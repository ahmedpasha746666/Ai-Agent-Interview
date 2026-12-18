import { AI_TIMEOUT_MS } from "@/config/env";
import { get, post } from "@/services/http";
import type { EvaluationSummary, InterviewEvaluation } from "@/types/api";

export const evaluationService = {
  generate: (executionId: string) =>
    post<{ evaluation: InterviewEvaluation; saved: boolean; processing_seconds: number }>(
      "/api/evaluations/generate",
      { execution_id: executionId },
      { timeout: AI_TIMEOUT_MS },
    ),

  list: (params: { executionId?: string; sessionId?: string } = {}) =>
    get<{ total: number; evaluations: EvaluationSummary[] }>("/api/evaluations", {
      params: { execution_id: params.executionId, session_id: params.sessionId },
    }).then((data) => data.evaluations),

  detail: (evaluationId: string) => get<InterviewEvaluation>(`/api/evaluations/${evaluationId}`),
};
