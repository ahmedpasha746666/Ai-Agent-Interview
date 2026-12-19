import { usePreferences } from "@/store/preferences-store";

interface Recognition {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: (event: { results: ArrayLike<{ 0: { transcript: string } }> }) => void;
  onerror: () => void;
  onend: () => void;
  start(): void;
  abort(): void;
}

type Constructor = new () => Recognition;
const locales: Record<string, string> = {
  English: "en-US", Arabic: "ar-SA", French: "fr-FR", German: "de-DE",
  Hindi: "hi-IN", Portuguese: "pt-BR", Spanish: "es-ES", Urdu: "ur-PK",
};

export function startTranscript(language: string, display: (text: string) => void) {
  if (usePreferences.getState().liveTranscript !== true) return null;
  const browser = window as Window & { SpeechRecognition?: Constructor; webkitSpeechRecognition?: Constructor };
  const Engine = browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
  if (!Engine || !locales[language]) return null;

  try {
    const engine = new Engine();
    engine.lang = locales[language];
    engine.continuous = true;
    engine.interimResults = true;
    let closed = false;
    const close = () => {
      if (closed) return;
      closed = true;
      display("");
    };
    engine.onresult = ({ results }) => {
      if (closed) return;
      const parts = Array.from(results);
      const text = parts.map((part) => part[0].transcript.trim()).join(" ").trim();
      display(text);
    };
    engine.onerror = close;
    engine.onend = close;
    engine.start();
    return {
      cancel() {
        if (closed) return;
        close();
        engine.abort();
      },
    };
  } catch {
    return null;
  }
}
