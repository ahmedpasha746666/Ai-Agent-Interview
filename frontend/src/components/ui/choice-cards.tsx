import type { LucideIcon } from "lucide-react";
import { RadioGroup } from "radix-ui";

import { cn } from "@/utils/cn";

interface Option<T extends string> {
  value: T;
  label: string;
  description?: string;
  icon?: LucideIcon;
}

/** Card-style single choice (arrow-key navigable radio group). */
export function ChoiceCards<T extends string>({
  label,
  value,
  onChange,
  options,
  className,
}: {
  label: string;
  value: T;
  onChange: (value: T) => void;
  options: Option<T>[];
  className?: string;
}) {
  return (
    <RadioGroup.Root
      aria-label={label}
      value={value}
      onValueChange={(next) => onChange(next as T)}
      className={cn("grid gap-3 sm:grid-cols-3", className)}
    >
      {options.map(({ value: option, label: text, description, icon: Icon }) => (
        <RadioGroup.Item
          key={option}
          value={option}
          className="group cursor-pointer rounded-xl border border-input bg-surface p-4 text-left transition-all hover:border-brand-blue/50 data-[state=checked]:border-brand-blue data-[state=checked]:bg-primary/10 data-[state=checked]:shadow-lg data-[state=checked]:shadow-brand-blue/20"
        >
          <span className="flex items-center gap-2 text-sm font-medium">
            {Icon && (
              <Icon className="size-4 text-muted-foreground group-data-[state=checked]:text-primary" aria-hidden />
            )}
            {text}
          </span>
          {description && <span className="mt-1.5 block text-xs text-muted-foreground">{description}</span>}
        </RadioGroup.Item>
      ))}
    </RadioGroup.Root>
  );
}
