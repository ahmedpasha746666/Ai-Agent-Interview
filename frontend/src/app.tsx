import { QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import { lazy, Suspense, type ComponentType } from "react";
import { createBrowserRouter, Outlet, RouterProvider, ScrollRestoration } from "react-router";
import { Toaster } from "sonner";

import { ErrorBoundary } from "@/components/common/error-boundary";
import { AppShell } from "@/components/layout/app-shell";
import { GuestRoute, ProtectedRoute } from "@/components/layout/route-guards";
import { PageSkeleton } from "@/components/ui/skeleton";
import { queryClient } from "@/config/query-client";
import { useApplyReducedMotion } from "@/hooks/use-reduced-motion";
import { useApplyTheme } from "@/hooks/use-theme";

function page(load: () => Promise<{ default: ComponentType }>) {
  const Page = lazy(load);
  return (
    <Suspense
      fallback={
        <div className="mx-auto w-full max-w-7xl p-6">
          <PageSkeleton />
        </div>
      }
    >
      <Page />
    </Suspense>
  );
}

const router = createBrowserRouter([
  {
    element: (
      <ErrorBoundary>
        <Outlet />
        <ScrollRestoration />
      </ErrorBoundary>
    ),
    children: [
      { path: "/", element: page(() => import("@/pages/landing")) },
      {
        element: <GuestRoute />,
        children: [
          { path: "/login", element: page(() => import("@/pages/login")) },
          { path: "/register", element: page(() => import("@/pages/register")) },
        ],
      },
      {
        path: "/app",
        element: <ProtectedRoute />,
        children: [
          // Full screen, without the sidebar.
          { path: "interviews/:executionId/live", element: page(() => import("@/pages/live-interview")) },
          {
            element: <AppShell />,
            children: [
              { index: true, element: page(() => import("@/pages/dashboard")) },
              { path: "candidates", element: page(() => import("@/pages/candidates")) },
              { path: "candidates/new", element: page(() => import("@/pages/candidate-setup")) },
              { path: "candidates/:sessionId", element: page(() => import("@/pages/candidate-detail")) },
              { path: "interviews", element: page(() => import("@/pages/history")) },
              { path: "interviews/new", element: page(() => import("@/pages/interview-config")) },
              { path: "interviews/:executionId/results", element: page(() => import("@/pages/results")) },
              { path: "interviews/:executionId/roadmap", element: page(() => import("@/pages/roadmap")) },
              { path: "reports", element: page(() => import("@/pages/reports")) },
              { path: "reports/:reportId", element: page(() => import("@/pages/report-detail")) },
              { path: "settings", element: page(() => import("@/pages/settings")) },
            ],
          },
        ],
      },
      { path: "*", element: page(() => import("@/pages/not-found")) },
    ],
  },
]);

export function App() {
  const theme = useApplyTheme();
  const reduced = useApplyReducedMotion();
  return (
    <QueryClientProvider client={queryClient}>
      <MotionConfig reducedMotion={reduced ? "always" : "never"}>
        <RouterProvider router={router} />
        <Toaster theme={theme} position="bottom-right" richColors closeButton />
      </MotionConfig>
    </QueryClientProvider>
  );
}
