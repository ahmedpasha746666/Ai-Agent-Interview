import { ChevronRight, Plus, Users } from "lucide-react";
import { Link } from "react-router";

import { PageHeader } from "@/components/common/page-header";
import { EmptyState, ErrorState } from "@/components/common/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ListSkeleton } from "@/components/ui/skeleton";
import { useCandidates } from "@/features/candidates/queries";
import { formatRelative, initials } from "@/utils/format";

export default function CandidatesPage() {
  const { data, error, isPending, refetch } = useCandidates();
  const add = (
    <Button asChild className="lg:mr-4">
      <Link to="/app/candidates/new">
        <Plus /> Add a resume
      </Link>
    </Button>
  );
  return (
    <>
      <PageHeader title="Candidates" description="Each profile pairs one resume with one job description." actions={add} />
      {isPending ? (
        <ListSkeleton rows={3} />
      ) : error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : data.length === 0 ? (
        <Card>
          <EmptyState
            icon={Users}
            title="No candidate profiles yet"
            description="Add a resume and the job description you are preparing for. Interviews are built from the pair."
            action={add}
          />
        </Card>
      ) : (
        <ul className="grid gap-4 lg:grid-cols-2">
          {data.map((candidate) => (
            <li key={candidate.session_id}>
              <Link
                to={`/app/candidates/${candidate.session_id}`}
                className="glass group flex h-full flex-col rounded-2xl p-5 transition-all hover:-translate-y-0.5 hover:border-brand-blue/40"
              >
                <span className="flex items-center gap-4">
                  <span
                    aria-hidden
                    className="grid size-12 shrink-0 place-items-center rounded-xl bg-primary/15 font-semibold"
                  >
                    {initials(candidate.candidate_name)}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium">{candidate.candidate_name ?? "Unnamed candidate"}</span>
                    <span className="block truncate text-sm text-muted-foreground">
                      For {candidate.job_title ?? "an unspecified role"}
                      {candidate.company && ` at ${candidate.company}`}
                    </span>
                  </span>
                  <ChevronRight
                    className="size-5 text-muted-foreground transition-transform group-hover:translate-x-1"
                    aria-hidden
                  />
                </span>
                <span className="mt-4 flex flex-wrap gap-1.5">
                  {candidate.technical_skills.slice(0, 6).map((skill) => (
                    <Badge key={skill}>{skill}</Badge>
                  ))}
                </span>
                <span className="mt-auto flex flex-wrap gap-x-4 pt-4 text-xs text-muted-foreground">
                  {candidate.required_skill_coverage !== null && (
                    <span>{Math.round(candidate.required_skill_coverage)}% of required skills listed</span>
                  )}
                  <span>
                    {candidate.interview_plans.length} interview plan{candidate.interview_plans.length === 1 ? "" : "s"}
                  </span>
                  {candidate.created_at && <span>Added {formatRelative(candidate.created_at)}</span>}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
