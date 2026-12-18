import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/features/query-keys";
import { reportService, type ReportFormat } from "@/services/report-service";

export function useReports(filters: { sessionId?: string; executionId?: string } = {}, enabled = true) {
  return useQuery({
    queryKey: queryKeys.reportList(filters),
    queryFn: () => reportService.list(filters),
    enabled,
  });
}

export function useReport(reportId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.report(reportId ?? ""),
    queryFn: () => reportService.detail(reportId!),
    enabled: Boolean(reportId),
    staleTime: Infinity,
  });
}

export function useGenerateReport() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (input: { evaluationId?: string; executionId?: string }) => reportService.generate(input),
    onSuccess: (result) => {
      client.setQueryData(queryKeys.report(result.report_id), result.report);
      void client.invalidateQueries({ queryKey: queryKeys.reports });
      void client.invalidateQueries({ queryKey: queryKeys.interviews });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useDownloadReport() {
  return useMutation({
    mutationFn: (input: { reportId: string; format: ReportFormat }) => reportService.download(input.reportId, input.format),
  });
}
