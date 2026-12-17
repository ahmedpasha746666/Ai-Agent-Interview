from pathlib import Path

from config import (
    ALLOWED_FILE_EXTENSIONS,
    MAX_FILE_SIZE_MB
)


def validate_file(file_path: str | Path) -> Path:

    path = Path(file_path).expanduser().resolve()

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {path.name}"
        )

    if not path.is_file():
        raise ValueError("Invalid file path.")

    if path.suffix.lower() not in ALLOWED_FILE_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {path.suffix}"
        )

    file_size = path.stat().st_size

    max_size = MAX_FILE_SIZE_MB * 1024 * 1024

    if file_size == 0:
        raise ValueError("The file is empty.")

    if file_size > max_size:
        raise ValueError(
            f"File size exceeds {MAX_FILE_SIZE_MB} MB."
        )

    return path