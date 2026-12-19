import { Download, FileText, Lightbulb, Play, RefreshCw, Sparkles, ThumbsUp } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router";
import { toast } from "sonner";

import { AiWorking } from "@/components/common/ai-working";
import { LlmNotice } from "@/components/common/llm-notice";
import { PageHeader } from "@/components/common/page-header";
import { ScoreRing } from "@/components/common/score-ring";
import { EmptyState, ErrorState } from "@/components/common/states";
import { EvaluationStatusBadge } from "@/components/common/status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageSkeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AnswerReview } from "@/features/evaluations/answer-review";
import { useEvaluation, useEvaluations, useGenerateEvaluation } from "@/features/evaluations/queries";
import { useInterviewStatus, useTranscript } from "@/features/interviews/queries";
import { useDownloadReport, useGenerateReport, useReports } from "@/features/reports/queries";
import { ApiError, errorMessage } from "@/services/http";
import type { InterviewEvaluation, InterviewTranscript } from "@/types/api";
import { METRIC_LABELS } from "@/utils/format";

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

/** Downloads the PDF report, writing it first if it does not exist yet. */
function DownloadReport({ executionId, evaluationId }: { executionId: string; evaluationId: string }) {
  const reports = useReports({ executionId });
  const generate = useGenerateReport();
  const download = useDownloadReport();
  const existing = reports.data?.find((item) => item.evaluation_id === evaluationId) ?? reports.data?.[0];
  const busy = generate.isPending || download.isPending;

  const save = (reportId: string) =>
    download.mutate(
      { reportId, format: "pdf" },
      { onError: (error) => toast.error("Download failed", { description: errorMessage(error) }) },
    );
  const run = () => {
    if (busy) return;
    if (existing) {
      save(existing.report_id);
      return;
    }
    generate.mutate(
      { evaluationId },
      {
        onSuccess: (result) => save(result.report_id),
        onError: (error) => toast.error("The report could not be written", { description: errorMessage(error) }),
      },
    );
  };
  return (
    <Button variant="secondary" loading={busy} disabled={reports.isPending} onClick={run}>
      <Download /> {generate.isPending ? "Writing the report" : "Download PDF report"}
    </Button>
  );
}

function Transcript({ transcript }: { transcript: InterviewTranscript }) {
  if (!transcript.answers.length)
    return <p className="text-sm text-muted-foreground">No answers were recorded in this interview.</p>;
  return (
    <ol className="space-y-6">
      {transcript.answers.map((entry) => {
        const followup = entry.question_kind === "followup";
        return (
          <li key={entry.answer_id} className={followup ? "ml-4 sm:ml-10" : undefined}>
            <Badge tone={followup ? "violet" : "primary"}>
              {followup ? `Q${entry.sequence} follow-up ${entry.followup_number}` : `Question ${entry.sequence}`}
            </Badge>
            <p className="mt-2 font-medium leading-relaxed">{entry.question}</p>
            <p className="mt-2 rounded-xl bg-muted p-4 text-sm leading-relaxed whitespace-pre-wrap">
              {entry.status === "skipped" ? <span className="text-muted-foreground">Skipped</span> : entry.answer}
            </p>
          </li>
        );
      })}
    </ol>
  );
}

function Results({
  evaluation,
  transcript,
  onRetry,
}: {
  evaluation: InterviewEvaluation;
  transcript: InterviewTranscript | undefined;
  onRetry: () => void;
}) {
  const answers = new Map(transcript?.answers.map((entry) => [entry.answer_id, entry.answer]));
  const missing = [...new Set(evaluation.answer_evaluations.flatMap((answer) => answer.missing_concepts))];
  const metricAverages = Object.entries(METRIC_LABELS).map(([key, label]) => {
    const values = evaluation.answer_evaluations
      .map((answer) => answer.metrics?.[key as keyof typeof answer.metrics])
      .filter((value): value is number => typeof value === "number");
    return { key, label, value: values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null };
  });

  return (
    <div className="space-y-4">
      <Card className="gradient-border grid items-center gap-8 md:grid-cols-[auto_1fr]">
        <ScoreRing score={evaluation.overall_score} className="mx-auto" />
        <div>
          <EvaluationStatusBadge status={evaluation.status} />
          <dl className="mt-5 flex flex-wrap gap-x-10 gap-y-4">
            {[
              ["Questions scored", `${evaluation.scored_main_questions} of ${evaluation.total_main_questions}`],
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
            <DownloadReport executionId={evaluation.execution_id} evaluationId={evaluation.evaluation_id} />
            {evaluation.failed_answers > 0 && (
              <Button variant="ghost" onClick={onRetry}>
                <RefreshCw /> Retry {evaluation.failed_answers} unscored
              </Button>
            )}
          </div>
        </div>
      </Card>

      {evaluation.evaluated_answers > 0 && (
        <Card>
          <CardHeader title="Scores by measure" description="Average across the evaluated answers, out of 100" />
          <ul className="space-y-4">
            {metricAverages.map(({ key, label, value }) => (
              <li key={key}>
                <div className="mb-1.5 flex justify-between text-sm">
                  <span>{label}</span>
                  <span className="tabular-nums">{value === null ? "N/A" : Math.round(value)}</span>
                </div>
                <div className="h-2 rounded-r-sm bg-muted">
                  <div className="h-full rounded-r-sm bg-chart-1" style={{ width: `${value ?? 0}%` }} />
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}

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
      {missing.length > 0 && (
        <InsightList title="Concepts you did not mention" icon={Sparkles} items={missing} empty="" />
      )}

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

export default function ResultPage() {
  const { executionId } = useParams();
  const status = useInterviewStatus(executionId);
  const transcript = useTranscript(executionId);
  // Another request may already be evaluating (for example after a reload):
  // then poll until its result appears.
  const [waiting, setWaiting] = useState(false);
  const list = useEvaluations({ executionId }, true, { refetchInterval: waiting ? 5000 : false });
  const latest = list.data?.[0];
  const evaluation = useEvaluation(latest?.evaluation_id);
  const generate = useGenerateEvaluation();
  const started = useRef(false);

  const interviewStatus = status.data?.status;
  const completed = interviewStatus === "completed";
  const run = () => {
    if (!executionId || generate.isPending) return;
    generate.mutate(executionId, {
      onError: (error) => {
        if (error instanceof ApiError && error.status === 409) setWaiting(true);
      },
    });
  };

  // Results are produced without a click as soon as the interview is complete.
  useEffect(() => {
    if (!executionId || !completed || !list.data || list.data.length > 0 || started.current) return;
    started.current = true;
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [executionId, completed, list.data]);

  useEffect(() => {
    if (latest) setWaiting(false);
  }, [latest]);

  const error = status.error ?? list.error ?? evaluation.error;
  const loading = status.isPending || list.isPending || (Boolean(latest) && evaluation.isPending);
  const evaluating = generate.isPending || waiting;

  let results;
  if (evaluating)
    results = (
      <AiWorking
        title="Scoring your answers"
        description="Each answer is scored on five measures. This takes a minute or so. Keep this page open."
      />
    );
  else if (evaluation.data) results = <Results evaluation={evaluation.data} transcript={transcript.data} onRetry={run} />;
  else if (interviewStatus === "in_progress" || interviewStatus === "created")
    results = (
      <Card>
        <EmptyState
          icon={Play}
          title="This interview is not finished"
          description="Finish the interview first. Results appear here as soon as it ends."
          action={
            <Button asChild>
              <Link to={`/app/interviews/${executionId}/live`}>Continue interview</Link>
            </Button>
          }
        />
      </Card>
    );
  else if (interviewStatus === "cancelled")
    results = (
      <Card>
        <EmptyState
          icon={FileText}
          title="No score for an ended interview"
          description="Only interviews that reach the last question are scored. The transcript of your answers is still here."
        />
      </Card>
    );
  else
    results = (
      <>
        <LlmNotice />
        <Card>
          <EmptyState
            icon={Sparkles}
            title={generate.error ? "The scoring did not finish" : "Ready to score"}
            description={
              generate.error
                ? errorMessage(generate.error)
                : "Get a score and written feedback for each answer. Your answers are sent to OpenAI for this step."
            }
            action={
              <Button size="lg" onClick={run}>
                <Sparkles /> {generate.error ? "Try again" : "Score my answers"}
              </Button>
            }
          />
        </Card>
      </>
    );

  return (
    <>
      <PageHeader
        title="Interview results"
        description={[status.data?.job_title, status.data?.candidate_name].filter(Boolean).join(" · ")}
        back={{ to: "/app", label: "Interviews" }}
      />
      {error ? (
        <ErrorState
          error={error}
          onRetry={() => {
            void status.refetch();
            void list.refetch();
            if (latest) void evaluation.refetch();
          }}
        />
      ) : loading ? (
        <PageSkeleton cards={0} />
      ) : (
        <Tabs defaultValue={interviewStatus === "cancelled" ? "transcript" : "results"}>
          <TabsList aria-label="Results sections" className="mb-2">
            <TabsTrigger value="results">Results</TabsTrigger>
            <TabsTrigger value="transcript">Transcript</TabsTrigger>
          </TabsList>
          <TabsContent value="results">{results}</TabsContent>
          <TabsContent value="transcript">
            <Card>
              <CardHeader
                title="Transcript"
                description={
                  transcript.data
                    ? `${transcript.data.answers.length} ${transcript.data.answers.length === 1 ? "entry" : "entries"}`
                    : undefined
                }
              />
              {transcript.error ? (
                <ErrorState error={transcript.error} onRetry={() => void transcript.refetch()} />
              ) : transcript.data ? (
                <Transcript transcript={transcript.data} />
              ) : (
                <PageSkeleton cards={0} />
              )}
            </Card>
          </TabsContent>
        </Tabs>
      )}
    </>
  );
}
