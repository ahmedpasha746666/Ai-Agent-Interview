"""
Load Hugging Face models from the local cache first.

By default every load asks the Hugging Face hub whether a newer
file exists, which costs several seconds on each start. Try the
cache alone first and download only when the model is missing.
"""

import logging


logger = logging.getLogger(__name__)


def load_cached_first(factory, name: str):

    """factory(local_files_only=...) builds the model."""

    try:

        return factory(local_files_only=True)

    except Exception as error:

        logger.info(
            "%s is not in the local cache (%s); downloading it.",
            name,
            type(error).__name__
        )

        return factory(local_files_only=False)
