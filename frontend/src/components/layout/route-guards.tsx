import { Navigate, Outlet, useLocation } from "react-router";

import { useAuthStore } from "@/store/auth-store";

export function ProtectedRoute() {
  const token = useAuthStore((state) => state.token);
  const reason = useAuthStore((state) => state.signOutReason);
  const location = useLocation();
  if (token) return <Outlet />;
  // After an expired session, return to the same page once signed in.
  const from = reason === "user" ? undefined : `${location.pathname}${location.search}`;
  return <Navigate to="/login" replace state={{ from }} />;
}

/** Login and register: signed-in users go where they were heading. */
export function GuestRoute() {
  const token = useAuthStore((state) => state.token);
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from;
  if (!token) return <Outlet />;
  return <Navigate to={from?.startsWith("/app") ? from : "/app"} replace />;
}
