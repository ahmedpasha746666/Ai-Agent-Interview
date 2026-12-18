import { useMutation, useQuery } from "@tanstack/react-query";

import { queryKeys } from "@/features/query-keys";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/store/auth-store";

export function useAuthStatus() {
  return useQuery({ queryKey: queryKeys.authStatus, queryFn: authService.status, staleTime: 60_000 });
}

export function useLogin() {
  const signIn = useAuthStore((state) => state.signIn);
  return useMutation({
    mutationFn: (input: { email: string; password: string; remember: boolean }) =>
      authService.login(input.email, input.password),
    onSuccess: (response, input) => signIn(response, input.remember),
  });
}

export function useRegister() {
  const signIn = useAuthStore((state) => state.signIn);
  return useMutation({
    mutationFn: (input: { name: string; email: string; password: string }) =>
      authService.register(input.name, input.email, input.password),
    onSuccess: (response) => signIn(response, false),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (input: { current: string; next: string }) => authService.changePassword(input.current, input.next),
  });
}

export function useRefreshSession() {
  const updateToken = useAuthStore((state) => state.updateToken);
  return useMutation({ mutationFn: authService.refresh, onSuccess: updateToken });
}
