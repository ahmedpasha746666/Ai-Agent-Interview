import { Ban, CheckCircle2, CircleDashed, PlayCircle, TriangleAlert, XCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { EvaluationStatus, InterviewStatusValue } from "@/types/api";

const INTERVIEW = {
  created: { label: "Not started", tone: "muted", icon: CircleDashed },
  in_progress: { label: "In progress", tone: "primary", icon: PlayCircle },
  completed: { label: "Completed", tone: "success", icon: CheckCircle2 },
  cancelled: { label: "Cancelled", tone: "muted", icon: Ban },
} as const;

export function InterviewStatusBadge({ status }: { status: InterviewStatusValue }) {
  const { label, tone, icon: Icon } = INTERVIEW[status] ?? INTERVIEW.created;
  return (
    <Badge tone={tone}>
      <Icon aria-hidden /> {label}
    </Badge>
  );
}

const EVALUATION = {
  completed: { label: "Full evaluation", tone: "success", icon: CheckCircle2 },
  partial: { label: "Partial evaluation", tone: "warning", icon: TriangleAlert },
  unavailable: { label: "No score available", tone: "destructive", icon: XCircle },
} as const;

export function EvaluationStatusBadge({ status }: { status: EvaluationStatus }) {
  const { label, tone, icon: Icon } = EVALUATION[status] ?? EVALUATION.unavailable;
  return (
    <Badge tone={tone}>
      <Icon aria-hidden /> {label}
    </Badge>
  );
}
