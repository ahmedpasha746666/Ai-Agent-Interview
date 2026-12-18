import { AI_TIMEOUT_MS } from "@/config/env";
import { get, http, post } from "@/services/http";
import type { InterviewReport, ReportGenerateResult, ReportRecord } from "@/types/api";
import { saveBlob } from "@/utils/download";

export type ReportFormat = "pdf" | "json";

export const reportService = {
  generate: (input: { evaluationId?: string; executionId?: string }) =>
    post<ReportGenerateResult>(
      "/api/reports/generate",
      { evaluation_id: input.evaluationId ?? null, execution_id: input.executionId ?? null },
      { timeout: AI_TIMEOUT_MS },
    ),

  list: (params: { sessionId?: string; executionId?: string } = {}) =>
    get<{ total: number; reports: ReportRecord[] }>("/api/reports", {
      params: { session_id: params.sessionId, execution_id: params.executionId },
    }).then((data) => data.reports),

  detail: (reportId: string) => get<InterviewReport>(`/api/reports/${reportId}`),

  /** Authenticated download: fetched with the bearer token, then saved. */
  download: async (reportId: string, format: ReportFormat) => {
    const response = await http.get<Blob>("/api/reports/download", {
      params: { report_id: reportId, format },
      responseType: "blob",
      timeout: 120_000,
    });
    saveBlob(response.data, `interview_report_${reportId}.${format}`);
  },
};
