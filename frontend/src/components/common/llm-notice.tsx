import { KeyRound } from "lucide-react";

import { useHealth } from "@/features/system/queries";

/** Warns before an AI step when the backend has no OpenAI key. */
export function LlmNotice() {
  const { data } = useHealth();
  if (!data || data.llm_configured) return null;
  return (
    <div role="status" className="mb-6 flex gap-3 rounded-xl border border-warning/40 bg-warning/10 p-4 text-sm">
      <KeyRound className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden />
      <p>
        The backend has no OpenAI API key, so this step will fail. Add <code className="font-mono">OPENAI_API_KEY</code>{" "}
        to the project's <code className="font-mono">.env</code> file and restart the backend.
      </p>
    </div>
  );
}
