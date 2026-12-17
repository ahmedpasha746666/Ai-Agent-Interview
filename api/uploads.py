import re

from pathlib import Path

from fastapi import UploadFile


CHUNK_SIZE = 1024 * 1024


def safe_file_name(name: str | None, default: str) -> str:

    # Drop any client-supplied directories and
    # unusual characters.

    name = Path(name or "").name

    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" .")

    return name[:120] or default


def save_upload(
    upload: UploadFile,
    directory: Path,
    allowed_extensions: tuple[str, ...],
    max_size_mb: int,
    default_name: str
) -> Path:

    file_name = safe_file_name(
        upload.filename,
        default_name
    )

    suffix = Path(file_name).suffix.lower()

    if suffix not in allowed_extensions:

        raise ValueError(
            f"Unsupported file type '{suffix or 'none'}'. "
            f"Allowed: {', '.join(allowed_extensions)}"
        )

    directory.mkdir(parents=True, exist_ok=True)

    path = directory / file_name

    max_bytes = max_size_mb * 1024 * 1024

    written = 0

    try:

        with path.open("wb") as handle:

            while chunk := upload.file.read(CHUNK_SIZE):

                written += len(chunk)

                if written > max_bytes:

                    raise ValueError(
                        f"File exceeds {max_size_mb} MB."
                    )

                handle.write(chunk)

        if written == 0:

            raise ValueError(
                f"Uploaded file '{file_name}' is empty."
            )

    except Exception:

        path.unlink(missing_ok=True)

        raise

    return path
