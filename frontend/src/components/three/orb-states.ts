export type OrbState =
  | "idle"
  | "speaking"
  | "listening"
  | "recording"
  | "transcribing"
  | "thinking"
  | "processing"
  | "error"
  | "completed";

/** Hex values because three.js cannot parse oklch CSS colors. */
export const ORB_STATES: Record<
  OrbState,
  { label: string; color: string; accent: string; distort: number; speed: number }
> = {
  idle: { label: "Ready", color: "#3b6ff0", accent: "#58cdf5", distort: 0.22, speed: 1.1 },
  speaking: { label: "Speaking", color: "#1fa8ea", accent: "#6fe3ff", distort: 0.3, speed: 2 },
  listening: { label: "Your turn", color: "#3f7bff", accent: "#8f7bff", distort: 0.24, speed: 1.4 },
  recording: { label: "Recording", color: "#e0457b", accent: "#ff9d7a", distort: 0.28, speed: 1.8 },
  transcribing: { label: "Transcribing", color: "#7b5cf5", accent: "#5cc8ff", distort: 0.36, speed: 3 },
  thinking: { label: "Thinking", color: "#8a4df0", accent: "#4f8dff", distort: 0.42, speed: 3.4 },
  processing: { label: "Processing", color: "#5b62f5", accent: "#51d6f0", distort: 0.36, speed: 2.8 },
  error: { label: "Needs attention", color: "#d94343", accent: "#ff9a6b", distort: 0.16, speed: 0.7 },
  completed: { label: "Completed", color: "#19a974", accent: "#7be8c0", distort: 0.16, speed: 0.8 },
};
