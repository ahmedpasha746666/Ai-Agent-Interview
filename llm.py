import logging
import time

from typing import TypeVar

from openai import BadRequestError, OpenAI
from pydantic import BaseModel

from config import (
    OPENAI_API_KEY,
    LLM_MODEL,
    LLM_TIMEOUT,
    LLM_MAX_RETRIES,
    MAX_OUTPUT_TOKENS,
    MAX_INPUT_CHARACTERS,
    EXTRACTION_MAX_OUTPUT_TOKENS,
    LLM_REASONING_EFFORT,
    validate_config
)

from prompts.base_prompt import SYSTEM_PROMPT


logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMService:

    def __init__(self):

        validate_config()

        self.model = LLM_MODEL

        self.client = OpenAI(
            api_key=OPENAI_API_KEY,
            timeout=LLM_TIMEOUT,
            max_retries=LLM_MAX_RETRIES
        )

        # Hidden reasoning adds seconds to every call; keep it short.

        self._reasoning = (
            {"effort": LLM_REASONING_EFFORT}
            if LLM_REASONING_EFFORT
            else None
        )

    # ======================================
    # Send Request
    # ======================================

    def _send(self, method, **kwargs):

        """Call the API with the reasoning setting, dropping it if the model refuses it."""

        if self._reasoning is None:

            return method(**kwargs)

        try:

            return method(**kwargs, reasoning=self._reasoning)

        except BadRequestError as error:

            if "reasoning" not in str(error).lower():

                raise

            logger.warning(
                "Model %s does not accept reasoning effort %r; "
                "continuing without it.",
                self.model,
                self._reasoning["effort"]
            )

            self._reasoning = None

            return method(**kwargs)

    # ======================================
    # Validate Input
    # ======================================

    @staticmethod
    def validate_input(user_prompt: str):

        if not isinstance(user_prompt, str):
            raise TypeError("Prompt must be a string.")

        if not user_prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        if len(user_prompt) > MAX_INPUT_CHARACTERS:
            raise ValueError("Prompt exceeds input limit.")

    # ======================================
    # Validate Model Response
    # ======================================

    @staticmethod
    def validate_response(response):

        if response.status != "completed":
            raise RuntimeError(
                f"Response status: {response.status}"
            )

        for item in response.output:

            if item.type == "message":

                for content in item.content:

                    if content.type == "refusal":
                        raise RuntimeError(
                            "The model declined the request."
                        )

    # ======================================
    # Normal Text Response
    # ======================================

    def generate_response(
        self,
        user_prompt: str,
        system_prompt: str = SYSTEM_PROMPT
    ) -> dict:

        self.validate_input(user_prompt)

        start_time = time.perf_counter()

        response = self._send(
            self.client.responses.create,
            model=self.model,
            instructions=system_prompt,
            input=user_prompt,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            store=False
        )

        self.validate_response(response)

        answer = (response.output_text or "").strip()

        if not answer:
            raise RuntimeError("Empty LLM response.")

        usage = response.usage

        return {
            "response": answer,
            "model": response.model,
            "response_id": response.id,

            "input_tokens": (
                usage.input_tokens if usage else None
            ),

            "output_tokens": (
                usage.output_tokens if usage else None
            ),

            "total_tokens": (
                usage.total_tokens if usage else None
            ),

            "latency": round(
                time.perf_counter() - start_time, 3
            )
        }

    # ======================================
    # Structured Response
    # ======================================

    def generate_structured_response(
        self,
        user_prompt: str,
        system_prompt: str,
        response_schema: type[T]
    ) -> T:

        self.validate_input(user_prompt)

        if EXTRACTION_MAX_OUTPUT_TOKENS <= 0:
            raise ValueError(
                "Extraction token limit must be positive."
            )

        response = self._send(
            self.client.responses.parse,
            model=self.model,

            instructions=system_prompt,

            input=user_prompt,

            text_format=response_schema,

            max_output_tokens=(
                EXTRACTION_MAX_OUTPUT_TOKENS
            ),

            store=False
        )

        self.validate_response(response)

        parsed_output = response.output_parsed

        if parsed_output is None:
            raise RuntimeError(
                "No structured output was returned."
            )

        return parsed_output

    # ======================================
    # Close Connection
    # ======================================

    def close(self):

        self.client.close()