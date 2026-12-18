import time
import logging

import numpy as np

from faster_whisper import WhisperModel

from config import (
    SAMPLE_RATE,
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

            self.model = WhisperModel(

                self.model_name,

                device=self.device,

                compute_type=self.compute_type,

                cpu_threads=WHISPER_CPU_THREADS,

                download_root=str(
                    WHISPER_MODEL_DIR
                )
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

        self.model = WhisperModel(

            self.model_name,

            device="cpu",

            compute_type="int8",

            cpu_threads=WHISPER_CPU_THREADS,

            download_root=str(
                WHISPER_MODEL_DIR
            )
        )

    # ======================================
    # Internal Transcription
    # ======================================

    def transcribe_audio(
        self,
        audio: np.ndarray,
        language: str | None = None
    ):

        language = (language or WHISPER_LANGUAGE).strip()

        if language.lower() == "auto":

            language = None

        segments, info = self.model.transcribe(

            audio,

            language=language,

            beam_size=WHISPER_BEAM_SIZE,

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
        language: str | None = None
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
                language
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
                    self.transcribe_audio(audio, language)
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