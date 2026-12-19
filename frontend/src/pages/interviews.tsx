import { History, Play } from "lucide-react";
import { Link } from "react-router";

import { LlmNotice } from "@/components/common/llm-notice";
import { PageHeader } from "@/components/common/page-header";
import { EmptyState, ErrorState } from "@/components/common/states";
import { InterviewRow } from "@/components/interview/interview-row";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { useInterviewHistory } from "@/features/interviews/queries";

export default function InterviewsPage() {
  const { data, error, isPending, refetch } = useInterviewHistory();
  return (
    <>
      <PageHeader
        title="Interviews"
        description="Start a new interview, resume an unfinished one, or open the results and transcript."
        actions={
          <Button asChild size="lg">
            <Link to="/app/new">
              <Play /> New interview
            </Link>
          </Button>
        }
      />
      <LlmNotice />
      {isPending ? (
        <ListSkeleton />
      ) : error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : data.length === 0 ? (
        <Card>
          <EmptyState
            icon={History}
            title="No interviews yet"
            description="Your interviews are listed here, including any you leave part-way."
            action={
              <Button asChild>
                <Link to="/app/new">
                  <Play /> Start your first interview
                </Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <Card className="py-2 sm:py-2">
          <ul className="divide-y divide-border">
            {data.map((item) => (
              <InterviewRow key={item.execution_id} item={item} />
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}
