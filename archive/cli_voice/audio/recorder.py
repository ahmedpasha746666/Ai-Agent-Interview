import math
import time
import msvcrt

import numpy as np
import sounddevice as sd

from config import (
    SAMPLE_RATE,
    AUDIO_CHANNELS,
    RECORD_DURATION
)

from audio.device_manager import (
    AudioDeviceManager
)


class AudioRecorder:

    def __init__(self):

        self.device_manager = AudioDeviceManager()

    # ======================================
    # Find Supported Recording Format
    # ======================================

    def resolve_sample_rate(
        self,
        device_id: int
    ) -> int:

        device = self.device_manager.validate_device(
            device_id
        )

        try:

            sd.check_input_settings(

                device=device_id,

                channels=AUDIO_CHANNELS,

                samplerate=SAMPLE_RATE,

                dtype="float32"
            )

            return SAMPLE_RATE

        except sd.PortAudioError:

            native_rate = int(
                device["default_samplerate"]
            )

            sd.check_input_settings(

                device=device_id,

                channels=AUDIO_CHANNELS,

                samplerate=native_rate,

                dtype="float32"
            )

            return native_rate

    # ======================================
    # Record Microphone Audio
    # ======================================

    def record(
        self,
        device_id: int,
        max_duration: int = RECORD_DURATION
    ) -> tuple[np.ndarray, int]:

        if max_duration <= 0:

            raise ValueError(
                "Recording duration must be positive."
            )

        sample_rate = self.resolve_sample_rate(
            device_id
        )

        max_samples = int(
            sample_rate * max_duration
        )

        buffer = np.empty(

            (max_samples, AUDIO_CHANNELS),

            dtype=np.float32
        )

        position = 0

        stream_status = []

        def callback(
            indata,
            frames,
            time_info,
            status
        ):

            nonlocal position

            if status:

                stream_status.append(str(status))

            remaining = max_samples - position

            count = min(
                frames,
                remaining
            )

            if count > 0:

                buffer[
                    position:position + count
                ] = indata[:count]

                position += count

            if position >= max_samples:

                raise sd.CallbackStop

        input(
            "\nPress Enter to start recording..."
        )

        print("\nRecording started.")

        print("Speak now.")

        print("Press Enter to stop.")

        print(
            f"Maximum duration: {max_duration} seconds"
        )

        started_at = time.monotonic()

        with sd.InputStream(

            device=device_id,

            samplerate=sample_rate,

            channels=AUDIO_CHANNELS,

            dtype="float32",

            callback=callback

        ) as stream:

            while stream.active:

                if msvcrt.kbhit():

                    key = msvcrt.getwch()

                    if key in ("\r", "\n"):

                        break

                    if key == "\x03":

                        raise KeyboardInterrupt

                elapsed = (
                    time.monotonic() - started_at
                )

                if elapsed >= max_duration + 1:

                    break

                time.sleep(0.05)

        audio = buffer[:position].copy()

        if audio.size == 0:

            raise RuntimeError(
                "No microphone audio was recorded."
            )

        duration = (
            len(audio) / sample_rate
        )

        print("\nRecording completed.")

        print(
            f"Duration: {duration:.2f} seconds"
        )

        print("Sample rate:", sample_rate)

        if stream_status:

            raise RuntimeError(

                "Audio recording reported a stream error: "

                + stream_status[0]
            )

        return audio, sample_rate