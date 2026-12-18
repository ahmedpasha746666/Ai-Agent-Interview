import { Briefcase, FolderGit2, GraduationCap, Play } from "lucide-react";
import type { ReactNode } from "react";
import { Link, useParams } from "react-router";

import { PageHeader } from "@/components/common/page-header";
import { ErrorState } from "@/components/common/states";
import { TagList } from "@/components/common/tag-list";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageSkeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useCandidate } from "@/features/candidates/queries";
import { SkillMatchPanel } from "@/features/candidates/skill-match-panel";

function BulletList({ items }: { items: string[] }) {
  return (
    <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground marker:text-primary">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

function Entry({ title, meta, children }: { title: string; meta?: string; children?: ReactNode }) {
  return (
    <li className="border-l-2 border-primary/40 pl-4">
      <h3 className="text-sm font-medium">{title}</h3>
      {meta && <p className="mt-0.5 text-xs text-muted-foreground">{meta}</p>}
      {children && <div className="mt-2">{children}</div>}
    </li>
  );
}

const join = (...parts: (string | number | null | undefined | false)[]) => parts.filter(Boolean).join(" · ");

export default function CandidateDetailPage() {
  const { sessionId } = useParams();
  const { data, error, isPending, refetch } = useCandidate(sessionId);

  if (isPending) return <PageSkeleton />;
  if (error)
    return <ErrorState title="Candidate not available" error={error} onRetry={() => void refetch()} className="mt-10" />;

  const { candidate_profile: profile, job_requirements: job, skill_match: match } = data;
  const years = profile.experience_years;
  const experienceRange =
    job.minimum_experience_years !== null
      ? `${job.minimum_experience_years}${job.maximum_experience_years ? ` to ${job.maximum_experience_years}` : "+"} years`
      : null;

  return (
    <>
      <PageHeader
        title={profile.name ?? "Candidate"}
        description={join(profile.job_title, years !== null && `${years} years of experience`)}
        back={{ to: "/app/candidates", label: "Candidates" }}
        actions={
          <Button asChild size="lg" className="lg:mr-4">
            <Link to={`/app/interviews/new?session=${data.session_id}`}>
              <Play /> Set up interview
            </Link>
          </Button>
        }
      />
      {match && <SkillMatchPanel match={match} />}

      <Tabs defaultValue="resume" className="mt-6">
        <TabsList aria-label="Extracted information">
          <TabsTrigger value="resume">From the resume</TabsTrigger>
          <TabsTrigger value="job">From the job description</TabsTrigger>
        </TabsList>
        <TabsContent value="resume" className="grid gap-4 lg:grid-cols-2">
          <Card className="lg:col-span-2">
            {profile.professional_summary && (
              <p className="mb-5 max-w-3xl text-sm leading-relaxed">{profile.professional_summary}</p>
            )}
            <h2 className="mb-3 text-sm font-medium">Technical skills</h2>
            <TagList items={profile.technical_skills} />
          </Card>
          {profile.work_experience.length > 0 && (
            <Card>
              <CardHeader
                title={
                  <span className="flex items-center gap-2">
                    <Briefcase className="size-4 text-primary" aria-hidden /> Experience
                  </span>
                }
              />
              <ul className="space-y-6">
                {profile.work_experience.map((work, index) => (
                  <Entry key={index} title={work.job_title ?? "Role"} meta={join(work.company, work.duration)}>
                    {work.responsibilities.length > 0 && <BulletList items={work.responsibilities} />}
                  </Entry>
                ))}
              </ul>
            </Card>
          )}
          {profile.projects.length > 0 && (
            <Card>
              <CardHeader
                title={
                  <span className="flex items-center gap-2">
                    <FolderGit2 className="size-4 text-primary" aria-hidden /> Projects
                  </span>
                }
              />
              <ul className="space-y-6">
                {profile.projects.map((project, index) => (
                  <Entry key={index} title={project.name}>
                    {project.description && <p className="mb-3 text-sm text-muted-foreground">{project.description}</p>}
                    {project.technologies.length > 0 && <TagList items={project.technologies} />}
                  </Entry>
                ))}
              </ul>
            </Card>
          )}
          {(profile.education.length > 0 || profile.certifications.length > 0) && (
            <Card className="lg:col-span-2">
              <CardHeader
                title={
                  <span className="flex items-center gap-2">
                    <GraduationCap className="size-4 text-primary" aria-hidden /> Education and certifications
                  </span>
                }
              />
              <ul className="grid gap-5 sm:grid-cols-2">
                {profile.education.map((item, index) => (
                  <Entry
                    key={index}
                    title={item.degree ?? "Education"}
                    meta={join(item.institution, item.graduation_year)}
                  />
                ))}
                {profile.certifications.map((item) => (
                  <Entry key={item} title={item} />
                ))}
              </ul>
            </Card>
          )}
        </TabsContent>
        <TabsContent value="job" className="grid gap-4 lg:grid-cols-2">
          <Card className="lg:col-span-2">
            <h2 className="text-lg font-semibold">{job.job_title ?? "Role"}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{join(job.company, job.location, experienceRange)}</p>
            {job.job_summary && <p className="mt-4 max-w-3xl text-sm leading-relaxed">{job.job_summary}</p>}
          </Card>
          <Card>
            <h2 className="mb-3 text-sm font-medium">Required skills</h2>
            <TagList items={job.required_skills} tone="primary" />
            <h2 className="mt-6 mb-3 text-sm font-medium">Preferred skills</h2>
            <TagList items={job.preferred_skills} />
          </Card>
          <Card>
            <h2 className="mb-3 text-sm font-medium">Responsibilities</h2>
            {job.responsibilities.length ? (
              <BulletList items={job.responsibilities} />
            ) : (
              <p className="text-sm text-muted-foreground">None listed</p>
            )}
            {job.qualifications.length > 0 && (
              <>
                <h2 className="mt-6 mb-3 text-sm font-medium">Qualifications</h2>
                <BulletList items={job.qualifications} />
              </>
            )}
          </Card>
        </TabsContent>
      </Tabs>
    </>
  );
}
