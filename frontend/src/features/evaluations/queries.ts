import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/features/query-keys";
import { evaluationService } from "@/services/evaluation-service";

export function useEvaluations(
  filters: { executionId?: string; sessionId?: string } = {},
  enabled = true,
  options: { refetchInterval?: number | false } = {},
) {
  return useQuery({
    queryKey: queryKeys.evaluationList(filters),
    queryFn: () => evaluationService.list(filters),
    enabled,
    refetchInterval: options.refetchInterval ?? false,
  });
}

export function useEvaluation(evaluationId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.evaluation(evaluationId ?? ""),
    queryFn: () => evaluationService.detail(evaluationId!),
    enabled: Boolean(evaluationId),
    staleTime: Infinity,
  });
}

export function useGenerateEvaluation() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (executionId: string) => evaluationService.generate(executionId),
    onSuccess: ({ evaluation }) => {
      client.setQueryData(queryKeys.evaluation(evaluation.evaluation_id), evaluation);
      void client.invalidateQueries({ queryKey: queryKeys.evaluations });
      void client.invalidateQueries({ queryKey: queryKeys.interviews });
    },
  });
}
