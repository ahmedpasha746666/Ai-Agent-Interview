from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf

from config import TTS_PLAYBACK_DEVICE


class AudioPlayer:

    # ======================================
    # Resolve Output Device
    # ======================================

    @staticmethod
    def resolve_device() -> int | None:

        if (
            TTS_PLAYBACK_DEVICE.lower()
            == "default"
        ):

            return None

        device_id = int(
            TTS_PLAYBACK_DEVICE
        )

        device = sd.query_devices(
            device_id,
            kind="output"
        )

        if device["max_output_channels"] < 1:

            raise ValueError(
                "Invalid audio output device."
            )

        return device_id

    # ======================================
    # List Output Devices
    # ======================================

    @staticmethod
    def display_output_devices():

        print("\nAVAILABLE OUTPUT DEVICES")

        print("-" * 60)

        devices = sd.query_devices()

        for index, device in enumerate(devices):

            if device["max_output_channels"] > 0:

                print(

                    f'{index}: {device["name"]} '

                    f'({device["max_output_channels"]} '

                    f'channels)'
                )

    # ======================================
    # Play WAV Audio
    # ======================================

    def play_file(
        self,
        audio_path: str | Path
    ):

        path = Path(audio_path)

        if not path.is_file():

            raise FileNotFoundError(
                f"Audio file not found: {path}"
            )

        audio, sample_rate = sf.read(

            str(path),

            dtype="float32",

            always_2d=True
        )

        if audio.size == 0:

            raise ValueError(
                "Audio file is empty."
            )

        if not np.isfinite(audio).all():

            raise ValueError(
                "Audio contains invalid samples."
            )

        device_id = self.resolve_device()

        sd.check_output_settings(

            device=device_id,

            channels=audio.shape[1],

            samplerate=sample_rate,

            dtype="float32"
        )

        print("\nPlaying generated audio...")

        try:

            sd.play(

                audio,

                samplerate=sample_rate,

                device=device_id,

                blocking=True
            )

        finally:

            sd.stop()

    # ======================================
    # Stop Playback
    # ======================================

    @staticmethod
    def stop():

        sd.stop()