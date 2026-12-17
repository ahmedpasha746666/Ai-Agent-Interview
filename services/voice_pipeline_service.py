import time

import soundfile as sf

from config import (
    AUTO_VOICE_MODE,
    VAD_THRESHOLD,
    VAD_FRAME_MS,
    VAD_START_SECONDS,
    VAD_SILENCE_SECONDS,
    VAD_MIN_SPEECH_SECONDS,
    VAD_WAIT_TIMEOUT,
    VAD_MAX_RECORD_SECONDS,
    VAD_PRE_ROLL_SECONDS,
    VOICE_MAX_RETRIES,
    VOICE_CONFIRM_TRANSCRIPT,
    VOICE_SAVE_RECORDINGS,
    VOICE_LANGUAGE,
    VOICE_PLAYBACK_SETTLE_SECONDS,
    RECORDINGS_DIR,
    MAX_ANSWER_CHARACTERS
)

from audio.smart_recorder import SmartRecorder

from schemas.voice_pipeline import (
    VoiceState,
    VADSettings,
    VoiceTurnRecord
)

from database.voice_repository import (
    VoiceRepository
)


class VoicePipelineService:

    def __init__(
        self,
        runner,
        interviewer,
        repository: VoiceRepository
    ):

        self.runner = runner

        self.interviewer = interviewer

        self.repository = repository

        self.state = VoiceState.IDLE

        self.auto_mode = AUTO_VOICE_MODE

        self.device_id = None

        self.settings = VADSettings(

            threshold=VAD_THRESHOLD,

            frame_ms=VAD_FRAME_MS,

            start_seconds=VAD_START_SECONDS,

            silence_seconds=VAD_SILENCE_SECONDS,

            min_speech_seconds=VAD_MIN_SPEECH_SECONDS,

            wait_timeout=VAD_WAIT_TIMEOUT,

            max_record_seconds=VAD_MAX_RECORD_SECONDS,

            pre_roll_seconds=VAD_PRE_ROLL_SECONDS
        )

        self.recorder = SmartRecorder(
            self.settings
        )

    # ======================================
    # Interview Lifecycle
    # ======================================

    def set_state(
        self,
        state: VoiceState
    ):

        self.state = state

        print(
            f"\n[VOICE STATE: {state.value.upper()}]"
        )

    # ======================================
    # Microphone Configuration
    # ======================================

    def set_microphone(
        self,
        device_id: int | None
    ):

        self.device_id = device_id

    # ======================================
    # Save Optional Candidate Audio
    # ======================================

    def save_recording(
        self,
        record,
        recording
    ) -> str | None:

        if not VOICE_SAVE_RECORDINGS:

            return None

        directory = (

            RECORDINGS_DIR

            / record.execution_id

            / record.question_id
        )

        directory.mkdir(

            parents=True,

            exist_ok=True
        )

        path = directory / (
            f"{record.turn_id}.wav"
        )

        sf.write(

            str(path),

            recording.audio,

            recording.sample_rate,

            subtype="PCM_16"
        )

        return str(path)

    # ======================================
    # Validate Candidate Answer
    # ======================================

    @staticmethod
    def validate_answer(
        answer: str
    ) -> str:

        answer = answer.strip()

        if not answer:

            raise ValueError(
                "Answer cannot be empty."
            )

        if len(answer) > MAX_ANSWER_CHARACTERS:

            raise ValueError(
                "Answer exceeds maximum length."
            )

        return answer

    # ======================================
    # Faster Whisper Transcription
    # ======================================

    def transcribe_audio(
        self,
        recording
    ) -> str:

        whisper = self.interviewer.whisper

        # Reuse the model initialized in Step 14.

        loaded_model = whisper.load_model()

        model = getattr(
            whisper,
            "model",
            None
        )

        if model is None:

            model = loaded_model

        if model is None or not hasattr(
            model, "transcribe"
        ):

            raise RuntimeError(

                "Faster Whisper model is unavailable. "

                "Check WhisperService.load_model()."
            )

        language = (

            None

            if VOICE_LANGUAGE.lower() == "auto"

            else VOICE_LANGUAGE
        )

        segments, info = model.transcribe(

            recording.audio,

            language=language,

            beam_size=5,

            vad_filter=True,

            condition_on_previous_text=False
        )

        # Faster Whisper returns a generator.
        # Consume it to finish transcription.

        transcript = " ".join(

            segment.text.strip()

            for segment in segments
        ).strip()

        return self.validate_answer(
            transcript
        )

    # ======================================
    # Speak Interview Question
    # ======================================

    def speak_question(
        self,
        execution_id,
        question,
        record,
        force=False
    ):

        self.set_state(
            VoiceState.SPEAKING
        )

        started = time.perf_counter()

        try:

            self.interviewer.speak_question(

                execution_id,

                question,

                force=force
            )

        finally:

            record.latency.tts_seconds += round(

                time.perf_counter() - started,

                3
            )

        # Allow speaker playback to settle.

        time.sleep(
            VOICE_PLAYBACK_SETTLE_SECONDS
        )

    # ======================================
    # Capture Voice Answer
    # ======================================

    def capture_answer(
        self,
        record
    ) -> str:

        self.interviewer.player.stop()

        self.interviewer.tts.stop()

        self.set_state(
            VoiceState.LISTENING
        )

        started = time.perf_counter()

        try:

            recording = self.recorder.record(

                device_id=self.device_id,

                on_speech_start=lambda: self.set_state(
                    VoiceState.RECORDING
                )
            )

        finally:

            record.latency.recording_seconds += round(

                time.perf_counter() - started,

                3
            )

        record.audio_duration = (
            recording.duration_seconds
        )

        record.detected_speech_seconds = (
            recording.speech_seconds
        )

        record.stop_reason = (
            recording.stop_reason
        )

        self.set_state(
            VoiceState.TRANSCRIBING
        )

        started = time.perf_counter()

        try:

            transcript = self.transcribe_audio(
                recording
            )

        finally:

            record.latency.stt_seconds += round(

                time.perf_counter() - started,

                3
            )

        record.original_transcript = (
            transcript
        )

        record.audio_path = self.save_recording(

            record,

            recording
        )

        return transcript

    # ======================================
    # Transcript Confirmation
    # ======================================

    def confirm_transcript(
        self,
        transcript
    ) -> tuple[str, str]:

        self.set_state(
            VoiceState.CONFIRMING
        )

        print("\nDetected transcript:")

        print("-" * 60)

        print(transcript)

        print("-" * 60)

        if not VOICE_CONFIRM_TRANSCRIPT:

            return "answer", transcript

        while True:

            print("\n1. Confirm answer")

            print("2. Edit transcript")

            print("3. Record again")

            print("4. Switch to text answer")

            print("5. Skip question")

            print("6. Pause interview")

            choice = input(
                "\nSelect option: "
            ).strip()

            if choice == "1":

                return "answer", transcript

            elif choice == "2":

                edited = input(

                    "\nEnter corrected transcript:\n"
                )

                try:

                    return (

                        "answer",

                        self.validate_answer(
                            edited
                        )
                    )

                except ValueError as error:

                    print(error)

            elif choice == "3":

                return "retry", ""

            elif choice == "4":

                return "text", ""

            elif choice == "5":

                return "skip", ""

            elif choice == "6":

                return "pause", ""

            else:

                print("Invalid option.")

    # ======================================
    # Text Input and Control Commands
    # ======================================

    def text_input(
        self
    ) -> tuple[str, str]:

        self.set_state(
            VoiceState.CONFIRMING
        )

        while True:

            print(

                "\nType an answer or use "

                "/voice, /repeat, /skip, "

                "/pause, /exit, /auto."
            )

            answer = input(
                "\nYour answer: "
            ).strip()

            command = answer.lower()

            commands = {

                "/voice": "voice",

                "/repeat": "repeat",

                "/skip": "skip",

                "/pause": "pause",

                "/exit": "cancel",

                "/auto": "auto"
            }

            if command in commands:

                return commands[command], ""

            if answer.startswith("/"):

                print("Unknown command.")

                continue

            try:

                return (

                    "answer",

                    self.validate_answer(answer)
                )

            except ValueError as error:

                print(error)

    # ======================================
    # Save Tracking Record
    # ======================================

    def save_turn(
        self,
        record
    ):

        self.repository.save_turn(
            record
        )

    # ======================================
    # Display Latency
    # ======================================

    @staticmethod
    def display_latency(
        record
    ):

        latency = record.latency

        print("\nVOICE TURN PERFORMANCE")

        print("-" * 45)

        print(

            "TTS:",

            latency.tts_seconds,

            "sec"
        )

        print(

            "Recording:",

            latency.recording_seconds,

            "sec"
        )

        print(

            "STT:",

            latency.stt_seconds,

            "sec"
        )

        print(

            "Confirmation:",

            latency.confirmation_seconds,

            "sec"
        )

        print(

            "Agent processing:",

            latency.agent_seconds,

            "sec"
        )

        print(

            "Total turn:",

            latency.total_seconds,

            "sec"
        )

    # ======================================
    # Submit Answer Safely
    # ======================================

    def submit_answer(
        self,
        record,
        action,
        answer
    ):

        self.set_state(
            VoiceState.PROCESSING
        )

        record.confirmed_transcript = (

            answer

            if action == "answer"

            else None
        )

        # Save intent before invoking LangGraph.

        record.status = "submitting"

        self.save_turn(record)

        started = time.perf_counter()

        try:

            result = self.runner.submit_response(

                execution_id=record.execution_id,

                question_id=record.question_id,

                action=action,

                answer=answer
            )

        except Exception as error:

            record.status = "submission_unknown"

            record.error_message = (
                type(error).__name__
            )

            raise

        finally:

            record.latency.agent_seconds += round(

                time.perf_counter() - started,

                3
            )

        if action == "answer":

            record.status = "submitted"

        elif action == "skip":

            record.status = "skipped"

        else:

            record.status = "cancelled"

        record.error_message = None

        return result

    # ======================================
    # Process One Interview Turn
    # ======================================

    def process_turn(
        self,
        result
    ):

        question = result["current_question"]

        if question is None:

            raise RuntimeError(
                "No active interview question."
            )

        execution_id = result["execution_id"]

        record = VoiceTurnRecord(

            execution_id=execution_id,

            question_id=question["question_id"],

            question_kind=question.get(
                "question_kind",
                "main"
            )
        )

        started = time.perf_counter()

        use_voice = self.auto_mode

        try:

            self.save_turn(record)

            print("\n" + "=" * 60)

            print(

                "QUESTION:",

                question["sequence"]
            )

            print(

                "TYPE:",

                record.question_kind
            )

            print("\n" + question["question"])

            print("=" * 60)

            self.speak_question(

                execution_id,

                question,

                record
            )

            while True:

                # ==========================
                # Automatic Voice Mode
                # ==========================

                if use_voice:

                    record.input_mode = "voice"

                    try:

                        transcript = (
                            self.capture_answer(
                                record
                            )
                        )

                        confirm_started = (
                            time.perf_counter()
                        )

                        try:

                            action, answer = (

                                self.confirm_transcript(
                                    transcript
                                )
                            )

                        finally:

                            record.latency.confirmation_seconds += round(

                                time.perf_counter()

                                - confirm_started,

                                3
                            )

                    except Exception as error:

                        self.set_state(
                            VoiceState.ERROR
                        )

                        record.error_message = (
                            type(error).__name__
                        )

                        print(

                            "\nVoice capture failed:",

                            str(error)
                        )

                        if (

                            record.retry_count

                            < max(0, VOICE_MAX_RETRIES)
                        ):

                            record.retry_count += 1

                            print(

                                "Retrying voice capture...",

                                record.retry_count
                            )

                            continue

                        print(

                            "Switching to text input."
                        )

                        use_voice = False

                        continue

                # ==========================
                # Manual Text Mode
                # ==========================

                else:

                    record.input_mode = "text"

                    action, answer = self.text_input()

                # ==========================
                # Voice Controls
                # ==========================

                if action == "retry":

                    record.retry_count += 1

                    use_voice = True

                    continue

                if action == "text":

                    use_voice = False

                    continue

                if action == "voice":

                    use_voice = True

                    continue

                if action == "auto":

                    self.auto_mode = (
                        not self.auto_mode
                    )

                    use_voice = self.auto_mode

                    print(

                        "Automatic voice mode:",

                        self.auto_mode
                    )

                    continue

                if action == "repeat":

                    self.speak_question(

                        execution_id,

                        question,

                        record,

                        force=True
                    )

                    continue

                # ==========================
                # Pause Interview
                # ==========================

                if action == "pause":

                    self.runner.save_session(
                        execution_id
                    )

                    record.status = "paused"

                    self.set_state(
                        VoiceState.PAUSED
                    )

                    return result, True

                # ==========================
                # Submit Candidate Answer
                # ==========================

                if action == "answer":

                    answer = self.validate_answer(
                        answer
                    )

                next_result = self.submit_answer(

                    record,

                    action,

                    answer
                )

                return next_result, False

        except (KeyboardInterrupt, EOFError):

            if record.status == "submitting":

                record.status = "submission_unknown"

            else:

                record.status = "interrupted"

            self.set_state(
                VoiceState.PAUSED
            )

            raise

        except Exception as error:

            if record.status not in {

                "submitting",

                "submission_unknown"
            }:

                record.status = "failed"

            record.error_message = (
                type(error).__name__
            )

            self.set_state(
                VoiceState.ERROR
            )

            raise

        finally:

            record.latency.total_seconds = round(

                time.perf_counter() - started,

                3
            )

            try:

                self.save_turn(record)

            except Exception as error:

                print(

                    "Voice metadata save failed:",

                    str(error)
                )

            self.display_latency(record)

    # ======================================
    # Run Complete Voice Interview
    # ======================================

    def run(
        self,
        result,
        resumed=False
    ):

        execution_id = result["execution_id"]

        self.set_state(
            VoiceState.IDLE
        )

        self.interviewer.reset()

        try:

            self.interviewer.welcome(
                resumed=resumed
            )

            while result["status"] == "in_progress":

                result, paused = self.process_turn(
                    result
                )

                if paused:

                    print(

                        "\nInterview paused. "

                        "Resume from the main menu."
                    )

                    return result

            if result["status"] == "completed":

                self.set_state(
                    VoiceState.COMPLETED
                )

                self.interviewer.complete_interview()

            elif result["status"] == "cancelled":

                self.set_state(
                    VoiceState.CANCELLED
                )

            return result

        except (KeyboardInterrupt, EOFError):

            self.set_state(
                VoiceState.PAUSED
            )

            print(

                "\nInterview interrupted. "

                "Check the saved session before resuming."
            )

            return self.runner.get_public_status(
                execution_id
            )

        except Exception as error:

            self.set_state(
                VoiceState.ERROR
            )

            print(

                "\nVoice pipeline stopped:",

                type(error).__name__,

                str(error)
            )

            print(

                "Inspect the persistent interview "

                "before retrying a submission."
            )

            return self.runner.get_public_status(
                execution_id
            )

        finally:

            try:

                self.runner.save_session(
                    execution_id
                )

            except Exception as error:

                print(

                    "Interview synchronization failed:",

                    str(error)
                )