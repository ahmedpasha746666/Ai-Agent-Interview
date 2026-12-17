import json

from pathlib import Path

from config import KNOWLEDGE_BASE_DIR

from schemas.knowledge import KnowledgeRecord

from scripts.knowledge_topics import FILE_NAMES


class KnowledgeLoader:

    def __init__(
        self,
        knowledge_dir: Path = KNOWLEDGE_BASE_DIR
    ):

        self.knowledge_dir = knowledge_dir

    def load_file(
        self,
        file_path: Path
    ) -> list[KnowledgeRecord]:

        if not file_path.exists():

            raise FileNotFoundError(
                f"Knowledge file not found: {file_path.name}"
            )

        with file_path.open(
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        if not isinstance(data, list):

            raise ValueError(
                "Knowledge dataset must be a JSON list."
            )

        records = [
            KnowledgeRecord.model_validate(item)
            for item in data
        ]

        if not records:
            raise ValueError("Knowledge dataset is empty.")

        return records

    def load_category(
        self,
        category: str
    ) -> list[KnowledgeRecord]:

        if category not in FILE_NAMES:

            raise ValueError(
                f"Unknown category: {category}"
            )

        file_path = (
            self.knowledge_dir
            / category
            / FILE_NAMES[category]
        )

        records = self.load_file(file_path)

        for record in records:

            if record.category != category:

                raise ValueError(
                    f"Invalid category in {file_path.name}"
                )

        return records

    def load_all(
        self
    ) -> list[KnowledgeRecord]:

        records = []

        seen_ids = set()

        for category, filename in FILE_NAMES.items():

            file_path = (
                self.knowledge_dir
                / category
                / filename
            )

            if not file_path.exists():
                continue

            category_records = self.load_category(
                category
            )

            for record in category_records:

                if record.question_id in seen_ids:

                    raise ValueError(
                        f"Duplicate ID: {record.question_id}"
                    )

                seen_ids.add(record.question_id)

                records.append(record)

        if not records:

            raise ValueError(
                "No knowledge base records found."
            )

        return records