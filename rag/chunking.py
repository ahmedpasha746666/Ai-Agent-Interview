from langchain_core.documents import Document

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from config import (
    CHUNK_SIZE,
    CHUNK_OVERLAP
)

from utils.id_utils import generate_chunk_id


class DocumentChunker:

    def __init__(
        self,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP
    ):

        if chunk_size <= 0:

            raise ValueError(
                "Chunk size must be positive."
            )

        if not 0 <= chunk_overlap < chunk_size:

            raise ValueError(
                "Invalid chunk overlap."
            )

        self.chunk_size = chunk_size

        self.chunk_overlap = chunk_overlap

        self.splitter = (
            RecursiveCharacterTextSplitter(

                chunk_size=self.chunk_size,

                chunk_overlap=self.chunk_overlap,

                length_function=len,

                separators=[
                    "\n\n",
                    "\n",
                    ". ",
                    " ",
                    ""
                ],

                add_start_index=True
            )
        )

    # ======================================
    # Split Resume and JD Documents
    # ======================================

    def split_document(
        self,
        document: Document
    ) -> list[Document]:

        source_type = document.metadata.get(
            "source_type"
        )

        if source_type not in (
            "resume",
            "job_description"
        ):

            raise ValueError(
                "Only resume and JD documents "
                "should be split by this method."
            )

        session_id = document.metadata.get(
            "session_id"
        )

        if not session_id:

            raise ValueError(
                "Missing session ID."
            )

        chunks = self.splitter.split_documents(
            [document]
        )

        for index, chunk in enumerate(chunks):

            chunk_id = generate_chunk_id(

                session_id,

                source_type,

                document.metadata["document_id"],

                str(index),

                chunk.page_content
            )

            chunk.id = chunk_id

            chunk.metadata.update({

                "chunk_id": chunk_id,

                "chunk_index": index,

                "total_chunks": len(chunks),

                "chunk_character_count": len(
                    chunk.page_content
                )
            })

        return chunks

    # ======================================
    # Split Multiple Documents
    # ======================================

    def split_documents(
        self,
        documents: list[Document]
    ) -> list[Document]:

        all_chunks = []

        for document in documents:

            chunks = self.split_document(
                document
            )

            all_chunks.extend(chunks)

        return all_chunks