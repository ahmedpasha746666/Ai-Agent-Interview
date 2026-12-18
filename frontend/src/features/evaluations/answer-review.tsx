import { ChevronDown } from "lucide-react";
import { Accordion } from "radix-ui";

import { ScoreRing } from "@/components/common/score-ring";
import { Badge } from "@/components/ui/badge";
import type { EvaluationMetrics, QuestionKind } from "@/types/api";
import { METRIC_LABELS } from "@/utils/format";

/** Shared by live evaluations and saved reports. */
export interface ReviewItem {
  id: string;
  sequence: number;
  kind: QuestionKind;
  followupNumber: number;
  topic: string;
  question: string;
  answer: string | null;
  status: string;
  score: number | null;
  metrics: Partial<EvaluationMetrics> | null;
  feedback: string;
  strengths: string[];
  missing: string[];
  incorrect: string[];
  suggestions: string[];
}

function PointList({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div>
      <h4 className="mb-2 text-sm font-medium">{title}</h4>
      <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground marker:text-primary">
        {items.map((item, index) => (
          <li key={index}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

export function AnswerReview({ items }: { items: ReviewItem[] }) {
  return (
    <Accordion.Root type="multiple" className="space-y-3">
      {items.map((item) => (
        <Accordion.Item
          key={item.id}
          value={item.id}
          className={item.kind === "followup" ? "glass ml-4 rounded-2xl sm:ml-10" : "glass rounded-2xl"}
        >
          <Accordion.Header>
            <Accordion.Trigger className="group flex w-full cursor-pointer items-center gap-4 rounded-2xl p-4 text-left sm:p-5">
              <ScoreRing score={item.score} size={52} label="Answer score" />
              <span className="min-w-0 flex-1">
                <span className="mb-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  {item.kind === "followup" ? (
                    <Badge tone="violet">
                      Q{item.sequence} follow-up {item.followupNumber || ""}
                    </Badge>
                  ) : (
                    <Badge tone="primary">Question {item.sequence}</Badge>
                  )}
                  {item.topic}
                  {item.status === "skipped" && <Badge>Skipped</Badge>}
                  {item.status === "failed" && <Badge tone="destructive">Could not be scored</Badge>}
                </span>
                <span className="block text-sm leading-relaxed font-medium">{item.question}</span>
              </span>
              <ChevronDown
                className="size-5 shrink-0 text-muted-foreground transition-transform group-data-[state=open]:rotate-180"
                aria-hidden
              />
            </Accordion.Trigger>
          </Accordion.Header>
          <Accordion.Content className="border-t border-border p-5">
            {item.answer && (
              <div className="mb-5 rounded-xl bg-muted p-4">
                <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">Your answer</h4>
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{item.answer}</p>
              </div>
            )}
            {item.feedback && <p className="mb-5 max-w-3xl text-sm leading-relaxed">{item.feedback}</p>}
            {item.metrics && Object.keys(item.metrics).length > 0 && (
              <dl className="mb-6 flex flex-wrap gap-x-8 gap-y-3">
                {Object.entries(METRIC_LABELS).map(([key, label]) => {
                  const value = item.metrics?.[key as keyof EvaluationMetrics];
                  return (
                    <div key={key}>
                      <dt className="text-xs text-muted-foreground">{label}</dt>
                      <dd className="mt-0.5 text-lg font-semibold">
                        {value === null || value === undefined ? "N/A" : Math.round(value)}
                      </dd>
                    </div>
                  );
                })}
              </dl>
            )}
            <div className="grid gap-6 md:grid-cols-2">
              <PointList title="What worked" items={item.strengths} />
              <PointList title="Missing concepts" items={item.missing} />
              <PointList title="To correct" items={item.incorrect} />
              <PointList title="Next time" items={item.suggestions} />
            </div>
          </Accordion.Content>
        </Accordion.Item>
      ))}
    </Accordion.Root>
  );
}
