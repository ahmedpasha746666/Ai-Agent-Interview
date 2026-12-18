import { useCallback, useEffect, useState } from "react";

export type MicPermission = "unknown" | "granted" | "denied" | "prompt" | "unsupported";

export interface MicDevice {
  deviceId: string;
  label: string;
}

export function isRecordingSupported() {
  return typeof window !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia) && "MediaRecorder" in window;
}

/** Lists microphones and tracks permission; refreshes on device changes. */
export function useMicrophones() {
  const [devices, setDevices] = useState<MicDevice[]>([]);
  const [permission, setPermission] = useState<MicPermission>(isRecordingSupported() ? "unknown" : "unsupported");

  const refresh = useCallback(async () => {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    const all = await navigator.mediaDevices.enumerateDevices();
    const inputs = all.filter((device) => device.kind === "audioinput");
    // Labels are empty until permission is granted.
    if (inputs.some((device) => device.label)) setPermission("granted");
    setDevices(
      inputs.map((device, index) => ({
        deviceId: device.deviceId || "default",
        label: device.label || (device.deviceId === "default" ? "System default microphone" : `Microphone ${index + 1}`),
      })),
    );
  }, []);

  /** Prompts for microphone access, then lists labelled devices. */
  const requestAccess = useCallback(async () => {
    if (!isRecordingSupported()) {
      setPermission("unsupported");
      return false;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      setPermission("granted");
      await refresh();
      return true;
    } catch {
      setPermission("denied");
      return false;
    }
  }, [refresh]);

  useEffect(() => {
    if (!isRecordingSupported()) return;
    void refresh();
    let status: PermissionStatus | null = null;
    const onPermission = () => {
      if (status) setPermission(status.state as MicPermission);
      void refresh();
    };
    navigator.permissions
      ?.query({ name: "microphone" as PermissionName })
      .then((result) => {
        status = result;
        setPermission(result.state as MicPermission);
        result.addEventListener("change", onPermission);
      })
      .catch(() => undefined);
    navigator.mediaDevices.addEventListener("devicechange", refresh);
    return () => {
      navigator.mediaDevices.removeEventListener("devicechange", refresh);
      status?.removeEventListener("change", onPermission);
    };
  }, [refresh]);

  return { devices, permission, refresh, requestAccess };
}
