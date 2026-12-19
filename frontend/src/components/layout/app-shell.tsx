import { LogOut, Moon, Play, Sun } from "lucide-react";
import { motion } from "motion/react";
import { Link, NavLink, Outlet, useLocation } from "react-router";

import { AmbientBackground } from "@/components/common/ambient-background";
import { ErrorBoundary } from "@/components/common/error-boundary";
import { Logo } from "@/components/common/logo";
import { Button } from "@/components/ui/button";
import { useResolvedTheme } from "@/hooks/use-theme";
import { useAuthStore } from "@/store/auth-store";
import { usePreferences } from "@/store/preferences-store";
import { cn } from "@/utils/cn";

export function ThemeToggle() {
  const theme = useResolvedTheme();
  const setPreference = usePreferences((state) => state.set);
  const next = theme === "dark" ? "light" : "dark";
  return (
    <Button variant="ghost" size="icon" aria-label={`Switch to ${next} theme`} onClick={() => setPreference("theme", next)}>
      {theme === "dark" ? <Sun /> : <Moon />}
    </Button>
  );
}

export function AppShell() {
  const { pathname } = useLocation();
  const user = useAuthStore((state) => state.user);
  const signOut = useAuthStore((state) => state.signOut);

  return (
    <div className="min-h-dvh">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-popover focus:px-4 focus:py-2"
      >
        Skip to content
      </a>
      <AmbientBackground />
      <header className="glass sticky top-0 z-20 border-x-0 border-t-0">
        <div className="mx-auto flex h-16 max-w-5xl items-center gap-3 px-4 sm:px-6">
          <Link to="/app" aria-label="Interviews">
            <Logo />
          </Link>
          <nav aria-label="Main" className="ml-3 hidden sm:block">
            <NavLink
              to="/app"
              end
              className={({ isActive }) =>
                cn(
                  "rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-primary/12 text-foreground" : "text-muted-foreground hover:text-foreground",
                )
              }
            >
              Interviews
            </NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-1">
            {!["/app", "/app/new"].includes(pathname) && (
              <Button asChild size="sm" className="mr-1">
                <Link to="/app/new">
                  <Play /> New interview
                </Link>
              </Button>
            )}
            <ThemeToggle />
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Sign out ${user?.name ?? ""}`.trim()}
              title={user ? `${user.name} (${user.email})` : undefined}
              onClick={() => signOut("user")}
            >
              <LogOut />
            </Button>
          </div>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-5xl px-4 py-8 outline-none sm:px-6">
        <ErrorBoundary resetKey={pathname}>
          <motion.div
            key={pathname}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, ease: [0.2, 0.7, 0.2, 1] }}
          >
            <Outlet />
          </motion.div>
        </ErrorBoundary>
      </main>
    </div>
  );
}
