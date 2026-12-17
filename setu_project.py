from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


PACKAGES = [
    "agents",
    "rag",
    "services",
    "prompts",
    "audio",
    "stt",
    "tts",
    "memory",
    "database",
    "schemas",
    "api",
    "api/routes",
    "utils"
]


DIRECTORIES = [
    "data/resumes",
    "data/job_descriptions",
    "data/knowledge_base/python",
    "data/knowledge_base/machine_learning",
    "data/knowledge_base/deep_learning",
    "data/knowledge_base/llm",
    "data/knowledge_base/rag",
    "data/knowledge_base/agentic_ai",
    "data/knowledge_base/fastapi",
    "storage/recordings",
    "storage/generated_audio",
    "storage/transcripts",
    "storage/reports",
    "frontend"
]


FILES = [
    "config.py",
    "llm.py",
    "main.py",
    "requirements.txt",
    ".env",
    ".gitignore",
    "README.md"
]


def create_project():

    for package in PACKAGES:

        path = BASE_DIR / package

        path.mkdir(parents=True, exist_ok=True)

        (path / "__init__.py").touch(exist_ok=True)

        print(f"Package created: {package}")

    for directory in DIRECTORIES:

        path = BASE_DIR / directory

        path.mkdir(parents=True, exist_ok=True)

        print(f"Directory created: {directory}")

    for file in FILES:

        path = BASE_DIR / file

        path.touch(exist_ok=True)

        print(f"File ready: {file}")

    print("\nProject structure created successfully!")


if __name__ == "__main__":

    create_project()