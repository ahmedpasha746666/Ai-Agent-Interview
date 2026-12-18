import { FileBarChart2, Lightbulb, Play, RefreshCw, Route, Sparkles, ThumbsUp } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router";
import { toast } from "sonner";

import { MetricRadar, QuestionScoresChart, SkillBars } from "@/components/charts/charts";
import { AiWorking } from "@/components/common/ai-working";
import { LlmNotice } from "@/components/common/llm-notice";
import { PageHeader } from "@/components/common/page-header";
import { ScoreRing } from "@/components/common/score-ring";
import { EmptyState, ErrorState } from "@/components/common/states";
import { EvaluationStatusBadge } from "@/components/common/status-badge";
import { VoiceStats } from "@/components/common/voice-stats";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageSkeleton } from "@/components/ui/skeleton";
import { AnswerReview } from "@/features/evaluations/answer-review";
import { useEvaluation, useEvaluations, useGenerateEvaluation } from "@/features/evaluations/queries";
import { useInterviewStatus, useTranscript } from "@/features/interviews/queries";
import { useGenerateReport, useReports } from "@/features/reports/queries";
import { errorMessage } from "@/services/http";
import type { EvaluationMetrics, InterviewEvaluation } from "@/types/api";
import { METRIC_LABELS } from "@/utils/format";

function averageMetrics(evaluation: InterviewEvaluation) {
  const result = {} as Record<keyof EvaluationMetrics, number | null>;
  for (const key of Object.keys(METRIC_LABELS) as (keyof EvaluationMetrics)[]) {
    const values = evaluation.answer_evaluations
      .map((answer) => answer.metrics?.[key])
      .filter((value): value is number => typeof value === "number");
    result[key] = values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;
  }
  return result;
}

function average(values: number[]) {
  return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;
}

function FollowupAnalysis({ evaluation }: { evaluation: InterviewEvaluation }) {
  const score = (kind: string) =>
    average(
      evaluation.answer_evaluations
        .filter((answer) => answer.question_kind === kind && answer.weighted_score !== null)
        .map((answer) => answer.weighted_score!),
    );
  const main = score("main");
  const followup = score("followup");
  if (main === null || followup === null) return null;
  const gap = followup - main;
  const reading =
    Math.abs(gap) < 5
      ? "Your follow-up answers held the same level as your first answers."
      : gap > 0
        ? "You scored higher on follow-ups. You knew more than your first answers showed, so try giving that detail sooner."
        : "You scored lower on follow-ups. Practice explaining the reasoning behind your first answers.";
  return (
    <Card>
      <CardHeader title="First answers and follow-ups" />
      <div className="flex flex-wrap items-center gap-8">
        <div className="text-center">
          <ScoreRing score={main} size={96} label="Average main answer score" />
          <p className="mt-2 text-xs text-muted-foreground">Main answers</p>
        </div>
        <div className="text-center">
          <ScoreRing score={followup} size={96} label="Average follow-up score" />
          <p className="mt-2 text-xs text-muted-foreground">Follow-ups</p>
        </div>
        <p className="max-w-sm flex-1 basis-56 text-sm leading-relaxed text-muted-foreground">
          {reading} Main answers count for {Math.round(evaluation.main_weight * 100)}% of each question's score when
          there are follow-ups.
        </p>
      </div>
    </Card>
  );
}

function InsightList({ title, icon: Icon, items, empty }: { title: string; icon: typeof ThumbsUp; items: string[]; empty: string }) {
  return (
    <Card>
      <CardHeader
        title={
          <span className="flex items-center gap-2">
            <Icon className="size-4 text-primary" aria-hidden /> {title}
          </span>
        }
      />
      {items.length ? (
        <ul className="space-y-3 text-sm leading-relaxed text-muted-foreground">
          {items.map((item, index) => (
            <li key={index} className="border-l-2 border-primary/40 pl-3">
              {item}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted-foreground">{empty}</p>
      )}
    </Card>
  );
}

function EvaluationView({ evaluation, onRegenerate }: { evaluation: InterviewEvaluation; onRegenerate: () => void }) {
  const navigate = useNavigate();
  const reports = useReports({ executionId: evaluation.execution_id });
  const generate = useGenerateReport();
  const transcript = useTranscript(evaluation.execution_id);
  const report = reports.data?.find((item) => item.evaluation_id === evaluation.evaluation_id);
  const answers = new Map(transcript.data?.answers.map((entry) => [entry.answer_id, entry.answer]));
  const metrics = averageMetrics(evaluation);
  const missing = [...new Set(evaluation.answer_evaluations.flatMap((answer) => answer.missing_concepts))];
  const scored = evaluation.evaluated_answers > 0;

  if (generate.isPending)
    return (
      <AiWorking
        title="Writing your report"
        description="Turning your evaluation into personal feedback and a learning roadmap. Keep this page open."
      />
    );

  return (
    <div className="space-y-4">
      <Card className="gradient-border grid items-center gap-8 md:grid-cols-[auto_1fr]">
        <ScoreRing score={evaluation.overall_score} className="mx-auto" />
        <div>
          <EvaluationStatusBadge status={evaluation.status} />
          <dl className="mt-5 flex flex-wrap gap-x-10 gap-y-4">
            {[
              ["Questions scored", `${evaluation.scored_main_questions} of ${evaluation.total_main_questions}`],
              ["Coverage", `${Math.round(evaluation.evaluation_coverage)}%`],
              ["Answers evaluated", evaluation.evaluated_answers],
              ["Skipped", evaluation.skipped_answers],
            ].map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-muted-foreground">{label}</dt>
                <dd className="mt-1 text-lg font-semibold">{value}</dd>
              </div>
            ))}
          </dl>
          {evaluation.status === "partial" && (
            <p className="mt-4 text-sm text-muted-foreground">
              Skipped questions are left out of the score, so it covers only part of the interview.
            </p>
          )}
          <p className="mt-4 text-xs text-muted-foreground">
            This is a coaching estimate produced by AI. It is not a hiring recommendation.
          </p>
          <div className="mt-6 flex flex-wrap gap-2">
            {report ? (
              <>
                <Button asChild>
                  <Link to={`/app/interviews/${evaluation.execution_id}/roadmap`}>
                    <Route /> Learning roadmap
                  </Link>
                </Button>
                <Button asChild variant="secondary">
                  <Link to={`/app/reports/${report.report_id}`}>
                    <FileBarChart2 /> Open report
                  </Link>
                </Button>
              </>
            ) : (
              <Button
                loading={reports.isPending}
                onClick={() =>
                  generate.mutate(
                    { evaluationId: evaluation.evaluation_id },
                    {
                      onSuccess: (result) => {
                        toast.success("Report ready");
                        void navigate(`/app/reports/${result.report_id}`);
                      },
                      onError: (error) => toast.error("Report failed", { description: errorMessage(error) }),
                    },
                  )
                }
              >
                <FileBarChart2 /> Create report and roadmap
              </Button>
            )}
            {evaluation.failed_answers > 0 && (
              <Button variant="secondary" onClick={onRegenerate}>
                <RefreshCw /> Retry {evaluation.failed_answers} unscored
              </Button>
            )}
          </div>
        </div>
      </Card>

      {scored && (
        <div className="grid gap-4 lg:grid-cols-5">
          <MetricRadar metrics={metrics} description="Average across evaluated answers" className="lg:col-span-2" />
          <QuestionScoresChart groups={evaluation.question_groups} className="lg:col-span-3" />
        </div>
      )}
      <FollowupAnalysis evaluation={evaluation} />
      <div className="grid gap-4 lg:grid-cols-2">
        <InsightList
          title="Strengths"
          icon={ThumbsUp}
          items={evaluation.strengths}
          empty="No strengths were identified from the evaluated answers."
        />
        <InsightList
          title="Areas to improve"
          icon={Lightbulb}
          items={evaluation.improvement_areas}
          empty="No improvement areas were identified."
        />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        {evaluation.skill_evaluations.length > 0 && (
          <SkillBars
            title="Score by topic"
            className={missing.length ? undefined : "lg:col-span-2"}
            data={evaluation.skill_evaluations.map((item) => ({
              skill: item.skill,
              score: item.average_score,
              samples: item.scored_questions,
            }))}
          />
        )}
        {missing.length > 0 && (
          <InsightList title="Concepts you did not mention" icon={Sparkles} items={missing} empty="" />
        )}
      </div>
      {evaluation.voice_statistics && <VoiceStats stats={evaluation.voice_statistics} />}
      <section aria-labelledby="answers">
        <h2 id="answers" className="mt-8 mb-4 text-xl font-semibold">
          Answer by answer
        </h2>
        <AnswerReview
          items={evaluation.answer_evaluations.map((item) => ({
            id: item.evaluation_id,
            sequence: item.sequence,
            kind: item.question_kind,
            followupNumber: item.followup_number,
            topic: item.topic,
            question: item.question,
            answer: answers.get(item.answer_id) ?? null,
            status: item.status,
            score: item.weighted_score,
            metrics: item.metrics,
            feedback: item.feedback,
            strengths: item.strengths,
            missing: item.missing_concepts,
            incorrect: item.incorrect_concepts,
            suggestions: item.improvement_suggestions,
          }))}
        />
      </section>
    </div>
  );
}

export default function ResultsPage() {
  const { executionId } = useParams();
  const status = useInterviewStatus(executionId);
  const list = useEvaluations({ executionId });
  const latest = list.data?.[0];
  const evaluation = useEvaluation(latest?.evaluation_id);
  const generate = useGenerateEvaluation();
  const run = () => {
    if (executionId && !generate.isPending) generate.mutate(executionId);
  };

  const error = status.error ?? list.error ?? evaluation.error;
  const loading = status.isPending || list.isPending || (Boolean(latest) && evaluation.isPending);

  let content;
  if (generate.isPending)
    content = (
      <AiWorking
        title="Evaluating your answers"
        description="Each answer is scored on five measures against reference material. This can take a few minutes. Keep this page open."
      />
    );
  else if (error)
    content = (
      <ErrorState
        error={error}
        onRetry={() => {
          void status.refetch();
          void list.refetch();
          if (latest) void evaluation.refetch();
        }}
      />
    );
  else if (loading) content = <PageSkeleton cards={0} />;
  else if (evaluation.data) content = <EvaluationView evaluation={evaluation.data} onRegenerate={run} />;
  else if (status.data && ["in_progress", "created"].includes(status.data.status))
    content = (
      <Card>
        <EmptyState
          icon={Play}
          title="This interview is not finished"
          description="Finish or end the interview first, then evaluate your answers."
          action={
            <Button asChild>
              <Link to={`/app/interviews/${executionId}/live`}>Continue interview</Link>
            </Button>
          }
        />
      </Card>
    );
  else
    content = (
      <>
        <LlmNotice />
        <Card>
          <EmptyState
            icon={Sparkles}
            title="Ready to evaluate"
            description="Get a score and written feedback for each answer. Your answers are sent to OpenAI for this step."
            action={
              <Button size="lg" onClick={run}>
                <Sparkles /> Evaluate my answers
              </Button>
            }
          />
          {generate.error && (
            <p role="alert" className="pb-6 text-center text-sm text-destructive">
              {errorMessage(generate.error)}
            </p>
          )}
        </Card>
      </>
    );

  return (
    <>
      <PageHeader
        title="Interview results"
        description={[status.data?.job_title, status.data?.candidate_name].filter(Boolean).join(" · ")}
        back={{ to: "/app/interviews", label: "Interviews" }}
      />
      {content}
    </>
  );
}
