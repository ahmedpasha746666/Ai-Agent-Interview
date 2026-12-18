import { MessageSquareText } from "lucide-react";
import { useEffect, useRef } from "react";

import { Badge } from "@/components/ui/badge";
import { useTranscript } from "@/features/interviews/queries";
import { errorMessage } from "@/services/http";

/** Saved questions and answers so far. */
export function Conversation({ executionId }: { executionId: string }) {
  const { data, error } = useTranscript(executionId);
  const list = useRef<HTMLOListElement>(null);
  const count = data?.answers.length ?? 0;

  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [count]);

  if (error)
    return (
      <p role="alert" className="p-5 text-sm text-destructive">
        {errorMessage(error)}
      </p>
    );
  if (!count)
    return (
      <div className="grid h-full place-content-center justify-items-center p-8 text-center text-sm text-muted-foreground">
        <MessageSquareText className="mb-3 size-6" aria-hidden />
        Your answers are saved here as you go.
      </div>
    );
  return (
    <ol ref={list} tabIndex={0} aria-label="Questions and answers" className="h-full space-y-6 overflow-y-auto p-5">
      {data!.answers.map((entry) => (
        <li key={entry.answer_id} className="space-y-2.5 text-sm">
          <div>
            <Badge tone={entry.question_kind === "main" ? "primary" : "violet"}>
              {entry.question_kind === "main"
                ? `Question ${entry.sequence}`
                : `Q${entry.sequence} follow-up ${entry.followup_number}`}
            </Badge>
            <p className="mt-2 leading-relaxed">{entry.question}</p>
          </div>
          <p className="ml-4 rounded-xl rounded-tr-sm bg-primary/12 p-3 leading-relaxed whitespace-pre-wrap">
            {entry.status === "skipped" ? <span className="text-muted-foreground">Skipped</span> : entry.answer}
          </p>
        </li>
      ))}
    </ol>
  );
}
