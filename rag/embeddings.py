import numpy as np

from sentence_transformers import (
    SentenceTransformer
)

from utils.model_loading import load_cached_first

from config import (
    EMBEDDING_MODEL,
    EMBEDDING_DEVICE,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_NORMALIZE
)


class EmbeddingService:

    def __init__(self):

        if EMBEDDING_BATCH_SIZE <= 0:

            raise ValueError(
                "Embedding batch size must be positive."
            )

        print("Loading embedding model...")

        self.model_name = EMBEDDING_MODEL

        self.model = load_cached_first(
            lambda **options: SentenceTransformer(
                self.model_name,
                device=EMBEDDING_DEVICE,
                **options
            ),
            self.model_name
        )

        self.dimension = (
            self.model.get_sentence_embedding_dimension()
        )

        self.max_tokens = self.model.max_seq_length

        if not self.dimension or not self.max_tokens:

            raise RuntimeError(
                "Unable to determine model configuration."
            )

        print("Embedding model loaded successfully.")

        print("Model:", self.model_name)

        print("Dimension:", self.dimension)

        print("Maximum tokens:", self.max_tokens)

    # ======================================
    # Count Tokens
    # ======================================

    def count_tokens(self, text: str) -> int:

        tokens = self.model.tokenizer(
            text,
            add_special_tokens=True,
            truncation=False,
            verbose=False
        )

        return len(tokens["input_ids"])

    # ======================================
    # Prepare Embedding Text
    # ======================================

    def prepare_text(self, text: str) -> str:

        if not isinstance(text, str) or not text.strip():

            raise ValueError(
                "Embedding text cannot be empty."
            )

        token_count = self.count_tokens(text)

        if token_count <= self.max_tokens:

            return text

        # Preserve the beginning of long documents
        # for embedding while keeping full text in Qdrant.

        tokens = self.model.tokenizer(
            text,
            add_special_tokens=False,
            truncation=False,
            verbose=False
        )["input_ids"]

        special_tokens = (
            self.model.tokenizer
            .num_special_tokens_to_add(pair=False)
        )

        available_tokens = (
            self.max_tokens - special_tokens
        )

        prepared_text = self.model.tokenizer.decode(
            tokens[:available_tokens],
            skip_special_tokens=True
        )

        # Recheck after decoding and tokenization.

        while self.count_tokens(prepared_text) > self.max_tokens:

            available_tokens -= 1

            if available_tokens <= 0:

                raise ValueError(
                    "Unable to prepare embedding text."
                )

            prepared_text = self.model.tokenizer.decode(
                tokens[:available_tokens],
                skip_special_tokens=True
            )

        return prepared_text

    # ======================================
    # Generate Multiple Embeddings
    # ======================================

    def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        if not texts:

            return []

        prepared_texts = [
            self.prepare_text(text)
            for text in texts
        ]

        embeddings = self.model.encode(

            prepared_texts,

            batch_size=EMBEDDING_BATCH_SIZE,

            normalize_embeddings=EMBEDDING_NORMALIZE,

            convert_to_numpy=True,

            show_progress_bar=False
        )

        if embeddings.shape != (
            len(texts),
            self.dimension
        ):

            raise RuntimeError(
                "Unexpected embedding dimensions."
            )

        if not np.isfinite(embeddings).all():

            raise RuntimeError(
                "Invalid embedding values."
            )

        return embeddings.tolist()

    # ======================================
    # Generate Query Embedding
    # ======================================

    def embed_query(
        self,
        query: str
    ) -> list[float]:

        if not isinstance(query, str) or not query.strip():

            raise ValueError("Query cannot be empty.")

        if self.count_tokens(query) > self.max_tokens:

            raise ValueError(
                "Search query exceeds model token limit."
            )

        return self.embed_documents([query])[0]

    # ======================================
    # Model Information
    # ======================================

    def get_model_info(self) -> dict:

        return {

            "model": self.model_name,

            "dimension": self.dimension,

            "max_tokens": self.max_tokens,

            "device": EMBEDDING_DEVICE,

            "batch_size": EMBEDDING_BATCH_SIZE,

            "normalized": EMBEDDING_NORMALIZE
        }