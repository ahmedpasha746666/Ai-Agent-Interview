import { useEffect, useState } from "react";

const key = (id: string) => `ia-time:${id}`;

/**
 * Seconds spent in an interview. Time away after leaving is not counted,
 * which is why this does not use the server's start time.
 */
export function useActiveTime(id: string): number {
  const [seconds, setSeconds] = useState(() => Number(localStorage.getItem(key(id))) || 0);

  useEffect(() => {
    const base = Number(localStorage.getItem(key(id))) || 0;
    const started = Date.now();
    const timer = window.setInterval(() => {
      const total = base + (Date.now() - started) / 1000;
      localStorage.setItem(key(id), String(Math.floor(total)));
      setSeconds(total);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [id]);

  return seconds;
}

export function clearActiveTimes() {
  for (const name of Object.keys(localStorage)) if (name.startsWith("ia-time:")) localStorage.removeItem(name);
}
