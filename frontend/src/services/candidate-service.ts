import { AI_TIMEOUT_MS } from "@/config/env";
import { get, http } from "@/services/http";
import type { CandidateDetail, CandidateSummary, UploadResult } from "@/types/api";

export interface UploadInput {
  resume: File;
  jobDescription?: File | null;
  jobDescriptionText?: string;
  onUploadProgress?: (percent: number) => void;
  signal?: AbortSignal;
}

export const candidateService = {
  list: () =>
    get<{ total: number; candidates: CandidateSummary[] }>("/api/candidates").then((data) => data.candidates),

  detail: (sessionId: string) => get<CandidateDetail>(`/api/candidates/${sessionId}`),

  upload: async ({ resume, jobDescription, jobDescriptionText, onUploadProgress, signal }: UploadInput) => {
    const form = new FormData();
    form.append("resume", resume);
    if (jobDescription) form.append("job_description", jobDescription);
    else if (jobDescriptionText?.trim()) form.append("job_description_text", jobDescriptionText.trim());

    const response = await http.post<UploadResult>("/api/candidates/upload", form, {
      timeout: AI_TIMEOUT_MS,
      signal,
      onUploadProgress: (event) => {
        if (event.total) onUploadProgress?.(Math.round((event.loaded / event.total) * 100));
      },
    });
    return response.data;
  },
};
