import { useCallback, useEffect, useRef, useState } from "react";

import { startMetering } from "@/utils/audio";

export type PlayerState = "idle" | "loading" | "playing" | "blocked" | "error";

interface SpeakOptions {
  /** Loads the audio from the backend. */
  load: (signal: AbortSignal) => Promise<Blob>;
  /** Spoken by the browser voice if loading fails. */
  fallbackText?: string;
  volume?: number;
  rate?: number;
}

/**
 * Plays question audio through an analyser so visuals react to the real
 * signal. Browser speech is an optional fallback; it exposes no signal, so
 * visualizers stay at rest while it speaks.
 */
export function useAudioPlayer() {
  const [state, setState] = useState<PlayerState>("idle");
  const cleanup = useRef<(() => void) | null>(null);
  const context = useRef<AudioContext | null>(null);

  const stop = useCallback(() => {
    cleanup.current?.();
    cleanup.current = null;
    setState("idle");
  }, []);

  /**
   * Starts playback. The returned promise settles when the audio has
   * finished, failed, been blocked or been stopped, so callers can act
   * when the question has been heard.
   */
  const play = useCallback(({ load, fallbackText, volume = 1, rate }: SpeakOptions): Promise<void> => {
    cleanup.current?.();
    let settle: () => void = () => undefined;
    const finished = new Promise<void>((resolve) => {
      settle = resolve;
    });
    const abort = new AbortController();
    const disposers: (() => void)[] = [() => abort.abort(), () => settle()];
    const dispose = () => {
      while (disposers.length) disposers.pop()!();
    };
    cleanup.current = dispose;
    const isCurrent = () => cleanup.current === dispose && !abort.signal.aborted;
    const finish = (next: PlayerState) => {
      if (!isCurrent()) return;
      dispose();
      cleanup.current = null;
      setState(next);
    };

    const run = async () => {
      setState("loading");
      try {
        const blob = await load(abort.signal);
        if (!isCurrent()) return;
        const url = URL.createObjectURL(blob);
        disposers.push(() => URL.revokeObjectURL(url));

        context.current ??= new AudioContext();
        const audioContext = context.current;
        // Without a user gesture resume() never settles: don't wait for it.
        if (audioContext.state === "suspended") {
          await Promise.race([audioContext.resume(), new Promise((resolve) => setTimeout(resolve, 250))]);
        }
        if (!isCurrent()) return;
        if (audioContext.state !== "running") {
          finish("blocked");
          return;
        }

        const audio = new Audio(url);
        const gain = audioContext.createGain();
        gain.gain.value = volume;
        const analyser = audioContext.createAnalyser();
        analyser.fftSize = 2048;
        analyser.smoothingTimeConstant = 0.8;
        const source = audioContext.createMediaElementSource(audio);
        source.connect(analyser).connect(gain).connect(audioContext.destination);
        disposers.push(() => {
          audio.onended = null;
          audio.onerror = null;
          audio.pause();
          source.disconnect();
          analyser.disconnect();
          gain.disconnect();
        });
        audio.onended = () => finish("idle");
        audio.onerror = () => finish("error");
        await audio.play();
        if (!isCurrent()) return;
        disposers.push(startMetering(analyser, "playback"));
        setState("playing");
      } catch (reason) {
        if (!isCurrent()) return;
        if (reason instanceof DOMException && reason.name === "NotAllowedError") {
          finish("blocked");
          return;
        }
        if (!fallbackText || !("speechSynthesis" in window)) {
          finish("error");
          return;
        }
        const utterance = new SpeechSynthesisUtterance(fallbackText);
        utterance.volume = volume;
        // The backend rate is words per minute; about 170 is normal speed.
        utterance.rate = Math.min(2, Math.max(0.5, (rate ?? 170) / 170));
        utterance.onstart = () => isCurrent() && setState("playing");
        utterance.onend = () => finish("idle");
        utterance.onerror = (event) => finish(event.error === "not-allowed" ? "blocked" : "error");
        disposers.push(() => {
          utterance.onend = null;
          utterance.onerror = null;
          window.speechSynthesis.cancel();
        });
        window.speechSynthesis.speak(utterance);
      }
    };
    void run();
    return finished;
  }, []);

  useEffect(
    () => () => {
      cleanup.current?.();
      cleanup.current = null;
      void context.current?.close();
      context.current = null;
    },
    [],
  );

  return { state, play, stop };
}
