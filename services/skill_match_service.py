import re
from schemas.candidate import CandidateProfile
from schemas.job_description import JobRequirements
from schemas.skill_match import SkillMatchResult


class SkillMatchService:
    SKILL_ALIASES = {
        "large language models": "llm",
        "large language model": "llm",
        "llms": "llm",
        "retrieval augmented generation": "rag",
        "retrieval-augmented generation": "rag",
        "lang chain": "langchain",
        "lang graph": "langgraph",
        "fast api": "fastapi",
        "k8s": "kubernetes",
        "sklearn": "scikit-learn",
        "postgres": "postgresql",
        "function-calling": "function calling"
    }

    @classmethod
    def normalize_skill(cls, skill: str) -> str:
        skill = re.sub(r"\s+", " ", skill.strip().casefold())
        return cls.SKILL_ALIASES.get(skill, skill)

    @classmethod
    def unique_skills(cls, skills: list[str]) -> dict:
        result = {}
        for skill in skills:
            normalized = cls.normalize_skill(skill)
            if normalized and normalized not in result:
                result[normalized] = skill.strip()
        return result

    def compare(self, candidate: CandidateProfile, job: JobRequirements) -> SkillMatchResult:
        candidate_skills = list(candidate.technical_skills)
        for project in candidate.projects:
            candidate_skills.extend(project.technologies)
        candidate_map = self.unique_skills(candidate_skills)
        required_map = self.unique_skills(job.required_skills)
        preferred_map = self.unique_skills(job.preferred_skills)
        preferred_map = {k: v for k, v in preferred_map.items() if k not in required_map}
        matched_required = [v for k, v in required_map.items() if k in candidate_map]
        unlisted_required = [v for k, v in required_map.items() if k not in candidate_map]
        matched_preferred = [v for k, v in preferred_map.items() if k in candidate_map]
        unlisted_preferred = [v for k, v in preferred_map.items() if k not in candidate_map]
        coverage = round(len(matched_required) / len(required_map) * 100, 2) if required_map else None
        focus_areas = unlisted_required + matched_required + matched_preferred + unlisted_preferred
        return SkillMatchResult(
            matched_required_skills=matched_required,
            unlisted_required_skills=unlisted_required,
            matched_preferred_skills=matched_preferred,
            unlisted_preferred_skills=unlisted_preferred,
            required_skill_coverage=coverage,
            interview_focus_areas=focus_areas
        )
