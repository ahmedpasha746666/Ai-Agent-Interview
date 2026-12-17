import json
import logging

from config import (
    ENABLE_QUERY_REWRITING,
    QUERY_REWRITE_COUNT
)

from llm import LLMService

from rag.embeddings import EmbeddingService

from schemas.rag import QueryRewriteResult

from prompts.rag_prompt import (
    QUERY_REWRITE_PROMPT
)


logger = logging.getLogger(__name__)


class QueryRewriter:

    def __init__(
        self,
        llm: LLMService,
        embeddings: EmbeddingService
    ):

        self.llm = llm
        self.embeddings = embeddings

        if not 0 <= QUERY_REWRITE_COUNT <= 4:

            raise ValueError(
                "Invalid query rewrite count."
            )

    def rewrite(self, query: str) -> list[str]:

        query = query.strip()

        if not query:

            raise ValueError("Empty search query.")

        if (
            self.embeddings.count_tokens(query)
            > self.embeddings.max_tokens
        ):

            raise ValueError(
                "Search query is too long."
            )

        queries = [query]

        if (
            not ENABLE_QUERY_REWRITING
            or QUERY_REWRITE_COUNT == 0
        ):

            return queries

        try:

            user_prompt = json.dumps({

                "original_query": query,

                "number_of_rewrites": (
                    QUERY_REWRITE_COUNT
                )
            })

            result = (
                self.llm.generate_structured_response(

                    user_prompt=user_prompt,

                    system_prompt=QUERY_REWRITE_PROMPT,

                    response_schema=QueryRewriteResult
                )
            )

            seen = {
                " ".join(query.casefold().split())
            }

            for rewritten in result.queries:

                rewritten = rewritten.strip()

                normalized = " ".join(
                    rewritten.casefold().split()
                )

                if not rewritten or normalized in seen:

                    continue

                if (
                    self.embeddings.count_tokens(rewritten)
                    > self.embeddings.max_tokens
                ):

                    continue

                queries.append(rewritten)

                seen.add(normalized)

                if len(queries) >= QUERY_REWRITE_COUNT + 1:

                    break

        except Exception as error:

            logger.warning(
                "Query rewriting failed: %s. "
                "Using original query.",
                type(error).__name__
            )

        return queries