import { FileBarChart2, History, LayoutDashboard, LogOut, Menu, Moon, Play, Settings, Sun, Users, X } from "lucide-react";
import { motion } from "motion/react";
import { Dialog } from "radix-ui";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router";

import { AmbientBackground } from "@/components/common/ambient-background";
import { ErrorBoundary } from "@/components/common/error-boundary";
import { Logo } from "@/components/common/logo";
import { Button } from "@/components/ui/button";
import { useResolvedTheme } from "@/hooks/use-theme";
import { useAuthStore } from "@/store/auth-store";
import { usePreferences } from "@/store/preferences-store";
import { cn } from "@/utils/cn";
import { initials } from "@/utils/format";

const NAVIGATION = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/candidates", label: "Candidates", icon: Users },
  { to: "/app/interviews", label: "Interviews", icon: History },
  { to: "/app/reports", label: "Reports", icon: FileBarChart2 },
  { to: "/app/settings", label: "Settings", icon: Settings },
];

function Sidebar({ id }: { id: string }) {
  const user = useAuthStore((state) => state.user);
  const signOut = useAuthStore((state) => state.signOut);
  return (
    <div className="flex h-full flex-col p-4">
      <Link to="/" className="mb-8 px-2 pt-2">
        <Logo />
      </Link>
      <Button asChild className="mb-6 w-full">
        <Link to="/app/interviews/new">
          <Play /> New interview
        </Link>
      </Button>
      <nav aria-label="Main" className="space-y-1">
        {NAVIGATION.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              cn(
                "relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                isActive ? "text-foreground" : "text-muted-foreground hover:bg-accent/60 hover:text-foreground",
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <motion.span
                    layoutId={`active-${id}`}
                    transition={{ type: "spring", stiffness: 420, damping: 36 }}
                    className="absolute inset-0 rounded-lg border border-brand-blue/30 bg-primary/12"
                  />
                )}
                <Icon className={cn("relative size-4.5", isActive && "text-primary")} aria-hidden />
                <span className="relative">{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="mt-auto flex items-center gap-3 rounded-xl border border-border bg-surface p-3">
        <span
          aria-hidden
          className="grid size-9 shrink-0 place-items-center rounded-full bg-gradient-to-br from-[oklch(0.55_0.19_255)] to-[oklch(0.53_0.22_285)] text-xs font-semibold text-white"
        >
          {initials(user?.name)}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium">{user?.name}</p>
          <p className="truncate text-xs text-muted-foreground">{user?.email}</p>
        </div>
        <Button variant="ghost" size="icon" className="size-8" aria-label="Sign out" onClick={() => signOut("user")}>
          <LogOut />
        </Button>
      </div>
    </div>
  );
}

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
  const [open, setOpen] = useState(false);

  useEffect(() => setOpen(false), [pathname]);

  return (
    <div className="min-h-dvh lg:pl-64">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-popover focus:px-4 focus:py-2"
      >
        Skip to content
      </a>
      <AmbientBackground />
      <aside className="glass fixed inset-y-0 left-0 z-30 hidden w-64 border-y-0 border-l-0 lg:block">
        <Sidebar id="desktop" />
      </aside>

      <header className="glass sticky top-0 z-20 flex h-16 items-center justify-between border-x-0 border-t-0 px-4 lg:hidden">
        <Link to="/app">
          <Logo />
        </Link>
        <div className="flex">
          <ThemeToggle />
          <Dialog.Root open={open} onOpenChange={setOpen}>
            <Dialog.Trigger asChild>
              <Button variant="ghost" size="icon" aria-label="Open menu">
                <Menu />
              </Button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm" />
              <Dialog.Content
                aria-describedby={undefined}
                className="fixed inset-y-0 left-0 z-50 w-72 max-w-[85vw] border-r border-border bg-popover"
              >
                <Dialog.Title className="sr-only">Menu</Dialog.Title>
                <Sidebar id="mobile" />
                <Dialog.Close asChild>
                  <Button variant="ghost" size="icon" className="absolute top-4 right-3" aria-label="Close menu">
                    <X />
                  </Button>
                </Dialog.Close>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </div>
      </header>

      <div className="absolute top-5 right-6 z-10 hidden lg:block">
        <ThemeToggle />
      </div>

      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-7xl px-4 py-8 outline-none sm:px-6 lg:px-10 lg:pr-20">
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
