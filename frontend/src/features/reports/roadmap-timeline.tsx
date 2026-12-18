import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { BookOpen, Flag, Wrench } from "lucide-react";
import { useLayoutEffect, useRef } from "react";

import { useReducedMotion } from "@/hooks/use-reduced-motion";
import type { LearningWeek } from "@/types/api";

gsap.registerPlugin(ScrollTrigger);

/** Week-by-week plan. The line fills as you scroll through the weeks. */
export function RoadmapTimeline({ weeks }: { weeks: LearningWeek[] }) {
  const root = useRef<HTMLOListElement>(null);
  const line = useRef<HTMLSpanElement>(null);
  const reduced = useReducedMotion();

  useLayoutEffect(() => {
    if (reduced) return;
    const context = gsap.context(() => {
      gsap.fromTo(
        line.current,
        { scaleY: 0 },
        {
          scaleY: 1,
          ease: "none",
          scrollTrigger: { trigger: root.current, start: "top 65%", end: "bottom 75%", scrub: 0.4 },
        },
      );
    }, root);
    return () => context.revert();
  }, [reduced, weeks]);

  return (
    <ol ref={root} className="relative space-y-6 pl-12 sm:pl-16">
      <span aria-hidden className="absolute top-2 bottom-2 left-4 w-0.5 bg-muted sm:left-5">
        <span
          ref={line}
          className="block size-full origin-top bg-gradient-to-b from-brand-cyan via-brand-blue to-brand-violet"
        />
      </span>
      {weeks.map((week) => (
        <li key={week.week} className="relative">
          <span
            aria-hidden
            className="absolute top-5 -left-12 grid size-9 place-items-center rounded-full border-2 border-brand-blue bg-surface-strong text-sm font-semibold sm:-left-16 sm:size-11"
          >
            {week.week}
          </span>
          <article className="glass rounded-2xl p-5 sm:p-6">
            <p className="text-sm text-muted-foreground">Week {week.week}</p>
            <h3 className="mt-1 text-lg font-semibold text-balance">{week.focus_area}</h3>
            <div className="mt-5 grid gap-6 md:grid-cols-2">
              <div>
                <h4 className="mb-2 flex items-center gap-2 text-sm font-medium">
                  <BookOpen className="size-4 text-primary" aria-hidden /> Study
                </h4>
                <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground marker:text-primary">
                  {week.topics.map((topic) => (
                    <li key={topic}>{topic}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 className="mb-2 flex items-center gap-2 text-sm font-medium">
                  <Wrench className="size-4 text-primary" aria-hidden /> Practice
                </h4>
                <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground marker:text-primary">
                  {week.practical_tasks.map((task) => (
                    <li key={task}>{task}</li>
                  ))}
                </ul>
              </div>
            </div>
            <p className="mt-5 flex gap-2.5 border-t border-border pt-4 text-sm">
              <Flag className="mt-0.5 size-4 shrink-0 text-success" aria-hidden />
              <span>
                <span className="font-medium">By the end:</span> {week.expected_outcome}
              </span>
            </p>
          </article>
        </li>
      ))}
    </ol>
  );
}
