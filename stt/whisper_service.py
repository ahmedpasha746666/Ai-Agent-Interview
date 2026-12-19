import time
import logging
import re

import numpy as np

from faster_whisper import WhisperModel

from utils.model_loading import load_cached_first

from config import (
    WHISPER_MODEL_SIZE,
    WHISPER_DEVICE,
    WHISPER_COMPUTE_TYPE,
    WHISPER_CPU_FALLBACK,
    WHISPER_LANGUAGE,
    WHISPER_BEAM_SIZE,
    WHISPER_VAD_FILTER,
    WHISPER_MIN_SILENCE_MS,
    WHISPER_CPU_THREADS,
    WHISPER_MODEL_DIR
)

from schemas.speech import (
    AudioMetadata,
    TranscriptSegment,
    TranscriptionResult
)


logger = logging.getLogger(__name__)


def question_terms(question: str) -> str | None:
    """Give Whisper spelling hints from the spoken question only."""
    terms = []
    for match in re.finditer(r"(?<!\w)\.?[A-Za-z0-9]+(?:[./-][A-Za-z0-9]+)*[+#]*(?!\w)", question):
        word = match.group()
        if not 2 <= len(word) <= 32 or not any(c.isupper() for c in word):
            continue
        # Skip ordinary sentence starters, but keep acronyms and mixed case names.
        before = question[:match.start()].rstrip()
        if word.istitle() and (not before or before.endswith((".", "?", "!"))):
            continue
        if word not in terms:
            terms.append(word)
        if len(terms) == 10:
            break
    return ", ".join(terms) or None


class WhisperService:

    def __init__(self):

        self.model = None

        self.model_name = WHISPER_MODEL_SIZE

        self.device = WHISPER_DEVICE

        self.compute_type = WHISPER_COMPUTE_TYPE

    # ======================================
    # Load Whisper Model
    # ======================================

    def load_model(self):

        if self.model is not None:

            return

        print("\nLoading Faster Whisper model...")

        print("Model:", self.model_name)

        print("Device:", self.device)

        print("Compute type:", self.compute_type)

        try:

            self.model = self.create_model(
                self.device,
                self.compute_type
            )

        except Exception:

            if (
                self.device != "cpu"
                and WHISPER_CPU_FALLBACK
            ):

                self.load_cpu_model()

            else:

                raise

        print("Whisper model loaded successfully.")

    # ======================================
    # CPU Fallback
    # ======================================

    def load_cpu_model(self):

        print(
            "\nGPU initialization or inference failed."
        )

        print("Switching to CPU INT8 mode.")

        self.model = None

        self.device = "cpu"

        self.compute_type = "int8"

        self.model = self.create_model("cpu", "int8")

    # ======================================
    # Build Model
    # ======================================

    def create_model(self, device: str, compute_type: str):

        return load_cached_first(
            lambda **options: WhisperModel(
                self.model_name,
                device=device,
                compute_type=compute_type,
                cpu_threads=WHISPER_CPU_THREADS,
                download_root=str(WHISPER_MODEL_DIR),
                **options
            ),
            f"faster-whisper {self.model_name}"
        )

    # ======================================
    # Internal Transcription
    # ======================================

    def transcribe_audio(
        self,
        audio: np.ndarray,
        language: str | None = None,
        question: str = "",
    ):

        language = (language or WHISPER_LANGUAGE).strip()

        if language.lower() == "auto":

            language = None

        segments, info = self.model.transcribe(

            audio,

            language=language,

            beam_size=WHISPER_BEAM_SIZE,

            # Avoid repeated sampling passes on uncertain speech.
            temperature=0.0,
            hotwords=question_terms(question),

            task="transcribe",

            vad_filter=WHISPER_VAD_FILTER,

            vad_parameters={

                "min_silence_duration_ms":
                    WHISPER_MIN_SILENCE_MS
            },

            condition_on_previous_text=False
        )

        # Faster Whisper uses a generator.
        # Consume it here to execute inference.

        return list(segments), info

    # ======================================
    # Public Transcription Method
    # ======================================

    def transcribe(
        self,
        audio: np.ndarray,
        metadata: AudioMetadata,
        language: str | None = None,
        *,
        question: str = "",
    ) -> TranscriptionResult:

        if metadata.is_silent:

            raise ValueError(
                "Audio is too quiet. Record again."
            )

        if audio.ndim != 1:

            raise ValueError(
                "Whisper requires mono audio."
            )

        if metadata.processed_sample_rate != 16000:

            raise ValueError(
                "Whisper requires 16 kHz audio."
            )

        if not np.isfinite(audio).all():

            raise ValueError(
                "Invalid audio samples."
            )

        self.load_model()

        started_at = time.perf_counter()

        print("\nTranscribing audio...")

        try:

            segments, info = self.transcribe_audio(
                audio,
                language,
                question,
            )

        except Exception as error:

            if (
                self.device != "cpu"
                and WHISPER_CPU_FALLBACK
            ):

                logger.warning(

                    "GPU transcription failed: %s",

                    type(error).__name__
                )

                self.load_cpu_model()

                segments, info = (
                    self.transcribe_audio(audio, language, question)
                )

            else:

                raise

        transcript_segments = []

        texts = []

        for segment in segments:

            text = segment.text.strip()

            if not text:

                continue

            texts.append(text)

            transcript_segments.append(

                TranscriptSegment(

                    start=round(
                        float(segment.start), 3
                    ),

                    end=round(
                        float(segment.end), 3
                    ),

                    text=text,

                    average_log_probability=float(
                        segment.avg_logprob
                    ),

                    no_speech_probability=float(
                        segment.no_speech_prob
                    )
                )
            )

        full_text = " ".join(texts).strip()

        processing_time = (
            time.perf_counter() - started_at
        )

        return TranscriptionResult(

            recording_id=metadata.recording_id,

            text=full_text,

            language=info.language,

            language_probability=(
                float(info.language_probability)
                if info.language_probability is not None
                else None
            ),

            duration_seconds=(
                metadata.duration_seconds
            ),

            processing_seconds=round(
                processing_time, 3
            ),

            model_name=self.model_name,

            device=self.device,

            compute_type=self.compute_type,

            segments=transcript_segments
        )

    # ======================================
    # Release Model
    # ======================================

    def close(self):

        self.model = None
