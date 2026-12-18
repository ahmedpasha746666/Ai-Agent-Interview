import { get, post } from "@/services/http";
import type { AuthStatus, AuthUser, TokenResponse } from "@/types/api";

export const authService = {
  status: () => get<AuthStatus>("/api/auth/status"),
  login: (email: string, password: string) => post<TokenResponse>("/api/auth/login", { email, password }),
  register: (name: string, email: string, password: string) =>
    post<TokenResponse>("/api/auth/register", { name, email, password }),
  me: () => get<AuthUser>("/api/auth/me"),
  refresh: () => post<TokenResponse>("/api/auth/refresh"),
  changePassword: (current_password: string, new_password: string) =>
    post<{ changed: boolean }>("/api/auth/change-password", { current_password, new_password }),
};
