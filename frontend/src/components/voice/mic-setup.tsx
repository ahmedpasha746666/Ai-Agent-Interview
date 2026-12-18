import { CheckCircle2, Mic, MicOff, Square } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { AudioVisualizer } from "@/components/voice/audio-visualizer";
import { useSystemInfo } from "@/features/system/queries";
import { useMicrophones } from "@/hooks/use-media-devices";
import { useMicMonitor } from "@/hooks/use-mic-monitor";
import { usePreferences } from "@/store/preferences-store";

/** Microphone picker and live test, shared by interview setup and Settings. */
export function MicSetup() {
  const deviceId = usePreferences((state) => state.micDeviceId);
  const setPreference = usePreferences((state) => state.set);
  const { devices, permission, refresh } = useMicrophones();
  const monitor = useMicMonitor(deviceId);
  const threshold = useSystemInfo().data?.voice.vad_threshold;

  const options = [
    { value: "default", label: "System default microphone" },
    ...devices
      .filter((device) => device.deviceId !== "default")
      .map((device) => ({ value: device.deviceId, label: device.label })),
  ];
  const selected = options.some((option) => option.value === deviceId) ? deviceId : "default";
  const testing = monitor.state === "active";
  const problem =
    monitor.error ??
    (permission === "denied" ? "Microphone access is blocked in your browser's site settings." : null);

  if (permission === "unsupported") {
    return (
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <MicOff className="size-4" aria-hidden /> This browser cannot record audio. Text interviews still work.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <Field label="Microphone">
        <Select value={selected} onValueChange={(value) => setPreference("micDeviceId", value)} options={options} />
      </Field>
      <div className="rounded-xl border border-border bg-surface p-4">
        <AudioVisualizer variant="bars" className="h-14" />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <p role="status" className="flex items-center gap-2 text-xs text-muted-foreground">
            {testing && monitor.heard ? (
              <>
                <CheckCircle2 className="size-4 text-success" aria-hidden /> Your microphone is picking up sound.
              </>
            ) : testing ? (
              "Say something to check your level."
            ) : (
              "The test stays in your browser. Nothing is recorded."
            )}
          </p>
          <Button
            size="sm"
            variant="secondary"
            loading={monitor.state === "starting"}
            onClick={() => {
              if (testing) monitor.stop();
              else void monitor.start(threshold).then(refresh);
            }}
          >
            {testing ? <Square /> : <Mic />} {testing ? "Stop test" : "Test microphone"}
          </Button>
        </div>
      </div>
      {problem && (
        <p role="alert" className="text-sm text-destructive">
          {problem}
        </p>
      )}
    </div>
  );
}
