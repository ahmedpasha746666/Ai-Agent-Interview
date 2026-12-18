import { Keyboard, Mic, RotateCcw, Send, Square, X } from "lucide-react";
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

interface AnswerPanelProps {
  executionId: string;
  questionId: string;
  vad: VadSettings;
  maxCharacters: number;
  submitting: boolean;
  onSubmit: (answer: string, voiceTurnId: string | null) => void;
  /** Silences question playback before the microphone opens. */
  onBeforeRecord: () => void;
  onActivity: (activity: OrbState | null) => void;
  onDirty: (dirty: boolean) => void;
}

interface Recording {
  blob: Blob;
  url: string;
}

/** Answer input for one question. Mount with key={question_id} so it resets. */
export function AnswerPanel({
  executionId,
  questionId,
  vad,
  maxCharacters,
  submitting,
  onSubmit,
  onBeforeRecord,
  onActivity,
  onDirty,
}: AnswerPanelProps) {
  const mode = usePreferences((state) => state.interviewMode);
  const deviceId = usePreferences((state) => state.micDeviceId);
  const autoStop = usePreferences((state) => state.autoStopOnSilence);
  const setPreference = usePreferences((state) => state.set);

  const [answer, setAnswer] = useState("");
  const [turnId, setTurnId] = useState<string | null>(null);
  const [recording, setRecording] = useState<Recording | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const transcription = useTranscribeAnswer();
  const abort = useRef<AbortController | null>(null);
  const textarea = useRef<HTMLTextAreaElement>(null);

  const transcribe = (audio: Blob) => {
    abort.current?.abort();
    const controller = new AbortController();
    abort.current = controller;
    setNotice(null);
    transcription.mutate(
      { executionId, questionId, audio, signal: controller.signal },
      {
        onSuccess: (result) => {
          if (controller.signal.aborted) return;
          setAnswer(result.transcript);
          setTurnId(result.turn_id);
        },
        onError: (error) => {
          if (!controller.signal.aborted) setNotice(errorMessage(error));
        },
      },
    );
  };

  const recorder = useVoiceRecorder({
    deviceId,
    vad,
    autoStop,
    onComplete: ({ blob, speechDetected }) => {
      if (!speechDetected) {
        setNotice("No speech was picked up. Check your microphone, then record again.");
        return;
      }
      setRecording({ blob, url: URL.createObjectURL(blob) });
      transcribe(blob);
    },
  });

  // Free the previous recording when it is replaced or the panel closes.
  useEffect(() => {
    if (!recording) return;
    return () => URL.revokeObjectURL(recording.url);
  }, [recording]);
  useEffect(() => () => abort.current?.abort(), []);

  const isRecording = recorder.state === "recording" || recorder.state === "stopping";
  const problem = recorder.error ?? notice;
  const activity: OrbState | null = isRecording
    ? "recording"
    : transcription.isPending
      ? "transcribing"
      : recorder.state === "requesting"
        ? "processing"
        : problem
          ? "error"
          : null;
  const dirty = isRecording || transcription.isPending || answer.trim().length > 0;

  useEffect(() => {
    onActivity(activity);
    return () => onActivity(null);
  }, [activity, onActivity]);
  useEffect(() => {
    onDirty(dirty);
    return () => onDirty(false);
  }, [dirty, onDirty]);

  const voice = mode === "voice" && isRecordingSupported();
  const busy = submitting || transcription.isPending || isRecording || recorder.state === "requesting";
  const trimmed = answer.trim();
  const tooLong = trimmed.length > maxCharacters;
  const reviewing = turnId !== null;

  const record = () => {
    onBeforeRecord();
    transcription.reset();
    setNotice(null);
    setAnswer("");
    setTurnId(null);
    setRecording(null);
    void recorder.start();
  };

  const submit = () => {
    if (busy || !trimmed || tooLong) return;
    onSubmit(trimmed, turnId);
  };

  const switchMode = () => {
    recorder.cancel();
    setNotice(null);
    setPreference("interviewMode", voice ? "text" : "voice");
    if (voice) requestAnimationFrame(() => textarea.current?.focus());
  };

  return (
    <section aria-label="Your answer" className="glass gradient-border rounded-2xl p-4 sm:p-5">
      {isRecording ? (
        <div className="text-center">
          <AudioVisualizer variant="wave" className="h-16" />
          <p className="mt-2 font-mono text-2xl" role="timer" aria-label="Recording length">
            {formatDuration(recorder.seconds)}
          </p>
          <Progress
            value={(recorder.seconds / vad.maxRecordSeconds) * 100}
            label="Recording time used"
            className="mx-auto mt-3 max-w-xs"
          />
          <p className="mt-3 text-xs text-muted-foreground">
            {autoStop
              ? `Stops after ${vad.silenceSeconds} seconds of silence, or when you press stop.`
              : `Press stop when you finish. The limit is ${formatDuration(vad.maxRecordSeconds)}.`}
          </p>
          <div className="mt-4 flex justify-center gap-2">
            <Button size="lg" variant="destructive" loading={recorder.state === "stopping"} onClick={recorder.stop}>
              <Square /> Stop recording
            </Button>
            <Button size="lg" variant="ghost" onClick={recorder.cancel}>
              <X /> Discard
            </Button>
          </div>
        </div>
      ) : transcription.isPending ? (
        <div className="py-6 text-center">
          <p role="status" className="font-medium">
            Transcribing your answer
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            This runs on the server. The first one takes longer while the speech model loads.
          </p>
          <Progress value={null} label="Transcribing" className="mx-auto mt-5 max-w-xs" />
        </div>
      ) : !voice || reviewing ? (
        <div>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <label htmlFor="answer" className="text-sm font-medium">
              {reviewing ? "Check the transcript and fix any mistakes" : "Type your answer"}
            </label>
            {recording && reviewing && (
              <audio controls src={recording.url} className="h-9 w-56 max-w-full" aria-label="Your recording" />
            )}
          </div>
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
                submit();
              }
            }}
          />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <p className={cn("text-xs", tooLong ? "text-destructive" : "text-muted-foreground")}>
              {tooLong
                ? `Shorten your answer by ${(trimmed.length - maxCharacters).toLocaleString()} characters.`
                : "Press Ctrl+Enter to submit"}
            </p>
            <div className="flex flex-wrap gap-2">
              {reviewing ? (
                <Button variant="ghost" disabled={busy} onClick={record}>
                  <RotateCcw /> Record again
                </Button>
              ) : (
                isRecordingSupported() && (
                  <Button variant="ghost" disabled={busy} onClick={switchMode}>
                    <Mic /> Use voice
                  </Button>
                )
              )}
              <Button loading={submitting} disabled={!trimmed || tooLong || busy} onClick={submit}>
                <Send /> Submit answer
              </Button>
            </div>
          </div>
        </div>
      ) : (
        <div className="flex flex-col items-center py-3 text-center">
          <div className="flex flex-wrap items-center justify-center gap-2">
            <Button
              size="lg"
              className="h-14 px-8"
              loading={recorder.state === "requesting"}
              disabled={submitting}
              onClick={record}
            >
              <Mic /> {recorder.state === "requesting" ? "Opening microphone" : "Record answer"}
            </Button>
            <Button size="lg" variant="ghost" disabled={submitting} onClick={switchMode}>
              <Keyboard /> Type instead
            </Button>
          </div>
          <p className="mt-3 text-xs text-muted-foreground">You can check and edit the transcript before it is sent.</p>
        </div>
      )}

      {problem && !busy && (
        <div role="alert" className="mt-4 flex flex-wrap items-center justify-center gap-3 text-sm text-destructive">
          {problem}
          {recording && !reviewing && transcription.isError && (
            <Button size="sm" variant="secondary" onClick={() => transcribe(recording.blob)}>
              <RotateCcw /> Try transcribing again
            </Button>
          )}
        </div>
      )}
    </section>
  );
}
