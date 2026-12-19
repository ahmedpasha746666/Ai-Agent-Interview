import { ArrowLeft, Ban, FastForward, LoaderCircle, MessageSquareText, Sparkles, Square, Volume2, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useBeforeUnload, useNavigate, useParams } from "react-router";
import { toast } from "sonner";

import { AmbientBackground } from "@/components/common/ambient-background";
import { ErrorState } from "@/components/common/states";
import { Conversation } from "@/components/interview/conversation";
import { HandsFreePanel } from "@/components/interview/hands-free-panel";
import { Interviewer } from "@/components/three/interviewer";
import { ORB_STATES, type OrbState } from "@/components/three/orb-states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Progress } from "@/components/ui/progress";
import { AudioVisualizer } from "@/components/voice/audio-visualizer";
import { useInterviewStatus, useSubmitAnswer } from "@/features/interviews/queries";
import { useSystemInfo } from "@/features/system/queries";
import { useActiveTime } from "@/hooks/use-active-time";
import { useAudioPlayer } from "@/hooks/use-audio-player";
import { errorMessage } from "@/services/http";
import { interviewService } from "@/services/interview-service";
import type { AnswerAction, InterviewStatus, PublicQuestion, SystemInfo } from "@/types/api";
import { cn } from "@/utils/cn";
import { formatDuration } from "@/utils/format";

type Confirmation = "skip" | "cancel" | "leave" | null;

/** Seconds the completion screen stays before the results open. */
const RESULTS_DELAY_SECONDS = 3;

function Finished({ interview }: { interview: InterviewStatus }) {
  const navigate = useNavigate();
  const completed = interview.status === "completed";
  const answered = interview.progress?.answered_questions ?? 0;
  const results = `/app/interviews/${interview.execution_id}`;

  // A finished interview goes straight to its results, no click needed.
  useEffect(() => {
    if (!completed || answered === 0) return;
    const timer = window.setTimeout(() => void navigate(results, { replace: true }), RESULTS_DELAY_SECONDS * 1000);
    return () => window.clearTimeout(timer);
  }, [completed, answered, navigate, results]);

  return (
    <main className="grid min-h-dvh place-items-center px-5 py-10">
      <AmbientBackground still />
      <div className="max-w-lg text-center">
        <Interviewer state={completed ? "completed" : "idle"} className="mx-auto size-64" />
        <h1 className="mt-6 text-3xl font-semibold">{completed ? "Interview complete" : "Interview ended"}</h1>
        <p role="status" className="mt-3 text-muted-foreground">
          {answered > 0
            ? completed
              ? `You answered ${answered} of ${interview.progress?.total_questions} questions. Opening your results.`
              : `You answered ${answered} of ${interview.progress?.total_questions} questions before ending.`
            : "No questions were answered, so there is nothing to evaluate."}
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          {answered > 0 && (
            <Button asChild size="lg">
              <Link to={results}>
                <Sparkles /> {completed ? "See results now" : "See transcript"}
              </Link>
            </Button>
          )}
          <Button asChild size="lg" variant="secondary">
            <Link to="/app">All interviews</Link>
          </Button>
        </div>
      </div>
    </main>
  );
}

interface RoomProps {
  interview: InterviewStatus;
  question: PublicQuestion;
  info: SystemInfo;
  refetch: () => void;
}

function InterviewRoom({ interview, question, info, refetch }: RoomProps) {
  const executionId = interview.execution_id;
  const navigate = useNavigate();
  const submit = useSubmitAnswer();
  const player = useAudioPlayer();
  const seconds = useActiveTime(executionId);
  const [activity, setActivity] = useState<OrbState | null>(null);
  const [dirty, setDirty] = useState(false);
  const [confirmation, setConfirmation] = useState<Confirmation>(null);
  const [preview, setPreview] = useState("");
  const [historyOpen, setHistoryOpen] = useState(false);
  // The question whose audio has finished (or failed), so listening can start.
  const [spokenFor, setSpokenFor] = useState<string | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  const { play, stop } = player;
  const { question_id: questionId, question: text } = question;
  const ttsEnabled = info.text_to_speech_enabled;

  const speak = useCallback(
    () =>
      play({
        load: (signal) =>
          ttsEnabled
            ? interviewService.questionAudio(executionId, questionId, { signal })
            : Promise.reject(new Error("Question audio is turned off on the server.")),
        fallbackText: text,
      }),
    [play, executionId, questionId, text, ttsEnabled],
  );

  // Read each new question aloud once; listening starts when it ends.
  useEffect(() => {
    let current = true;
    void speak().finally(() => {
      if (current) setSpokenFor(questionId);
    });
    return () => {
      current = false;
      stop();
    };
  }, [speak, stop, questionId]);

  useBeforeUnload(
    useCallback(
      (event) => {
        if (dirty) event.preventDefault();
      },
      [dirty],
    ),
  );

  const send = (action: AnswerAction, answer = "", voiceTurnId: string | null = null) => {
    if (submit.isPending) return;
    stop();
    submit.mutate(
      { execution_id: executionId, question_id: questionId, action, answer, voice_turn_id: voiceTurnId },
      {
        onSettled: () => setConfirmation(null),
        onError: (error) => {
          toast.error("That did not go through", { description: errorMessage(error) });
          // The server may have moved on, for example after a timeout.
          refetch();
        },
      },
    );
  };

  const playing = player.state === "playing" || player.state === "loading";
  const recording = activity === "recording";
  const playbackState: OrbState =
    player.state === "playing" ? "speaking" : player.state === "loading" ? "processing" : "listening";
  const submitState: OrbState = submit.variables?.action === "answer" ? "thinking" : "processing";
  const state: OrbState = submit.isPending ? submitState : (activity ?? playbackState);
  const label =
    state === "thinking"
      ? "Reading your answer"
      : state === "processing"
        ? submit.isPending
          ? "Saving"
          : activity
            ? "Opening microphone"
            : "Preparing audio"
        : ORB_STATES[state].label;

  const progress = interview.progress;
  const followup = question.question_kind === "followup";
  const planned = (interview.duration_minutes ?? 0) * 60;
  const over = planned > 0 && seconds > planned;

  return (
    <div className="flex min-h-dvh flex-col lg:h-dvh lg:overflow-hidden">
      {/* Still and light: the CPU is needed to transcribe answers quickly. */}
      <AmbientBackground still />
      <header className="glass z-20 border-x-0 border-t-0 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="sm"
            disabled={submit.isPending}
            onClick={() => (dirty ? setConfirmation("leave") : void navigate("/app"))}
          >
            <ArrowLeft /> Leave
          </Button>
          <p className="min-w-0 flex-1 truncate text-sm font-medium">{interview.job_title ?? "Interview"}</p>
          <p
            role="timer"
            aria-label="Time in this interview"
            title={over ? "Past the planned time. You can keep going." : undefined}
            className={cn("font-mono text-sm tabular-nums", over && "text-warning")}
          >
            {formatDuration(seconds)}
            {planned > 0 && <span className="hidden text-muted-foreground sm:inline"> / {formatDuration(planned)}</span>}
          </p>
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-expanded={historyOpen}
            aria-label={historyOpen ? "Hide transcript" : "Show transcript"}
            onClick={() => setHistoryOpen((open) => !open)}
          >
            {historyOpen ? <X /> : <MessageSquareText />}
          </Button>
          <Button variant="destructive" size="sm" disabled={submit.isPending} onClick={() => setConfirmation("cancel")}>
            <Ban /> End
          </Button>
        </div>
        <Progress value={progress?.progress_percentage ?? 0} label="Interview progress" className="mt-3" />
      </header>

      <div className="grid flex-1 lg:min-h-0 lg:grid-cols-[1fr_23rem]">
        <main className="flex flex-col px-4 py-5 sm:px-8 lg:min-h-0 lg:overflow-y-auto">
          <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center">
            <Interviewer switchable state={state} className="mt-2 size-44 sm:size-52 xl:size-60" />
            <p role="status" className="mt-5 text-sm font-medium">
              {label}
            </p>
            <AudioVisualizer variant="bars" className="mt-3 h-10 max-w-xs" />

            <AnimatePresence
              mode="wait"
              initial={false}
              onExitComplete={() => requestAnimationFrame(() => heading.current?.focus({ preventScroll: true }))}
            >
              <motion.div
                key={questionId}
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.3 }}
                className="mt-5 mb-6 text-center"
              >
                <Badge tone={followup ? "violet" : "primary"}>
                  {followup
                    ? `Follow-up ${question.followup_number} to question ${question.sequence}`
                    : `Question ${question.sequence} of ${progress?.total_questions ?? "—"}`}
                </Badge>
                <h1
                  ref={heading}
                  tabIndex={-1}
                  className="mt-4 text-xl leading-relaxed font-medium text-balance outline-none sm:text-2xl"
                >
                  {text}
                </h1>
                <div className="mt-3 flex flex-wrap justify-center gap-1">
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={submit.isPending || recording}
                    onClick={() => (playing ? stop() : void speak())}
                  >
                    {player.state === "loading" ? (
                      <LoaderCircle className="animate-spin" />
                    ) : playing ? (
                      <Square />
                    ) : (
                      <Volume2 />
                    )}
                    {playing ? "Skip audio" : "Play again"}
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={submit.isPending || recording}
                    onClick={() => setConfirmation("skip")}
                  >
                    <FastForward /> Skip question
                  </Button>
                </div>
                {player.state === "blocked" && (
                  <p className="mt-2 text-xs text-muted-foreground">
                    Your browser paused the audio. Press Play again to hear the question.
                  </p>
                )}
                {player.state === "error" && (
                  <p role="alert" className="mt-2 text-xs text-muted-foreground">
                    The question could not be read aloud. You can still answer it.
                  </p>
                )}
              </motion.div>
            </AnimatePresence>
          </div>
          <div className="mx-auto w-full max-w-3xl">
            <HandsFreePanel
              key={questionId}
              executionId={executionId}
              onPreview={setPreview}
              language={interview.language}
              questionId={questionId}
              submitting={submit.isPending}
              questionSpoken={spokenFor === questionId}
              maxCharacters={info.limits.max_answer_characters}
              vad={{
                threshold: info.voice.vad_threshold,
                silenceSeconds: info.voice.silence_seconds,
                minSpeechSeconds: info.voice.min_speech_seconds,
                maxRecordSeconds: info.voice.max_record_seconds,
              }}
              onSubmit={(answer, voiceTurnId) => send("answer", answer, voiceTurnId)}
              onActivity={setActivity}
              onDirty={setDirty}
            />
          </div>
        </main>

        <aside
          aria-label="Transcript"
          className={cn(
            "glass border-y-0 border-r-0 lg:flex lg:min-h-0 lg:flex-col",
            historyOpen ? "order-first flex max-h-[60dvh] flex-col lg:order-none lg:max-h-none" : "hidden",
          )}
        >
          <div className="flex items-baseline justify-between border-b border-border px-5 py-4">
            <h2 className="text-sm font-semibold">Transcript</h2>
            <p className="text-xs text-muted-foreground">
              {progress?.answered_questions ?? 0} answered, {progress?.skipped_questions ?? 0} skipped
            </p>
          </div>
          <div className="min-h-0 flex-1">
            <Conversation executionId={executionId} />
          </div>
          {preview && (
            <div className="border-t border-border p-4">
              <p className="mb-2 text-xs font-medium text-primary">Current answer</p>
              <p dir="auto" className="max-h-[28dvh] overflow-y-auto break-words text-sm leading-relaxed"
                ref={(node) => { if (node) node.scrollTop = node.scrollHeight; }}>
                {preview}
              </p>
            </div>
          )}
        </aside>
      </div>

      <ConfirmDialog
        open={confirmation === "skip"}
        onOpenChange={() => setConfirmation(null)}
        title="Skip this question?"
        description="You will not be able to come back to it. Skipped questions are left out of your score."
        confirmLabel="Skip question"
        loading={submit.isPending}
        onConfirm={() => send("skip")}
      />
      <ConfirmDialog
        open={confirmation === "cancel"}
        onOpenChange={() => setConfirmation(null)}
        title="End this interview?"
        description="This is permanent, and the remaining questions are not asked. Submitted answers are kept. To continue later, choose Leave instead."
        confirmLabel="End interview"
        cancelLabel="Keep going"
        destructive
        loading={submit.isPending}
        onConfirm={() => send("cancel")}
      />
      <ConfirmDialog
        open={confirmation === "leave"}
        onOpenChange={() => setConfirmation(null)}
        title="Leave without sending?"
        description="Your current answer will be lost. Everything you sent is saved, and you can resume at this question."
        confirmLabel="Leave"
        cancelLabel="Stay"
        onConfirm={() => void navigate("/app")}
      />
    </div>
  );
}

export default function LiveInterviewPage() {
  const { executionId } = useParams();
  const status = useInterviewStatus(executionId);
  const info = useSystemInfo();
  const interview = status.data;

  if ((status.error && !interview) || (info.error && !info.data))
    return (
      <main className="mx-auto max-w-2xl px-5 py-16">
        <AmbientBackground />
        <ErrorState
          title="This interview could not be opened"
          error={status.error ?? info.error}
          onRetry={() => {
            void status.refetch();
            void info.refetch();
          }}
        />
        <p className="mt-6 text-center">
          <Link to="/app" className="text-sm underline underline-offset-4">
            All interviews
          </Link>
        </p>
      </main>
    );
  if (!interview || !info.data)
    return (
      <main role="status" className="grid min-h-dvh place-content-center justify-items-center gap-4">
        <AmbientBackground />
        <LoaderCircle className="size-8 animate-spin text-primary" aria-hidden />
        <p className="text-sm text-muted-foreground">Opening your interview</p>
      </main>
    );
  if (interview.status === "completed" || interview.status === "cancelled") return <Finished interview={interview} />;
  if (!interview.current_question)
    return (
      <main className="mx-auto max-w-2xl px-5 py-16">
        <AmbientBackground />
        <ErrorState
          title="No question is waiting"
          error={new Error("The interview is open but has no current question. Try again in a moment.")}
          onRetry={() => void status.refetch()}
        />
      </main>
    );
  return (
    <InterviewRoom
      interview={interview}
      question={interview.current_question}
      info={info.data}
      refetch={() => void status.refetch()}
    />
  );
}
