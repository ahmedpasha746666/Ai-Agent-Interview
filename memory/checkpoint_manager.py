import sqlite3

from contextlib import contextmanager

from langgraph.checkpoint.sqlite import SqliteSaver

from langgraph.checkpoint.memory import InMemorySaver

from config import (
    CHECKPOINT_DB_PATH,
    SQLITE_TIMEOUT_SECONDS,
    ENABLE_PERSISTENT_MEMORY
)


@contextmanager
def create_checkpointer():

    if not ENABLE_PERSISTENT_MEMORY:

        yield InMemorySaver()

        return

    connection = sqlite3.connect(

        str(CHECKPOINT_DB_PATH),

        timeout=SQLITE_TIMEOUT_SECONDS,

        check_same_thread=False
    )

    try:

        connection.execute(
            "PRAGMA journal_mode=WAL"
        )

        checkpointer = SqliteSaver(
            connection
        )

        checkpointer.setup()

        print(
            "Persistent LangGraph memory initialized."
        )

        yield checkpointer

    finally:

        connection.close()