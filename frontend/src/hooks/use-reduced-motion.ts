import { useEffect, useSyncExternalStore } from "react";

import { usePreferences } from "@/store/preferences-store";

const reduceQuery = "(prefers-reduced-motion: reduce)";

function subscribe(callback: () => void) {
  const media = window.matchMedia(reduceQuery);
  media.addEventListener("change", callback);
  return () => media.removeEventListener("change", callback);
}

/** True when animations should be minimized (OS setting or app preference). */
export function useReducedMotion(): boolean {
  const preference = usePreferences((state) => state.motion);
  const systemReduce = useSyncExternalStore(subscribe, () => window.matchMedia(reduceQuery).matches, () => false);
  if (preference === "reduce") return true;
  if (preference === "full") return false;
  return systemReduce;
}

/** Mirrors the motion preference onto <html> for CSS. Mount once. */
export function useApplyReducedMotion() {
  const reduced = useReducedMotion();
  useEffect(() => {
    document.documentElement.dataset.reducedMotion = String(reduced);
  }, [reduced]);
  return reduced;
}
