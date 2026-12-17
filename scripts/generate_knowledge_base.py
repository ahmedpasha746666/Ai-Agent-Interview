import json
import argparse

from pathlib import Path

from config import (
    KNOWLEDGE_BASE_DIR,
    QUESTIONS_PER_CATEGORY,
    KNOWLEDGE_BATCH_SIZE
)

from llm import LLMService

from schemas.knowledge import (
    KnowledgeBatch,
    KnowledgeRecord
)

from prompts.knowledge_prompt import (
    KNOWLEDGE_GENERATION_PROMPT
)

from scripts.knowledge_topics import (
    KNOWLEDGE_TOPICS,
    FILE_NAMES,
    CATEGORY_PREFIXES
)


class KnowledgeBaseGenerator:

    def __init__(self, llm: LLMService):

        self.llm = llm

        if not 1 <= QUESTIONS_PER_CATEGORY <= 10:
            raise ValueError(
                "Questions per category must be 1 to 10."
            )

        if not 1 <= KNOWLEDGE_BATCH_SIZE <= 5:
            raise ValueError(
                "Batch size must be 1 to 5."
            )

    @staticmethod
    def build_topic_plan(category: str):

        topics = KNOWLEDGE_TOPICS[category][
            :QUESTIONS_PER_CATEGORY
        ]

        plan = []

        for index, topic in enumerate(topics):

            if index < 3:

                difficulty = "beginner"
                question_type = "conceptual"

            elif index < 7:

                difficulty = "intermediate"
                question_type = "practical"

            else:

                difficulty = "advanced"
                question_type = "scenario"

            plan.append({
                "topic": topic,
                "difficulty": difficulty,
                "question_type": question_type
            })

        return plan

    def generate_batch(
        self,
        category: str,
        topic_plan: list[dict]
    ) -> KnowledgeBatch:

        user_prompt = json.dumps(
            {
                "category": category,
                "requested_records": topic_plan
            },
            indent=4
        )

        batch = self.llm.generate_structured_response(
            user_prompt=user_prompt,

            system_prompt=KNOWLEDGE_GENERATION_PROMPT,

            response_schema=KnowledgeBatch
        )

        if len(batch.questions) != len(topic_plan):

            raise ValueError(
                "Generated question count is incorrect."
            )

        for question, expected in zip(
            batch.questions,
            topic_plan
        ):

            if question.topic != expected["topic"]:
                raise ValueError("Unexpected topic.")

            if question.difficulty != expected["difficulty"]:
                raise ValueError("Unexpected difficulty.")

            if question.question_type != expected["question_type"]:
                raise ValueError("Unexpected question type.")

            if not question.question.strip():
                raise ValueError("Empty interview question.")

            if not question.reference_answer.strip():
                raise ValueError("Empty reference answer.")

            if len(question.follow_up_questions) != 2:
                raise ValueError("Expected two follow-ups.")

            if not 3 <= len(question.evaluation_criteria) <= 5:
                raise ValueError("Invalid evaluation criteria.")

            if not question.expected_keywords:
                raise ValueError("Missing keywords.")

        return batch

    def generate_category(
        self,
        category: str
    ) -> list[KnowledgeRecord]:

        plan = self.build_topic_plan(category)

        records = []

        seen_questions = set()

        prefix = CATEGORY_PREFIXES[category]

        for start in range(
            0,
            len(plan),
            KNOWLEDGE_BATCH_SIZE
        ):

            topic_batch = plan[
                start:start + KNOWLEDGE_BATCH_SIZE
            ]

            print(
                f"  Generating questions "
                f"{start + 1} to "
                f"{start + len(topic_batch)}..."
            )

            batch = self.generate_batch(
                category=category,
                topic_plan=topic_batch
            )

            for question in batch.questions:

                normalized = " ".join(
                    question.question.casefold().split()
                )

                if normalized in seen_questions:

                    raise ValueError(
                        "Duplicate question detected."
                    )

                seen_questions.add(normalized)

                question_id = (
                    f"{prefix}-{len(records) + 1:03d}"
                )

                record = KnowledgeRecord(
                    question_id=question_id,
                    category=category,
                    **question.model_dump()
                )

                records.append(record)

        return records

    @staticmethod
    def save_category(
        category: str,
        records: list[KnowledgeRecord]
    ) -> Path:

        output_dir = KNOWLEDGE_BASE_DIR / category

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path = output_dir / FILE_NAMES[category]

        data = [
            record.model_dump(mode="json")
            for record in records
        ]

        # Write to a temporary file first.
        temp_path = file_path.with_suffix(".tmp")

        temp_path.write_text(
            json.dumps(
                data,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        temp_path.replace(file_path)

        return file_path

    def generate_all(
        self,
        categories: list[str],
        overwrite: bool = False
    ):

        completed = 0
        skipped = 0
        failed = 0
        total_questions = 0

        for category in categories:

            print("\n" + "=" * 50)

            print(
                f"Category: {category.upper()}"
            )

            file_path = (
                KNOWLEDGE_BASE_DIR
                / category
                / FILE_NAMES[category]
            )

            if file_path.exists() and not overwrite:

                print("Dataset already exists. Skipping.")

                skipped += 1

                continue

            try:

                records = self.generate_category(
                    category
                )

                saved_path = self.save_category(
                    category,
                    records
                )

                total_questions += len(records)

                completed += 1

                print(
                    f"Generated: {len(records)} questions"
                )

                print(f"Saved: {saved_path}")

            except Exception as error:

                failed += 1

                print(
                    f"Generation failed: "
                    f"{type(error).__name__}: {error}"
                )

        print("\n" + "=" * 50)

        print("KNOWLEDGE BASE GENERATION SUMMARY")

        print("=" * 50)

        print(f"Completed categories: {completed}")
        print(f"Skipped categories: {skipped}")
        print(f"Failed categories: {failed}")
        print(f"New questions generated: {total_questions}")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--category",
        choices=list(KNOWLEDGE_TOPICS),
        default=None
    )

    parser.add_argument(
        "--overwrite",
        action="store_true"
    )

    args = parser.parse_args()

    categories = (
        [args.category]
        if args.category
        else list(KNOWLEDGE_TOPICS)
    )

    print("Technical Knowledge Base Generator")

    print("This operation uses the OpenAI API.")

    print("API usage may incur charges.")

    print("Only predefined technical topics are sent.")

    consent = input(
        "\nContinue? (yes/no): "
    ).strip().lower()

    if consent != "yes":
        return

    llm = LLMService()

    try:

        generator = KnowledgeBaseGenerator(llm)

        generator.generate_all(
            categories=categories,
            overwrite=args.overwrite
        )

    finally:

        llm.close()


if __name__ == "__main__":

    main()