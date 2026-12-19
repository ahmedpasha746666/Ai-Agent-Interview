import { Keyboard, Mic, Pencil, Plus, RotateCcw, Send, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import type { OrbState } from "@/components/three/orb-states";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { AudioVisualizer } from "@/components/voice/audio-visualizer";
import { useTranscribeAnswer } from "@/features/interviews/queries";
import { isRecordingSupported } from "@/hooks/use-media-devices";
import { useVoiceRecorder, type VadSettings } from "@/hooks/use-voice-recorder";
import { errorMessage } from "@/services/http";
import { usePreferences } from "@/store/preferences-store";
import { cn } from "@/utils/cn";
import { formatDuration } from "@/utils/format";

/** Seconds the transcript stays on screen before it is sent by itself. */
const GRACE_SECONDS = 4;
/** Listening restarts after this long without any speech. */
const WAIT_FOR_SPEECH_SECONDS = 20;
/** Silent restarts before the panel stops and asks for a click. */
const MAX_SILENT_ATTEMPTS = 3;

type Phase = "waiting" | "listening" | "transcribing" | "review" | "typing" | "paused";

interface HandsFreePanelProps {
  executionId: string;
  onPreview: (text: string) => void;
  language?: string;
  questionId: string;
  vad: VadSettings;
  maxCharacters: number;
  submitting: boolean;
  /** True once the question has been read aloud, or could not be. */
  questionSpoken: boolean;
  onSubmit: (answer: string, voiceTurnId: string | null) => void;
  onActivity: (activity: OrbState | null) => void;
  onDirty: (dirty: boolean) => void;
}

/**
 * Hands-free answer input for one question. Mount with key={question_id}.
 *
 * Voice: the microphone opens when the question ends, recording stops after
 * a pause, the transcript is shown for a few seconds, then it is sent. No
 * click is needed. "Add more", "Edit" and "Type instead" are escape hatches.
 */
export function HandsFreePanel({
  executionId,
  questionId,
  language,
  onPreview,
  vad,
  maxCharacters,
  submitting,
  questionSpoken,
  onSubmit,
  onActivity,
  onDirty,
}: HandsFreePanelProps) {
  const mode = usePreferences((state) => state.interviewMode);
  const setPreference = usePreferences((state) => state.set);
  const voiceAvailable = isRecordingSupported();
  const voice = mode === "voice" && voiceAvailable;

  const [phase, setPhase] = useState<Phase>(voice ? "waiting" : "typing");
  const [answer, setAnswer] = useState("");
  const [turnId, setTurnId] = useState<string | null>(null);
  const [countdown, setCountdown] = useState(GRACE_SECONDS);
  const [hint, setHint] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [lastRecording, setLastRecording] = useState<Blob | null>(null);
  const appending = useRef(false);
  const silentAttempts = useRef(0);
  const abort = useRef<AbortController | null>(null);
  const textarea = useRef<HTMLTextAreaElement>(null);
  const transcription = useTranscribeAnswer();

  const review = (addition: string, id: string | null) => {
    const text = appending.current ? [answer.trim(), addition].join(" ").trim() : addition;
    setAnswer(text);
    appending.current = false;
    setTurnId(id);
    setCountdown(text.length > maxCharacters ? -1 : GRACE_SECONDS);
    setPhase("review");
  };

  const transcribe = (audio: Blob) => {
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    setLastRecording(audio);
    setPhase("transcribing");
    transcription.mutate(
      { executionId, questionId, audio, signal: controller.signal },
      {
        onSuccess: (result) => {
          if (controller.signal.aborted) return;
          review(result.transcript.trim(), result.turn_id);
        },
        onError: (error) => {
          if (controller.signal.aborted) return;
          setProblem(errorMessage(error));
          setPhase("paused");
        },
      },
    );
  };

  const recorder = useVoiceRecorder({
    executionId, questionId,
    language,
    vad: { ...vad, waitForSpeechSeconds: WAIT_FOR_SPEECH_SECONDS },
    autoStop: true,
    onComplete: ({ blob, speechDetected, transcript }) => {
      if (speechDetected) {
        silentAttempts.current = 0;
        if (transcript) review(transcript, null);
        else transcribe(blob);
        return;
      }
      silentAttempts.current += 1;
      if (silentAttempts.current < MAX_SILENT_ATTEMPTS) {
        setHint("Nothing was heard yet. Speak whenever you are ready.");
        listen();
      } else {
        appending.current = false;
        setHint("No speech was picked up. Check that your microphone works, then press Listen, or type your answer.");
        setPhase("paused");
      }
    },
  });

  const listen = () => {
    setProblem(null);
    setPhase("listening");
    void recorder.start();
  };

  // Hands-free: start listening as soon as the question has been spoken.
  useEffect(() => {
    if (voice && questionSpoken && phase === "waiting") listen();
    // listen() reads only the latest state through the recorder hook.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [voice, questionSpoken, phase]);

  // The microphone failed: fall back to typing with the reason shown.
  useEffect(() => {
    if (recorder.state === "error" && recorder.error) {
      setProblem(recorder.error);
      setPhase("paused");
    }
  }, [recorder.state, recorder.error]);

  // Count down, then send the transcript without a click. It is sent once;
  // if that fails, the buttons stay so the user can send it again.
  useEffect(() => {
    if (phase !== "review" || submitting || countdown < 0) return;
    if (countdown === 0) {
      setCountdown(-1);
      onSubmit(answer.trim(), turnId);
      return;
    }
    const timer = window.setTimeout(() => setCountdown((value) => value - 1), 1000);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, countdown, submitting]);

  useEffect(() => () => abort.current?.abort(), []);

  const listening = phase === "listening";
  const preview = listening ? recorder.preview : phase === "review" ? answer : "";
  useEffect(() => {
    onPreview(preview);
    return () => onPreview("");
  }, [onPreview, preview]);
  const activity: OrbState | null = listening
    ? recorder.state === "requesting"
      ? "processing"
      : "recording"
    : phase === "transcribing"
      ? "transcribing"
      : problem
        ? "error"
        : null;
  const dirty = listening || phase === "transcribing" || phase === "review" || answer.trim().length > 0;

  useEffect(() => {
    onActivity(activity);
    return () => onActivity(null);
  }, [activity, onActivity]);
  useEffect(() => {
    onDirty(dirty);
    return () => onDirty(false);
  }, [dirty, onDirty]);

  const trimmed = answer.trim();
  const tooLong = trimmed.length > maxCharacters;
  const busy = submitting || phase === "transcribing" || listening;

  const sendNow = () => {
    if (busy || !trimmed || tooLong) return;
    onSubmit(trimmed, turnId);
  };
  const addMore = () => {
    appending.current = true;
    listen();
  };
  const edit = () => {
    setPhase("typing");
    requestAnimationFrame(() => textarea.current?.focus());
  };
  const typeInstead = () => {
    abort.current?.abort();
    recorder.cancel();
    appending.current = false;
    setProblem(null);
    setPreference("interviewMode", "text");
    edit();
  };
  const useVoice = () => {
    setPreference("interviewMode", "voice");
    setHint(null);
    listen();
  };

  return (
    <section aria-label="Your answer" className="glass gradient-border rounded-2xl p-4 sm:p-5">
      {phase === "waiting" && (
        <div className="flex flex-col items-center gap-3 py-4 text-center">
          <p role="status" className="text-sm text-muted-foreground">
            The microphone opens as soon as the question ends.
          </p>
          <Button variant="ghost" size="sm" onClick={typeInstead}>
            <Keyboard /> Type instead
          </Button>
        </div>
      )}

      {listening && (
        <div className="text-center">
          <AudioVisualizer variant="wave" className="h-16" />
          {recorder.preview && (
            <p dir="auto" aria-label="Live transcript"
              ref={(node) => { if (node) node.scrollTop = node.scrollHeight; }}
              className="mt-3 max-h-48 overflow-y-auto rounded-xl bg-muted p-4 text-start text-sm leading-relaxed">
              {appending.current && answer.trim() + " "}{recorder.preview}
            </p>
          )}
          <p className="mt-2 font-mono text-2xl" role="timer" aria-label="Recording length">
            {formatDuration(recorder.seconds)}
          </p>
          <p role="status" className="mt-3 text-sm">
            {recorder.state === "requesting"
              ? "Opening the microphone"
              : recorder.heardSpeech
                ? `Listening. It sends itself after ${vad.silenceSeconds} seconds of silence.`
                : (hint ?? (appending.current ? "Go on, I am listening." : "Speak your answer whenever you are ready."))}
          </p>
          <div className="mt-4 flex flex-wrap justify-center gap-2">
            <Button
              size="lg"
              variant="secondary"
              disabled={!recorder.heardSpeech}
              loading={recorder.state === "stopping"}
              onClick={recorder.stop}
            >
              <Square /> Done
            </Button>
            <Button size="lg" variant="ghost" onClick={typeInstead}>
              <Keyboard /> Type instead
            </Button>
          </div>
        </div>
      )}

      {phase === "transcribing" && (
        <div className="py-6 text-center">
          <p role="status" className="font-medium">
            Writing down your answer
          </p>
          <Progress value={null} label="Transcribing" className="mx-auto mt-5 max-w-xs" />
        </div>
      )}

      {phase === "review" && (
        <div>
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-sm font-medium">Here is what I heard</h2>
            <p role="status" aria-live="polite" className="text-xs text-muted-foreground">
              {submitting
                ? "Sending"
                : countdown > 0
                  ? `Sending in ${countdown} ${countdown === 1 ? "second" : "seconds"}`
                  : "Ready to send"}
            </p>
          </div>
          <p className="max-h-56 overflow-y-auto rounded-xl bg-muted p-4 text-sm leading-relaxed whitespace-pre-wrap">{answer}</p>
          {tooLong && (
            <p role="alert" className="mt-2 text-xs text-destructive">
              Shorten your answer by {(trimmed.length - maxCharacters).toLocaleString()} characters.
            </p>
          )}
          <div className="mt-4 flex flex-wrap justify-end gap-2">
            <Button variant="ghost" disabled={busy} onClick={addMore}>
              <Plus /> Add more
            </Button>
            <Button variant="ghost" disabled={busy} onClick={edit}>
              <Pencil /> Edit
            </Button>
            <Button loading={submitting} disabled={busy || tooLong} onClick={sendNow}>
              <Send /> Send now
            </Button>
          </div>
        </div>
      )}

      {phase === "typing" && (
        <div>
          <label htmlFor="answer" className="mb-3 block text-sm font-medium">
            {turnId ? "Fix anything that was heard wrong" : "Type your answer"}
          </label>
          <Textarea
            id="answer"
            ref={textarea}
            value={answer}
            disabled={submitting}
            className="max-h-72 min-h-32"
            placeholder="Explain your thinking, and use an example from your own work if you have one"
            onChange={(event) => setAnswer(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
                event.preventDefault();
                sendNow();
              }
            }}
          />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <p className={cn("text-xs", tooLong ? "text-destructive" : "text-muted-foreground")}>
              {tooLong
                ? `Shorten your answer by ${(trimmed.length - maxCharacters).toLocaleString()} characters.`
                : "Press Ctrl+Enter to send"}
            </p>
            <div className="flex flex-wrap gap-2">
              {voiceAvailable && (
                <Button variant="ghost" disabled={busy} onClick={useVoice}>
                  <Mic /> {turnId ? "Add more by voice" : "Use voice"}
                </Button>
              )}
              <Button loading={submitting} disabled={!trimmed || tooLong || busy} onClick={sendNow}>
                <Send /> Send answer
              </Button>
            </div>
          </div>
        </div>
      )}

      {phase === "paused" && (
        <div className="flex flex-col items-center py-3 text-center">
          <p role={problem ? "alert" : "status"} className={cn("max-w-md text-sm", problem && "text-destructive")}>
            {problem ?? hint}
          </p>
          <div className="mt-4 flex flex-wrap justify-center gap-2">
            {lastRecording && transcription.isError && (
              <Button variant="secondary" onClick={() => transcribe(lastRecording)}>
                <RotateCcw /> Try again
              </Button>
            )}
            {voiceAvailable && (
              <Button onClick={useVoice}>
                <Mic /> Listen
              </Button>
            )}
            <Button variant="ghost" onClick={typeInstead}>
              <Keyboard /> Type instead
            </Button>
          </div>
        </div>
      )}
    </section>
  );
}
