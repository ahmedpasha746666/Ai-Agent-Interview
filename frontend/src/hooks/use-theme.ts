import { useEffect, useSyncExternalStore } from "react";

import { usePreferences } from "@/store/preferences-store";

const darkQuery = "(prefers-color-scheme: dark)";

function subscribe(callback: () => void) {
  const media = window.matchMedia(darkQuery);
  media.addEventListener("change", callback);
  return () => media.removeEventListener("change", callback);
}

function useSystemDark() {
  return useSyncExternalStore(subscribe, () => window.matchMedia(darkQuery).matches, () => true);
}

/** Resolved theme ("dark" | "light") honoring the "system" preference. */
export function useResolvedTheme(): "dark" | "light" {
  const theme = usePreferences((state) => state.theme);
  const systemDark = useSystemDark();
  return theme === "system" ? (systemDark ? "dark" : "light") : theme;
}

/** Applies the theme class to <html>. Mount once at the app root. */
export function useApplyTheme() {
  const resolved = useResolvedTheme();
  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("dark", resolved === "dark");
    root.style.colorScheme = resolved;
  }, [resolved]);
  return resolved;
}
