from schemas.rag import (
    RetrievalRequest,
    RetrievalTarget
)


class RetrievalRouter:

    @staticmethod
    def route(
        request: RetrievalRequest
    ) -> list[RetrievalTarget]:

        mode = request.mode

        if mode in (
            "resume",
            "job_description",
            "interview"
        ):

            if not request.session_id:

                raise ValueError(
                    "Candidate session ID is required."
                )

        if mode == "resume":

            return [
                RetrievalTarget(
                    collection_type="candidates",
                    source_type="resume"
                )
            ]

        if mode == "job_description":

            return [
                RetrievalTarget(
                    collection_type="candidates",
                    source_type="job_description"
                )
            ]

        if mode == "technical":

            return [
                RetrievalTarget(
                    collection_type="questions"
                )
            ]

        if mode == "interview":

            return [

                RetrievalTarget(
                    collection_type="candidates",
                    source_type="resume"
                ),

                RetrievalTarget(
                    collection_type="candidates",
                    source_type="job_description"
                ),

                RetrievalTarget(
                    collection_type="questions"
                )
            ]

        if mode == "evaluation":

            if not request.question_id:

                raise ValueError(
                    "Question ID is required for evaluation."
                )

            return [
                RetrievalTarget(
                    collection_type="evaluations"
                )
            ]

        raise ValueError(
            f"Unsupported retrieval mode: {mode}"
        )