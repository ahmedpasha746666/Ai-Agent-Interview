from langchain_core.documents import Document

from schemas.document import ProcessedDocument
from schemas.knowledge import KnowledgeRecord

from scripts.knowledge_topics import FILE_NAMES

from utils.id_utils import generate_chunk_id


class DocumentConverter:

    # ======================================
    # Convert Resume and Job Description
    # ======================================

    @staticmethod
    def convert_candidate_document(
        document: ProcessedDocument,
        session_id: str
    ) -> Document:

        if not session_id.strip():

            raise ValueError(
                "Session ID is required."
            )

        if document.document_type not in (
            "resume",
            "job_description"
        ):

            raise ValueError(
                "Expected resume or job description."
            )

        return Document(

            page_content=document.text,

            metadata={

                "document_id": document.document_id,

                "source": document.file_name,

                "source_type": document.document_type,

                "session_id": session_id,

                "scope": "candidate",

                "content_type": "candidate_context",

                "file_extension": (
                    document.file_extension
                ),

                "page_count": (
                    document.page_count
                    if document.page_count is not None
                    else 0
                ),

                "character_count": (
                    document.character_count
                ),

                "word_count": document.word_count
            }
        )

    # ======================================
    # Convert Technical Knowledge
    # ======================================

    @staticmethod
    def convert_knowledge_record(
        record: KnowledgeRecord
    ) -> list[Document]:

        source = (
            f"{record.category}/"
            f"{FILE_NAMES[record.category]}"
        )

        common_metadata = {

            "document_id": record.question_id,

            "question_id": record.question_id,

            "source": source,

            "source_type": "knowledge_base",

            "scope": "global",

            "category": record.category,

            "topic": record.topic,

            "difficulty": record.difficulty,

            "question_type": record.question_type
        }

        # ----------------------------------
        # Question Generation Content
        # ----------------------------------

        question_text = "\n".join([

            f"Category: {record.category}",

            f"Topic: {record.topic}",

            f"Difficulty: {record.difficulty}",

            f"Question Type: {record.question_type}",

            f"Question: {record.question}",

            "Follow-up Questions:",

            *record.follow_up_questions
        ])

        question_id = generate_chunk_id(
            "knowledge_base",
            record.question_id,
            "question"
        )

        question_document = Document(

            id=question_id,

            page_content=question_text,

            metadata={

                **common_metadata,

                "chunk_id": question_id,

                "chunk_index": 0,

                "content_type": "interview_question"
            }
        )

        # ----------------------------------
        # Answer Evaluation Content
        # ----------------------------------

        evaluation_text = "\n".join([

            f"Category: {record.category}",

            f"Topic: {record.topic}",

            f"Difficulty: {record.difficulty}",

            f"Question: {record.question}",

            f"Reference Answer: {record.reference_answer}",

            "Expected Keywords: "
            + ", ".join(record.expected_keywords),

            "Evaluation Criteria:",

            *record.evaluation_criteria
        ])

        evaluation_id = generate_chunk_id(
            "knowledge_base",
            record.question_id,
            "evaluation"
        )

        evaluation_document = Document(

            id=evaluation_id,

            page_content=evaluation_text,

            metadata={

                **common_metadata,

                "chunk_id": evaluation_id,

                "chunk_index": 0,

                "content_type": "answer_evaluation"
            }
        )

        return [
            question_document,
            evaluation_document
        ]

    # ======================================
    # Convert Multiple Knowledge Records
    # ======================================

    def convert_knowledge_base(
        self,
        records: list[KnowledgeRecord]
    ) -> list[Document]:

        documents = []

        for record in records:

            converted = self.convert_knowledge_record(
                record
            )

            documents.extend(converted)

        return documents