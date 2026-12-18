import { Check, CircleHelp } from "lucide-react";

import { ScoreRing } from "@/components/common/score-ring";
import { TagList } from "@/components/common/tag-list";
import { Card, CardHeader } from "@/components/ui/card";
import type { SkillMatch } from "@/types/api";

function SkillColumn({ title, matched, unlisted }: { title: string; matched: string[]; unlisted: string[] }) {
  const total = matched.length + unlisted.length;
  if (!total) return null;
  return (
    <div>
      <h3 className="mb-3 text-sm font-medium">
        {title}{" "}
        <span className="font-normal text-muted-foreground">
          {matched.length} of {total} on the resume
        </span>
      </h3>
      <ul className="space-y-2">
        {[...matched.map((skill) => ({ skill, on: true })), ...unlisted.map((skill) => ({ skill, on: false }))].map(
          ({ skill, on }) => (
            <li key={skill} className="flex items-center gap-2.5 text-sm">
              {on ? (
                <Check className="size-4 shrink-0 text-success" aria-hidden />
              ) : (
                <CircleHelp className="size-4 shrink-0 text-warning" aria-hidden />
              )}
              <span className={on ? undefined : "text-muted-foreground"}>
                {skill}
                {!on && <span className="sr-only"> (not listed on the resume)</span>}
              </span>
            </li>
          ),
        )}
      </ul>
    </div>
  );
}

/** How the resume lines up with the job's required and preferred skills. */
export function SkillMatchPanel({ match }: { match: SkillMatch }) {
  return (
    <Card>
      <CardHeader
        title="Skill match"
        description="Compared by what the resume lists. A skill that is not listed may still be one you have."
      />
      <div className="grid gap-8 md:grid-cols-[auto_1fr_1fr]">
        <div className="text-center">
          <ScoreRing score={match.required_skill_coverage} size={104} label="Required skill coverage" />
          <p className="mt-2 text-xs text-muted-foreground">% of required skills</p>
        </div>
        <SkillColumn
          title="Required"
          matched={match.matched_required_skills}
          unlisted={match.unlisted_required_skills}
        />
        <SkillColumn
          title="Preferred"
          matched={match.matched_preferred_skills}
          unlisted={match.unlisted_preferred_skills}
        />
      </div>
      {match.interview_focus_areas.length > 0 && (
        <div className="mt-8 border-t border-border pt-5">
          <h3 className="mb-3 text-sm font-medium">Likely interview focus</h3>
          <TagList items={match.interview_focus_areas} tone="primary" />
        </div>
      )}
    </Card>
  );
}
