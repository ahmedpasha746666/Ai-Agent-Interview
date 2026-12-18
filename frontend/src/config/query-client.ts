import { QueryClient } from "@tanstack/react-query";

import { ApiError } from "@/services/http";
import { useAuthStore } from "@/store/auth-store";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      // Retry outages, never client errors such as 401 or 404.
      retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status >= 400 && error.status < 500),
    },
    mutations: { retry: false },
  },
});

// One account's data must never be visible to the next one.
useAuthStore.subscribe((state, previous) => {
  if (state.user?.user_id !== previous.user?.user_id) queryClient.clear();
});
