import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { queryKeys } from "@/features/query-keys";
import { interviewService } from "@/services/interview-service";
import type { AnswerRequest, InterviewStatus, PlanRequest } from "@/types/api";

export function usePlans(sessionId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.plans(sessionId ?? ""),
    queryFn: () => interviewService.listPlans(sessionId!),
    enabled: Boolean(sessionId),
  });
}

export function usePlan(sessionId: string | undefined, interviewId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.plan(sessionId ?? "", interviewId ?? ""),
    queryFn: () => interviewService.plan(sessionId!, interviewId!),
    enabled: Boolean(sessionId && interviewId),
    staleTime: Infinity,
  });
}

export function useCreatePlan() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (request: PlanRequest) => interviewService.createPlan(request),
    onSuccess: (plan) => {
      client.setQueryData(queryKeys.plan(plan.session_id, plan.interview_id), plan);
      void client.invalidateQueries({ queryKey: queryKeys.plans(plan.session_id) });
      void client.invalidateQueries({ queryKey: queryKeys.candidates });
    },
  });
}

function useStoreStatus() {
  const client = useQueryClient();
  return (status: InterviewStatus) => {
    client.setQueryData(queryKeys.interviewStatus(status.execution_id), status);
    void client.invalidateQueries({ queryKey: queryKeys.interviews });
    void client.invalidateQueries({ queryKey: queryKeys.dashboard });
  };
}

export function useStartInterview() {
  const store = useStoreStatus();
  return useMutation({
    mutationFn: (input: { sessionId: string; interviewId: string }) =>
      interviewService.start(input.sessionId, input.interviewId),
    onSuccess: store,
  });
}

export function useInterviewStatus(executionId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.interviewStatus(executionId ?? ""),
    queryFn: () => interviewService.status(executionId!),
    enabled: Boolean(executionId),
    refetchOnWindowFocus: false,
  });
}

export function useResumeInterview() {
  const store = useStoreStatus();
  return useMutation({ mutationFn: (executionId: string) => interviewService.resume(executionId), onSuccess: store });
}

export function useSubmitAnswer() {
  const store = useStoreStatus();
  const client = useQueryClient();
  return useMutation({
    mutationFn: (request: AnswerRequest) => interviewService.answer(request),
    onSuccess: (status) => {
      store(status);
      void client.invalidateQueries({ queryKey: queryKeys.transcript(status.execution_id) });
    },
  });
}

export function useTranscribeAnswer() {
  return useMutation({
    mutationFn: (input: { executionId: string; questionId: string; audio: Blob; signal?: AbortSignal }) =>
      interviewService.voiceAnswer(input.executionId, input.questionId, input.audio, false, input.signal),
  });
}

export function useInterviewHistory(filters: { status?: string; resumableOnly?: boolean } = {}) {
  return useQuery({
    queryKey: queryKeys.interviewList(filters),
    queryFn: () => interviewService.history(filters),
  });
}

export function useTranscript(executionId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.transcript(executionId ?? ""),
    queryFn: () => interviewService.transcript(executionId!),
    enabled: Boolean(executionId),
  });
}
