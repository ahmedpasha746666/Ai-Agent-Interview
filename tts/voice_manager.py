from schemas.tts import VoiceInfo


class VoiceManager:

    """
    Lists and resolves the voices installed for a
    pyttsx3 engine.
    """

    def __init__(self, engine):

        if engine is None:

            raise ValueError(
                "TTS engine is not initialized."
            )

        self.engine = engine

    # ======================================
    # Helpers
    # ======================================

    @staticmethod
    def _decode_languages(languages) -> list[str]:

        results = []

        for language in languages or []:

            if isinstance(language, bytes):

                language = language.decode(
                    "utf-8",
                    errors="ignore"
                )

            language = str(language).strip(
                "\x00\x05 "
            )

            if language:

                results.append(language)

        return results

    def _default_voice_id(self) -> str | None:

        try:

            return self.engine.getProperty("voice")

        except Exception:

            return None

    # ======================================
    # List Installed Voices
    # ======================================

    def list_voices(self) -> list[VoiceInfo]:

        voices = self.engine.getProperty("voices") or []

        default_id = self._default_voice_id()

        return [

            VoiceInfo(

                voice_id=str(voice.id),

                name=str(
                    getattr(voice, "name", None)
                    or voice.id
                ),

                languages=self._decode_languages(
                    getattr(voice, "languages", [])
                ),

                gender=getattr(voice, "gender", None),

                age=(
                    str(voice.age)
                    if getattr(voice, "age", None)
                    is not None
                    else None
                ),

                is_default=(
                    str(voice.id) == str(default_id)
                )
            )

            for voice in voices
        ]

    def display_voices(self):

        voices = self.list_voices()

        if not voices:

            print("No TTS voices installed.")

            return

        print("\nINSTALLED VOICES")

        print("=" * 60)

        for index, voice in enumerate(
            voices,
            start=1
        ):

            marker = " (default)" if voice.is_default else ""

            print(f"{index}. {voice.name}{marker}")

            print("   ID:", voice.voice_id)

            if voice.languages:

                print(
                    "   Languages:",
                    ", ".join(voice.languages)
                )

    # ======================================
    # Resolve Voice ID
    # ======================================

    def resolve_voice(self, voice_id: str | None) -> str:

        voices = self.list_voices()

        if not voices:

            raise RuntimeError(
                "No TTS voices are installed."
            )

        requested = (voice_id or "").strip()

        if not requested or requested.lower() == "default":

            for voice in voices:

                if voice.is_default:

                    return voice.voice_id

            return voices[0].voice_id

        # 1. Exact ID match

        for voice in voices:

            if voice.voice_id == requested:

                return voice.voice_id

        # 2. Case-insensitive name match or
        #    partial match (e.g. "zira", "david").

        lowered = requested.casefold()

        for voice in voices:

            if (
                voice.name.casefold() == lowered
                or lowered in voice.name.casefold()
                or lowered in voice.voice_id.casefold()
            ):

                return voice.voice_id

        raise ValueError(
            f"TTS voice not found: {requested}"
        )

    # ======================================
    # Interactive Voice Selection (CLI)
    # ======================================

    def select_voice(self) -> str:

        voices = self.list_voices()

        if not voices:

            raise RuntimeError(
                "No TTS voices are installed."
            )

        self.display_voices()

        while True:

            choice = input(
                "\nSelect voice number: "
            ).strip()

            if choice.isdigit():

                index = int(choice) - 1

                if 0 <= index < len(voices):

                    return voices[index].voice_id

            print("Invalid selection.")
