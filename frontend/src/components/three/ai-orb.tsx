import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";

import { ErrorBoundary } from "@/components/common/error-boundary";
import { ORB_STATES, type OrbState } from "@/components/three/orb-states";
import { useReducedMotion } from "@/hooks/use-reduced-motion";
import { useWebGLSupport } from "@/hooks/use-webgl";
import { audioLevelStore } from "@/store/audio-level-store";
import { usePreferences } from "@/store/preferences-store";
import { cn } from "@/utils/cn";

const OrbScene = lazy(() => import("@/components/three/orb-scene"));

/**
 * AI presence orb. Uses WebGL when available, otherwise a CSS version.
 * lite: always the CSS version, where the CPU is needed for other work.
 */
export function AiOrb({ state = "idle", lite = false, className }: { state?: OrbState; lite?: boolean; className?: string }) {
  const enabled = usePreferences((store) => store.enable3d) && !lite;
  const supported = useWebGLSupport();
  const reduced = useReducedMotion();
  const fallback = <CssOrb state={state} />;
  // The first WebGL frame can take a while to compile, so the CSS orb stays until it is drawn.
  const [drawn, setDrawn] = useState(false);
  const onDrawn = useCallback(() => setDrawn(true), []);
  return (
    <div aria-hidden className={cn("relative", className)}>
      {enabled && supported ? (
        <ErrorBoundary fallback={fallback}>
          <Suspense fallback={fallback}>
            <OrbScene state={state} reduced={reduced} onDrawn={onDrawn} />
            {!drawn && <div className="absolute inset-0">{fallback}</div>}
          </Suspense>
        </ErrorBoundary>
      ) : (
        fallback
      )}
    </div>
  );
}

function CssOrb({ state }: { state: OrbState }) {
  const core = useRef<HTMLDivElement>(null);
  const reduced = useReducedMotion();
  const { color, accent } = ORB_STATES[state];

  useEffect(() => {
    if (reduced) return;
    return audioLevelStore.subscribe(({ level }) => {
      if (core.current) core.current.style.scale = String(1 + level * 0.18);
    });
  }, [reduced]);

  return (
    <div className="grid size-full place-items-center">
      <div
        ref={core}
        className="size-[58%] rounded-full transition-[background,box-shadow] duration-700"
        style={{
          background: `radial-gradient(circle at 32% 28%, ${accent}, ${color} 52%, #0a1024 112%)`,
          boxShadow: `0 0 70px -8px ${color}`,
        }}
      />
    </div>
  );
}
