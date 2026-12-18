import { useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/features/query-keys";
import { systemService } from "@/services/system-service";

export function useSystemInfo() {
  return useQuery({ queryKey: queryKeys.systemInfo, queryFn: systemService.info, staleTime: 5 * 60_000 });
}

export function useHealth(options: { refetchInterval?: number } = {}) {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: systemService.health,
    staleTime: 15_000,
    retry: false,
    refetchInterval: options.refetchInterval,
  });
}

export function useVoices(enabled = true) {
  return useQuery({
    queryKey: queryKeys.voices,
    queryFn: systemService.voices,
    staleTime: 30 * 60_000,
    retry: false,
    enabled,
  });
}

export function useDashboard() {
  return useQuery({ queryKey: queryKeys.dashboard, queryFn: systemService.dashboard });
}
