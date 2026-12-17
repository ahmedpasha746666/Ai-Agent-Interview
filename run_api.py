"""
Start the Advanced AI Interview Agent REST API.

    python run_api.py

Docs: http://127.0.0.1:8000/docs
"""

import uvicorn

from config import API_HOST, API_PORT


if __name__ == "__main__":

    # A single worker is required: local Qdrant and the
    # LangGraph SQLite checkpointer are single-process.

    uvicorn.run(

        "api.main:app",

        host=API_HOST,

        port=API_PORT,

        workers=1,

        reload=False
    )
