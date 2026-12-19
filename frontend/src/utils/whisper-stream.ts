import { http } from "@/services/http";
import { voicePhrases } from "@/utils/voice-phrases";

// Keep one request in flight per answer. Short pauses are preferred cut points.
export function streamWhisper(
  source: MediaStreamAudioSourceNode, executionId: string, questionId: string,
  threshold: number, display: (text: string) => void,
) {
  const context = source.context;
  const rate = context.sampleRate;
  const node = context.createScriptProcessor(2048, 1, 1);
  const controller = new AbortController();
  let detached = false;

  const phrases = voicePhrases(rate, threshold, async (samples) => {
    const form = new FormData();
    form.append("execution_id", executionId);
    form.append("question_id", questionId);
    form.append("rate", String(rate));
    form.append("audio", new Blob([samples.buffer]), "segment.pcm");
    const { data } = await http.post<{ transcript: string }>("/api/interviews/voice-segment", form, {
      signal: controller.signal, timeout: 15000,
    });
    return data.transcript;
  }, display);

  node.onaudioprocess = ({ inputBuffer }) => {
    if (!detached) phrases.push(inputBuffer.getChannelData(0).slice());
  };
  source.connect(node);
  node.connect(context.destination);
  function detach() {
    if (detached) return;
    detached = true;
    node.onaudioprocess = null;
    node.disconnect();
    source.disconnect(node);
  }
  return {
    cancel() { phrases.cancel(); controller.abort(); detach(); },
    async finish(seconds: number) {
      detach();
      const text = await phrases.finish(seconds);
      if (!text) controller.abort();
      return text;
    },
  };
}
