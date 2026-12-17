import json

from pathlib import Path
from uuid import UUID

import soundfile as sf

from config import (
    SAMPLE_RATE,
    SAVE_AUDIO,
    SAVE_TRANSCRIPTS,
    RECORDINGS_DIR,
    TRANSCRIPTS_DIR,
    MIN_TRANSCRIPT_CHARACTERS,
    MAX_ANSWER_CHARACTERS,
    ENABLE_TRANSCRIPT_CONFIRMATION
)

from audio.recorder import AudioRecorder

from audio.preprocessing import AudioPreprocessor

from stt.whisper_service import WhisperService

from schemas.speech import (
    AudioMetadata,
    TranscriptionResult
)


class VoiceAnswerService:

    def __init__(
        self,
        whisper_service: WhisperService
    ):

        self.recorder = AudioRecorder()

        self.preprocessor = AudioPreprocessor()

        self.whisper = whisper_service

    # ======================================
    # Validate Transcript
    # ======================================

    @staticmethod
    def validate_transcript(
        text: str
    ) -> str:

        text = text.strip()

        if len(text) < MIN_TRANSCRIPT_CHARACTERS:

            raise ValueError(

                "No valid speech detected. "

                "Please record again."
            )

        if len(text) > MAX_ANSWER_CHARACTERS:

            raise ValueError(

                "Transcript exceeds the maximum "

                "answer length."
            )

        if not any(
            character.isalnum()
            for character in text
        ):

            raise ValueError(
                "Transcript contains no usable text."
            )

        return text

    # ======================================
    # Capture and Transcribe Voice
    # ======================================

    def capture_answer(
        self,
        device_id: int
    ) -> tuple[
        AudioMetadata,
        TranscriptionResult
    ]:

        audio, original_rate = (
            self.recorder.record(
                device_id
            )
        )

        processed_audio, metadata = (
            self.preprocessor.process(

                audio,

                original_rate,

                device_id
            )
        )

        if metadata.is_silent:

            raise ValueError(

                "Recording is too quiet. "

                "Check your microphone."
            )

        transcript = self.whisper.transcribe(

            processed_audio,

            metadata
        )

        self.validate_transcript(
            transcript.text
        )

        if SAVE_AUDIO:

            path = (

                RECORDINGS_DIR

                / f"{metadata.recording_id}.wav"
            )

            sf.write(

                str(path),

                processed_audio,

                SAMPLE_RATE,

                subtype="PCM_16"
            )

            metadata.audio_path = str(path)

        return metadata, transcript

    # ======================================
    # Display Transcript
    # ======================================

    @staticmethod
    def display_transcript(
        transcript: TranscriptionResult
    ):

        print("\n" + "=" * 60)

        print("TRANSCRIPTION RESULT")

        print("=" * 60)

        print("\nTranscript:")

        print(transcript.text)

        print("\nLanguage:", transcript.language)

        print(
            "Audio duration:",
            transcript.duration_seconds,
            "seconds"
        )

        print(
            "Processing time:",
            transcript.processing_seconds,
            "seconds"
        )

        print("Device:", transcript.device)

        print("Model:", transcript.model_name)

    # ======================================
    # Confirm or Correct Transcript
    # ======================================

    def confirm_transcript(
        self,
        transcript: TranscriptionResult
    ) -> tuple[str, str]:

        self.display_transcript(transcript)

        if not ENABLE_TRANSCRIPT_CONFIRMATION:

            return (

                "accept",

                self.validate_transcript(
                    transcript.text
                )
            )

        while True:

            print("\n1. Accept transcript")

            print("2. Edit transcript")

            print("3. Record again")

            print("4. Cancel voice input")

            choice = input(
                "\nSelect option: "
            ).strip()

            if choice == "1":

                return (

                    "accept",

                    self.validate_transcript(
                        transcript.text
                    )
                )

            elif choice == "2":

                corrected = input(

                    "\nEnter corrected transcript:\n"

                ).strip()

                try:

                    corrected = (
                        self.validate_transcript(
                            corrected
                        )
                    )

                    return "accept", corrected

                except ValueError as error:

                    print(error)

            elif choice == "3":

                return "retry", ""

            elif choice == "4":

                return "cancel", ""

            else:

                print("Invalid option.")

    # ======================================
    # Save Transcript Metadata
    # ======================================

    @staticmethod
    def save_transcript(
        metadata: AudioMetadata,
        transcript: TranscriptionResult,
        confirmed_text: str,
        execution_id: str | None = None,
        question_id: str | None = None
    ) -> Path | None:

        if not SAVE_TRANSCRIPTS:

            return None

        if execution_id is not None:

            execution_id = str(
                UUID(execution_id)
            )

        if question_id is not None:

            question_id = str(
                UUID(question_id)
            )

        directory = (

            TRANSCRIPTS_DIR

            / (
                execution_id
                if execution_id
                else "standalone"
            )
        )

        directory.mkdir(

            parents=True,

            exist_ok=True
        )

        data = {

            "execution_id": execution_id,

            "question_id": question_id,

            "audio_metadata": (
                metadata.model_dump(
                    mode="json"
                )
            ),

            "transcription": (
                transcript.model_dump(
                    mode="json"
                )
            ),

            "confirmed_text": confirmed_text,

            "was_edited": (

                confirmed_text
                != transcript.text
            )
        }

        path = (

            directory

            / f"{transcript.transcript_id}.json"
        )

        temporary_path = path.with_suffix(
            ".tmp"
        )

        temporary_path.write_text(

            json.dumps(

                data,

                indent=4,

                ensure_ascii=False,

                allow_nan=False
            ),

            encoding="utf-8"
        )

        temporary_path.replace(path)

        return path

    # ======================================
    # Complete Voice Input Operation
    # ======================================

    def get_voice_answer(
        self,
        device_id: int
    ) -> tuple[
        str | None,
        AudioMetadata | None,
        TranscriptionResult | None
    ]:

        while True:

            try:

                metadata, transcript = (
                    self.capture_answer(
                        device_id
                    )
                )

                action, text = (
                    self.confirm_transcript(
                        transcript
                    )
                )

                if action == "retry":

                    continue

                if action == "cancel":

                    return None, None, None

                return text, metadata, transcript

            except ValueError as error:

                print(
                    "\nVoice input error:",
                    error
                )

                retry = input(

                    "Record again? (yes/no): "

                ).strip().lower()

                if retry != "yes":

                    return None, None, None