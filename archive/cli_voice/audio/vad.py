import numpy as np

from schemas.voice_pipeline import VADSettings


class VoiceActivityDetector:

    def __init__(
        self,
        settings: VADSettings
    ):

        self.settings = settings

    # ======================================
    # Calculate Audio Energy
    # ======================================

    @staticmethod
    def calculate_rms(
        audio: np.ndarray
    ) -> float:

        if audio.size == 0:

            return 0.0

        audio = audio.astype(
            np.float64
        )

        if not np.isfinite(audio).all():

            raise ValueError(
                "Invalid audio samples."
            )

        rms = np.sqrt(
            np.mean(np.square(audio))
        )

        return float(rms)

    # ======================================
    # Detect Speech Activity
    # ======================================

    def is_speech(
        self,
        audio: np.ndarray
    ) -> bool:

        energy = self.calculate_rms(
            audio
        )

        return (
            energy >= self.settings.threshold
        )