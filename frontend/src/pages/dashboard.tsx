import { ArrowRight, CheckCircle2, FileBarChart2, Gauge, Mic, Play, Trophy, type LucideIcon } from "lucide-react";
import { Link } from "react-router";

import { ActivityChart, MetricRadar, ScoreTrendChart, SkillBars } from "@/components/charts/charts";
import { AnimatedCounter } from "@/components/common/animated-counter";
import { PageHeader } from "@/components/common/page-header";
import { EmptyState, ErrorState } from "@/components/common/states";
import { InterviewRow } from "@/components/interview/interview-row";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { PageSkeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/features/system/queries";
import { useAuthStore } from "@/store/auth-store";
import type { InterviewHistoryItem } from "@/types/api";
import { formatDate, formatRelative, formatScore } from "@/utils/format";

function Stat({
  icon: Icon,
  label,
  value,
  note,
}: {
  icon: LucideIcon;
  label: string;
  value: number | null;
  note: string;
}) {
  return (
    <Card className="transition-transform duration-300 hover:-translate-y-0.5">
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        {label} <Icon className="size-4" aria-hidden />
      </div>
      <p className="mt-3 text-3xl font-semibold">{value === null ? "—" : <AnimatedCounter value={value} />}</p>
      <p className="mt-1 truncate text-xs text-muted-foreground">{note}</p>
    </Card>
  );
}

function ResumeBanner({ item }: { item: InterviewHistoryItem }) {
  return (
    <section className="glass gradient-border mb-6 flex flex-wrap items-center gap-x-8 gap-y-4 rounded-2xl p-6">
      <div className="min-w-0 flex-1 basis-64">
        <h2 className="text-lg font-semibold">Continue: {item.job_title ?? "your interview"}</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          {item.answered} of {item.total_questions ?? "—"} questions answered, last active {formatRelative(item.updated_at)}
        </p>
        <Progress value={item.progress} label="Interview progress" className="mt-4 max-w-md" />
      </div>
      <Button asChild size="lg">
        <Link to={`/app/interviews/${item.execution_id}/live`}>
          <Play /> Resume
        </Link>
      </Button>
    </section>
  );
}

export default function DashboardPage() {
  const name = useAuthStore((state) => state.user?.name.split(" ")[0]);
  const { data, error, isPending, refetch } = useDashboard();

  const header = (
    <PageHeader
      title={name ? `Hello, ${name}` : "Dashboard"}
      description="Your interview practice at a glance."
      actions={
        <Button asChild className="lg:mr-4">
          <Link to="/app/interviews/new">
            <Play /> New interview
          </Link>
        </Button>
      }
    />
  );

  if (isPending)
    return (
      <>
        {header}
        <PageSkeleton />
      </>
    );
  if (error)
    return (
      <>
        {header}
        <ErrorState error={error} onRetry={() => void refetch()} />
      </>
    );

  const { totals } = data;
  if (totals.interviews === 0) {
    const ready = totals.candidates > 0;
    return (
      <>
        {header}
        <Card>
          <EmptyState
            icon={Mic}
            title="No interviews yet"
            description={
              ready
                ? "A candidate profile is ready. Choose your settings and start the first interview."
                : "Add a resume and a job description. The agent uses both to write your questions."
            }
            action={
              <Button asChild size="lg">
                <Link to={ready ? "/app/interviews/new" : "/app/candidates/new"}>
                  {ready ? "Set up an interview" : "Add a resume"} <ArrowRight />
                </Link>
              </Button>
            }
          />
        </Card>
      </>
    );
  }

  const hasMetrics = Object.values(data.metric_averages).some((value) => value !== null);
  const best = data.best_performance;
  return (
    <>
      {header}
      {data.resumable_interviews[0] && <ResumeBanner item={data.resumable_interviews[0]} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat
          icon={Mic}
          label="Interviews"
          value={totals.interviews}
          note={`${totals.in_progress} in progress, ${totals.cancelled} cancelled`}
        />
        <Stat icon={CheckCircle2} label="Completed" value={totals.completed} note={`${totals.evaluated} evaluated`} />
        <Stat
          icon={Gauge}
          label="Average score"
          value={data.average_score}
          note={data.average_score === null ? "Appears after your first evaluation" : "Across evaluated interviews"}
        />
        <Stat
          icon={Trophy}
          label="Best score"
          value={best?.score ?? null}
          note={best ? `${best.job_title ?? "Interview"}, ${formatDate(best.date)}` : "Appears after your first evaluation"}
        />
      </div>

      {data.score_trend.length > 0 && (
        <div className="mt-4 grid gap-4 lg:grid-cols-5">
          <ScoreTrendChart data={data.score_trend} className={hasMetrics ? "lg:col-span-3" : "lg:col-span-5"} />
          {hasMetrics && (
            <MetricRadar
              className="lg:col-span-2"
              metrics={data.metric_averages}
              title="Average by measure"
              description="Out of 100, across all evaluated answers"
            />
          )}
        </div>
      )}

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        {data.skill_performance.length > 0 && (
          <SkillBars
            description="Average score by topic"
            data={data.skill_performance.map((item) => ({
              skill: item.skill,
              score: item.average_score,
              samples: item.samples,
            }))}
          />
        )}
        <ActivityChart data={data.activity} className={data.skill_performance.length ? undefined : "lg:col-span-2"} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-5">
        <Card className={data.recent_reports.length ? "lg:col-span-3" : "lg:col-span-5"}>
          <CardHeader
            title="Recent interviews"
            className="mb-1"
            action={
              <Link to="/app/interviews" className="text-sm text-muted-foreground hover:text-foreground">
                View all
              </Link>
            }
          />
          <ul className="divide-y divide-border">
            {data.recent_interviews.map((item) => (
              <InterviewRow key={item.execution_id} item={item} compact />
            ))}
          </ul>
        </Card>
        {data.recent_reports.length > 0 && (
          <Card className="lg:col-span-2">
            <CardHeader title="Recent reports" className="mb-1" />
            <ul className="divide-y divide-border">
              {data.recent_reports.map((report) => (
                <li key={report.report_id}>
                  <Link to={`/app/reports/${report.report_id}`} className="group flex items-center gap-3 py-4">
                    <FileBarChart2 className="size-5 shrink-0 text-primary" aria-hidden />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium group-hover:underline">{report.job_title}</span>
                      <span className="text-xs text-muted-foreground">{formatDate(report.created_at)}</span>
                    </span>
                    <span className="text-sm font-medium tabular-nums">{formatScore(report.overall_score)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </div>
    </>
  );
}
