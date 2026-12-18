import { ArrowRight, Clock, Flame, Keyboard, Leaf, ListChecks, Mic, Play, RotateCcw, Sprout, UserPlus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { toast } from "sonner";

import { AiWorking } from "@/components/common/ai-working";
import { LlmNotice } from "@/components/common/llm-notice";
import { PageHeader } from "@/components/common/page-header";
import { EmptyState, ErrorState } from "@/components/common/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ChoiceCards } from "@/components/ui/choice-cards";
import { Field } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { PageSkeleton } from "@/components/ui/skeleton";
import { SliderField } from "@/components/ui/slider";
import { MicSetup } from "@/components/voice/mic-setup";
import { useCandidates } from "@/features/candidates/queries";
import { useCreatePlan, usePlan, usePlans, useStartInterview } from "@/features/interviews/queries";
import { useSystemInfo } from "@/features/system/queries";
import { errorMessage } from "@/services/http";
import { usePreferences, type InterviewMode } from "@/store/preferences-store";
import type { CandidateSummary, Difficulty, InterviewPlan, InterviewSettings, SystemInfo } from "@/types/api";
import { formatRelative, titleCase } from "@/utils/format";

const DIFFICULTIES = [
  { value: "beginner" as Difficulty, label: "Beginner", description: "Core concepts and definitions", icon: Sprout },
  { value: "intermediate" as Difficulty, label: "Intermediate", description: "Applied knowledge and trade-offs", icon: Leaf },
  { value: "advanced" as Difficulty, label: "Advanced", description: "Design, depth and edge cases", icon: Flame },
];

const MODES = [
  { value: "voice" as InterviewMode, label: "Voice", description: "Speak, then check the transcript", icon: Mic },
  { value: "text" as InterviewMode, label: "Text", description: "Type every answer", icon: Keyboard },
];

function ModePicker() {
  const mode = usePreferences((state) => state.interviewMode);
  const setPreference = usePreferences((state) => state.set);
  return (
    <Card>
      <CardHeader title="How you will answer" description="You can switch at any point during the interview." />
      <ChoiceCards
        label="Answer mode"
        className="sm:grid-cols-2"
        value={mode}
        onChange={(value) => setPreference("interviewMode", value)}
        options={MODES}
      />
      {mode === "voice" && (
        <div className="mt-6">
          <MicSetup />
        </div>
      )}
    </Card>
  );
}

function PlanReady({ plan, onBack }: { plan: InterviewPlan; onBack: () => void }) {
  const navigate = useNavigate();
  const start = useStartInterview();
  const { settings, strategy } = plan;
  return (
    <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
      <Card className="gradient-border">
        <Badge tone="success">Interview ready</Badge>
        <h2 className="mt-4 text-2xl font-semibold text-balance">{strategy.interview_title}</h2>
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{strategy.interview_objective}</p>
        <dl className="mt-6 flex flex-wrap gap-x-8 gap-y-4 border-y border-border py-5 text-sm">
          {[
            ["Questions", settings.total_questions],
            ["Difficulty", titleCase(settings.difficulty)],
            ["Planned time", `${settings.duration_minutes} min`],
            ["Follow-ups", `Up to ${settings.max_followups} each`],
            ["Language", settings.language],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="text-xs text-muted-foreground">{label}</dt>
              <dd className="mt-1 font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        <h3 className="mt-6 mb-4 text-sm font-medium">Topics to expect</h3>
        <ul className="space-y-4">
          {strategy.topics.map((topic) => (
            <li key={topic.topic}>
              <span className="flex flex-wrap items-center gap-2 text-sm font-medium">
                {topic.topic}
                <Badge tone={topic.priority === "high" ? "primary" : "muted"}>{titleCase(topic.priority)} priority</Badge>
              </span>
              <p className="mt-1 text-sm text-muted-foreground">{topic.reason}</p>
            </li>
          ))}
        </ul>
      </Card>
      <div className="space-y-4">
        <ModePicker />
        {start.error && (
          <p role="alert" className="text-sm text-destructive">
            {errorMessage(start.error)}
          </p>
        )}
        <Button
          size="lg"
          className="w-full"
          loading={start.isPending}
          onClick={() =>
            start.mutate(
              { sessionId: plan.session_id, interviewId: plan.interview_id },
              { onSuccess: (status) => void navigate(`/app/interviews/${status.execution_id}/live`) },
            )
          }
        >
          <Play /> Start interview
        </Button>
        <Button variant="ghost" className="w-full" disabled={start.isPending} onClick={onBack}>
          <RotateCcw /> Change settings
        </Button>
      </div>
    </div>
  );
}

function ConfigForm({ candidates, info }: { candidates: CandidateSummary[]; info: SystemInfo }) {
  const [params, setParams] = useSearchParams();
  const requested = params.get("session");
  const candidate = candidates.find((item) => item.session_id === requested) ?? candidates[0]!;
  const interviewId = params.get("plan") ?? undefined;

  const defaults = info.interview_defaults;
  const [settings, setSettings] = useState<InterviewSettings>({
    difficulty: "intermediate",
    duration_minutes: defaults.duration_minutes,
    total_questions: defaults.total_questions,
    max_followups: defaults.max_followups,
    language: defaults.language,
  });
  const update = (patch: Partial<InterviewSettings>) => setSettings((current) => ({ ...current, ...patch }));
  const create = useCreatePlan();
  const plans = usePlans(candidate.session_id);
  const plan = usePlan(candidate.session_id, interviewId);

  const open = (session: string, planId?: string) => setParams(planId ? { session, plan: planId } : { session });

  if (create.isPending)
    return (
      <AiWorking
        title="Writing your questions"
        description={`Planning ${settings.total_questions} questions for ${candidate.job_title ?? "this role"}. This often takes a minute or two. Keep this page open.`}
      />
    );
  if (interviewId) {
    if (plan.isPending) return <PageSkeleton cards={0} />;
    if (plan.error) return <ErrorState error={plan.error} onRetry={() => open(candidate.session_id)} />;
    return <PlanReady plan={plan.data} onBack={() => open(candidate.session_id)} />;
  }

  const minutesEach = Math.round((settings.duration_minutes / settings.total_questions) * 10) / 10;
  return (
    <>
      <LlmNotice />
      <div className="grid items-start gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div className="space-y-4">
          <Card>
            <CardHeader
              title="Candidate and role"
              action={
                <Button asChild variant="ghost" size="sm">
                  <Link to="/app/candidates/new">
                    <UserPlus /> New
                  </Link>
                </Button>
              }
            />
            <Field label="Profile">
              <Select
                value={candidate.session_id}
                onValueChange={(value) => open(value)}
                options={candidates.map((item) => ({
                  value: item.session_id,
                  label: `${item.candidate_name ?? "Unnamed candidate"}, ${item.job_title ?? "unspecified role"}`,
                }))}
              />
            </Field>
          </Card>
          <Card>
            <CardHeader title="Difficulty" />
            <ChoiceCards
              label="Difficulty"
              value={settings.difficulty}
              onChange={(difficulty) => update({ difficulty })}
              options={DIFFICULTIES}
            />
          </Card>
          <Card className="space-y-8">
            <SliderField
              label="Questions"
              value={settings.total_questions}
              min={5}
              max={20}
              onChange={(total_questions) => update({ total_questions })}
            />
            <SliderField
              label="Planned time"
              value={settings.duration_minutes}
              min={10}
              max={120}
              step={5}
              format={(value) => `${value} min`}
              hint={
                minutesEach < 2
                  ? `About ${minutesEach} minutes per question, which is tight. Add time or use fewer questions.`
                  : `About ${minutesEach} minutes per question. The timer is a guide and never cuts you off.`
              }
              onChange={(duration_minutes) => update({ duration_minutes })}
            />
            <SliderField
              label="Follow-ups per question"
              value={settings.max_followups}
              min={0}
              max={5}
              format={(value) => (value === 0 ? "None" : `Up to ${value}`)}
              hint={
                info.dynamic_followups
                  ? "Asked only when an answer leaves something to explore."
                  : "Follow-ups are turned off on this server."
              }
              disabled={!info.dynamic_followups}
              onChange={(max_followups) => update({ max_followups })}
            />
            <Field label="Language" hint="Used for questions, follow-ups and speech recognition.">
              <Select
                value={settings.language}
                onValueChange={(language) => update({ language })}
                options={info.interview_languages.map((language) => ({ value: language, label: language }))}
              />
            </Field>
          </Card>
        </div>
        <div className="space-y-4">
          <ModePicker />
          {create.error && (
            <p role="alert" className="rounded-xl border border-destructive/35 bg-destructive/10 p-4 text-sm">
              {errorMessage(create.error)}
            </p>
          )}
          <Button
            size="lg"
            className="w-full"
            onClick={() =>
              create.mutate(
                { session_id: candidate.session_id, ...settings },
                {
                  onSuccess: (created) => {
                    toast.success("Interview ready");
                    open(created.session_id, created.interview_id);
                  },
                },
              )
            }
          >
            Create interview <ArrowRight />
          </Button>
          {Boolean(plans.data?.length) && (
            <Card>
              <CardHeader title="Use an earlier plan" description="Same questions, new attempt." className="mb-2" />
              <ul className="max-h-72 divide-y divide-border overflow-y-auto">
                {plans.data!.map((item) => (
                  <li key={item.interview_id} className="flex items-center gap-3 py-3">
                    <div className="min-w-0 flex-1 text-sm">
                      <p className="font-medium">{titleCase(item.difficulty)}</p>
                      <p className="mt-0.5 flex flex-wrap gap-x-3 text-xs text-muted-foreground">
                        <span className="inline-flex items-center gap-1">
                          <ListChecks className="size-3" aria-hidden /> {item.total_questions} questions
                        </span>
                        <span className="inline-flex items-center gap-1">
                          <Clock className="size-3" aria-hidden /> {formatRelative(item.created_at)}
                        </span>
                      </p>
                    </div>
                    <Button size="sm" variant="secondary" onClick={() => open(candidate.session_id, item.interview_id)}>
                      Open
                    </Button>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}

export default function InterviewConfigPage() {
  const candidates = useCandidates();
  const info = useSystemInfo();
  const error = candidates.error ?? info.error;
  return (
    <>
      <PageHeader title="New interview" description="Choose how long and how hard. The agent writes the questions." />
      {error ? (
        <ErrorState
          error={error}
          onRetry={() => {
            void candidates.refetch();
            void info.refetch();
          }}
        />
      ) : !candidates.data || !info.data ? (
        <PageSkeleton cards={0} />
      ) : candidates.data.length === 0 ? (
        <Card>
          <EmptyState
            icon={UserPlus}
            title="Add a resume first"
            description="Questions are written from a resume and a job description, so the agent needs both."
            action={
              <Button asChild>
                <Link to="/app/candidates/new">
                  Add a resume <ArrowRight />
                </Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <ConfigForm candidates={candidates.data} info={info.data} />
      )}
    </>
  );
}
