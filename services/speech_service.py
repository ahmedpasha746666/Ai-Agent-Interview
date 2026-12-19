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

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from pathlib import Path

from config import (
    GENERATED_AUDIO_DIR,
    TTS_RATE,
    TTS_VOICE_ID
)


logger = logging.getLogger(__name__)

CACHE_DIR = GENERATED_AUDIO_DIR / "cache"

TIMEOUT_SECONDS = 30


class SpeechSynthesisService:

    def __init__(self):

        self._start_worker()

        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ======================================
    # Worker Thread Helpers
    # ======================================

    def _start_worker(self):

        self._executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="tts"
        )

        self._tts = None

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

        executor = self._executor

        try:

            return executor.submit(function, *args).result(
                timeout=TIMEOUT_SECONDS
            )

        except TimeoutError:

            # The speech driver is stuck. Abandon that thread so
            # later questions are not blocked behind it.

            if self._executor is executor:

                logger.warning("Speech engine stalled; restarting it.")

                executor.shutdown(wait=False, cancel_futures=True)

                self._start_worker()

            raise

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

        # A prefetch may have finished this one while it was queued.

        if target.is_file() and target.stat().st_size > 0:

            return target

        tts = self._engine()

        try:

            tts.set_voice(voice_id)

            tts.set_rate(rate)

            result = tts.generate_audio(text)

        finally:

            # A pyttsx3 engine hangs when it is reused for a second
            # recording, so each one gets a new engine.

            tts.close()

            self._tts = None

        shutil.move(result.audio_path, target)

        return target

    @staticmethod
    def _plan(text: str, voice_id: str | None, rate: int | None):

        voice_id = (voice_id or TTS_VOICE_ID or "default").strip()

        rate = int(rate or TTS_RATE)

        if not 80 <= rate <= 300:

            raise ValueError("Speaking rate must be between 80 and 300.")

        key = hashlib.sha256(
            f"{voice_id}|{rate}|{text}".encode("utf-8")
        ).hexdigest()

        return voice_id, rate, CACHE_DIR / f"{key}.wav"

    def synthesize(
        self,
        text: str,
        voice_id: str | None = None,
        rate: int | None = None
    ) -> Path:

        voice_id, rate, target = self._plan(text, voice_id, rate)

        if target.is_file() and target.stat().st_size > 0:

            return target

        return self._run(self._synthesize, text, voice_id, rate, target)

    def prefetch(
        self,
        texts: list[str],
        voice_id: str | None = None,
        rate: int | None = None
    ):

        """Generate audio in the background so playback is instant later."""

        for text in texts:

            voice_id, rate, target = self._plan(text, voice_id, rate)

            if target.is_file() and target.stat().st_size > 0:

                continue

            future = self._executor.submit(
                self._synthesize, text, voice_id, rate, target
            )

            future.add_done_callback(self._log_prefetch)

    @staticmethod
    def _log_prefetch(future):

        error = future.exception() if not future.cancelled() else None

        if error is not None:

            logger.warning("Question audio prefetch failed: %s", error)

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
