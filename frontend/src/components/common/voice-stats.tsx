import { Card, CardHeader } from "@/components/ui/card";
import type { VoiceStatistics } from "@/types/api";
import { formatDuration } from "@/utils/format";

export function VoiceStats({ stats }: { stats: VoiceStatistics }) {
  if (!stats.voice_answers) return null;
  const items = [
    ["Voice answers", String(stats.voice_answers)],
    ["Typed answers", String(stats.text_answers)],
    ["Recorded audio", formatDuration(stats.total_audio_seconds)],
    ["Average transcription time", `${stats.average_stt_seconds.toFixed(1)} s`],
  ];
  return (
    <Card>
      <CardHeader title="Voice statistics" description="How you answered is recorded here. It does not affect your score." />
      <dl className="flex flex-wrap gap-x-12 gap-y-5">
        {items.map(([label, value]) => (
          <div key={label}>
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="mt-1 text-xl font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}
