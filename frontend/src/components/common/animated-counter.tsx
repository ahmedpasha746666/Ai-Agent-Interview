import { animate, useInView } from "motion/react";
import { useEffect, useRef } from "react";

import { useReducedMotion } from "@/hooks/use-reduced-motion";

/** Counts up to the value when scrolled into view. */
export function AnimatedCounter({ value, digits = 0, suffix = "" }: { value: number; digits?: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const shown = useRef(0);
  const visible = useInView(ref, { once: true });
  const reduced = useReducedMotion();

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    // Keep a visible value even before the element scrolls into view.
    if (!node.textContent) node.textContent = `${(0).toFixed(digits)}${suffix}`;
    const write = (current: number) => {
      shown.current = current;
      node.textContent = `${current.toFixed(digits)}${suffix}`;
    };
    if (reduced) {
      write(value);
      return;
    }
    if (!visible) return;
    const controls = animate(shown.current, value, { duration: 1.1, ease: [0.2, 0.7, 0.2, 1], onUpdate: write });
    return () => controls.stop();
  }, [value, digits, suffix, visible, reduced]);

  return (
    <>
      {/* Text is written by the effect, so React must not own it. */}
      <span ref={ref} aria-hidden />
      <span className="sr-only">
        {value.toFixed(digits)}
        {suffix}
      </span>
    </>
  );
}
