import { Progress as Primitive } from "radix-ui";

import { cn } from "@/utils/cn";

/** Pass value={null} for an indeterminate bar. */
export function Progress({ value, label, className }: { value: number | null; label: string; className?: string }) {
  return (
    <Primitive.Root
      value={value === null ? null : Math.round(value)}
      aria-label={label}
      className={cn("relative h-1.5 w-full overflow-hidden rounded-full bg-muted", className)}
    >
      <Primitive.Indicator
        className={cn(
          "h-full rounded-full bg-gradient-to-r from-brand-cyan via-brand-blue to-brand-violet transition-[width] duration-500",
          value === null && "animate-gradient-pan bg-[length:200%_100%] opacity-70",
        )}
        style={{ width: value === null ? "100%" : `${Math.min(100, Math.max(0, value))}%` }}
      />
    </Primitive.Root>
  );
}
