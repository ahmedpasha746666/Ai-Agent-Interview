import { FileBarChart2 } from "lucide-react";
import { Link } from "react-router";

import { PageHeader } from "@/components/common/page-header";
import { ScoreRing } from "@/components/common/score-ring";
import { EmptyState, ErrorState } from "@/components/common/states";
import { EvaluationStatusBadge } from "@/components/common/status-badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { useReports } from "@/features/reports/queries";
import { ReportDownloads } from "@/features/reports/report-actions";
import { formatDate } from "@/utils/format";

export default function ReportsPage() {
  const { data, error, isPending, refetch } = useReports();
  return (
    <>
      <PageHeader title="Reports" description="Feedback and roadmaps from your evaluated interviews." />
      {isPending ? (
        <ListSkeleton rows={3} />
      ) : error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : data.length === 0 ? (
        <Card>
          <EmptyState
            icon={FileBarChart2}
            title="No reports yet"
            description="Finish and evaluate an interview, then create its report from the results page."
            action={
              <Button asChild>
                <Link to="/app/interviews?status=completed">Completed interviews</Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <ul className="grid gap-4 lg:grid-cols-2">
          {data.map((report) => (
            <li key={report.report_id}>
              <Card className="flex h-full flex-col">
                <div className="flex items-start gap-5">
                  <ScoreRing score={report.overall_score} size={76} />
                  <div className="min-w-0 flex-1">
                    <h2 className="truncate text-lg font-semibold">
                      <Link to={`/app/reports/${report.report_id}`} className="hover:underline">
                        {report.job_title}
                      </Link>
                    </h2>
                    <p className="mt-1 mb-3 text-sm text-muted-foreground">
                      {report.candidate_name} · {formatDate(report.created_at)}
                    </p>
                    <EvaluationStatusBadge status={report.evaluation_status} />
                  </div>
                </div>
                <div className="mt-auto flex flex-wrap justify-between gap-2 pt-6">
                  <ReportDownloads reportId={report.report_id} size="sm" />
                  <Button asChild size="sm">
                    <Link to={`/app/reports/${report.report_id}`}>Open</Link>
                  </Button>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
