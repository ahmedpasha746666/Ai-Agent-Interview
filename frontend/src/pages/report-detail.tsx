import { Route } from "lucide-react";
import { Link, useParams } from "react-router";

import { QuestionScoresChart, SkillBars } from "@/components/charts/charts";
import { PageHeader } from "@/components/common/page-header";
import { ScoreRing } from "@/components/common/score-ring";
import { ErrorState } from "@/components/common/states";
import { EvaluationStatusBadge } from "@/components/common/status-badge";
import { TagList } from "@/components/common/tag-list";
import { VoiceStats } from "@/components/common/voice-stats";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageSkeleton } from "@/components/ui/skeleton";
import { AnswerReview } from "@/features/evaluations/answer-review";
import { useReport } from "@/features/reports/queries";
import { ReportDownloads } from "@/features/reports/report-actions";
import type { EvidenceFeedback } from "@/types/api";
import { formatDateTime, titleCase } from "@/utils/format";

function FeedbackList({ title, items }: { title: string; items: EvidenceFeedback[] }) {
  return (
    <Card>
      <CardHeader title={title} />
      {items.length ? (
        <ul className="space-y-5">
          {items.map((item, index) => (
            <li key={index} className="border-l-2 border-primary/40 pl-4">
              <h3 className="text-sm font-medium">{item.title}</h3>
              <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{item.description}</p>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted-foreground">Nothing was identified from the evaluated answers.</p>
      )}
    </Card>
  );
}

export default function ReportDetailPage() {
  const { reportId } = useParams();
  const { data: report, error, isPending, refetch } = useReport(reportId);
  if (isPending) return <PageSkeleton cards={0} />;
  if (error)
    return <ErrorState title="Report not available" error={error} onRetry={() => void refetch()} className="mt-10" />;

  const feedback = report.personalized_feedback;
  return (
    <>
      <PageHeader
        title={report.job_title}
        description={`${report.candidate_name} · ${titleCase(report.difficulty)} · ${formatDateTime(report.created_at)}`}
        back={{ to: "/app/reports", label: "Reports" }}
        actions={
          <div className="lg:mr-4">
            <ReportDownloads reportId={report.report_id} />
          </div>
        }
      />
      <div className="space-y-4">
        <Card className="gradient-border grid items-center gap-8 md:grid-cols-[auto_1fr]">
          <ScoreRing score={report.overall_score} className="mx-auto" />
          <div>
            <div className="flex flex-wrap gap-2">
              <EvaluationStatusBadge status={report.evaluation_status} />
              {report.feedback_source === "rule_based" && <Badge>Feedback written without AI</Badge>}
            </div>
            <p className="mt-4 max-w-3xl leading-relaxed">{feedback.executive_summary}</p>
            <Button asChild className="mt-6">
              <Link to={`/app/interviews/${report.execution_id}/roadmap`}>
                <Route /> Learning roadmap
              </Link>
            </Button>
          </div>
        </Card>
        <div className="grid gap-4 lg:grid-cols-2">
          <FeedbackList title="Strengths" items={feedback.strengths} />
          <FeedbackList title="Areas to improve" items={feedback.improvement_areas} />
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          <QuestionScoresChart groups={report.question_groups} />
          <SkillBars
            title="Score by topic"
            data={report.skill_scores.map((item) => ({
              skill: item.skill,
              score: item.average_score,
              samples: item.scored_questions,
            }))}
          />
        </div>
        {report.missing_concepts.length > 0 && (
          <Card>
            <CardHeader title="Concepts you did not mention" />
            <TagList items={[...new Set(report.missing_concepts)]} />
          </Card>
        )}
        {report.voice_statistics && <VoiceStats stats={report.voice_statistics} />}
        <section aria-labelledby="answers">
          <h2 id="answers" className="mt-8 mb-4 text-xl font-semibold">
            Answer by answer
          </h2>
          <AnswerReview
            items={report.question_feedback.map((item) => ({
              id: item.answer_id,
              sequence: item.sequence,
              kind: item.question_kind,
              followupNumber: 0,
              topic: item.topic,
              question: item.question,
              answer: item.candidate_answer,
              status: item.status,
              score: item.score,
              metrics: item.metrics,
              feedback: item.feedback,
              strengths: item.strengths,
              missing: item.missing_concepts,
              incorrect: item.incorrect_concepts,
              suggestions: item.improvement_suggestions,
            }))}
          />
        </section>
        <p className="pt-4 text-xs text-muted-foreground">{report.disclaimer}</p>
      </div>
    </>
  );
}
