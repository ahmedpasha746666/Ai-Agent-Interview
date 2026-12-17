from math import gcd

import numpy as np

from scipy.signal import resample_poly

from config import (
    SAMPLE_RATE,
    MIN_RECORD_DURATION,
    AUDIO_SILENCE_THRESHOLD
)

from schemas.speech import AudioMetadata


class AudioPreprocessor:

    # ======================================
    # Convert Audio to Mono
    # ======================================

    @staticmethod
    def convert_to_mono(
        audio: np.ndarray
    ) -> np.ndarray:

        audio = np.asarray(
            audio,
            dtype=np.float32
        )

        if audio.ndim == 2:

            audio = np.mean(
                audio,
                axis=1
            )

        elif audio.ndim != 1:

            raise ValueError(
                "Invalid audio dimensions."
            )

        return audio

    # ======================================
    # Resample Audio
    # ======================================

    @staticmethod
    def resample_audio(
        audio: np.ndarray,
        original_rate: int,
        target_rate: int = SAMPLE_RATE
    ) -> np.ndarray:

        if original_rate <= 0 or target_rate <= 0:

            raise ValueError(
                "Invalid sample rate."
            )

        if original_rate == target_rate:

            return audio.astype(np.float32)

        divisor = gcd(
            original_rate,
            target_rate
        )

        up = target_rate // divisor

        down = original_rate // divisor

        result = resample_poly(

            audio,

            up,

            down
        )

        return result.astype(np.float32)

    # ======================================
    # Calculate Audio RMS
    # ======================================

    @staticmethod
    def calculate_rms(
        audio: np.ndarray
    ) -> float:

        if audio.size == 0:

            return 0.0

        return float(

            np.sqrt(

                np.mean(
                    np.square(audio)
                )
            )
        )

    # ======================================
    # Process Recorded Audio
    # ======================================

    def process(
        self,
        audio: np.ndarray,
        original_rate: int,
        device_id: int
    ) -> tuple[np.ndarray, AudioMetadata]:

        if audio.size == 0:

            raise ValueError(
                "Audio is empty."
            )

        if not np.isfinite(audio).all():

            raise ValueError(
                "Audio contains invalid samples."
            )

        # 1. Convert to mono.

        audio = self.convert_to_mono(audio)

        # 2. Convert to Whisper sample rate.

        audio = self.resample_audio(

            audio,

            original_rate,

            SAMPLE_RATE
        )

        # 3. Remove DC offset.

        audio = audio - np.mean(audio)

        # 4. Prevent invalid amplitudes.

        audio = np.clip(
            audio,
            -1.0,
            1.0
        )

        duration = (
            len(audio) / SAMPLE_RATE
        )

        if duration < MIN_RECORD_DURATION:

            raise ValueError(
                "Recording is too short."
            )

        # 5. Calculate signal properties.

        rms = self.calculate_rms(audio)

        peak = float(
            np.max(np.abs(audio))
        )

        # 6. Detect low-energy audio.

        is_silent = (
            rms < AUDIO_SILENCE_THRESHOLD
        )

        metadata = AudioMetadata(

            device_id=device_id,

            original_sample_rate=original_rate,

            processed_sample_rate=SAMPLE_RATE,

            channels=1,

            duration_seconds=round(
                duration, 3
            ),

            rms=round(rms, 6),

            peak_amplitude=round(peak, 6),

            is_silent=is_silent
        )

        return (

            np.ascontiguousarray(
                audio,
                dtype=np.float32
            ),

            metadata
        )