import { useEffect, useRef } from "react";

import { useReducedMotion } from "@/hooks/use-reduced-motion";
import { cn } from "@/utils/cn";

/**
 * Grid with soft brand-colored light. Purely decorative.
 * still: no movement at all, for pages where the CPU is needed for
 * speech recognition (moving light makes frosted panels re-blur every frame).
 */
export function AmbientBackground({
  particles = false,
  still = false,
  className,
}: {
  particles?: boolean;
  still?: boolean;
  className?: string;
}) {
  return (
    <div aria-hidden className={cn("pointer-events-none fixed inset-0 -z-10 overflow-hidden", className)}>
      <div className="bg-grid absolute inset-0 [mask-image:radial-gradient(ellipse_at_50%_0%,black,transparent_75%)]" />
      <div className={cn("absolute -top-48 -left-32 size-[34rem] rounded-full bg-brand-blue/15 blur-[120px]", !still && "animate-float-slow")} />
      <div className={cn(
          "absolute top-1/4 -right-40 size-[30rem] rounded-full bg-brand-violet/12 blur-[120px] [animation-delay:-4s]",
          !still && "animate-float-slow",
        )} />
      {particles && !still && <ParticleField />}
    </div>
  );
}

const COLORS = ["105,205,245", "90,140,250", "155,115,245"];

/** Lightweight 2D canvas particles. Static with reduced motion. */
function ParticleField() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const reduced = useReducedMotion();

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;

    let frame = 0;
    let width = 0;
    let height = 0;
    let dots: { x: number; y: number; r: number; vx: number; vy: number; color: string; alpha: number }[] = [];

    const draw = () => {
      context.clearRect(0, 0, width, height);
      for (const dot of dots) {
        context.beginPath();
        context.arc(dot.x, dot.y, dot.r, 0, Math.PI * 2);
        context.fillStyle = `rgba(${dot.color},${dot.alpha})`;
        context.fill();
      }
    };
    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio, 1.5);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      const count = Math.min(70, Math.round((width * height) / 24_000));
      dots = Array.from({ length: count }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        r: 0.6 + Math.random() * 1.6,
        vx: (Math.random() - 0.5) * 0.16,
        vy: -0.04 - Math.random() * 0.16,
        color: COLORS[Math.floor(Math.random() * COLORS.length)]!,
        alpha: 0.2 + Math.random() * 0.5,
      }));
      draw();
    };
    const tick = () => {
      frame = requestAnimationFrame(tick);
      for (const dot of dots) {
        dot.x = (dot.x + dot.vx + width) % width;
        dot.y = (dot.y + dot.vy + height) % height;
      }
      draw();
    };

    resize();
    window.addEventListener("resize", resize);
    // requestAnimationFrame already pauses in hidden tabs.
    if (!reduced) frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
    };
  }, [reduced]);

  return <canvas ref={canvasRef} className="absolute inset-0 size-full" />;
}
