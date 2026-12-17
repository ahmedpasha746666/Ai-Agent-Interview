import math
import time

from collections import deque
from dataclasses import dataclass

import numpy as np
import sounddevice as sd

from scipy.signal import resample_poly

from audio.vad import VoiceActivityDetector

from schemas.voice_pipeline import VADSettings


@dataclass
class RecordingResult:

    audio: np.ndarray

    sample_rate: int

    duration_seconds: float

    speech_seconds: float

    stop_reason: str


class SmartRecorder:

    def __init__(
        self,
        settings: VADSettings
    ):

        self.settings = settings

        self.vad = VoiceActivityDetector(
            settings
        )

        self.target_sample_rate = 16000

    # ======================================
    # Resolve Microphone Sample Rate
    # ======================================

    def get_sample_rate(
        self,
        device_id: int | None
    ) -> int:

        try:

            sd.check_input_settings(

                device=device_id,

                channels=1,

                dtype="float32",

                samplerate=16000
            )

            return 16000

        except (sd.PortAudioError, ValueError):

            device = sd.query_devices(
                device_id,
                kind="input"
            )

            sample_rate = int(
                device["default_samplerate"]
            )

            sd.check_input_settings(

                device=device_id,

                channels=1,

                dtype="float32",

                samplerate=sample_rate
            )

            return sample_rate

    # ======================================
    # Audio Preprocessing
    # ======================================

    def preprocess(
        self,
        audio: np.ndarray,
        sample_rate: int
    ) -> np.ndarray:

        audio = np.asarray(
            audio,
            dtype=np.float32
        ).reshape(-1)

        if audio.size == 0:

            raise ValueError(
                "No audio recorded."
            )

        if not np.isfinite(audio).all():

            raise ValueError(
                "Invalid audio samples."
            )

        # Remove DC offset.

        audio = audio - np.mean(audio)

        # Resample for Faster Whisper.

        if sample_rate != self.target_sample_rate:

            divisor = math.gcd(

                sample_rate,

                self.target_sample_rate
            )

            audio = resample_poly(

                audio,

                self.target_sample_rate // divisor,

                sample_rate // divisor
            )

        audio = np.clip(
            audio,
            -1.0,
            1.0
        )

        return np.ascontiguousarray(
            audio,
            dtype=np.float32
        )

    # ======================================
    # Automatic Voice Recording
    # ======================================

    def record(
        self,
        device_id: int | None = None,
        on_speech_start=None
    ) -> RecordingResult:

        sample_rate = self.get_sample_rate(
            device_id
        )

        frame_size = max(

            1,

            int(

                sample_rate

                * self.settings.frame_ms

                / 1000
            )
        )

        frame_seconds = (
            frame_size / sample_rate
        )

        pre_roll_frames = max(

            1,

            math.ceil(

                max(

                    self.settings.pre_roll_seconds,

                    self.settings.start_seconds

                ) / frame_seconds
            )
        )

        pre_roll = deque(
            maxlen=pre_roll_frames
        )

        recorded_frames = []

        speech_started = False

        consecutive_speech = 0.0

        silence_duration = 0.0

        speech_duration = 0.0

        recorded_duration = 0.0

        waiting_started = time.monotonic()

        stop_reason = "unknown"

        print("\nListening... Please speak.")

        with sd.InputStream(

            device=device_id,

            samplerate=sample_rate,

            channels=1,

            dtype="float32",

            blocksize=frame_size

        ) as stream:

            while True:

                frame, overflowed = stream.read(
                    frame_size
                )

                if overflowed:

                    raise RuntimeError(

                        "Microphone input overflow. "

                        "Please retry recording."
                    )

                frame = frame.reshape(-1).copy()

                active = self.vad.is_speech(
                    frame
                )

                # ==========================
                # Wait for Speech
                # ==========================

                if not speech_started:

                    pre_roll.append(
                        frame
                    )

                    if active:

                        consecutive_speech += (
                            frame_seconds
                        )

                    else:

                        consecutive_speech = 0.0

                    if (

                        consecutive_speech

                        >= self.settings.start_seconds
                    ):

                        speech_started = True

                        recorded_frames.extend(
                            pre_roll
                        )

                        recorded_duration = (

                            len(pre_roll)

                            * frame_seconds
                        )

                        speech_duration = (
                            consecutive_speech
                        )

                        print(
                            "Speech detected. Recording..."
                        )

                        if on_speech_start:

                            on_speech_start()

                        continue

                    if (

                        time.monotonic()

                        - waiting_started

                        >= self.settings.wait_timeout
                    ):

                        raise TimeoutError(

                            "No speech detected "

                            "within the waiting period."
                        )

                    continue

                # ==========================
                # Record Candidate Speech
                # ==========================

                recorded_frames.append(
                    frame
                )

                recorded_duration += (
                    frame_seconds
                )

                if active:

                    speech_duration += (
                        frame_seconds
                    )

                    silence_duration = 0.0

                else:

                    silence_duration += (
                        frame_seconds
                    )

                # ==========================
                # Maximum Duration
                # ==========================

                if (

                    recorded_duration

                    >= self.settings.max_record_seconds
                ):

                    stop_reason = "maximum_duration"

                    break

                # ==========================
                # Silence Detection
                # ==========================

                if (

                    silence_duration

                    >= self.settings.silence_seconds
                ):

                    stop_reason = "silence"

                    break

        if (

            speech_duration

            < self.settings.min_speech_seconds
        ):

            raise ValueError(

                "Detected speech is too short. "

                "Please provide a longer answer."
            )

        audio = np.concatenate(
            recorded_frames
        )

        # Remove excess trailing silence,
        # preserving a short natural ending.

        if stop_reason == "silence":

            trim_samples = int(

                max(
                    0.0,
                    silence_duration - 0.25
                )

                * sample_rate
            )

            if 0 < trim_samples < audio.size:

                audio = audio[:-trim_samples]

        audio = self.preprocess(

            audio,

            sample_rate
        )

        duration = (

            audio.size

            / self.target_sample_rate
        )

        print("\nRecording finished.")

        print("Stop reason:", stop_reason)

        print(
            f"Audio duration: {duration:.2f} seconds"
        )

        return RecordingResult(

            audio=audio,

            sample_rate=self.target_sample_rate,

            duration_seconds=round(duration, 3),

            speech_seconds=round(
                speech_duration, 3
            ),

            stop_reason=stop_reason
        )