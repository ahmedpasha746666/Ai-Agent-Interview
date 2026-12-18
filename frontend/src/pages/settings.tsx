import { CheckCircle2, Monitor, Moon, RefreshCw, Sun, Trash2, XCircle } from "lucide-react";
import { useState, type ReactNode } from "react";
import { toast } from "sonner";

import { PageHeader } from "@/components/common/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ChoiceCards } from "@/components/ui/choice-cards";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field, Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { SliderField } from "@/components/ui/slider";
import { SwitchField } from "@/components/ui/switch";
import { MicSetup } from "@/components/voice/mic-setup";
import { useChangePassword, useRefreshSession } from "@/features/auth/queries";
import { useHealth, useSystemInfo, useVoices } from "@/features/system/queries";
import { clearActiveTimes } from "@/hooks/use-active-time";
import { errorMessage } from "@/services/http";
import { useAuthStore } from "@/store/auth-store";
import { usePreferences, type MotionPreference, type ThemePreference } from "@/store/preferences-store";
import { formatDateTime } from "@/utils/format";

const THEMES = [
  { value: "dark" as ThemePreference, label: "Dark", icon: Moon },
  { value: "light" as ThemePreference, label: "Light", icon: Sun },
  { value: "system" as ThemePreference, label: "Match device", icon: Monitor },
];
const MOTION = [
  { value: "system" as MotionPreference, label: "Match device" },
  { value: "full" as MotionPreference, label: "Full motion" },
  { value: "reduce" as MotionPreference, label: "Reduced motion" },
];

function Appearance() {
  const preferences = usePreferences();
  return (
    <Card className="space-y-6">
      <CardHeader title="Appearance" />
      <ChoiceCards
        label="Theme"
        value={preferences.theme}
        onChange={(value) => preferences.set("theme", value)}
        options={THEMES}
      />
      <Field label="Animation">
        <Select
          value={preferences.motion}
          onValueChange={(value) => preferences.set("motion", value as MotionPreference)}
          options={MOTION}
        />
      </Field>
      <SwitchField
        label="3D orb"
        description="Turn off on slower computers to use a simpler version."
        checked={preferences.enable3d}
        onChange={(value) => preferences.set("enable3d", value)}
      />
    </Card>
  );
}

function QuestionAudio() {
  const preferences = usePreferences();
  const info = useSystemInfo();
  const enabled = info.data?.text_to_speech_enabled ?? false;
  const voices = useVoices(enabled);
  const options = [
    { value: "default", label: "Server default" },
    ...(voices.data ?? []).map((voice) => ({ value: voice.voice_id, label: voice.name })),
  ];
  return (
    <Card className="space-y-6">
      <CardHeader title="Question audio" description="How questions are read aloud." />
      <SwitchField
        label="Read questions automatically"
        checked={preferences.autoPlayQuestions}
        onChange={(value) => preferences.set("autoPlayQuestions", value)}
      />
      <Field
        label="Voice"
        hint={
          info.data && !enabled
            ? "Voices are turned off on the server."
            : "These are the voices installed on the computer running the backend."
        }
        error={voices.error ? errorMessage(voices.error) : undefined}
      >
        <Select
          value={options.some((option) => option.value === preferences.ttsVoiceId) ? preferences.ttsVoiceId : "default"}
          onValueChange={(value) => preferences.set("ttsVoiceId", value)}
          options={options}
          disabled={!enabled}
        />
      </Field>
      <SliderField
        label="Speed"
        value={preferences.ttsRate}
        min={100}
        max={260}
        step={10}
        format={(value) => `${value} words/min`}
        onChange={(value) => preferences.set("ttsRate", value)}
      />
      <SliderField
        label="Volume"
        value={Math.round(preferences.playbackVolume * 100)}
        min={0}
        max={100}
        step={5}
        format={(value) => `${value}%`}
        onChange={(value) => preferences.set("playbackVolume", value / 100)}
      />
      <SwitchField
        label="Use browser voice if needed"
        description="Used when the server cannot produce audio. The orb does not react to this voice."
        checked={preferences.browserSpeechFallback}
        onChange={(value) => preferences.set("browserSpeechFallback", value)}
      />
    </Card>
  );
}

function StatusRow({ label, ok, children }: { label: string; ok?: boolean; children: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-border py-3 text-sm last:border-0">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="flex min-w-0 items-center gap-2 text-right font-medium">
        {ok === true && <CheckCircle2 className="size-4 shrink-0 text-success" aria-hidden />}
        {ok === false && <XCircle className="size-4 shrink-0 text-destructive" aria-hidden />}
        <span className="truncate">{children}</span>
      </dd>
    </div>
  );
}

function ServerStatus() {
  const health = useHealth();
  const info = useSystemInfo().data;
  return (
    <Card>
      <CardHeader
        title="Server"
        className="mb-2"
        action={
          <Button size="sm" variant="secondary" loading={health.isFetching} onClick={() => void health.refetch()}>
            <RefreshCw /> Check
          </Button>
        }
      />
      <dl>
        <StatusRow label="Backend" ok={health.isPending ? undefined : health.isSuccess}>
          {health.isPending
            ? "Checking"
            : health.isSuccess
              ? `Online, version ${health.data.version}`
              : "Cannot be reached"}
        </StatusRow>
        {health.isSuccess && (
          <>
            <StatusRow label="Database">{health.data.database}</StatusRow>
            <StatusRow label="OpenAI key" ok={health.data.llm_configured}>
              {health.data.llm_configured ? "Configured" : "Missing"}
            </StatusRow>
            <StatusRow label="Language model">{health.data.llm_model}</StatusRow>
          </>
        )}
        {info && <StatusRow label="Speech recognition">{info.speech_to_text_model}</StatusRow>}
      </dl>
    </Card>
  );
}

function PasswordForm() {
  const change = useChangePassword();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const valid = next.length >= 8 && /[A-Za-z]/.test(next) && /\d/.test(next);
  return (
    <form
      className="space-y-4 border-t border-border pt-6"
      onSubmit={(event) => {
        event.preventDefault();
        if (!current || !valid) return;
        change.mutate(
          { current, next },
          {
            onSuccess: () => {
              toast.success("Password changed");
              setCurrent("");
              setNext("");
            },
          },
        );
      }}
    >
      <h3 className="text-sm font-medium">Change password</h3>
      <Field label="Current password">
        <Input
          type="password"
          autoComplete="current-password"
          value={current}
          onChange={(event) => setCurrent(event.target.value)}
        />
      </Field>
      <Field
        label="New password"
        hint="At least 8 characters, with a letter and a number."
        error={change.error ? errorMessage(change.error) : undefined}
      >
        <Input type="password" autoComplete="new-password" value={next} onChange={(event) => setNext(event.target.value)} />
      </Field>
      <Button type="submit" variant="secondary" disabled={!current || !valid} loading={change.isPending}>
        Change password
      </Button>
    </form>
  );
}

function Session() {
  const user = useAuthStore((state) => state.user);
  const expiresAt = useAuthStore((state) => state.expiresAt);
  const signOut = useAuthStore((state) => state.signOut);
  const refresh = useRefreshSession();
  const reset = usePreferences((state) => state.reset);
  const [confirming, setConfirming] = useState(false);

  const clear = () => {
    clearActiveTimes();
    reset();
    signOut("user");
  };

  return (
    <Card className="space-y-6">
      <CardHeader title="Account and session" />
      <dl>
        <StatusRow label="Signed in as">{user?.email}</StatusRow>
        <StatusRow label="Session ends">
          {expiresAt ? formatDateTime(new Date(expiresAt * 1000).toISOString()) : "—"}
        </StatusRow>
      </dl>
      <Button
        variant="secondary"
        loading={refresh.isPending}
        onClick={() =>
          refresh.mutate(undefined, {
            onSuccess: () => toast.success("Session extended"),
            onError: (error) => toast.error("Session not extended", { description: errorMessage(error) }),
          })
        }
      >
        <RefreshCw /> Extend session
      </Button>
      <PasswordForm />
      <div className="border-t border-border pt-6">
        <h3 className="text-sm font-medium">Clear this browser</h3>
        <p className="mt-1 mb-4 text-sm text-muted-foreground">
          Signs you out and resets the settings on this page. Your interviews and reports stay on the server.
        </p>
        <Button variant="destructive" onClick={() => setConfirming(true)}>
          <Trash2 /> Clear local session
        </Button>
      </div>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title="Clear local session?"
        description="You will be signed out and your settings will return to their defaults. Nothing on the server is deleted."
        confirmLabel="Clear and sign out"
        cancelLabel="Cancel"
        destructive
        onConfirm={clear}
      />
    </Card>
  );
}

export default function SettingsPage() {
  const autoStop = usePreferences((state) => state.autoStopOnSilence);
  const setPreference = usePreferences((state) => state.set);
  return (
    <>
      <PageHeader title="Settings" description="Preferences are saved in this browser." />
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <div className="space-y-4">
          <Appearance />
          <Card className="space-y-6">
            <CardHeader title="Voice input" />
            <MicSetup />
            <SwitchField
              label="Stop recording when I stop talking"
              description="Turn off if long pauses cut your answers short."
              checked={autoStop}
              onChange={(value) => setPreference("autoStopOnSilence", value)}
            />
          </Card>
          <ServerStatus />
        </div>
        <div className="space-y-4">
          <QuestionAudio />
          <Session />
        </div>
      </div>
    </>
  );
}
