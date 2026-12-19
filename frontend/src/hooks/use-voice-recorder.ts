import { useCallback, useEffect, useRef, useState } from "react";

import { isRecordingSupported } from "@/hooks/use-media-devices";
import { describeMicError, openMicrophone, pickRecordingMimeType, startMetering } from "@/utils/audio";

import { streamWhisper } from "@/utils/whisper-stream";
import { startTranscript } from "@/utils/live-transcript";

export type RecorderState = "idle" | "requesting" | "recording" | "stopping" | "error";

export interface VadSettings {
  threshold: number;
  silenceSeconds: number;
  minSpeechSeconds: number;
  maxRecordSeconds: number;
  /** Stop (with no speech) if nothing is heard for this long. */
  waitForSpeechSeconds?: number;
}

interface Options {
  executionId: string;
  questionId: string;
  language?: string;
  vad: VadSettings;
  autoStop: boolean;
  onComplete: (recording: { transcript: string; blob: Blob; seconds: number; speechDetected: boolean }) => void;
}

interface ActiveRecording {
  recorder: MediaRecorder;
  release: () => void;
  discard: boolean;
}

/**
 * Records the default microphone with MediaRecorder and stops by itself
 * after speech followed by silence, or at the maximum length.
 */
export function useVoiceRecorder({ executionId, questionId, language, vad, autoStop, onComplete }: Options) {
  const [state, setState] = useState<RecorderState>("idle");
  const [preview, setPreview] = useState("");
  const [seconds, setSeconds] = useState(0);
  const [heardSpeech, setHeardSpeech] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const active = useRef<ActiveRecording | null>(null);
  // Invalidates a pending permission prompt when cancelled or unmounted.
  const attempt = useRef(0);
  const latest = useRef({ vad, autoStop, onComplete });

  useEffect(() => {
    latest.current = { vad, autoStop, onComplete };
  });

  const stop = useCallback(() => {
    const current = active.current;
    if (current && current.recorder.state !== "inactive") {
      setState("stopping");
      current.recorder.stop();
    }
  }, []);

  const cancel = useCallback(() => {
    attempt.current += 1;
    const current = active.current;
    active.current = null;
    if (current) {
      current.discard = true;
      if (current.recorder.state !== "inactive") current.recorder.stop();
      current.release();
    }
    setSeconds(0);
    setHeardSpeech(false);
    setState("idle");
  }, []);

  const start = useCallback(async () => {
    if (active.current) return;
    setPreview("");
    setError(null);
    setSeconds(0);
    setHeardSpeech(false);
    if (!isRecordingSupported()) {
      setError("This browser cannot record audio. Answer by typing instead.");
      setState("error");
      return;
    }

    const id = (attempt.current += 1);
    setState("requesting");
    let stream: MediaStream;
    try {
      stream = await openMicrophone("default");
    } catch (reason) {
      if (id !== attempt.current) return;
      setError(describeMicError(reason));
      setState("error");
      return;
    }
    if (id !== attempt.current) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }

    let context: AudioContext | null = null;
    try {
      context = new AudioContext();
      void context.resume();
      const analyser = context.createAnalyser();
      analyser.fftSize = 2048;
      analyser.smoothingTimeConstant = 0.8;
      const source = context.createMediaStreamSource(stream);
      source.connect(analyser);

      const mimeType = pickRecordingMimeType();
      const recorder = new MediaRecorder(stream, { mimeType, audioBitsPerSecond: 64_000 });
      const chunks: Blob[] = [];
      let elapsed = 0;
      let shown = 0;
      let speech = 0;
      let silence = 0;
      let announced = false;

      const stopMeter = startMetering(analyser, "microphone", (rms, delta) => {
        if (recorder.state !== "recording") return;
        const { vad: settings, autoStop: auto } = latest.current;
        // Wall clock, so throttled background tabs stay accurate.
        elapsed = (performance.now() - startedAt) / 1000;
        if (elapsed - shown >= 0.2) {
          shown = elapsed;
          setSeconds(elapsed);
        }
        if (rms >= settings.threshold) {
          speech += delta;
          silence = 0;
        } else {
          silence += delta;
        }
        if (!announced && speech >= settings.minSpeechSeconds) {
          announced = true;
          setHeardSpeech(true);
        }
        const finished = auto && speech >= settings.minSpeechSeconds && silence >= settings.silenceSeconds;
        const gaveUp =
          settings.waitForSpeechSeconds !== undefined && !announced &&
          elapsed >= settings.waitForSpeechSeconds && silence >= settings.silenceSeconds;
        if (finished || gaveUp) stop();
      });
      // Animation frames pause in hidden tabs; this limit must not.
      const limit = window.setTimeout(stop, latest.current.vad.maxRecordSeconds * 1000);

      let live: ReturnType<typeof startTranscript> = null;
      let local: ReturnType<typeof streamWhisper> | undefined;
      let released = false;
      const audioContext = context;
      const release = () => {
        if (session.discard) {
          live?.cancel();
          local?.cancel();
        }
        if (released) return;
        released = true;
        window.clearTimeout(limit);
        stopMeter();
        stream.getTracks().forEach((track) => track.stop());
        void audioContext.close();
      };

      const session: ActiveRecording = { recorder, release, discard: false };
      const startedAt = performance.now();
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunks.push(event.data);
      };
      recorder.onerror = () => {
        session.discard = true;
        release();
        if (active.current === session) active.current = null;
        setError("Recording stopped unexpectedly. Please record again.");
        setState("error");
      };
      recorder.onstop = async () => {
        if (session.discard) return;
        setState("stopping");
        const total = (performance.now() - startedAt) / 1000;
        const localResult = local?.finish(total);
        // Browser captions can be incomplete even when marked final.
        live?.cancel();
        release();
        const transcript = (await localResult) || "";
        if (session.discard) return;
        active.current = null;
        setSeconds(total);
        setState("idle");
        latest.current.onComplete({
          transcript,
          blob: new Blob(chunks, { type: recorder.mimeType || mimeType || "audio/webm" }),
          seconds: total,
          speechDetected: speech > 0 || Boolean(transcript),
        });
      };

      recorder.start(250);
      let browserText = "";
      let localText = "";
      if (language) live = startTranscript(language, (text) => {
        browserText = text;
        setPreview(text || localText);
      });
      try {
        local = streamWhisper(source, executionId, questionId, latest.current.vad.threshold, (text) => {
          localText = text;
          if (!browserText) setPreview(text);
        });
      } catch {
        // MediaRecorder still provides the complete recording on older browsers.
      }
      active.current = session;
      setState("recording");
    } catch (reason) {
      stream.getTracks().forEach((track) => track.stop());
      void context?.close();
      setError(describeMicError(reason));
      setState("error");
    }
  }, [stop, language, executionId, questionId]);

  // Release the microphone if the page is left while recording.
  useEffect(() => cancel, [cancel]);

  return { state, preview, seconds, heardSpeech, error, start, stop, cancel };
}
