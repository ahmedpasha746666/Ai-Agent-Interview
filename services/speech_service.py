"""
Thread-safe text-to-speech for the API.

pyttsx3 (SAPI5 on Windows) is a COM object that must be
created and used on a single thread, so every operation
runs on one dedicated worker thread. Generated question
audio is cached by content so repeated plays are instant.
"""

import hashlib
import logging
import shutil

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from config import (
    GENERATED_AUDIO_DIR,
    TTS_RATE,
    TTS_VOICE_ID
)


logger = logging.getLogger(__name__)

CACHE_DIR = GENERATED_AUDIO_DIR / "cache"

TIMEOUT_SECONDS = 60


class SpeechSynthesisService:

    def __init__(self):

        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="tts"
        )

        self._tts = None

        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ======================================
    # Worker Thread Helpers
    # ======================================

    def _engine(self):

        # Runs on the worker thread.

        if self._tts is None:

            try:

                import comtypes

                comtypes.CoInitialize()

            except Exception:

                # Not on Windows or already initialized.

                pass

            from tts.tts_service import TTSService

            tts = TTSService()

            tts.initialize()

            self._tts = tts

        return self._tts

    def _run(self, function, *args):

        return self._executor.submit(function, *args).result(
            timeout=TIMEOUT_SECONDS
        )

    # ======================================
    # Voices
    # ======================================

    def _list_voices(self) -> list[dict]:

        return [
            voice.model_dump()
            for voice in self._engine().list_voices()
        ]

    def list_voices(self) -> list[dict]:

        return self._run(self._list_voices)

    # ======================================
    # Synthesis
    # ======================================

    def _synthesize(self, text: str, voice_id: str, rate: int, target: Path):

        tts = self._engine()

        tts.set_voice(voice_id)

        tts.set_rate(rate)

        result = tts.generate_audio(text)

        shutil.move(result.audio_path, target)

        return target

    def synthesize(
        self,
        text: str,
        voice_id: str | None = None,
        rate: int | None = None
    ) -> Path:

        voice_id = (voice_id or TTS_VOICE_ID or "default").strip()

        rate = int(rate or TTS_RATE)

        if not 80 <= rate <= 300:

            raise ValueError("Speaking rate must be between 80 and 300.")

        key = hashlib.sha256(
            f"{voice_id}|{rate}|{text}".encode("utf-8")
        ).hexdigest()

        target = CACHE_DIR / f"{key}.wav"

        if target.is_file() and target.stat().st_size > 0:

            return target

        return self._run(self._synthesize, text, voice_id, rate, target)

    # ======================================
    # Shutdown
    # ======================================

    def close(self):

        def release():

            if self._tts is not None:

                try:

                    self._tts.close()

                except Exception as error:

                    logger.warning("TTS close failed: %s", error)

                self._tts = None

        try:

            self._executor.submit(release).result(timeout=10)

        except Exception:

            pass

        self._executor.shutdown(wait=False)
