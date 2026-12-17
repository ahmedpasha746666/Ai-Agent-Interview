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

from services.voice_pipeline_service import (
    VoicePipelineService
)

from services.persistent_runner import (
    PersistentInterviewRunner
)

from database.connection import (
    initialize_database
)

from database.repository import (
    InterviewRepository
)

from database.voice_repository import (
    VoiceRepository
)

from memory.checkpoint_manager import (
    create_checkpointer
)

from main_agent import (
    select_interview
)

from main_persistent import (
    display_history,
    select_execution,
    view_evaluations
)

from main_voice_interview import (
    configure_voice
)


# ==========================================
# Display Voice History
# ==========================================

def display_voice_history(
    repository
):

    execution_id = input(

        "\nEnter interview execution ID: "

    ).strip()

    history = repository.get_history(
        execution_id
    )

    if not history:

        print(
            "No voice records found."
        )

        return

    for index, record in enumerate(

        history,

        start=1
    ):

        print("\n" + "-" * 60)

        print("Turn:", index)

        print(
            "Turn ID:",
            record["turn_id"]
        )

        print(
            "Question ID:",
            record["question_id"]
        )

        print(
            "Question type:",
            record["question_kind"]
        )

        print(
            "Input mode:",
            record["input_mode"]
        )

        print(
            "Status:",
            record["status"]
        )

        print(
            "Audio duration:",
            record["audio_duration"]
        )

        print(
            "Stop reason:",
            record["stop_reason"]
        )

        print(
            "Retries:",
            record["retry_count"]
        )

        print(
            "Audio path:",
            record["audio_path"]
        )

        print(
            "Latency:",
            record["latency"]
        )


# ==========================================
# Display Voice Performance
# ==========================================

def display_statistics(
    repository
):

    execution_id = input(

        "\nEnter interview execution ID: "

    ).strip()

    statistics = repository.get_statistics(
        execution_id
    )

    print("\nVOICE INTERVIEW STATISTICS")

    print("=" * 60)

    for key, value in statistics.items():

        label = key.replace(
            "_",
            " "
        ).title()

        print(
            f"{label}: {value}"
        )


# ==========================================
# Main Application Menu
# ==========================================

def run_menu(
    runner,
    pipeline,
    interviewer,
    voice_repository,
    device_manager
):

    repository = InterviewRepository()

    print(

        "\nRecovered checkpoint sessions:",

        runner.recover_checkpoints()
    )

    while True:

        print("\n" + "=" * 60)

        print("AUTOMATIC VOICE INTERVIEW")

        print("=" * 60)

        print("1. Start new interview")

        print("2. Resume unfinished interview")

        print("3. List microphones")

        print("4. Select microphone")

        print("5. Configure interviewer voice")

        print("6. Toggle automatic voice mode")

        print("7. View interview history")

        print("8. View voice turn history")

        print("9. View voice performance statistics")

        print("10. View evaluation history")

        print("11. View VAD configuration")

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

                    print(

                        "\nExecution ID:",

                        result["execution_id"]
                    )

                    pipeline.run(
                        result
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

                    pipeline.run(

                        result,

                        resumed=True
                    )

            elif choice == "3":

                device_manager.display_microphones()

            elif choice == "4":

                device_id = (

                    device_manager.select_device()
                )

                pipeline.set_microphone(
                    device_id
                )

                print(

                    "Selected microphone:",

                    device_id
                )

            elif choice == "5":

                configure_voice(
                    interviewer
                )

            elif choice == "6":

                pipeline.auto_mode = (

                    not pipeline.auto_mode
                )

                print(

                    "Automatic voice mode:",

                    pipeline.auto_mode
                )

            elif choice == "7":

                display_history(

                    repository.list_executions()
                )

            elif choice == "8":

                display_voice_history(
                    voice_repository
                )

            elif choice == "9":

                display_statistics(
                    voice_repository
                )

            elif choice == "10":

                view_evaluations(
                    repository
                )

            elif choice == "11":

                print("\nVAD CONFIGURATION")

                print("-" * 60)

                settings = (

                    pipeline.settings.model_dump()
                )

                for key, value in settings.items():

                    print(
                        f"{key}: {value}"
                    )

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
# Initialize Complete Voice Pipeline
# ==========================================

def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("COMPLETE VOICE INTERVIEW PIPELINE")

    print("=" * 60)

    print("\nSTT: Faster Whisper")

    print("TTS: Local pyttsx3")

    print("VAD: RMS audio energy")

    print("Agent: LangGraph")

    print("LLM: OpenAI")

    print("Memory: Persistent SQLite")

    print("Docker required: No")

    print(

        "\nAudio is processed locally. "

        "\nTranscripts and interview data may be "

        "sent to OpenAI and stored in SQLite. "

        "\nUse fictional candidate data."
    )

    consent = input(

        "\nContinue? (yes/no): "

    ).strip().lower()

    if consent != "yes":

        return

    llm = None

    vector_store = None

    interviewer = None

    voice_repository = None

    rag_service = None

    try:

        # ==================================
        # Database Initialization
        # ==================================

        initialize_database()

        voice_repository = VoiceRepository()

        # ==================================
        # Initialize Voice Components
        # ==================================

        whisper = WhisperService()

        tts = TTSService()

        interviewer = VoiceInterviewerService(

            tts_service=tts,

            whisper_service=whisper
        )

        device_manager = AudioDeviceManager()

        # ==================================
        # Initialize LLM
        # ==================================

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

                    "RAG initialization failed:",

                    str(error)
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
        # Persistent Interview Runner
        # ==================================

        with create_checkpointer() as checkpointer:

            runner = PersistentInterviewRunner(

                followup_agent,

                checkpointer
            )

            pipeline = VoicePipelineService(

                runner=runner,

                interviewer=interviewer,

                repository=voice_repository
            )

            run_menu(

                runner=runner,

                pipeline=pipeline,

                interviewer=interviewer,

                voice_repository=voice_repository,

                device_manager=device_manager
            )

    except (KeyboardInterrupt, EOFError):

        print("\nApplication stopped.")

    except Exception as error:

        print(

            "\nApplication failed:",

            type(error).__name__,

            str(error)
        )

    finally:

        resources = [

            interviewer,

            voice_repository,

            vector_store,

            llm
        ]

        for resource in resources:

            if resource is not None:

                try:

                    resource.close()

                except Exception as error:

                    print(

                        "Cleanup failed:",

                        type(error).__name__
                    )

        print("\nApplication closed.")


if __name__ == "__main__":

    main()