from config import ENABLE_FOLLOWUP_RAG

from llm import LLMService

from rag.embeddings import EmbeddingService

from rag.vector_store import VectorStore

from rag.rag_service import RAGService

from agents.followup_agent import FollowupAgent

from audio.device_manager import AudioDeviceManager

from stt.whisper_service import WhisperService

from tts.tts_service import TTSService

from services.voice_interviewer_service import (
    VoiceInterviewerService
)

from services.persistent_runner import (
    PersistentInterviewRunner
)

from services.database_sync_service import (
    DatabaseSyncService
)

from database.connection import (
    initialize_database
)

from database.repository import (
    InterviewRepository
)

from memory.checkpoint_manager import (
    create_checkpointer
)

from main_agent import (
    select_interview,
    display_progress
)

from main_persistent import (
    display_history,
    select_execution,
    view_evaluations
)


# ==========================================
# Configure Interviewer Voice
# ==========================================

def configure_voice(interviewer):

    tts = interviewer.tts

    while True:

        print("\nVOICE SETTINGS")

        print("-" * 60)

        print("1. List available voices")

        print("2. Select voice")

        print("3. Change speaking rate")

        print("4. Change volume")

        print("5. Preview voice")

        print("6. View current settings")

        print("7. Toggle interviewer voice")

        print("8. Toggle automatic question playback")

        print("0. Back")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                tts.display_voices()

            elif choice == "2":

                tts.select_voice()

                print("Voice updated.")

            elif choice == "3":

                rate = int(

                    input(
                        "Speaking rate (80-300): "
                    )
                )

                tts.set_rate(rate)

            elif choice == "4":

                volume = float(

                    input(
                        "Volume (0.0-1.0): "
                    )
                )

                tts.set_volume(volume)

            elif choice == "5":

                tts.speak(

                    "Hello. I am your AI interviewer. "

                    "Let us begin your technical interview."
                )

            elif choice == "6":

                print(tts.get_settings())

                print(

                    "Voice enabled:",

                    interviewer.enabled
                )

                print(

                    "Automatic playback:",

                    interviewer.auto_speak
                )

            elif choice == "7":

                print(

                    "Voice enabled:",

                    interviewer.toggle_voice()
                )

            elif choice == "8":

                interviewer.auto_speak = (

                    not interviewer.auto_speak
                )

                print(

                    "Automatic playback:",

                    interviewer.auto_speak
                )

            elif choice == "0":

                return

            else:

                print("Invalid option.")

        except Exception as error:

            print("Voice settings error:", error)


# ==========================================
# Conduct Voice Interview
# ==========================================

def conduct_voice_interview(
    runner,
    result,
    interviewer,
    device_manager,
    device_id,
    resumed=False
):

    execution_id = result["execution_id"]

    print("\nExecution ID:", execution_id)

    interviewer.reset()

    try:

        interviewer.welcome(
            resumed=resumed
        )

        while result["status"] == "in_progress":

            question = result["current_question"]

            if question is None:

                raise RuntimeError(
                    "No active interview question."
                )

            print("\n" + "=" * 60)

            if question["question_kind"] == "followup":

                print(

                    f'QUESTION {question["sequence"]} '

                    f'- FOLLOW-UP '

                    f'{question["followup_number"]}'
                )

            else:

                print(

                    f'QUESTION {question["sequence"]} '

                    f'OF '

                    f'{result["progress"]["total_questions"]}'
                )

            print("=" * 60)

            print("\nAI Interviewer:")

            print(question["question"])

            # ==================================
            # Speak Current Question
            # ==================================

            interviewer.speak_question(

                execution_id,

                question
            )

            # ==================================
            # Candidate Input
            # ==================================

            print("\nINPUT OPTIONS")

            print("/voice    - Record voice answer")

            print("/repeat   - Repeat question")

            print("/settings - Configure interviewer voice")

            print("/mute     - Toggle interviewer voice")

            print("/mic      - Change microphone")

            print("/skip     - Skip question")

            print("/pause    - Pause interview")

            print("/exit     - Cancel interview")

            print("Or type your answer directly.")

            user_input = input(

                "\nYour answer or command: "

            ).strip()

            command = user_input.lower()

            metadata = None

            transcript = None

            # ==================================
            # Repeat Question
            # ==================================

            if command == "/repeat":

                if not interviewer.enabled:

                    print(

                        "Interviewer voice is disabled. "

                        "Use /mute to enable it."
                    )

                else:

                    interviewer.speak_question(

                        execution_id,

                        question,

                        force=True
                    )

                continue

            # ==================================
            # Voice Settings
            # ==================================

            if command == "/settings":

                configure_voice(interviewer)

                continue

            # ==================================
            # Toggle Voice
            # ==================================

            if command == "/mute":

                enabled = (
                    interviewer.toggle_voice()
                )

                print("Voice enabled:", enabled)

                continue

            # ==================================
            # Pause Interview
            # ==================================

            if command == "/pause":

                runner.save_session(
                    execution_id
                )

                print("\nInterview paused.")

                return device_id

            # ==================================
            # Change Microphone
            # ==================================

            if command == "/mic":

                try:

                    device_id = (
                        device_manager.select_device()
                    )

                except Exception as error:

                    print(

                        "Microphone selection failed:",

                        error
                    )

                continue

            # ==================================
            # Capture Voice Answer
            # ==================================

            if command == "/voice":

                try:

                    if device_id is None:

                        device_id = (

                            device_manager
                            .resolve_device()
                        )

                    answer, metadata, transcript = (

                        interviewer.capture_voice_answer(

                            device_id
                        )
                    )

                    if answer is None:

                        print("Voice input cancelled.")

                        continue

                    action = "answer"

                except Exception as error:

                    print(

                        "\nVoice recording failed:",

                        type(error).__name__,

                        str(error)
                    )

                    print(

                        "Retry or type your answer."
                    )

                    continue

            # ==================================
            # Skip Question
            # ==================================

            elif command == "/skip":

                action = "skip"

                answer = ""

            # ==================================
            # Cancel Interview
            # ==================================

            elif command == "/exit":

                action = "cancel"

                answer = ""

            # ==================================
            # Text Answer
            # ==================================

            else:

                if not user_input:

                    print("Please provide an answer.")

                    continue

                if user_input.startswith("/"):

                    print("Unknown command.")

                    continue

                action = "answer"

                answer = user_input

            # ==================================
            # Submit Answer to LangGraph
            # ==================================

            try:

                print("\nProcessing response...")

                result = runner.submit_response(

                    execution_id=execution_id,

                    question_id=question["question_id"],

                    action=action,

                    answer=answer
                )

            except Exception as error:

                print(

                    "Response submission failed:",

                    type(error).__name__,

                    str(error)
                )

                print(

                    "Inspect the saved interview "

                    "before submitting again."
                )

                return device_id

            # ==================================
            # Optional Transcript Storage
            # ==================================

            if (
                metadata is not None
                and transcript is not None
            ):

                try:

                    path = interviewer.save_transcript(

                        metadata=metadata,

                        transcript=transcript,

                        confirmed_text=answer,

                        execution_id=execution_id,

                        question_id=question[
                            "question_id"
                        ]
                    )

                    if path:

                        print(

                            "Transcript saved:",

                            path
                        )

                except Exception as error:

                    print(

                        "Optional transcript save failed:",

                        str(error)
                    )

            display_progress(result)

    except (KeyboardInterrupt, EOFError):

        print("\nInterview interrupted.")

    finally:

        try:

            runner.save_session(
                execution_id
            )

        except Exception as error:

            print(

                "Session synchronization failed:",

                str(error)
            )

    result = runner.get_public_status(
        execution_id
    )

    print(

        "\nInterview status:",

        result["status"]
    )

    display_progress(result)

    # ======================================
    # Interview Completion
    # ======================================

    if result["status"] == "completed":

        interviewer.complete_interview()

        print(

            "\nRun main_evaluation.py "

            "to evaluate the interview."
        )

    elif result["status"] == "cancelled":

        print("\nInterview cancelled.")

    return device_id


# ==========================================
# Voice Interview Menu
# ==========================================

def run_menu(
    runner,
    interviewer,
    device_manager
):

    repository = InterviewRepository()

    sync_service = DatabaseSyncService()

    device_id = None

    print(

        "\nRecovered checkpoint sessions:",

        runner.recover_checkpoints()
    )

    while True:

        print("\n" + "=" * 60)

        print("VOICE AI INTERVIEW MENU")

        print("=" * 60)

        print("1. Start new voice interview")

        print("2. Resume unfinished interview")

        print("3. List microphones")

        print("4. Select microphone")

        print("5. View interview history")

        print("6. View evaluation history")

        print("7. View database statistics")

        print("8. Sync existing JSON data")

        print("9. Configure interviewer voice")

        print("10. List audio output devices")

        print("0. Exit")

        choice = input(

            "\nSelect option: "

        ).strip()

        try:

            if choice == "1":

                plan = select_interview()

                if plan is not None:

                    result = runner.start_interview(
                        plan
                    )

                    device_id = (

                        conduct_voice_interview(

                            runner,

                            result,

                            interviewer,

                            device_manager,

                            device_id,

                            resumed=False
                        )
                    )

            elif choice == "2":

                records = (

                    runner.list_resumable_interviews()
                )

                execution_id = select_execution(
                    records
                )

                if execution_id is not None:

                    result = runner.resume_interview(
                        execution_id
                    )

                    device_id = (

                        conduct_voice_interview(

                            runner,

                            result,

                            interviewer,

                            device_manager,

                            device_id,

                            resumed=True
                        )
                    )

            elif choice == "3":

                device_manager.display_microphones()

            elif choice == "4":

                device_id = (

                    device_manager.select_device()
                )

                print(

                    "Selected microphone:",

                    device_id
                )

            elif choice == "5":

                display_history(

                    repository.list_executions()
                )

            elif choice == "6":

                view_evaluations(repository)

            elif choice == "7":

                statistics = (

                    repository.get_statistics()
                )

                for key, value in statistics.items():

                    print(f"{key}: {value}")

            elif choice == "8":

                print(
                    sync_service.sync_all()
                )

                runner.recover_checkpoints()

            elif choice == "9":

                configure_voice(interviewer)

            elif choice == "10":

                interviewer.player.display_output_devices()

            elif choice == "0":

                break

            else:

                print("Invalid option.")

        except Exception as error:

            print(

                "\nOperation failed:",

                type(error).__name__,

                str(error)
            )


# ==========================================
# Main Application
# ==========================================

def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("VOICE INTERVIEW - STT + TTS")

    print("=" * 60)

    print("\nSpeech recognition: Faster Whisper")

    print("Speech synthesis: Local pyttsx3")

    print("Interview intelligence: OpenAI")

    print("Conversation memory: SQLite")

    print("Docker required: No")

    print(

        "\nMicrophone audio is transcribed locally."

        "\nConfirmed answers may be sent to OpenAI."

        "\nUse fictional data. API charges may apply."
    )

    consent = input(

        "\nContinue? (yes/no): "

    ).strip().lower()

    if consent != "yes":

        return

    llm = None

    vector_store = None

    rag_service = None

    interviewer = None

    try:

        whisper = WhisperService()

        tts = TTSService()

        device_manager = AudioDeviceManager()

        interviewer = VoiceInterviewerService(

            tts_service=tts,

            whisper_service=whisper
        )

        initialize_database()

        llm = LLMService()

        # ==================================
        # Initialize Advanced RAG
        # ==================================

        if ENABLE_FOLLOWUP_RAG:

            try:

                embeddings = EmbeddingService()

                vector_store = VectorStore(
                    embeddings
                )

                vector_store.check_connection()

                vector_store.initialize_collections()

                rag_service = RAGService(

                    llm=llm,

                    embeddings=embeddings,

                    vector_store=vector_store
                )

            except Exception as error:

                print(

                    "RAG initialization unavailable:",

                    type(error).__name__
                )

                print(

                    "Continuing without follow-up RAG."
                )

                if vector_store is not None:

                    vector_store.close()

                    vector_store = None

        # ==================================
        # Initialize Follow-up Agent
        # ==================================

        followup_agent = FollowupAgent(

            llm=llm,

            rag_service=rag_service
        )

        # ==================================
        # Persistent LangGraph Checkpoints
        # ==================================

        with create_checkpointer() as checkpointer:

            runner = PersistentInterviewRunner(

                followup_agent,

                checkpointer
            )

            run_menu(

                runner,

                interviewer,

                device_manager
            )

    except (KeyboardInterrupt, EOFError):

        print("\nApplication stopped.")

    except Exception as error:

        print(

            "Application error:",

            type(error).__name__,

            str(error)
        )

    finally:

        if interviewer is not None:

            try:

                interviewer.close()

            except Exception as error:

                print("Voice cleanup error:", error)

        if vector_store is not None:

            vector_store.close()

        if llm is not None:

            llm.close()

        print("\nApplication closed.")


if __name__ == "__main__":

    main()