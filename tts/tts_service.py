import time
from pathlib import Path
from uuid import uuid4

import pyttsx3
import soundfile as sf

from config import (
    TTS_DRIVER,
    TTS_VOICE_ID,
    TTS_RATE,
    TTS_VOLUME,
    TTS_MAX_CHARACTERS,
    GENERATED_AUDIO_DIR
)

from schemas.tts import (
    TTSSettings,
    TTSResult
)

from tts.voice_manager import VoiceManager


class TTSService:

    def __init__(self):

        self.engine = None

        self.voice_manager = None

        self.settings = TTSSettings(

            voice_id=TTS_VOICE_ID,

            rate=TTS_RATE,

            volume=TTS_VOLUME
        )

    # ======================================
    # Initialize TTS Engine
    # ======================================

    def initialize(self):

        if self.engine is not None:

            return

        print("\nInitializing local TTS engine...")

        try:

            self.engine = pyttsx3.init(
                driverName=TTS_DRIVER
            )

            self.voice_manager = VoiceManager(
                self.engine
            )

            self.settings.voice_id = (
                self.voice_manager.resolve_voice(
                    self.settings.voice_id
                )
            )

            self.apply_settings()

        except Exception:

            self.close()

            raise

        print("TTS engine initialized.")

        print("Driver:", TTS_DRIVER)

        print("Speaking rate:", self.settings.rate)

        print("Volume:", self.settings.volume)

    # ======================================
    # Apply Voice Settings
    # ======================================

    def apply_settings(self):

        if self.engine is None:

            raise RuntimeError(
                "TTS engine is not initialized."
            )

        self.engine.setProperty(

            "voice",

            self.settings.voice_id
        )

        self.engine.setProperty(

            "rate",

            self.settings.rate
        )

        self.engine.setProperty(

            "volume",

            self.settings.volume
        )

    # ======================================
    # Validate Text
    # ======================================

    @staticmethod
    def validate_text(text: str) -> str:

        text = " ".join(
            text.split()
        ).strip()

        if not text:

            raise ValueError(
                "Speech text cannot be empty."
            )

        if len(text) > TTS_MAX_CHARACTERS:

            raise ValueError(
                "Speech text exceeds maximum length."
            )

        return text

    # ======================================
    # List Installed Voices
    # ======================================

    def list_voices(self):

        self.initialize()

        return self.voice_manager.list_voices()

    def display_voices(self):

        self.initialize()

        self.voice_manager.display_voices()

    # ======================================
    # Change Voice
    # ======================================

    def set_voice(self, voice_id: str):

        self.initialize()

        resolved_voice = (
            self.voice_manager.resolve_voice(
                voice_id
            )
        )

        self.settings = TTSSettings(

            voice_id=resolved_voice,

            rate=self.settings.rate,

            volume=self.settings.volume
        )

        self.apply_settings()

    def select_voice(self):

        self.initialize()

        voice_id = (
            self.voice_manager.select_voice()
        )

        self.set_voice(voice_id)

    # ======================================
    # Change Speaking Rate
    # ======================================

    def set_rate(self, rate: int):

        self.initialize()

        self.settings = TTSSettings(

            voice_id=self.settings.voice_id,

            rate=rate,

            volume=self.settings.volume
        )

        self.apply_settings()

    # ======================================
    # Change Volume
    # ======================================

    def set_volume(self, volume: float):

        self.initialize()

        self.settings = TTSSettings(

            voice_id=self.settings.voice_id,

            rate=self.settings.rate,

            volume=volume
        )

        self.apply_settings()

    # ======================================
    # Execute Speech Operation
    # ======================================

    def execute(self, enqueue):

        errors = []

        def on_error(name, exception):

            errors.append(str(exception))

        token = self.engine.connect(
            "error",
            on_error
        )

        try:

            enqueue()

            self.engine.runAndWait()

            if errors:

                raise RuntimeError(
                    errors[0]
                )

        except BaseException:

            self.engine.stop()

            raise

        finally:

            self.engine.disconnect(token)

    # ======================================
    # Speak Text Directly
    # ======================================

    def speak(self, text: str) -> TTSResult:

        text = self.validate_text(text)

        self.initialize()

        started_at = time.perf_counter()

        self.execute(

            lambda: self.engine.say(text)
        )

        elapsed = (
            time.perf_counter() - started_at
        )

        return TTSResult(

            text=text,

            voice_id=self.settings.voice_id,

            rate=self.settings.rate,

            volume=self.settings.volume,

            processing_seconds=round(
                elapsed, 3
            )
        )

    # ======================================
    # Generate WAV File
    # ======================================

    def generate_audio(
        self,
        text: str
    ) -> TTSResult:

        text = self.validate_text(text)

        self.initialize()

        speech_id = str(uuid4())

        audio_path = (

            GENERATED_AUDIO_DIR

            / f"{speech_id}.wav"
        )

        started_at = time.perf_counter()

        try:

            self.execute(

                lambda: self.engine.save_to_file(

                    text,

                    str(audio_path)
                )
            )

            # Allow the speech driver a short
            # period to finish writing the file.

            deadline = time.monotonic() + 3

            audio_info = None

            while time.monotonic() < deadline:

                try:

                    info = sf.info(
                        str(audio_path)
                    )

                    if (
                        info.frames > 0
                        and info.samplerate > 0
                        and info.format == "WAV"
                    ):

                        audio_info = info

                        break

                except (RuntimeError, OSError):

                    pass

                time.sleep(0.1)

            if audio_info is None:

                raise RuntimeError(

                    "TTS engine did not generate "

                    "a valid WAV file."
                )

            elapsed = (
                time.perf_counter() - started_at
            )

            return TTSResult(

                speech_id=speech_id,

                text=text,

                voice_id=self.settings.voice_id,

                rate=self.settings.rate,

                volume=self.settings.volume,

                audio_path=str(audio_path),

                duration_seconds=round(

                    audio_info.duration,

                    3
                ),

                processing_seconds=round(

                    elapsed,

                    3
                )
            )

        except BaseException:

            audio_path.unlink(
                missing_ok=True
            )

            raise

    # ======================================
    # Current Configuration
    # ======================================

    def get_settings(self) -> dict:

        return self.settings.model_dump()

    # ======================================
    # Stop Speech
    # ======================================

    def stop(self):

        if self.engine is not None:

            self.engine.stop()

    # ======================================
    # Release Resources
    # ======================================

    def close(self):

        try:

            self.stop()

        finally:

            self.voice_manager = None

            self.engine = None