from pydantic import BaseModel, Field


class SkillMatchResult(BaseModel):

    matched_required_skills: list[str]

    unlisted_required_skills: list[str]

    matched_preferred_skills: list[str]

    unlisted_preferred_skills: list[str]

    required_skill_coverage: float | None = Field(
        ge=0,
        le=100
    )

    interview_focus_areas: list[str]