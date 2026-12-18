import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/features/query-keys";
import { candidateService, type UploadInput } from "@/services/candidate-service";

export function useCandidates() {
  return useQuery({ queryKey: queryKeys.candidates, queryFn: candidateService.list });
}

export function useCandidate(sessionId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.candidate(sessionId ?? ""),
    queryFn: () => candidateService.detail(sessionId!),
    enabled: Boolean(sessionId),
  });
}

export function useUploadCandidate() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (input: UploadInput) => candidateService.upload(input),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: queryKeys.candidates });
      void client.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}
