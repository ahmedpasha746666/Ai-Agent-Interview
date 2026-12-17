import json

from uuid import uuid4
from pathlib import Path

from openai import OpenAIError

from config import (
    RESUME_DIR,
    JD_DIR,
    EXTRACTED_PROFILES_DIR
)

from llm import LLMService

from services.resume_service import ResumeService
from services.jd_service import JDService

from services.skill_match_service import (
    SkillMatchService
)


def save_json(data: dict, file_path: Path):

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with file_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )


def display_json(title: str, data: dict):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)

    print(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False
        )
    )


def main():

    print("=" * 60)
    print("AI INTERVIEW AGENT - INFORMATION EXTRACTION")
    print("=" * 60)

    print("\nResume and JD text will be sent to OpenAI.")
    print("API usage may incur charges.")
    print("Extracted profiles will be saved locally.")
    print("Use fictional candidate data for development.")

    consent = input(
        "\nContinue? (yes/no): "
    ).strip().lower()

    if consent != "yes":
        return

    llm = None

    try:

        # Initialize services

        llm = LLMService()

        resume_service = ResumeService(llm)

        jd_service = JDService(llm)

        skill_match_service = SkillMatchService()

        # Select documents

        resume_path = RESUME_DIR / "sample_resume.txt"

        jd_path = JD_DIR / "sample_jd.txt"

        # Process documents

        print("\nProcessing resume...")

        resume_document = (
            resume_service.process_resume(
                resume_path
            )
        )

        print("Processing job description...")

        jd_document = jd_service.process_jd(
            jd_path
        )

        # Extract candidate information

        print("\nExtracting candidate profile...")

        candidate = resume_service.extract_profile(
            resume_document
        )

        # Extract job requirements

        print("Extracting job requirements...")

        job = jd_service.extract_requirements(
            jd_document
        )

        # Compare technical skills

        print("Comparing technical skills...")

        skill_match = skill_match_service.compare(
            candidate=candidate,
            job=job
        )

        # Convert Pydantic objects into dictionaries

        candidate_data = candidate.model_dump(
            mode="json"
        )

        job_data = job.model_dump(
            mode="json"
        )

        match_data = skill_match.model_dump(
            mode="json"
        )

        # Display results

        display_json(
            "CANDIDATE PROFILE",
            candidate_data
        )

        display_json(
            "JOB REQUIREMENTS",
            job_data
        )

        display_json(
            "SKILL COMPARISON",
            match_data
        )

        # Create unique extraction session

        session_id = str(uuid4())

        output_dir = (
            EXTRACTED_PROFILES_DIR / session_id
        )

        # Save extracted information

        save_json(
            candidate_data,
            output_dir / "candidate_profile.json"
        )

        save_json(
            job_data,
            output_dir / "job_requirements.json"
        )

        save_json(
            match_data,
            output_dir / "skill_match.json"
        )

        save_json(
            {
                "session_id": session_id,
                "resume_document_id": (
                    resume_document.document_id
                ),
                "resume_file_name": (
                    resume_document.file_name
                ),
                "jd_document_id": (
                    jd_document.document_id
                ),
                "jd_file_name": (
                    jd_document.file_name
                )
            },
            output_dir / "metadata.json"
        )

        print("\n" + "=" * 60)

        print("Extraction completed successfully!")

        print("Session ID:", session_id)

        print("Files saved in:", output_dir)

        print("=" * 60)

    except OpenAIError as error:

        print(
            f"OpenAI request failed: "
            f"{type(error).__name__}"
        )

    except Exception as error:

        print(
            f"Extraction failed: "
            f"{type(error).__name__}"
        )

    finally:

        if llm is not None:

            llm.close()


if __name__ == "__main__":

    main()