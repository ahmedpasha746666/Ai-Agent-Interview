import { useEffect, useState } from "react";

import { AiOrb } from "@/components/three/ai-orb";
import { Progress } from "@/components/ui/progress";
import { formatDuration } from "@/utils/format";

/**
 * Shown during long AI requests. The backend reports no intermediate
 * progress, so this shows real elapsed time, never an invented percentage.
 */
export function AiWorking({ title, description }: { title: string; description: string }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const started = Date.now();
    const timer = window.setInterval(() => setSeconds((Date.now() - started) / 1000), 1000);
    return () => window.clearInterval(timer);
  }, []);
  return (
    <div className="glass flex flex-col items-center rounded-2xl px-6 py-10 text-center">
      <AiOrb lite state="thinking" className="size-44" />
      <div role="status">
        <h2 className="mt-4 text-xl font-semibold">{title}</h2>
        <p className="mt-2 max-w-md text-sm text-muted-foreground">{description}</p>
      </div>
      <Progress value={null} label={title} className="mt-6 max-w-xs" />
      <p className="mt-3 font-mono text-xs text-muted-foreground" aria-hidden>
        {formatDuration(seconds)} elapsed
      </p>
    </div>
  );
}
