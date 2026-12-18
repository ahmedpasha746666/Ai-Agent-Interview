import { motion } from "motion/react";
import { useId } from "react";

import { AnimatedCounter } from "@/components/common/animated-counter";
import { useReducedMotion } from "@/hooks/use-reduced-motion";
import { cn } from "@/utils/cn";
import { scoreBand } from "@/utils/format";

export function ScoreRing({
  score,
  size = 180,
  label = "Overall score",
  className,
}: {
  score: number | null;
  size?: number;
  label?: string;
  className?: string;
}) {
  const gradient = useId();
  const reduced = useReducedMotion();
  const fraction = Math.min(1, Math.max(0, (score ?? 0) / 100));
  const small = size < 110;
  return (
    <div
      role="img"
      aria-label={score === null ? `${label}: not scored` : `${label}: ${score.toFixed(0)} out of 100`}
      className={cn("relative shrink-0", className)}
      style={{ width: size, height: size }}
    >
      <svg viewBox="0 0 120 120" className="size-full -rotate-90">
        <defs>
          <linearGradient id={gradient} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="var(--brand-cyan)" />
            <stop offset="55%" stopColor="var(--brand-blue)" />
            <stop offset="100%" stopColor="var(--brand-violet)" />
          </linearGradient>
        </defs>
        <circle cx="60" cy="60" r="52" fill="none" stroke="var(--muted)" strokeWidth="8" />
        {fraction > 0 && (
          <motion.circle
            cx="60"
            cy="60"
            r="52"
            fill="none"
            stroke={`url(#${gradient})`}
            strokeWidth="8"
            strokeLinecap="round"
            initial={{ pathLength: reduced ? fraction : 0 }}
            animate={{ pathLength: fraction }}
            transition={{ duration: reduced ? 0 : 1.3, ease: [0.2, 0.7, 0.2, 1] }}
          />
        )}
      </svg>
      <div aria-hidden className="absolute inset-0 grid place-content-center text-center">
        <span className={cn("font-semibold", small ? "text-base" : "text-4xl")}>
          {score === null ? "N/A" : small ? score.toFixed(0) : <AnimatedCounter value={score} />}
        </span>
        {!small && <span className="mt-1 text-xs text-muted-foreground">{scoreBand(score).label}</span>}
      </div>
    </div>
  );
}
