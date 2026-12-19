import { Orbit, UserRound } from "lucide-react";
import { lazy, Suspense, useCallback, useState } from "react";

import { ErrorBoundary } from "@/components/common/error-boundary";
import { AiOrb } from "@/components/three/ai-orb";
import { ORB_STATES, type OrbState } from "@/components/three/orb-states";
import { Button } from "@/components/ui/button";
import { useReducedMotion } from "@/hooks/use-reduced-motion";
import { useWebGLSupport } from "@/hooks/use-webgl";
import { usePreferences } from "@/store/preferences-store";
import { cn } from "@/utils/cn";

const AvatarScene = lazy(() => import("./avatar-scene"));

export function Interviewer({ state, className, switchable = false }: {
  state: OrbState;
  className?: string;
  switchable?: boolean;
}) {
  const supported = useWebGLSupport();
  const enabled = usePreferences((s) => s.showInterviewer);
  const set = usePreferences((s) => s.set);
  const reduced = useReducedMotion();
  const [failed, setFailed] = useState(false);
  const onFailure = useCallback(() => setFailed(true), []);
  const fallback = <AiOrb lite state={state} className="size-full" />;
  const show = enabled && supported && !failed;
  const { color, accent } = ORB_STATES[state];

  return (
    <div className={cn("relative shrink-0", className)}>
      <ErrorBoundary fallback={fallback}>
        {show ? (
          <Suspense fallback={fallback}>
            <div aria-hidden className="size-full overflow-hidden rounded-full border border-white/20"
              style={{
                background: "radial-gradient(ellipse at 46% 68%, #a9c9e2, #456489 55%, #202e4a 90%)",
                boxShadow: `0 0 0 4px var(--background), 0 0 0 6px ${accent}99, 0 10px 48px ${color}40`,
              }}>
              <AvatarScene state={state} reduced={reduced} onFailure={onFailure} />
            </div>
          </Suspense>
        ) : fallback}
        {switchable && supported && !failed && (
          <Button
            variant="secondary"
            size="icon"
            className="absolute right-[3%] bottom-[3%] rounded-full border bg-background shadow-md"
            aria-label={show ? "Switch to orb" : "Show 3D interviewer"}
            title={show ? "Switch to orb" : "Show 3D interviewer"}
            onClick={() => set("showInterviewer", !enabled)}
          >
            {show ? <Orbit /> : <UserRound />}
          </Button>
        )}
      </ErrorBoundary>
    </div>
  );
}
