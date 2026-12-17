from collections import Counter
from rag.knowledge_loader import KnowledgeLoader
from schemas.knowledge import KnowledgeRecord


class KnowledgeService:
    def __init__(self):
        self.loader = KnowledgeLoader()
        self.records = self.loader.load_all()

    def get_all_questions(self) -> list[KnowledgeRecord]:
        return list(self.records)

    def get_categories(self) -> list[str]:
        return sorted({record.category for record in self.records})

    def get_question(self, question_id: str) -> KnowledgeRecord | None:
        for record in self.records:
            if record.question_id == question_id:
                return record
        return None

    def filter_questions(self, category: str | None = None,
                         difficulty: str | None = None,
                         question_type: str | None = None) -> list[KnowledgeRecord]:
        results = self.records
        if category:
            results = [r for r in results if r.category == category]
        if difficulty:
            results = [r for r in results if r.difficulty == difficulty]
        if question_type:
            results = [r for r in results if r.question_type == question_type]
        return list(results)

    def get_statistics(self) -> dict:
        categories = Counter(r.category for r in self.records)
        difficulties = Counter(r.difficulty for r in self.records)
        question_types = Counter(r.question_type for r in self.records)
        return {
            "total_questions": len(self.records),
            "total_categories": len(categories),
            "categories": dict(categories),
            "difficulty_distribution": dict(difficulties),
            "question_type_distribution": dict(question_types)
        }
