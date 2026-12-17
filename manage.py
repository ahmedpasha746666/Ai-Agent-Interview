"""
Maintenance commands for the Advanced AI Interview Agent.

    python manage.py init-db                 Create database tables
    python manage.py sync-db                 Import saved JSON data into SQLite
    python manage.py kb-generate [...]       Generate knowledge base JSON with the LLM
    python manage.py kb-process              Chunk the knowledge base for RAG
    python manage.py kb-index                Embed the knowledge base into Qdrant
    python manage.py reindex-candidate ID    Re-embed one candidate's resume and JD
    python manage.py stats                   Database and vector statistics
    python manage.py recover-checkpoints     Sync interview checkpoints to SQLite/JSON
    python manage.py create-user             Create an account
    python manage.py assign-sessions EMAIL   Give unowned candidate sessions to an account

Stop the API server before running commands that use the
vector database (kb-index, reindex-candidate, stats): local
Qdrant storage can only be opened by one process.
"""

import argparse
import getpass
import json
import sys

from pathlib import Path


# ==========================================
# Helpers
# ==========================================

def save_documents(documents, path: Path):

    path.parent.mkdir(parents=True, exist_ok=True)

    data = [
        {
            "id": document.id,
            "page_content": document.page_content,
            "metadata": document.metadata
        }
        for document in documents
    ]

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    temporary.replace(path)


def open_vector_store():

    from rag.embeddings import EmbeddingService
    from rag.vector_store import VectorStore

    store = VectorStore(EmbeddingService())

    store.check_connection()

    store.initialize_collections()

    return store


def print_json(data):

    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))


# ==========================================
# Commands
# ==========================================

def cmd_init_db(args):

    from database.connection import initialize_database
    from database.report_repository import ReportRepository
    from database.voice_repository import VoiceRepository

    initialize_database()

    # These repositories create their own tables.

    ReportRepository().close()

    VoiceRepository().close()

    print("All tables are ready.")


def cmd_sync_db(args):

    from database.connection import initialize_database
    from services.database_sync_service import DatabaseSyncService

    initialize_database()

    print_json(DatabaseSyncService().sync_all())


def cmd_kb_generate(args):

    from scripts import generate_knowledge_base

    sys.argv = ["generate_knowledge_base"] + args.extra

    generate_knowledge_base.main()


def cmd_kb_process(args):

    from config import PROCESSED_DOCUMENTS_DIR
    from services.document_service import DocumentService

    documents = DocumentService().process_knowledge_base()

    questions = [
        item for item in documents
        if item.metadata["content_type"] == "interview_question"
    ]

    evaluations = [
        item for item in documents
        if item.metadata["content_type"] == "answer_evaluation"
    ]

    ids = [item.id for item in documents]

    if len(ids) != len(set(ids)):

        raise ValueError("Duplicate knowledge chunk IDs detected.")

    directory = PROCESSED_DOCUMENTS_DIR / "knowledge_base"

    save_documents(questions, directory / "question_documents.json")

    save_documents(evaluations, directory / "evaluation_documents.json")

    print(f"Question documents:   {len(questions)}")

    print(f"Evaluation documents: {len(evaluations)}")

    print("Saved to:", directory)

    print("Next: python manage.py kb-index")


def cmd_kb_index(args):

    from services.indexing_service import IndexingService

    store = open_vector_store()

    try:

        print_json(IndexingService(store).index_knowledge_base())

    finally:

        store.close()


def cmd_reindex_candidate(args):

    from services.indexing_service import IndexingService

    store = open_vector_store()

    try:

        print_json(IndexingService(store).index_candidate(args.session_id))

    finally:

        store.close()


def cmd_stats(args):

    from database.connection import initialize_database
    from database.repository import InterviewRepository
    from services import auth_service

    initialize_database()

    print("Database")

    statistics = InterviewRepository().get_statistics()

    statistics["users"] = auth_service.count_users()

    print_json(statistics)

    if args.skip_vectors:

        return

    print("\nVector database")

    store = open_vector_store()

    try:

        print_json(store.get_statistics())

    finally:

        store.close()


def cmd_recover_checkpoints(args):

    from agents.followup_agent import FollowupAgent
    from database.connection import initialize_database
    from memory.checkpoint_manager import create_checkpointer
    from services.persistent_runner import PersistentInterviewRunner

    initialize_database()

    # Recovery only reads saved state; no LLM calls are made.

    with create_checkpointer() as checkpointer:

        runner = PersistentInterviewRunner(
            FollowupAgent(llm=None),
            checkpointer
        )

        print("Recovered interviews:", runner.recover_checkpoints())


def cmd_create_user(args):

    from database.connection import initialize_database
    from services import auth_service

    initialize_database()

    name = args.name or input("Name: ").strip()

    email = args.email or input("Email: ").strip()

    password = getpass.getpass("Password: ")

    if password != getpass.getpass("Confirm password: "):

        raise ValueError("Passwords do not match.")

    user = auth_service.register_user(name, email, password)

    print("Created account:", user["email"])


def cmd_assign_sessions(args):

    from sqlalchemy import select

    from database.connection import get_db, initialize_database
    from database.models import User
    from services import auth_service

    initialize_database()

    with get_db() as db:

        user = db.scalar(
            select(User).where(User.email == args.email.strip().lower())
        )

        if user is None:

            raise ValueError("No account with that email.")

        user_id = user.user_id

    print(
        "Assigned sessions:",
        auth_service.claim_unowned_sessions(user_id)
    )


# ==========================================
# Entry Point
# ==========================================

def build_parser():

    parser = argparse.ArgumentParser(
        prog="manage.py",
        description="Advanced AI Interview Agent maintenance commands."
    )

    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init-db", help="Create database tables").set_defaults(
        handler=cmd_init_db
    )

    commands.add_parser(
        "sync-db", help="Import saved JSON data into SQLite"
    ).set_defaults(handler=cmd_sync_db)

    generate = commands.add_parser(
        "kb-generate",
        help="Generate knowledge base JSON with the LLM "
        "(options: --category NAME, --overwrite)"
    )

    generate.add_argument("extra", nargs=argparse.REMAINDER)

    generate.set_defaults(handler=cmd_kb_generate)

    commands.add_parser(
        "kb-process", help="Chunk the knowledge base for RAG"
    ).set_defaults(handler=cmd_kb_process)

    commands.add_parser(
        "kb-index", help="Embed the knowledge base into Qdrant"
    ).set_defaults(handler=cmd_kb_index)

    reindex = commands.add_parser(
        "reindex-candidate", help="Re-embed one candidate's resume and JD"
    )

    reindex.add_argument("session_id")

    reindex.set_defaults(handler=cmd_reindex_candidate)

    stats = commands.add_parser("stats", help="Database and vector statistics")

    stats.add_argument(
        "--skip-vectors",
        action="store_true",
        help="Skip Qdrant (use while the API server is running)"
    )

    stats.set_defaults(handler=cmd_stats)

    commands.add_parser(
        "recover-checkpoints",
        help="Sync interview checkpoints to SQLite and JSON"
    ).set_defaults(handler=cmd_recover_checkpoints)

    create_user = commands.add_parser("create-user", help="Create an account")

    create_user.add_argument("--name")

    create_user.add_argument("--email")

    create_user.set_defaults(handler=cmd_create_user)

    assign = commands.add_parser(
        "assign-sessions",
        help="Give candidate sessions without an owner to an account"
    )

    assign.add_argument("email")

    assign.set_defaults(handler=cmd_assign_sessions)

    return parser


def main():

    args = build_parser().parse_args()

    try:

        args.handler(args)

    except KeyboardInterrupt:

        print("\nCancelled.")

        return 1

    except Exception as error:

        print(f"Error: {type(error).__name__}: {error}")

        return 1

    return 0


if __name__ == "__main__":

    sys.exit(main())
