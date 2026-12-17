from audio.device_manager import (
    AudioDeviceManager
)

from stt.whisper_service import WhisperService

from services.voice_answer_service import (
    VoiceAnswerService
)

from config import (
    SAVE_AUDIO,
    SAVE_TRANSCRIPTS
)


def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("MICROPHONE AND SPEECH-TO-TEXT")

    print("=" * 60)

    print("\nLocal transcription: Yes")

    print("Save audio:", SAVE_AUDIO)

    print("Save transcripts:", SAVE_TRANSCRIPTS)

    print("Docker required: No")

    consent = input(

        "\nAllow microphone recording? (yes/no): "

    ).strip().lower()

    if consent != "yes":

        return

    whisper = WhisperService()

    device_manager = AudioDeviceManager()

    voice_service = VoiceAnswerService(
        whisper
    )

    device_id = None

    try:

        while True:

            print("\n" + "=" * 60)

            print("SPEECH-TO-TEXT MENU")

            print("=" * 60)

            print("1. List available microphones")

            print("2. Select microphone")

            print("3. Load Whisper model")

            print("4. Record and transcribe")

            print("0. Exit")

            choice = input(

                "\nSelect option: "

            ).strip()

            try:

                if choice == "1":

                    device_manager.display_microphones()

                elif choice == "2":

                    device_id = (
                        device_manager.select_device()
                    )

                    print(

                        "Selected microphone:",

                        device_id
                    )

                elif choice == "3":

                    whisper.load_model()

                elif choice == "4":

                    if device_id is None:

                        device_id = (
                            device_manager.resolve_device()
                        )

                    whisper.load_model()

                    text, metadata, transcript = (
                        voice_service.get_voice_answer(
                            device_id
                        )
                    )

                    if text is None:

                        print(
                            "Voice input cancelled."
                        )

                        continue

                    print("\nCONFIRMED ANSWER")

                    print(text)

                    path = (
                        voice_service.save_transcript(

                            metadata,

                            transcript,

                            text
                        )
                    )

                    if path:

                        print(
                            "\nTranscript saved:",
                            path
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

    except (KeyboardInterrupt, EOFError):

        print("\nApplication stopped.")

    finally:

        whisper.close()

        print("\nApplication closed.")


if __name__ == "__main__":

    main()