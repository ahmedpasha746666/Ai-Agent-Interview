import { createStore } from "zustand/vanilla";

/**
 * Real-time audio level (0..1) from the active analyser: the microphone
 * while recording, or question playback while the AI speaks.
 * Written every animation frame and read imperatively (getState) by
 * visualizers, so it never triggers React re-renders.
 */
export interface AudioLevelState {
  level: number;
  source: "none" | "microphone" | "playback";
  analyser: AnalyserNode | null;
}

export const audioLevelStore = createStore<AudioLevelState>(() => ({
  level: 0,
  source: "none",
  analyser: null,
}));

export function setAudioSource(source: AudioLevelState["source"], analyser: AnalyserNode | null) {
  audioLevelStore.setState({ source, analyser, level: 0 });
}

export function setAudioLevel(level: number) {
  audioLevelStore.setState({ level });
}

export function clearAudioSource(analyser: AnalyserNode | null) {
  // Only clear if the caller still owns the active source.
  if (audioLevelStore.getState().analyser === analyser) {
    audioLevelStore.setState({ source: "none", analyser: null, level: 0 });
  }
}
