import { clearAudioSource, setAudioLevel, setAudioSource } from "@/store/audio-level-store";

/** Root-mean-square amplitude, on the same scale as the backend VAD_THRESHOLD. */
export function readRms(analyser: AnalyserNode, buffer: Float32Array<ArrayBuffer>): number {
  analyser.getFloatTimeDomainData(buffer);
  let sum = 0;
  for (let index = 0; index < buffer.length; index += 1) sum += buffer[index]! * buffer[index]!;
  return Math.sqrt(sum / buffer.length);
}

/**
 * Publishes the analyser's real level to audioLevelStore each frame.
 * Returns a function that stops metering and releases the source.
 */
export function startMetering(
  analyser: AnalyserNode,
  source: "microphone" | "playback",
  onFrame?: (rms: number, deltaSeconds: number) => void,
): () => void {
  const buffer = new Float32Array(analyser.fftSize);
  let frame = 0;
  let level = 0;
  let previous = performance.now();
  setAudioSource(source, analyser);

  const tick = (now: number) => {
    frame = requestAnimationFrame(tick);
    const rms = readRms(analyser, buffer);
    const target = Math.min(1, rms * 7);
    // Fast attack, slow release reads naturally as speech.
    level += (target - level) * (target > level ? 0.45 : 0.12);
    setAudioLevel(level);
    const delta = Math.min(0.25, Math.max(0, (now - previous) / 1000));
    previous = now;
    onFrame?.(rms, delta);
  };
  frame = requestAnimationFrame(tick);

  return () => {
    cancelAnimationFrame(frame);
    clearAudioSource(analyser);
  };
}

const MIME_CANDIDATES = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];

export function pickRecordingMimeType(): string | undefined {
  return MIME_CANDIDATES.find((type) => MediaRecorder.isTypeSupported(type));
}

export async function openMicrophone(deviceId: string): Promise<MediaStream> {
  const base: MediaTrackConstraints = { echoCancellation: true, noiseSuppression: true, autoGainControl: true };
  if (!deviceId || deviceId === "default") return navigator.mediaDevices.getUserMedia({ audio: base });
  try {
    return await navigator.mediaDevices.getUserMedia({ audio: { ...base, deviceId: { exact: deviceId } } });
  } catch (error) {
    // The saved microphone was unplugged: use the system default.
    if (error instanceof DOMException && ["OverconstrainedError", "NotFoundError"].includes(error.name)) {
      return navigator.mediaDevices.getUserMedia({ audio: base });
    }
    throw error;
  }
}

export function describeMicError(error: unknown): string {
  if (error instanceof DOMException) {
    if (error.name === "NotAllowedError" || error.name === "SecurityError")
      return "Microphone access is blocked. Allow it in your browser's site settings, or answer by typing.";
    if (error.name === "NotFoundError" || error.name === "OverconstrainedError")
      return "No microphone was found. Connect one, or answer by typing.";
    if (error.name === "NotReadableError") return "The microphone is being used by another application.";
  }
  return "Recording could not start. Try again, or answer by typing.";
}
