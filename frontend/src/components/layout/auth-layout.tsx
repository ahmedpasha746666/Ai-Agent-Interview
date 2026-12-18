import type { ReactNode } from "react";
import { Link } from "react-router";

import { AmbientBackground } from "@/components/common/ambient-background";
import { Logo } from "@/components/common/logo";
import { ThemeToggle } from "@/components/layout/app-shell";
import { AiOrb } from "@/components/three/ai-orb";
import { useMediaQuery } from "@/hooks/use-media-query";

export function AuthLayout({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  const wide = useMediaQuery("(min-width: 1024px)");
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.1fr_1fr]">
      <AmbientBackground particles />
      <aside className="hidden flex-col justify-between p-12 lg:flex">
        <Link to="/">
          <Logo />
        </Link>
        {wide && <AiOrb className="mx-auto aspect-square w-full max-w-md" />}
        <p className="max-w-md font-display text-2xl leading-snug font-medium text-balance">
          Practice the interview you are about to have, with questions built from your resume and the job.
        </p>
      </aside>
      <main className="flex flex-col items-center justify-center px-5 py-10">
        <div className="absolute top-5 right-5">
          <ThemeToggle />
        </div>
        <Link to="/" className="mb-8 lg:hidden">
          <Logo />
        </Link>
        <div className="glass gradient-border w-full max-w-md rounded-2xl p-7 sm:p-9">
          <h1 className="text-2xl font-semibold">{title}</h1>
          <p className="mt-2 mb-7 text-sm text-muted-foreground">{description}</p>
          {children}
        </div>
      </main>
    </div>
  );
}
