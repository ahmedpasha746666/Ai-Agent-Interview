import { useCallback, useEffect, useRef, useState } from "react";

import { isRecordingSupported } from "@/hooks/use-media-devices";
import { describeMicError, openMicrophone, startMetering } from "@/utils/audio";

/** Live microphone level without recording (mic test and landing demo). */
export function useMicMonitor(deviceId: string) {
  const [state, setState] = useState<"idle" | "starting" | "active">("idle");
  const [error, setError] = useState<string | null>(null);
  const [heard, setHeard] = useState(false);
  const release = useRef<(() => void) | null>(null);
  const attempt = useRef(0);

  const stop = useCallback(() => {
    attempt.current += 1;
    release.current?.();
    release.current = null;
    setState("idle");
  }, []);

  const start = useCallback(
    async (threshold = 0.012) => {
      stop();
      const id = (attempt.current += 1);
      setError(null);
      setHeard(false);
      if (!isRecordingSupported()) {
        setError("This browser cannot access a microphone.");
        return;
      }
      setState("starting");
      try {
        const stream = await openMicrophone(deviceId);
        if (id !== attempt.current) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        const context = new AudioContext();
        void context.resume();
        const analyser = context.createAnalyser();
        analyser.fftSize = 2048;
        context.createMediaStreamSource(stream).connect(analyser);
        let speech = 0;
        const stopMeter = startMetering(analyser, "microphone", (rms, delta) => {
          if (rms < threshold || speech > 0.4) return;
          speech += delta;
          if (speech > 0.4) setHeard(true);
        });
        release.current = () => {
          stopMeter();
          stream.getTracks().forEach((track) => track.stop());
          void context.close();
        };
        setState("active");
      } catch (reason) {
        if (id !== attempt.current) return;
        setError(describeMicError(reason));
        setState("idle");
      }
    },
    [deviceId, stop],
  );

  // Switching device or leaving the page releases the microphone.
  useEffect(() => stop, [deviceId, stop]);

  return { state, error, heard, start, stop };
}
