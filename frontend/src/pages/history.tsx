import { History, Play, Search, SearchX } from "lucide-react";
import { useDeferredValue, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";

import { PageHeader } from "@/components/common/page-header";
import { EmptyState, ErrorState } from "@/components/common/states";
import { InterviewRow } from "@/components/interview/interview-row";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ListSkeleton } from "@/components/ui/skeleton";
import { useInterviewHistory } from "@/features/interviews/queries";

const STATUSES = [
  { value: "all", label: "All statuses" },
  { value: "in_progress", label: "In progress" },
  { value: "completed", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
];
const SORTS = [
  { value: "recent", label: "Most recent" },
  { value: "score", label: "Highest score" },
];

export default function HistoryPage() {
  const { data, error, isPending, refetch } = useInterviewHistory();
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const query = useDeferredValue(search.trim().toLowerCase());
  const status = params.get("status") ?? "all";
  const [sort, setSort] = useState("recent");

  const items = useMemo(() => {
    const filtered = (data ?? []).filter(
      (item) =>
        (status === "all" || item.status === status) &&
        (!query ||
          [item.job_title, item.candidate_name, item.difficulty].some((text) => text?.toLowerCase().includes(query))),
    );
    if (sort === "score")
      return filtered.sort((a, b) => (b.evaluation?.overall_score ?? -1) - (a.evaluation?.overall_score ?? -1));
    return filtered;
  }, [data, query, status, sort]);

  return (
    <>
      <PageHeader title="Interviews" description="Resume unfinished interviews, or open results and reports." />
      {isPending ? (
        <ListSkeleton />
      ) : error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : data.length === 0 ? (
        <Card>
          <EmptyState
            icon={History}
            title="No interviews yet"
            description="Interviews you start are listed here, including any you leave part-way."
            action={
              <Button asChild>
                <Link to="/app/interviews/new">
                  <Play /> New interview
                </Link>
              </Button>
            }
          />
        </Card>
      ) : (
        <>
          <div className="mb-4 grid gap-3 sm:grid-cols-[1fr_11rem_11rem]">
            <div className="relative">
              <Search className="absolute top-3.5 left-3.5 size-4 text-muted-foreground" aria-hidden />
              <Input
                type="search"
                aria-label="Search interviews"
                placeholder="Search by role or candidate"
                className="pl-10"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>
            <Select
              aria-label="Filter by status"
              value={status}
              onValueChange={(value) => setParams(value === "all" ? {} : { status: value }, { replace: true })}
              options={STATUSES}
            />
            <Select aria-label="Sort" value={sort} onValueChange={setSort} options={SORTS} />
          </div>
          <Card className="py-2 sm:py-2">
            {items.length ? (
              <ul className="divide-y divide-border">
                {items.map((item) => (
                  <InterviewRow key={item.execution_id} item={item} />
                ))}
              </ul>
            ) : (
              <EmptyState
                icon={SearchX}
                title="No matches"
                description="No interviews match this search and status."
                action={
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setSearch("");
                      setParams({}, { replace: true });
                    }}
                  >
                    Clear filters
                  </Button>
                }
              />
            )}
          </Card>
        </>
      )}
    </>
  );
}
