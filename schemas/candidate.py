from pydantic import BaseModel, ConfigDict


class Project(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str

    description: str | None

    technologies: list[str]


class WorkExperience(BaseModel):

    model_config = ConfigDict(extra="forbid")

    company: str | None

    job_title: str | None

    duration: str | None

    responsibilities: list[str]


class Education(BaseModel):

    model_config = ConfigDict(extra="forbid")

    degree: str | None

    institution: str | None

    graduation_year: int | None


class CandidateProfile(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str | None

    job_title: str | None

    experience_years: float | None

    professional_summary: str | None

    technical_skills: list[str]

    work_experience: list[WorkExperience]

    projects: list[Project]

    education: list[Education]

    certifications: list[str]