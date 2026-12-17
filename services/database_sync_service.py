import json

from config import (
    EXTRACTED_PROFILES_DIR,
    INTERVIEW_PLANS_DIR,
    INTERVIEW_SESSIONS_DIR,
    EVALUATIONS_DIR
)

from database.repository import InterviewRepository

from schemas.interview import InterviewPlan

from schemas.evaluation import InterviewEvaluation


class DatabaseSyncService:

    def __init__(self):

        self.repository = InterviewRepository()

    @staticmethod
    def read_json(path):

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    # ======================================
    # Sync Candidate
    # ======================================

    def sync_candidate(
        self,
        session_id: str
    ):

        from uuid import UUID

        session_id = str(UUID(session_id))

        directory = (
            EXTRACTED_PROFILES_DIR / session_id
        )

        candidate = self.read_json(

            directory / "candidate_profile.json"
        )

        job = self.read_json(

            directory / "job_requirements.json"
        )

        skill_path = directory / "skill_match.json"

        skill_match = (

            self.read_json(skill_path)

            if skill_path.exists()

            else {}
        )

        self.repository.save_candidate(

            session_id=session_id,

            candidate_profile=candidate,

            job_requirements=job,

            skill_match=skill_match
        )

    # ======================================
    # Sync All Existing Data
    # ======================================

    def sync_all(self) -> dict:

        counts = {

            "candidates": 0,

            "plans": 0,

            "executions": 0,

            "evaluations": 0,

            "failed": 0
        }

        def process(label, path, operation):

            try:

                operation()

                counts[label] += 1

            except Exception as error:

                counts["failed"] += 1

                print(

                    f"Import failed: {path.name} - "

                    f"{type(error).__name__}: {error}"
                )

        # 1. Candidates

        for directory in EXTRACTED_PROFILES_DIR.iterdir():

            if not directory.is_dir():

                continue

            if not (
                directory / "candidate_profile.json"
            ).is_file():

                continue

            process(

                "candidates",

                directory,

                lambda d=directory: (
                    self.sync_candidate(d.name)
                )
            )

        # 2. Interview plans

        for path in INTERVIEW_PLANS_DIR.glob("*/*.json"):

            process(

                "plans",

                path,

                lambda p=path: self.repository.save_plan(

                    InterviewPlan.model_validate(
                        self.read_json(p)
                    )
                )
            )

        # 3. Interview executions

        for path in INTERVIEW_SESSIONS_DIR.glob(
            "*/*/*.json"
        ):

            process(

                "executions",

                path,

                lambda p=path: (
                    self.repository.save_execution(
                        self.read_json(p)
                    )
                )
            )

        # 4. Evaluation results

        for path in EVALUATIONS_DIR.glob(
            "*/*/*/*.json"
        ):

            process(

                "evaluations",

                path,

                lambda p=path: (
                    self.repository.save_evaluation(

                        InterviewEvaluation.model_validate(
                            self.read_json(p)
                        )
                    )
                )
            )

        return counts