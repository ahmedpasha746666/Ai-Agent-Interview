from pydantic import BaseModel, ConfigDict


class JobRequirements(BaseModel):

    model_config = ConfigDict(extra="forbid")

    job_title: str | None

    company: str | None

    location: str | None

    minimum_experience_years: float | None

    maximum_experience_years: float | None

    job_summary: str | None

    required_skills: list[str]

    preferred_skills: list[str]

    responsibilities: list[str]

    qualifications: list[str]