from config import SAVE_GENERATED_AUDIO

from tts.tts_service import TTSService

from audio.player import AudioPlayer


def main():

    print("=" * 60)

    print("ADVANCED AI INTERVIEW AGENT")

    print("LOCAL TEXT-TO-SPEECH")

    print("=" * 60)

    print("\nLocal speech synthesis: Yes")

    print("Docker required: No")

    print(

        "Automatic audio storage:",

        SAVE_GENERATED_AUDIO
    )

    tts = TTSService()

    player = AudioPlayer()

    last_audio_path = None

    try:

        tts.initialize()

        while True:

            print("\n" + "=" * 60)

            print("TEXT-TO-SPEECH MENU")

            print("=" * 60)

            print("1. List available voices")

            print("2. Select voice")

            print("3. Change speaking rate")

            print("4. Change volume")

            print("5. Speak custom text")

            print("6. Generate WAV file")

            print("7. Play last generated WAV")

            print("8. View current settings")

            print("9. List output devices")

            print("10. Speak sample interview question")

            print("0. Exit")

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

                    print("Speaking rate updated.")

                elif choice == "4":

                    volume = float(

                        input(
                            "Volume (0.0-1.0): "
                        )
                    )

                    tts.set_volume(volume)

                    print("Volume updated.")

                elif choice == "5":

                    text = input(

                        "\nEnter text to speak:\n"

                    )

                    result = tts.speak(text)

                    print(

                        "Speech operation time:",

                        result.processing_seconds,

                        "seconds"
                    )

                elif choice == "6":

                    text = input(

                        "\nEnter text for WAV generation:\n"

                    )

                    result = tts.generate_audio(
                        text
                    )

                    last_audio_path = (
                        result.audio_path
                    )

                    print(

                        "\nAudio saved:",

                        result.audio_path
                    )

                    print(

                        "Audio duration:",

                        result.duration_seconds,

                        "seconds"
                    )

                    print(

                        "Generation time:",

                        result.processing_seconds,

                        "seconds"
                    )

                elif choice == "7":

                    if last_audio_path is None:

                        print(

                            "Generate an audio file first."
                        )

                        continue

                    player.play_file(
                        last_audio_path
                    )

                elif choice == "8":

                    settings = tts.get_settings()

                    for key, value in settings.items():

                        print(f"{key}: {value}")

                elif choice == "9":

                    player.display_output_devices()

                elif choice == "10":

                    question = (

                        "Can you explain the difference "

                        "between an AI agent and "

                        "a traditional large language "

                        "model application?"
                    )

                    print("\nQuestion:", question)

                    tts.speak(question)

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

    except Exception as error:

        print(

            "\nTTS initialization failed:",

            str(error)
        )

    finally:

        player.stop()

        tts.close()

        print("\nApplication closed.")


if __name__ == "__main__":

    main()