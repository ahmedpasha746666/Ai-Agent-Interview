import { FileBarChart2, Route } from "lucide-react";
import { Link, useParams } from "react-router";

import { PageHeader } from "@/components/common/page-header";
import { EmptyState, ErrorState } from "@/components/common/states";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { useReport, useReports } from "@/features/reports/queries";
import { RoadmapTimeline } from "@/features/reports/roadmap-timeline";

export default function RoadmapPage() {
  const { executionId } = useParams();
  const reports = useReports({ executionId });
  const latest = reports.data?.[0];
  const report = useReport(latest?.report_id);
  const error = reports.error ?? report.error;
  const feedback = report.data?.personalized_feedback;

  return (
    <>
      <PageHeader
        title="Learning roadmap"
        description={
          report.data
            ? `${feedback!.learning_roadmap.length} weeks, based on your ${report.data.job_title} interview.`
            : "What to study next, based on your answers."
        }
        back={{ to: `/app/interviews/${executionId}/results`, label: "Results" }}
        actions={
          latest && (
            <Button asChild variant="secondary" className="lg:mr-4">
              <Link to={`/app/reports/${latest.report_id}`}>
                <FileBarChart2 /> Full report
              </Link>
            </Button>
          )
        }
      />
      {error ? (
        <ErrorState
          error={error}
          onRetry={() => {
            void reports.refetch();
            if (latest) void report.refetch();
          }}
        />
      ) : reports.isPending || (latest && report.isPending) ? (
        <ListSkeleton rows={4} />
      ) : feedback ? (
        <>
          <RoadmapTimeline weeks={feedback.learning_roadmap} />
          {feedback.final_recommendations.length > 0 && (
            <Card className="mt-8">
              <CardHeader title="Keep in mind" />
              <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-muted-foreground marker:text-primary">
                {feedback.final_recommendations.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Card>
          )}
        </>
      ) : (
        <Card>
          <EmptyState
            icon={Route}
            title="No roadmap yet"
            description="The roadmap is created with your report. Open the results to evaluate your answers and create one."
            action={
              <Button asChild>
                <Link to={`/app/interviews/${executionId}/results`}>Open results</Link>
              </Button>
            }
          />
        </Card>
      )}
    </>
  );
}
