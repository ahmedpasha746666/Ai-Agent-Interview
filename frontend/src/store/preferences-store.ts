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
  showInterviewer: boolean;
  liveTranscript: boolean;
  /** Voice answers are hands-free; text answers are typed. */
  interviewMode: InterviewMode;
  set: <K extends keyof Omit<PreferencesState, "set" | "reset">>(key: K, value: PreferencesState[K]) => void;
  reset: () => void;
}

const defaults = {
  theme: "dark" as ThemePreference,
  motion: "system" as MotionPreference,
  enable3d: true,
  showInterviewer: true,
  liveTranscript: false,
  interviewMode: "voice" as InterviewMode,
};

export const usePreferences = create<PreferencesState>()(
  persist(
    (set) => ({
      ...defaults,
      set: (key, value) => set({ [key]: value } as Partial<PreferencesState>),
      reset: () => set(defaults),
    }),
    {
      name: "ia-preferences",
      version: 2,
      // Keep only the settings that still exist.
      migrate: (persisted) => {
        const stored = (persisted ?? {}) as Partial<typeof defaults>;
        return {
          ...defaults,
          ...(stored.theme && { theme: stored.theme }),
          ...(stored.motion && { motion: stored.motion }),
          ...(typeof stored.enable3d === "boolean" && { enable3d: stored.enable3d }),
          ...(typeof stored.showInterviewer === "boolean" && { showInterviewer: stored.showInterviewer }),
          ...(stored.interviewMode && { interviewMode: stored.interviewMode }),
        };
      },
    },
  ),
);
