import json

from uuid import uuid5, NAMESPACE_URL


def generate_chunk_id(*values: str) -> str:

    content = json.dumps(
        values,
        ensure_ascii=False
    )

    return str(
        uuid5(
            NAMESPACE_URL,
            content
        )
    )