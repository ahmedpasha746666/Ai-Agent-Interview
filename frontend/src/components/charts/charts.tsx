import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { axisProps, ChartCard, gridProps, TooltipBox } from "@/components/charts/chart-kit";
import { useReducedMotion } from "@/hooks/use-reduced-motion";
import type { EvaluationMetrics, QuestionGroupEvaluation, ScorePoint } from "@/types/api";
import { formatDate, formatScore, METRIC_LABELS } from "@/utils/format";

const shortDate = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" });
const TICKS = [0, 25, 50, 75, 100];

/** The payload recharts passes to a custom tooltip, narrowed to one datum. */
function datum<T>(payload: unknown): T | null {
  return (payload as { payload: T }[] | undefined)?.[0]?.payload ?? null;
}

export function ScoreTrendChart({ data, className }: { data: ScorePoint[]; className?: string }) {
  const reduced = useReducedMotion();
  const points = data.map((point, index) => ({ ...point, index }));
  return (
    <ChartCard
      title="Score trend"
      description="Overall score of each evaluated interview"
      className={className}
      table={{
        columns: ["Date", "Role", "Score"],
        rows: data.map((point) => [formatDate(point.date), point.job_title ?? "—", formatScore(point.score, 1)]),
      }}
    >
      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={points} margin={{ top: 16, right: 16, left: -18, bottom: 0 }}>
          <CartesianGrid {...gridProps} vertical={false} />
          <XAxis
            dataKey="index"
            {...axisProps}
            minTickGap={28}
            tickFormatter={(index: number) => {
              const point = data[index];
              return point ? shortDate.format(new Date(point.date)) : "";
            }}
          />
          <YAxis domain={[0, 100]} ticks={TICKS} {...axisProps} axisLine={false} />
          <Tooltip
            cursor={{ stroke: "var(--muted-foreground)", strokeWidth: 1 }}
            content={({ active, payload }) => {
              const point = datum<ScorePoint>(payload);
              if (!active || !point) return null;
              return (
                <TooltipBox
                  title={point.job_title ?? "Interview"}
                  rows={[
                    { label: "Score", value: formatScore(point.score, 1) },
                    { label: "Date", value: formatDate(point.date) },
                  ]}
                />
              );
            }}
          />
          <Area
            type="linear"
            dataKey="score"
            stroke="var(--chart-1)"
            strokeWidth={2}
            fill="var(--chart-1)"
            fillOpacity={0.1}
            dot={{ r: 4, fill: "var(--chart-1)", fillOpacity: 1, stroke: "var(--surface-strong)", strokeWidth: 2 }}
            activeDot={{ r: 6, stroke: "var(--surface-strong)", strokeWidth: 2 }}
            isAnimationActive={!reduced}
          />
        </AreaChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export interface SkillDatum {
  skill: string;
  score: number | null;
  samples: number;
}

/** Ranked horizontal bars, with the value at each bar's end. */
export function SkillBars({
  data,
  title = "Skill performance",
  description,
  className,
}: {
  data: SkillDatum[];
  title?: string;
  description?: string;
  className?: string;
}) {
  const ranked = [...data].sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
  return (
    <ChartCard
      title={title}
      description={description}
      className={className}
      table={{
        columns: ["Skill", "Average score", "Scored questions"],
        rows: ranked.map((item) => [item.skill, formatScore(item.score, 1), item.samples]),
      }}
    >
      <ul className="space-y-4">
        {ranked.map((item) => (
          <li
            key={item.skill}
            title={`${item.skill}: ${formatScore(item.score, 1)} from ${item.samples} scored question${item.samples === 1 ? "" : "s"}`}
          >
            <div className="mb-1.5 flex items-baseline justify-between gap-3 text-sm">
              <span className="truncate">{item.skill}</span>
              <span className="font-medium tabular-nums">{formatScore(item.score)}</span>
            </div>
            <div className="h-2 rounded-r-sm bg-muted">
              <div
                className="h-full rounded-r-sm bg-chart-1 transition-[width] duration-700"
                style={{ width: `${item.score ?? 0}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </ChartCard>
  );
}

const METRIC_KEYS = Object.keys(METRIC_LABELS) as (keyof EvaluationMetrics)[];
const SHORT_METRICS: Record<keyof EvaluationMetrics, string> = {
  technical_correctness: "Technical",
  relevance: "Relevance",
  completeness: "Completeness",
  clarity: "Clarity",
  practical_understanding: "Practical",
};

export function MetricRadar({
  metrics,
  title = "Evaluation metrics",
  description,
  className,
}: {
  metrics: Record<keyof EvaluationMetrics, number | null>;
  title?: string;
  description?: string;
  className?: string;
}) {
  const reduced = useReducedMotion();
  const data = METRIC_KEYS.filter((key) => metrics[key] !== null).map((key) => ({
    name: SHORT_METRICS[key],
    full: METRIC_LABELS[key]!,
    value: metrics[key]!,
  }));
  return (
    <ChartCard
      title={title}
      description={description}
      className={className}
      table={{
        columns: ["Metric", "Average"],
        rows: METRIC_KEYS.map((key) => [METRIC_LABELS[key]!, formatScore(metrics[key], 1)]),
      }}
    >
      <ResponsiveContainer width="100%" height={280}>
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="var(--border)" />
          <PolarAngleAxis dataKey="name" tick={{ fill: "var(--muted-foreground)", fontSize: 12 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          <Tooltip
            content={({ active, payload }) => {
              const item = datum<(typeof data)[number]>(payload);
              if (!active || !item) return null;
              return <TooltipBox title={item.full} rows={[{ label: "Average", value: formatScore(item.value, 1) }]} />;
            }}
          />
          <Radar
            dataKey="value"
            stroke="var(--chart-1)"
            strokeWidth={2}
            fill="var(--chart-1)"
            fillOpacity={0.14}
            dot={{ r: 4, fill: "var(--chart-1)", fillOpacity: 1 }}
            isAnimationActive={!reduced}
          />
        </RadarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** Main answer versus follow-up average for each question. */
export function QuestionScoresChart({ groups, className }: { groups: QuestionGroupEvaluation[]; className?: string }) {
  const reduced = useReducedMotion();
  const data = groups.map((group) => ({ ...group, name: `Q${group.sequence}` }));
  const hasFollowups = groups.some((group) => group.followup_average !== null);
  return (
    <ChartCard
      title="Question by question"
      description={hasFollowups ? "Main answers compared with their follow-ups" : "Score for each main question"}
      className={className}
      legend={
        hasFollowups
          ? [
              { label: "Main answer", color: "var(--chart-1)" },
              { label: "Follow-up average", color: "var(--chart-2)" },
            ]
          : undefined
      }
      table={{
        columns: ["Question", "Topic", "Main", "Follow-ups", "Combined"],
        rows: groups.map((group) => [
          `Q${group.sequence}`,
          group.topic,
          formatScore(group.main_score, 1),
          formatScore(group.followup_average, 1),
          formatScore(group.group_score, 1),
        ]),
      }}
    >
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 16, right: 8, left: -18, bottom: 0 }} barGap={2}>
          <CartesianGrid {...gridProps} vertical={false} />
          <XAxis dataKey="name" {...axisProps} />
          <YAxis domain={[0, 100]} ticks={TICKS} {...axisProps} axisLine={false} />
          <Tooltip
            cursor={{ fill: "var(--muted)", opacity: 0.5 }}
            content={({ active, payload }) => {
              const group = datum<(typeof data)[number]>(payload);
              if (!active || !group) return null;
              return (
                <TooltipBox
                  title={`${group.name}: ${group.topic}`}
                  rows={[
                    { label: "Main answer", value: formatScore(group.main_score, 1), color: "var(--chart-1)" },
                    { label: "Follow-ups", value: formatScore(group.followup_average, 1), color: "var(--chart-2)" },
                    { label: "Combined", value: formatScore(group.group_score, 1) },
                  ]}
                />
              );
            }}
          />
          <Bar dataKey="main_score" fill="var(--chart-1)" maxBarSize={20} radius={[4, 4, 0, 0]} isAnimationActive={!reduced} />
          {hasFollowups && (
            <Bar
              dataKey="followup_average"
              fill="var(--chart-2)"
              maxBarSize={20}
              radius={[4, 4, 0, 0]}
              isAnimationActive={!reduced}
            />
          )}
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

export function ActivityChart({ data, className }: { data: { date: string; interviews: number }[]; className?: string }) {
  const reduced = useReducedMotion();
  // Dates are calendar days: parse as local time, not UTC midnight.
  const label = (value: string) => shortDate.format(new Date(`${value}T00:00:00`));
  const peak = Math.max(...data.map((item) => item.interviews), 0);
  return (
    <ChartCard
      title="Practice activity"
      description="Interviews started in the last 14 days"
      className={className}
      table={{ columns: ["Date", "Interviews"], rows: data.map((item) => [label(item.date), item.interviews]) }}
    >
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 18, right: 8, left: -28, bottom: 0 }}>
          <CartesianGrid {...gridProps} vertical={false} />
          <XAxis dataKey="date" {...axisProps} tickFormatter={label} minTickGap={24} />
          <YAxis allowDecimals={false} domain={[0, Math.max(peak, 4)]} {...axisProps} axisLine={false} />
          <Tooltip
            cursor={{ fill: "var(--muted)", opacity: 0.5 }}
            content={({ active, payload }) => {
              const item = datum<(typeof data)[number]>(payload);
              if (!active || !item) return null;
              return <TooltipBox title={label(item.date)} rows={[{ label: "Interviews", value: String(item.interviews) }]} />;
            }}
          />
          <Bar dataKey="interviews" fill="var(--chart-1)" maxBarSize={20} radius={[4, 4, 0, 0]} isAnimationActive={!reduced}>
            <LabelList
              dataKey="interviews"
              position="top"
              fill="var(--foreground)"
              fontSize={12}
              formatter={(value) => (Number(value) === peak && peak > 0 ? String(value) : "")}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}
