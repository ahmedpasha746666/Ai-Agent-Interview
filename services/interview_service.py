import json

from uuid import UUID

from pathlib import Path

from config import (
    EXTRACTED_PROFILES_DIR,
    INTERVIEW_PLANS_DIR,
    SAVE_INTERVIEW_PLANS
)

from llm import LLMService

from rag.rag_service import RAGService

from schemas.candidate import CandidateProfile

from schemas.job_description import JobRequirements

from schemas.interview import (
    InterviewSettings,
    InterviewPlan
)

from services.skill_match_service import (
    SkillMatchService
)

from agents.interview_planner import (
    InterviewPlanner
)

from agents.question_agent import (
    QuestionAgent
)


class InterviewService:

    def __init__(
        self,
        llm: LLMService,
        rag_service: RAGService
    ):

        self.planner = InterviewPlanner(
            llm
        )

        self.question_agent = QuestionAgent(

            llm=llm,

            rag_service=rag_service
        )

        self.skill_match_service = (
            SkillMatchService()
        )

    # ======================================
    # Load Candidate Profile and JD
    # ======================================

    @staticmethod
    def load_session(
        session_id: str
    ) -> tuple[
        CandidateProfile,
        JobRequirements
    ]:

        session_id = str(UUID(session_id))

        session_dir = (
            EXTRACTED_PROFILES_DIR / session_id
        )

        candidate_file = (
            session_dir / "candidate_profile.json"
        )

        job_file = (
            session_dir / "job_requirements.json"
        )

        if not candidate_file.is_file():

            raise FileNotFoundError(
                "Candidate profile not found."
            )

        if not job_file.is_file():

            raise FileNotFoundError(
                "Job requirements not found."
            )

        candidate = CandidateProfile.model_validate_json(

            candidate_file.read_text(
                encoding="utf-8"
            )
        )

        job = JobRequirements.model_validate_json(

            job_file.read_text(
                encoding="utf-8"
            )
        )

        return candidate, job

    # ======================================
    # List Extracted Candidate Sessions
    # ======================================

    @staticmethod
    def list_candidate_sessions() -> list[str]:

        if not EXTRACTED_PROFILES_DIR.exists():

            return []

        sessions = []

        for directory in EXTRACTED_PROFILES_DIR.iterdir():

            if not directory.is_dir():

                continue

            try:

                session_id = str(
                    UUID(directory.name)
                )

            except ValueError:

                continue

            if (

                (directory / "candidate_profile.json")
                .is_file()

                and

                (directory / "job_requirements.json")
                .is_file()
            ):

                sessions.append(session_id)

        return sorted(sessions)

    # ======================================
    # Create Complete Interview Plan
    # ======================================

    def create_interview(
        self,
        session_id: str,
        settings: InterviewSettings
    ) -> InterviewPlan:

        session_id = str(UUID(session_id))

        print("\nLoading candidate profile...")

        candidate, job = self.load_session(
            session_id
        )

        print("Analyzing technical skill match...")

        skill_match = (
            self.skill_match_service.compare(

                candidate,

                job
            )
        )

        slots = self.planner.create_question_slots(
            settings
        )

        print("Generating interview strategy...")

        strategy = self.planner.create_strategy(

            candidate=candidate,

            job=job,

            skill_match=skill_match,

            settings=settings
        )

        print("Retrieving relevant RAG knowledge...")

        print("Generating personalized questions...")

        questions, sources = (
            self.question_agent.generate_questions(

                session_id=session_id,

                candidate=candidate,

                job=job,

                skill_match=skill_match,

                strategy=strategy,

                settings=settings,

                slots=slots
            )
        )

        plan = InterviewPlan(

            session_id=session_id,

            candidate_name=candidate.name,

            job_title=job.job_title,

            settings=settings,

            strategy=strategy,

            questions=questions,

            sources=sources
        )

        if SAVE_INTERVIEW_PLANS:

            path = self.save_plan(plan)

            print("\nInterview plan saved:", path)

        return plan

    # ======================================
    # Save Interview Plan
    # ======================================

    @staticmethod
    def save_plan(
        plan: InterviewPlan
    ) -> Path:

        session_id = str(
            UUID(plan.session_id)
        )

        interview_id = str(
            UUID(plan.interview_id)
        )

        directory = (
            INTERVIEW_PLANS_DIR / session_id
        )

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path = (
            directory / f"{interview_id}.json"
        )

        temporary_path = file_path.with_suffix(
            ".tmp"
        )

        temporary_path.write_text(

            json.dumps(

                plan.model_dump(mode="json"),

                indent=4,

                ensure_ascii=False,

                allow_nan=False
            ),

            encoding="utf-8"
        )

        temporary_path.replace(file_path)

        return file_path

    # ======================================
    # Load Existing Interview Plan
    # ======================================

    @staticmethod
    def load_plan(
        session_id: str,
        interview_id: str
    ) -> InterviewPlan:

        session_id = str(UUID(session_id))

        interview_id = str(UUID(interview_id))

        file_path = (

            INTERVIEW_PLANS_DIR

            / session_id

            / f"{interview_id}.json"
        )

        if not file_path.is_file():

            raise FileNotFoundError(
                "Interview plan not found."
            )

        plan = InterviewPlan.model_validate_json(

            file_path.read_text(
                encoding="utf-8"
            )
        )

        if (
            plan.session_id != session_id
            or plan.interview_id != interview_id
        ):

            raise ValueError(
                "Interview plan identity mismatch."
            )

        return plan

    # ======================================
    # List Existing Interview Plans
    # ======================================

    @staticmethod
    def list_plans(
        session_id: str
    ) -> list[str]:

        session_id = str(UUID(session_id))

        directory = (
            INTERVIEW_PLANS_DIR / session_id
        )

        if not directory.exists():

            return []

        return sorted([

            path.stem

            for path in directory.glob("*.json")
        ])

    # ======================================
    # Candidate-Facing Question
    # ======================================

    @staticmethod
    def get_public_question(
        plan: InterviewPlan,
        sequence: int
    ) -> dict:

        for question in plan.questions:

            if question.sequence == sequence:

                return {

                    "question_id": question.question_id,

                    "sequence": question.sequence,

                    "question": question.question,

                    "estimated_minutes": (
                        question.estimated_minutes
                    )
                }

        raise ValueError(
            "Question sequence not found."
        )