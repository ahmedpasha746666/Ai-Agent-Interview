import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";

import { cn } from "@/utils/cn";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium [&_svg]:size-3",
  {
    variants: {
      tone: {
        muted: "border-border bg-muted text-muted-foreground",
        primary: "border-primary/30 bg-primary/12 text-foreground [&_svg]:text-primary",
        success: "border-success/35 bg-success/12 text-foreground [&_svg]:text-success",
        warning: "border-warning/40 bg-warning/12 text-foreground [&_svg]:text-warning",
        destructive: "border-destructive/35 bg-destructive/12 text-foreground [&_svg]:text-destructive",
        violet: "border-brand-violet/35 bg-brand-violet/12 text-foreground [&_svg]:text-brand-violet",
      },
    },
    defaultVariants: { tone: "muted" },
  },
);

export type BadgeTone = NonNullable<VariantProps<typeof badgeVariants>["tone"]>;

export function Badge({ className, tone, ...props }: ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
}
