import re
import unicodedata

from config import MAX_DOCUMENT_CHARACTERS


def clean_text(text: str) -> str:

    if not isinstance(text, str):
        raise TypeError("Text must be a string.")

    # Normalize Unicode characters
    text = unicodedata.normalize("NFC", text)

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove unwanted control characters
    text = re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]",
        "",
        text
    )

    # Remove unnecessary spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Clean individual lines
    lines = [
        line.strip()
        for line in text.split("\n")
    ]

    text = "\n".join(lines)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def validate_text(text: str) -> str:

    if not text.strip():
        raise ValueError(
            "No readable text was found in the document."
        )

    if len(text) > MAX_DOCUMENT_CHARACTERS:
        raise ValueError(
            "Document exceeds the maximum text length."
        )

    return text