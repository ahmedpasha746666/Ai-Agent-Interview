import { FileText, Play, Sparkles } from "lucide-react";
import { Link } from "react-router";

import { ScoreRing } from "@/components/common/score-ring";
import { InterviewStatusBadge } from "@/components/common/status-badge";
import { Button } from "@/components/ui/button";
import type { InterviewHistoryItem } from "@/types/api";
import { formatRelative, titleCase } from "@/utils/format";

/** One interview with the action that makes sense for its state. */
export function InterviewRow({ item }: { item: InterviewHistoryItem }) {
  const details = [
    item.candidate_name,
    item.difficulty && titleCase(item.difficulty),
    item.total_questions && `${item.answered} of ${item.total_questions} answered`,
    formatRelative(item.completed_at ?? item.updated_at ?? item.started_at),
  ].filter(Boolean);
  const open = item.status === "in_progress" || item.status === "created";
  const finished = !open && item.answered > 0;
  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-3 py-4">
      <ScoreRing score={item.evaluation?.overall_score ?? null} size={52} />
      <div className="min-w-0 flex-1 basis-48">
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate font-medium">{item.job_title ?? "Interview"}</span>
          <InterviewStatusBadge status={item.status} />
        </div>
        <p className="mt-1 text-xs text-muted-foreground">{details.join(" · ")}</p>
      </div>
      {open && (
        <Button asChild size="sm">
          <Link to={`/app/interviews/${item.execution_id}/live`}>
            <Play /> Resume
          </Link>
        </Button>
      )}
      {finished && (
        <Button asChild size="sm" variant={item.evaluation ? "secondary" : "primary"}>
          <Link to={`/app/interviews/${item.execution_id}`}>
            {item.status === "completed" ? (
              <>
                <Sparkles /> {item.evaluation ? "Results" : "See results"}
              </>
            ) : (
              <>
                <FileText /> Transcript
              </>
            )}
          </Link>
        </Button>
      )}
    </li>
  );
}
