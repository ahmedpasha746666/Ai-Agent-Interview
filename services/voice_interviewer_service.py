import logging
from pathlib import Path

from config import (
    ENABLE_TTS,
    TTS_AUTO_SPEAK,
    TTS_SPEAK_WELCOME,
    TTS_SPEAK_COMPLETION,
    SAVE_GENERATED_AUDIO
)

from audio.player import AudioPlayer

from stt.whisper_service import WhisperService

from tts.tts_service import TTSService

from services.voice_answer_service import (
    VoiceAnswerService
)


logger = logging.getLogger(__name__)


class VoiceInterviewerService:

    def __init__(
        self,
        tts_service: TTSService,
        whisper_service: WhisperService
    ):

        self.tts = tts_service

        self.whisper = whisper_service

        self.player = AudioPlayer()

        self.voice_answer_service = (
            VoiceAnswerService(
                whisper_service
            )
        )

        self.enabled = ENABLE_TTS

        self.auto_speak = TTS_AUTO_SPEAK

        self.last_question_key = None

    # ======================================
    # Speak Interviewer Message
    # ======================================

    def speak_message(
        self,
        text: str
    ) -> bool:

        if not self.enabled:

            return False

        try:

            if SAVE_GENERATED_AUDIO:

                result = self.tts.generate_audio(
                    text
                )

                self.player.play_file(
                    result.audio_path
                )

                print(

                    "Generated audio:",

                    result.audio_path
                )

            else:

                self.tts.speak(text)

            return True

        except Exception as error:

            logger.warning(

                "TTS operation failed: %s",

                type(error).__name__
            )

            print("\nVoice playback unavailable.")

            print("Reason:", str(error))

            print(

                "Continuing with text questions."
            )

            return False

    # ======================================
    # Welcome Message
    # ======================================

    def welcome(self, resumed: bool = False):

        if not TTS_SPEAK_WELCOME:

            return

        if resumed:

            message = (

                "Welcome back. "

                "We will continue your interview "

                "from the saved question."
            )

        else:

            message = (

                "Welcome to your AI interview. "

                "Please listen to each question "

                "and provide your answer. "

                "You can answer using voice or text."
            )

        print("\nAI Interviewer:", message)

        self.speak_message(message)

    # ======================================
    # Speak Interview Question
    # ======================================

    def speak_question(
        self,
        execution_id: str,
        question: dict,
        force: bool = False
    ) -> bool:

        question_key = (

            execution_id,

            question["question_id"]
        )

        if not force:

            if not self.auto_speak:

                return False

            if (
                question_key
                == self.last_question_key
            ):

                return False

        text = question["question"]

        if question.get(
            "question_kind"
        ) == "followup":

            message = (

                "Here is a follow-up question. "

                + text
            )

        else:

            message = text

        success = self.speak_message(
            message
        )

        if success:

            self.last_question_key = (
                question_key
            )

        return success

    # ======================================
    # Record Candidate Answer
    # ======================================

    def capture_voice_answer(
        self,
        device_id: int
    ):

        # Stop any remaining speaker playback
        # before starting microphone capture.

        self.player.stop()

        self.tts.stop()

        self.whisper.load_model()

        return (

            self.voice_answer_service
            .get_voice_answer(device_id)
        )

    # ======================================
    # Save Transcript
    # ======================================

    def save_transcript(
        self,
        metadata,
        transcript,
        confirmed_text,
        execution_id,
        question_id
    ):

        return (

            self.voice_answer_service
            .save_transcript(

                metadata=metadata,

                transcript=transcript,

                confirmed_text=confirmed_text,

                execution_id=execution_id,

                question_id=question_id
            )
        )

    # ======================================
    # Toggle Interviewer Voice
    # ======================================

    def toggle_voice(self) -> bool:

        self.enabled = not self.enabled

        if not self.enabled:

            self.tts.stop()

            self.player.stop()

        return self.enabled

    # ======================================
    # Completion Message
    # ======================================

    def complete_interview(self):

        message = (

            "Thank you for completing the interview. "

            "Your answers have been recorded. "

            "You can now proceed to your "

            "interview evaluation."
        )

        print("\nAI Interviewer:", message)

        if TTS_SPEAK_COMPLETION:

            self.speak_message(message)

    # ======================================
    # Reset Question Playback Tracking
    # ======================================

    def reset(self):

        self.last_question_key = None

    # ======================================
    # Release Resources
    # ======================================

    def close(self):

        self.player.stop()

        self.tts.close()

        self.whisper.close()