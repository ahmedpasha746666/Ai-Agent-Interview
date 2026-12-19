import json
import re
import time
import logging

from config import MAX_INPUT_CHARACTERS

from llm import LLMService

from schemas.rag import (
    RetrievalRequest,
    RAGResponse,
    GroundedAnswer
)

from rag.embeddings import EmbeddingService
from rag.vector_store import VectorStore

from rag.retrieval_router import RetrievalRouter
from rag.query_rewriter import QueryRewriter
from rag.retriever import IntelligentRetriever
from rag.reranker import DocumentReranker
from rag.context_builder import ContextBuilder

from prompts.rag_prompt import RAG_SYSTEM_PROMPT


logger = logging.getLogger(__name__)


class RAGService:

    def __init__(
        self,
        llm: LLMService,
        embeddings: EmbeddingService,
        vector_store: VectorStore
    ):

        self.llm = llm

        # Used by agents to fit queries within the
        # embedding model's token limit.

        self.embeddings = embeddings

        self.router = RetrievalRouter()

        self.query_rewriter = QueryRewriter(
            llm,
            embeddings
        )

        self.retriever = IntelligentRetriever(
            vector_store
        )

        self.reranker = DocumentReranker()

        self.context_builder = ContextBuilder()

    # ======================================
    # Retrieve and Prepare Context
    # ======================================

    def retrieve_context(
        self,
        request: RetrievalRequest,
        *,
        internal_evaluation: bool = False,
        rewrite: bool = True,
        rerank: bool = True
    ) -> dict:

        """
        rewrite=False skips the query-rewriting LLM call and
        rerank=False skips the cross-encoder: both are used where
        speed matters more than the last bit of ranking quality.
        """

        # Evaluation retrieval is internal only.

        if (
            request.mode == "evaluation"
            and not internal_evaluation
        ):

            raise PermissionError(
                "Evaluation retrieval is restricted."
            )

        self.router.route(request)

        # Exact evaluation lookup does not need
        # query rewriting or reranking.

        if request.mode == "evaluation" or not rewrite:

            queries = [request.query]

        else:

            queries = self.query_rewriter.rewrite(
                request.query
            )

        documents = self.retriever.retrieve(

            request=request,

            queries=queries
        )

        retrieved_count = len(documents)

        if request.mode == "evaluation":

            ranked_documents = documents

        elif not rerank:

            from config import RERANK_TOP_K

            ranked_documents = self.reranker.select_balanced(
                sorted(
                    documents,
                    key=lambda document: document.fusion_score,
                    reverse=True
                ),
                RERANK_TOP_K
            )

        else:

            try:

                ranked_documents = self.reranker.rerank(

                    query=request.query,

                    documents=documents
                )

            except Exception as error:

                logger.warning(
                    "Reranking failed: %s. "
                    "Using fusion ranking.",
                    type(error).__name__
                )

                ranked = sorted(

                    documents,

                    key=lambda document: (
                        document.fusion_score
                    ),

                    reverse=True
                )

                from config import RERANK_TOP_K

                ranked_documents = (
                    self.reranker.select_balanced(
                        ranked,
                        RERANK_TOP_K
                    )
                )

        context_result = self.context_builder.build(
            ranked_documents
        )

        return {

            "queries": queries,

            "retrieved_count": retrieved_count,

            "context": context_result.context,

            "sources": context_result.sources,

            "context_characters": (
                context_result.total_characters
            )
        }

    # ======================================
    # Generate Grounded Response
    # ======================================

    def answer(
        self,
        request: RetrievalRequest
    ) -> RAGResponse:

        start_time = time.perf_counter()

        if request.mode == "evaluation":

            raise PermissionError(
                "Evaluation references cannot be "
                "returned through the answer interface."
            )

        retrieval = self.retrieve_context(
            request
        )

        def build_response(
            answer: str,
            sources: list,
            insufficient_context: bool
        ) -> RAGResponse:

            return RAGResponse(

                query=request.query,

                mode=request.mode,

                rewritten_queries=retrieval["queries"],

                answer=answer,

                sources=sources,

                retrieved_count=(
                    retrieval["retrieved_count"]
                ),

                context_document_count=len(
                    retrieval["sources"]
                ),

                context_characters=(
                    retrieval["context_characters"]
                ),

                latency_seconds=round(
                    time.perf_counter() - start_time,
                    3
                ),

                insufficient_context=(
                    insufficient_context
                )
            )

        # No context: avoid unsupported generation.

        if not retrieval["context"]:

            return build_response(

                answer=(
                    "I could not find sufficient "
                    "information in the knowledge base."
                ),

                sources=[],

                insufficient_context=True
            )

        user_prompt = json.dumps({

            "retrieval_mode": request.mode,

            "user_query": request.query,

            "retrieved_context": json.loads(
                retrieval["context"]
            )
        }, ensure_ascii=False)

        if len(user_prompt) > MAX_INPUT_CHARACTERS:

            raise ValueError(
                "RAG input exceeds configured limit."
            )

        result = self.llm.generate_structured_response(

            user_prompt=user_prompt,

            system_prompt=RAG_SYSTEM_PROMPT,

            response_schema=GroundedAnswer
        )

        valid_source_ids = {

            source.citation_id

            for source in retrieval["sources"]
        }

        declared_ids = set(
            result.cited_source_ids
        )

        inline_ids = set(

            re.findall(
                r"\[(S\d+)\]",
                result.answer
            )
        )

        # Validate citation identifiers.

        invalid_citations = (

            (declared_ids | inline_ids)
            - valid_source_ids
        )

        if invalid_citations:

            raise ValueError(
                "LLM returned invalid source citations."
            )

        if declared_ids != inline_ids:

            raise ValueError(
                "Inline and declared citations do not match."
            )

        if not result.answer.strip():

            raise ValueError(
                "LLM returned an empty answer."
            )

        if (
            not result.insufficient_context
            and not declared_ids
        ):

            raise ValueError(
                "Grounded response is missing citations."
            )

        cited_sources = [

            source

            for source in retrieval["sources"]

            if source.citation_id in declared_ids
        ]

        return build_response(

            answer=result.answer,

            sources=cited_sources,

            insufficient_context=(
                result.insufficient_context
            )
        )