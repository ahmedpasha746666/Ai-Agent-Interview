import { Slider as Primitive } from "radix-ui";
import { useId } from "react";

interface SliderFieldProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  hint?: string;
  format?: (value: number) => string;
  onChange: (value: number) => void;
  disabled?: boolean;
}

export function SliderField({ label, value, min, max, step = 1, hint, format, onChange, disabled }: SliderFieldProps) {
  const id = useId();
  const text = format ? format(value) : String(value);
  return (
    <div className="space-y-3">
      <div className="flex items-baseline justify-between gap-3">
        <span id={id} className="text-sm font-medium">
          {label}
        </span>
        <span className="font-mono text-sm text-foreground tabular-nums">{text}</span>
      </div>
      <Primitive.Root
        className="relative flex h-5 w-full touch-none items-center select-none data-disabled:opacity-50"
        value={[value]}
        min={min}
        max={max}
        step={step}
        disabled={disabled}
        onValueChange={([next]) => next !== undefined && onChange(next)}
      >
        <Primitive.Track className="relative h-1.5 grow overflow-hidden rounded-full bg-muted">
          <Primitive.Range className="absolute h-full bg-gradient-to-r from-brand-cyan to-brand-blue" />
        </Primitive.Track>
        <Primitive.Thumb
          aria-labelledby={id}
          aria-valuetext={text}
          className="block size-5 cursor-grab rounded-full border-2 border-brand-blue bg-white shadow-lg transition-transform hover:scale-110 active:cursor-grabbing"
        />
      </Primitive.Root>
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}
