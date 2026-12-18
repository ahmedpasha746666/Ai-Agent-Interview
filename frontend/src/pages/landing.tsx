import {
  ArrowRight,
  AudioLines,
  BrainCircuit,
  FileSearch,
  GitBranch,
  Mic,
  Route,
  ShieldCheck,
  Square,
  Target,
  UploadCloud,
} from "lucide-react";
import gsap from "gsap";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { AmbientBackground } from "@/components/common/ambient-background";
import { AnimatedCounter } from "@/components/common/animated-counter";
import { Logo } from "@/components/common/logo";
import { Reveal } from "@/components/common/reveal";
import { ScoreRing } from "@/components/common/score-ring";
import { ThemeToggle } from "@/components/layout/app-shell";
import { AiOrb } from "@/components/three/ai-orb";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AudioVisualizer } from "@/components/voice/audio-visualizer";
import { useSystemInfo } from "@/features/system/queries";
import { useMicMonitor } from "@/hooks/use-mic-monitor";
import { useReducedMotion } from "@/hooks/use-reduced-motion";
import { useAuthStore } from "@/store/auth-store";
import { usePreferences } from "@/store/preferences-store";
import { cn } from "@/utils/cn";

const FEATURES = [
  {
    icon: FileSearch,
    title: "Built from your resume and the job",
    text: "Your skills are compared with the role's requirements, and the questions focus on where they meet and where they don't.",
  },
  {
    icon: GitBranch,
    title: "Follow-ups that respond to you",
    text: "Each answer is read before the next question. Thin or unclear answers get a follow-up, as they would in a real interview.",
  },
  {
    icon: AudioLines,
    title: "Speak or type",
    text: "Answer out loud and check the transcript before you send it, or type. Speech is transcribed on this server.",
  },
  {
    icon: Target,
    title: "Five measures per answer",
    text: "Technical correctness, relevance, completeness, clarity and practical understanding, with reasons for each score.",
  },
  {
    icon: Route,
    title: "A learning plan",
    text: "Missed concepts become a week-by-week roadmap with topics to study and practical tasks to finish.",
  },
  {
    icon: ShieldCheck,
    title: "Private to your account",
    text: "Interviews and reports are stored on this server and can only be opened by you. Leave at any time and resume later.",
  },
];

const STEPS = [
  { icon: UploadCloud, title: "Upload", text: "Add your resume and the job description." },
  { icon: BrainCircuit, title: "Plan", text: "Choose difficulty and length. The agent writes your questions." },
  { icon: Mic, title: "Interview", text: "Answer by voice or text, with follow-ups as you go." },
  { icon: Route, title: "Improve", text: "Get scores, feedback, a roadmap and a PDF report." },
];

function Navbar() {
  const signedIn = useAuthStore((state) => Boolean(state.token));
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const update = () => setScrolled(window.scrollY > 12);
    update();
    window.addEventListener("scroll", update, { passive: true });
    return () => window.removeEventListener("scroll", update);
  }, []);
  return (
    <header className={cn("fixed inset-x-0 top-0 z-40 transition-all", scrolled && "glass border-x-0 border-t-0")}>
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5">
        <Logo />
        <nav aria-label="Sections" className="hidden gap-7 text-sm text-muted-foreground md:flex">
          <a href="#features" className="hover:text-foreground">Features</a>
          <a href="#how" className="hover:text-foreground">How it works</a>
          <a href="#voice" className="hover:text-foreground">Voice</a>
          <a href="#evaluation" className="hover:text-foreground">Evaluation</a>
        </nav>
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <Button asChild size="sm">
            <Link to={signedIn ? "/app" : "/login"}>{signedIn ? "Dashboard" : "Sign in"}</Link>
          </Button>
        </div>
      </div>
    </header>
  );
}

function Hero() {
  const root = useRef<HTMLElement>(null);
  const reduced = useReducedMotion();
  const signedIn = useAuthStore((state) => Boolean(state.token));

  useLayoutEffect(() => {
    if (reduced) return;
    const context = gsap.context(() => {
      gsap
        .timeline({ defaults: { ease: "power3.out" } })
        .from("[data-line]", { yPercent: 110, duration: 0.9, stagger: 0.12 })
        .from("[data-fade]", { opacity: 0, y: 16, duration: 0.6, stagger: 0.1 }, "-=0.45")
        .from("[data-orb]", { opacity: 0, scale: 0.85, duration: 1.2 }, 0.1);
    }, root);
    return () => context.revert();
  }, [reduced]);

  return (
    <section
      ref={root}
      className="mx-auto grid min-h-dvh max-w-7xl items-center gap-6 px-5 pt-24 pb-12 lg:grid-cols-[1.15fr_1fr]"
    >
      <div>
        <h1 className="text-4xl leading-[1.08] font-semibold sm:text-6xl xl:text-7xl">
          <span className="block overflow-hidden pb-1">
            <span data-line className="block">Walk in having</span>
          </span>
          <span className="block overflow-hidden pb-2">
            <span data-line className="text-gradient block animate-gradient-pan">already done it.</span>
          </span>
        </h1>
        <p data-fade className="mt-6 max-w-xl text-lg leading-relaxed text-muted-foreground">
          An AI interviewer reads your resume and the job description, asks the questions you are likely to face, and
          shows you exactly what to improve.
        </p>
        <div data-fade className="mt-9 flex flex-wrap gap-3">
          <Button asChild size="lg">
            <Link to={signedIn ? "/app/interviews/new" : "/register"}>
              Start an interview <ArrowRight />
            </Link>
          </Button>
          <Button asChild size="lg" variant="outline">
            <a href="#how">See how it works</a>
          </Button>
        </div>
      </div>
      <div data-orb className="mx-auto aspect-square w-full max-w-sm sm:max-w-lg">
        <AiOrb className="size-full" />
      </div>
    </section>
  );
}

/** Real numbers from the backend; hidden when it cannot be reached. */
function Statistics() {
  const { data } = useSystemInfo();
  if (!data) return null;
  const items = [
    { value: data.knowledge_base.questions, label: "reference questions" },
    { value: data.knowledge_base.categories, label: "technical categories" },
    { value: Object.keys(data.evaluation_weights).length, label: "measures per answer" },
    { value: data.interviews_completed, label: "interviews completed here" },
  ].filter((item) => item.value > 0);
  return (
    <section aria-label="Statistics" className="mx-auto max-w-7xl px-5">
      <dl className="glass flex flex-wrap justify-around gap-x-8 gap-y-6 rounded-2xl px-6 py-8">
        {items.map((item) => (
          <div key={item.label} className="flex flex-col-reverse text-center">
            <dt className="mt-1 text-sm text-muted-foreground">{item.label}</dt>
            <dd className="text-3xl font-semibold sm:text-4xl">
              <AnimatedCounter value={item.value} />
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function SectionTitle({ title, text }: { title: string; text: string }) {
  return (
    <Reveal className="mb-12 max-w-2xl">
      <h2 className="text-3xl font-semibold text-balance sm:text-4xl">{title}</h2>
      <p className="mt-4 leading-relaxed text-muted-foreground">{text}</p>
    </Reveal>
  );
}

function VoiceDemo() {
  const deviceId = usePreferences((state) => state.micDeviceId);
  const monitor = useMicMonitor(deviceId);
  const active = monitor.state === "active";
  return (
    <section id="voice" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24">
      <div className="glass gradient-border grid items-center gap-8 rounded-3xl p-7 sm:p-12 lg:grid-cols-2">
        <div>
          <h2 className="text-3xl font-semibold text-balance sm:text-4xl">It hears you. Try it.</h2>
          <p className="mt-4 leading-relaxed text-muted-foreground">
            Turn on your microphone and speak. The orb and the bars move with your actual voice, as they do during an
            interview. This demo runs in your browser and records nothing.
          </p>
          <Button
            size="lg"
            className="mt-7"
            variant={active ? "secondary" : "primary"}
            loading={monitor.state === "starting"}
            onClick={() => (active ? monitor.stop() : void monitor.start())}
          >
            {active ? <Square /> : <Mic />} {active ? "Turn off microphone" : "Turn on microphone"}
          </Button>
          {monitor.error && (
            <p role="alert" className="mt-4 text-sm text-destructive">
              {monitor.error}
            </p>
          )}
        </div>
        <div>
          <AiOrb state={active ? "recording" : "idle"} className="mx-auto size-64" />
          <AudioVisualizer variant="bars" className="mt-2 h-20" />
        </div>
      </div>
    </section>
  );
}

const EXAMPLE_METRICS = [
  ["Technical correctness", 84],
  ["Relevance", 90],
  ["Completeness", 68],
  ["Communication clarity", 81],
  ["Practical understanding", 74],
] as const;

function EvaluationPreview() {
  return (
    <section id="evaluation" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24">
      <SectionTitle
        title="Feedback you can act on"
        text="Every score comes with what you did well, what was missing, and what to say next time. Scores are coaching estimates, not hiring decisions."
      />
      <Reveal>
        <figure className="glass grid gap-8 rounded-3xl p-7 sm:p-10 lg:grid-cols-[auto_1fr_1fr]">
          <div className="flex flex-col items-center gap-4">
            <ScoreRing score={79} />
            <Badge>Example result</Badge>
          </div>
          <ul className="space-y-4 self-center">
            {EXAMPLE_METRICS.map(([label, value]) => (
              <li key={label}>
                <div className="mb-1.5 flex justify-between text-sm">
                  <span>{label}</span>
                  <span className="tabular-nums">{value}</span>
                </div>
                <div className="h-2 rounded-r-sm bg-muted">
                  <div className="h-full rounded-r-sm bg-chart-1" style={{ width: `${value}%` }} />
                </div>
              </li>
            ))}
          </ul>
          <div className="space-y-5 self-center text-sm leading-relaxed">
            <div>
              <h3 className="mb-1 font-semibold">What worked</h3>
              <p className="text-muted-foreground">Explained when to use a hybrid search and gave a concrete project example.</p>
            </div>
            <div>
              <h3 className="mb-1 font-semibold">What was missing</h3>
              <p className="text-muted-foreground">How you would measure retrieval quality before and after the change.</p>
            </div>
            <div>
              <h3 className="mb-1 font-semibold">Next time</h3>
              <p className="text-muted-foreground">Name one metric, such as recall at 10, and what result would change your decision.</p>
            </div>
          </div>
          <figcaption className="sr-only">An illustrative example of an evaluated answer.</figcaption>
        </figure>
      </Reveal>
    </section>
  );
}

export default function LandingPage() {
  return (
    <div className="overflow-x-clip">
      <AmbientBackground particles />
      <Navbar />
      <main>
        <Hero />
        <Statistics />

        <section id="features" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24">
          <SectionTitle
            title="An interviewer that has done its homework"
            text="Generic question lists don't know you or the job. This does, before it asks the first question."
          />
          <div className="grid gap-x-10 gap-y-12 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(({ icon: Icon, title, text }, index) => (
              <Reveal key={title} delay={(index % 3) * 0.08}>
                <Icon className="mb-4 size-7 text-primary" aria-hidden />
                <h3 className="text-lg font-semibold">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{text}</p>
              </Reveal>
            ))}
          </div>
        </section>

        <section id="how" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-24">
          <SectionTitle title="Four steps, one sitting" text="You can stop part-way. Your place is saved after every answer." />
          <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(({ icon: Icon, title, text }, index) => (
              <li key={title}>
                <Reveal delay={index * 0.08} className="glass h-full rounded-2xl p-6">
                  <div className="mb-8 flex items-center justify-between">
                    <Icon className="size-6 text-primary" aria-hidden />
                    <span className="font-mono text-sm text-muted-foreground">{index + 1}</span>
                  </div>
                  <h3 className="text-lg font-semibold">{title}</h3>
                  <p className="mt-2 text-sm text-muted-foreground">{text}</p>
                </Reveal>
              </li>
            ))}
          </ol>
        </section>

        <VoiceDemo />
        <EvaluationPreview />

        <section className="mx-auto max-w-3xl px-5 py-24 text-center">
          <Reveal>
            <h2 className="text-3xl font-semibold text-balance sm:text-5xl">Make the first attempt the practice one.</h2>
            <Button asChild size="lg" className="mt-9">
              <Link to="/app/interviews/new">
                Start an interview <ArrowRight />
              </Link>
            </Button>
          </Reveal>
        </section>
      </main>
      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-8 text-sm text-muted-foreground">
          <Logo />
          <p>Scores are coaching estimates. They are not hiring recommendations.</p>
        </div>
      </footer>
    </div>
  );
}
