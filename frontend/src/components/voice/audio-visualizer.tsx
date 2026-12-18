import { useEffect, useRef } from "react";

import { audioLevelStore } from "@/store/audio-level-store";
import { cn } from "@/utils/cn";

/**
 * Draws the active analyser: frequency bars or the raw waveform.
 * With no audio it draws a flat resting line, never fake movement.
 */
export function AudioVisualizer({ variant, className }: { variant: "bars" | "wave"; className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) return;

    let frame = 0;
    let width = 0;
    let height = 0;
    let data = new Uint8Array(2048);
    let gradient: CanvasGradient | string = "#4f8dff";

    const drawBars = (analyser: AnalyserNode | null) => {
      const gap = 3;
      const count = Math.max(12, Math.floor(width / 7));
      const barWidth = Math.max(1, (width - gap * (count - 1)) / count);
      let bins = 0;
      if (analyser) {
        analyser.getByteFrequencyData(data);
        // Speech sits below about 6 kHz, so only draw that range.
        const hertzPerBin = analyser.context.sampleRate / analyser.fftSize;
        bins = Math.min(analyser.frequencyBinCount, Math.floor(6000 / hertzPerBin));
      }
      context.fillStyle = gradient;
      for (let index = 0; index < count; index += 1) {
        // Mirror from the center outwards.
        const distance = Math.abs(index - (count - 1) / 2) / (count / 2);
        const bin = Math.floor(distance ** 1.5 * Math.max(0, bins - 1)) + 1;
        const value = analyser ? data[bin]! / 255 : 0;
        const barHeight = Math.max(2, value * height * 0.92);
        context.globalAlpha = analyser ? 0.45 + value * 0.55 : 0.3;
        context.beginPath();
        context.roundRect(
          index * (barWidth + gap),
          (height - barHeight) / 2,
          barWidth,
          barHeight,
          Math.min(barWidth, barHeight) / 2,
        );
        context.fill();
      }
    };

    const drawWave = (analyser: AnalyserNode | null) => {
      const middle = height / 2;
      context.strokeStyle = gradient;
      context.lineWidth = 2;
      context.globalAlpha = analyser ? 1 : 0.35;
      context.beginPath();
      context.moveTo(0, middle);
      if (analyser) {
        analyser.getByteTimeDomainData(data);
        const step = data.length / Math.max(1, width);
        for (let x = 0; x <= width; x += 2) {
          const sample = (data[Math.min(data.length - 1, Math.floor(x * step))]! - 128) / 128;
          context.lineTo(x, middle + Math.max(-1, Math.min(1, sample * 2.5)) * middle * 0.9);
        }
      } else {
        context.lineTo(width, middle);
      }
      context.stroke();
    };

    const render = () => {
      const { analyser } = audioLevelStore.getState();
      if (analyser && data.length !== analyser.fftSize) data = new Uint8Array(analyser.fftSize);
      context.clearRect(0, 0, width, height);
      if (variant === "bars") drawBars(analyser);
      else drawWave(analyser);
      context.globalAlpha = 1;
    };

    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio, 2);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = Math.max(1, width * ratio);
      canvas.height = Math.max(1, height * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      const styles = getComputedStyle(canvas);
      const fill = context.createLinearGradient(0, 0, Math.max(1, width), 0);
      ["--brand-cyan", "--brand-blue", "--brand-violet"].forEach((token, index) =>
        fill.addColorStop(index / 2, styles.getPropertyValue(token).trim()),
      );
      gradient = fill;
      render();
    };

    const tick = () => {
      render();
      frame = requestAnimationFrame(tick);
    };
    // Animate only while there is a live audio source.
    const sync = (active: boolean) => {
      cancelAnimationFrame(frame);
      if (active) tick();
      else render();
    };

    const observer = new ResizeObserver(resize);
    observer.observe(canvas);
    resize();
    sync(Boolean(audioLevelStore.getState().analyser));
    const unsubscribe = audioLevelStore.subscribe((next, previous) => {
      if (next.analyser !== previous.analyser) sync(Boolean(next.analyser));
    });
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      unsubscribe();
    };
  }, [variant]);

  return <canvas ref={canvasRef} aria-hidden className={cn("block h-16 w-full", className)} />;
}
