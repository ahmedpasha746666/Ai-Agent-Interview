import { env } from "@/config/env";
import { cn } from "@/utils/cn";

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <span aria-hidden className="relative grid size-8 shrink-0 place-items-center">
        <span className="absolute inset-0 rounded-full bg-gradient-to-br from-brand-cyan via-brand-blue to-brand-violet opacity-90" />
        <span className="absolute inset-[5px] rounded-full bg-background/80" />
        <span className="z-10 size-2.5 rounded-full bg-gradient-to-br from-brand-cyan to-brand-violet" />
      </span>
      <span className="font-display text-base font-semibold tracking-tight">{env.appName}</span>
    </span>
  );
}
