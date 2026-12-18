import { get } from "@/services/http";
import type { DashboardData, HealthStatus, SystemInfo, TtsVoice } from "@/types/api";

export const systemService = {
  info: () => get<SystemInfo>("/api/system/info"),
  health: () => get<HealthStatus>("/api/health", { timeout: 8000 }),
  voices: () => get<{ voices: TtsVoice[] }>("/api/system/voices").then((data) => data.voices),
  dashboard: () => get<DashboardData>("/api/dashboard"),
};
