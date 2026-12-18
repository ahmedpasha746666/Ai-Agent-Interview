import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ThemePreference = "dark" | "light" | "system";
export type MotionPreference = "system" | "reduce" | "full";
export type InterviewMode = "voice" | "text";

interface PreferencesState {
  theme: ThemePreference;
  motion: MotionPreference;
  /** Render the 3D orb (falls back automatically without WebGL). */
  enable3d: boolean;
  micDeviceId: string;
  interviewMode: InterviewMode;
  autoPlayQuestions: boolean;
  playbackVolume: number;
  ttsVoiceId: string;
  ttsRate: number;
  browserSpeechFallback: boolean;
  autoStopOnSilence: boolean;
  set: <K extends keyof Omit<PreferencesState, "set" | "reset">>(key: K, value: PreferencesState[K]) => void;
  reset: () => void;
}

const defaults = {
  theme: "dark" as ThemePreference,
  motion: "system" as MotionPreference,
  enable3d: true,
  micDeviceId: "default",
  interviewMode: "voice" as InterviewMode,
  autoPlayQuestions: true,
  playbackVolume: 0.9,
  ttsVoiceId: "default",
  ttsRate: 170,
  browserSpeechFallback: true,
  autoStopOnSilence: true,
};

export const usePreferences = create<PreferencesState>()(
  persist(
    (set) => ({
      ...defaults,
      set: (key, value) => set({ [key]: value } as Partial<PreferencesState>),
      reset: () => set(defaults),
    }),
    { name: "ia-preferences", version: 1 },
  ),
);
