import { Check, Flame, Keyboard, Leaf, LoaderCircle, Mic, Play, Sprout } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { toast } from "sonner";

import { FileDropzone } from "@/components/common/file-dropzone";
import { LlmNotice } from "@/components/common/llm-notice";
import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/common/states";
import { AiOrb } from "@/components/three/ai-orb";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ChoiceCards } from "@/components/ui/choice-cards";
import { Field, Textarea } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { PageSkeleton } from "@/components/ui/skeleton";
import { SliderField } from "@/components/ui/slider";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useCandidates, useUploadCandidate } from "@/features/candidates/queries";
import { useCreatePlan, useStartInterview } from "@/features/interviews/queries";
import { useSystemInfo } from "@/features/system/queries";
import { isRecordingSupported } from "@/hooks/use-media-devices";
import { errorMessage } from "@/services/http";
import { usePreferences, type InterviewMode } from "@/store/preferences-store";
import type { CandidateSummary, Difficulty, InterviewSettings, SystemInfo } from "@/types/api";
import { cn } from "@/utils/cn";
import { formatRelative } from "@/utils/format";

const MIN_JD_CHARACTERS = 80;

const DIFFICULTIES = [
  { value: "beginner" as Difficulty, label: "Beginner", description: "Core concepts and definitions", icon: Sprout },
  { value: "intermediate" as Difficulty, label: "Intermediate", description: "Applied knowledge and trade-offs", icon: Leaf },
  { value: "advanced" as Difficulty, label: "Advanced", description: "Design, depth and edge cases", icon: Flame },
];

const MODES = [
  { value: "voice" as InterviewMode, label: "Voice", description: "Hands-free: speak, pause, done", icon: Mic },
  { value: "text" as InterviewMode, label: "Text", description: "Type every answer", icon: Keyboard },
];

type Stage = "microphone" | "upload" | "plan" | "start";

const STAGES: { key: Stage; label: string }[] = [
  { key: "microphone", label: "Checking the microphone" },
  { key: "upload", label: "Reading the resume and job description" },
  { key: "plan", label: "Writing the questions" },
  { key: "start", label: "Starting the interview" },
];

/** Asks for the microphone once now, so no prompt interrupts the interview. */
async function requestMicrophone(): Promise<boolean> {
  if (!isRecordingSupported()) return false;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    return true;
  } catch {
    return false;
  }
}

function Starting({ stage, stages, seconds }: { stage: Stage; stages: Stage[]; seconds: number }) {
  const position = stages.indexOf(stage);
  return (
    <Card className="flex flex-col items-center py-10 text-center">
      <AiOrb lite state="thinking" className="size-44" />
      <h2 role="status" className="mt-4 text-xl font-semibold">
        Setting up your interview
      </h2>
      <ol className="mt-6 space-y-2 text-left text-sm">
        {STAGES.filter((item) => stages.includes(item.key)).map((item, index) => {
          const done = index < position;
          const active = index === position;
          return (
            <li
              key={item.key}
              className={cn("flex items-center gap-3", !done && !active && "text-muted-foreground")}
              aria-current={active ? "step" : undefined}
            >
              <span className="grid size-6 place-items-center">
                {done ? (
                  <Check className="size-4 text-success" aria-hidden />
                ) : active ? (
                  <LoaderCircle className="size-4 animate-spin text-primary" aria-hidden />
                ) : (
                  <span className="size-1.5 rounded-full bg-muted-foreground/50" aria-hidden />
                )}
              </span>
              {item.label}
            </li>
          );
        })}
      </ol>
      <p className="mt-6 max-w-sm text-xs text-muted-foreground">
        Reading documents and writing questions each call the AI and usually take under a minute. Keep this page open.
      </p>
      <p className="mt-2 font-mono text-xs text-muted-foreground" aria-hidden>
        {Math.floor(seconds)}s
      </p>
    </Card>
  );
}

function SetupForm({ candidates, info }: { candidates: CandidateSummary[]; info: SystemInfo }) {
  const navigate = useNavigate();
  const liveTranscript = usePreferences((state) => state.liveTranscript);
  const mode = usePreferences((state) => state.interviewMode);
  const setPreference = usePreferences((state) => state.set);

  const [source, setSource] = useState<"existing" | "new">(candidates.length ? "existing" : "new");
  const [selected, setSelected] = useState(candidates[0]?.session_id ?? "");
  const [resume, setResume] = useState<File | null>(null);
  const [jobSource, setJobSource] = useState<"text" | "file">("text");
  const [jobFile, setJobFile] = useState<File | null>(null);
  const [jobText, setJobText] = useState("");

  const defaults = info.interview_defaults;
  const [settings, setSettings] = useState<InterviewSettings>({
    difficulty: "intermediate",
    duration_minutes: defaults.duration_minutes,
    total_questions: defaults.total_questions,
    max_followups: defaults.max_followups,
    language: defaults.language,
  });
  const update = (patch: Partial<InterviewSettings>) => setSettings((current) => ({ ...current, ...patch }));

  const [stage, setStage] = useState<Stage | null>(null);
  const [startedAt, setStartedAt] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const upload = useUploadCandidate();
  const createPlan = useCreatePlan();
  const start = useStartInterview();

  const limits = info.limits;
  const jobLength = jobText.trim().length;
  const needsUpload = source === "new";
  const ready = needsUpload
    ? Boolean(resume) && (jobSource === "file" ? Boolean(jobFile) : jobLength >= MIN_JD_CHARACTERS)
    : Boolean(selected);
  const voice = mode === "voice" && isRecordingSupported();
  const stages: Stage[] = [...(voice ? ["microphone" as const] : []), ...(needsUpload ? ["upload" as const] : []), "plan", "start"];

  const run = async () => {
    if (!ready || stage) return;
    setError(null);
    setStartedAt(Date.now());
    setSeconds(0);
    const timer = window.setInterval(() => setSeconds((Date.now() - startedAt) / 1000), 1000);
    try {
      let sessionId = needsUpload ? null : selected;
      if (voice) {
        setStage("microphone");
        if (!(await requestMicrophone())) {
          setPreference("interviewMode", "text");
          toast.warning("Microphone not available", { description: "You can type your answers instead." });
        }
      }
      if (!sessionId) {
        setStage("upload");
        const uploaded = await upload.mutateAsync({
          resume: resume!,
          jobDescription: jobSource === "file" ? jobFile : null,
          jobDescriptionText: jobSource === "text" ? jobText : undefined,
        });
        sessionId = uploaded.session_id;
        // If the next step fails, retrying must not read the documents again.
        setSelected(sessionId);
        setSource("existing");
      }
      setStage("plan");
      const plan = await createPlan.mutateAsync({ session_id: sessionId, ...settings });
      setStage("start");
      const status = await start.mutateAsync({ sessionId, interviewId: plan.interview_id });
      void navigate(`/app/interviews/${status.execution_id}/live`, { replace: true });
    } catch (reason) {
      setError(errorMessage(reason));
      setStage(null);
    } finally {
      window.clearInterval(timer);
    }
  };

  if (stage) return <Starting stage={stage} stages={stages} seconds={seconds} />;

  const minutesEach = Math.round((settings.duration_minutes / settings.total_questions) * 10) / 10;
  return (
    <>
      <LlmNotice />
      <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-4 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <div className="space-y-4">
          <Card>
            <CardHeader title="Resume and job description" description="The questions are written from these two documents." />
            {candidates.length > 0 && (
              <Tabs value={source} onValueChange={(value) => setSource(value as "existing" | "new")}>
                <TabsList aria-label="Resume source">
                  <TabsTrigger value="existing">Use a previous one</TabsTrigger>
                  <TabsTrigger value="new">Upload new</TabsTrigger>
                </TabsList>
                <TabsContent value="existing" className="mt-4">
                  <Field label="Profile">
                    <Select
                      value={selected}
                      onValueChange={setSelected}
                      options={candidates.map((item) => ({
                        value: item.session_id,
                        label: `${item.candidate_name ?? "Unnamed candidate"}, ${item.job_title ?? "unspecified role"} (${formatRelative(item.created_at)})`,
                      }))}
                    />
                  </Field>
                </TabsContent>
              </Tabs>
            )}
            {needsUpload && (
              <div className={cn("grid gap-5", candidates.length > 0 && "mt-4")}>
                <Field label="Resume" hint="Use a file with selectable text. Scanned images cannot be read.">
                  <FileDropzone
                    label="Resume file"
                    file={resume}
                    onChange={setResume}
                    extensions={limits.document_extensions}
                    maxMb={limits.max_document_mb}
                  />
                </Field>
                <div>
                  <Tabs value={jobSource} onValueChange={(value) => setJobSource(value as "text" | "file")}>
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-medium">Job description</span>
                      <TabsList aria-label="Job description source">
                        <TabsTrigger value="text">Paste text</TabsTrigger>
                        <TabsTrigger value="file">Upload file</TabsTrigger>
                      </TabsList>
                    </div>
                    <TabsContent value="text" className="mt-2">
                      <Field
                        label="Job description text"
                        hint={
                          jobLength < MIN_JD_CHARACTERS
                            ? `Paste at least ${MIN_JD_CHARACTERS} characters (${jobLength} so far).`
                            : `${jobLength.toLocaleString()} characters`
                        }
                      >
                        <Textarea
                          className="min-h-40"
                          value={jobText}
                          onChange={(event) => setJobText(event.target.value)}
                          placeholder="Paste the responsibilities and requirements here"
                        />
                      </Field>
                    </TabsContent>
                    <TabsContent value="file" className="mt-2">
                      <FileDropzone
                        label="Job description file"
                        file={jobFile}
                        onChange={setJobFile}
                        extensions={limits.document_extensions}
                        maxMb={limits.max_document_mb}
                      />
                    </TabsContent>
                  </Tabs>
                </div>
              </div>
            )}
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
            <Field label="Language" hint="Used for the questions and for speech recognition.">
              <Select
                value={settings.language}
                onValueChange={(language) => update({ language })}
                options={info.interview_languages.map((language) => ({ value: language, label: language }))}
              />
            </Field>
          </Card>
        </div>
        <div className="space-y-4 lg:sticky lg:top-24">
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
              <label className="mt-4 flex items-start gap-2 text-sm">
                <input type="checkbox" className="mt-1" checked={liveTranscript}
                  onChange={(event) => setPreference("liveTranscript", event.target.checked)} />
                <span>Also use browser speech recognition for word-by-word captions
                  <span className="block text-xs text-muted-foreground">
                    Your browser may send audio to its speech service. Whisper already transcribes live through the interview API.
                  </span>
                </span>
              </label>
            )}
            {mode === "voice" && (
              <p className="mt-4 text-xs leading-relaxed text-muted-foreground">
                Each question is read aloud, then the microphone opens by itself. When you stop talking for{" "}
                {info.voice.silence_seconds} seconds, your live transcript is shown for review before sending. Nothing to click.
              </p>
            )}
          </Card>
          {error && (
            <p role="alert" className="rounded-xl border border-destructive/35 bg-destructive/10 p-4 text-sm">
              {error} Your settings are still here, so you can try again.
            </p>
          )}
          <Button size="lg" className="w-full" disabled={!ready} onClick={() => void run()}>
            <Play /> Start interview
          </Button>
          <p className="text-xs text-muted-foreground">
            Documents and answers are stored on this computer. Their text is sent to OpenAI to write the questions and
            score the answers.
          </p>
        </div>
      </div>
    </>
  );
}

export default function SetupPage() {
  const candidates = useCandidates();
  const info = useSystemInfo();
  const error = candidates.error ?? info.error;
  return (
    <>
      <PageHeader
        title="New interview"
        description="Add the resume and the job, choose the length, and start."
        back={{ to: "/app", label: "Interviews" }}
      />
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
      ) : (
        <SetupForm candidates={candidates.data} info={info.data} />
      )}
    </>
  );
}
