import sounddevice as sd

from config import MICROPHONE_DEVICE

from schemas.speech import MicrophoneDevice


class AudioDeviceManager:

    # ======================================
    # Get Default Input Device
    # ======================================

    @staticmethod
    def get_default_device() -> int | None:

        try:

            device_id = int(
                sd.default.device[0]
            )

            if device_id < 0:

                return None

            return device_id

        except Exception:

            return None

    # ======================================
    # List Available Microphones
    # ======================================

    def list_microphones(
        self
    ) -> list[MicrophoneDevice]:

        devices = sd.query_devices()

        host_apis = sd.query_hostapis()

        default_id = self.get_default_device()

        microphones = []

        for index, device in enumerate(devices):

            if device["max_input_channels"] <= 0:

                continue

            host_api = host_apis[
                device["hostapi"]
            ]["name"]

            microphones.append(

                MicrophoneDevice(

                    device_id=index,

                    name=device["name"],

                    host_api=host_api,

                    max_input_channels=int(
                        device["max_input_channels"]
                    ),

                    default_sample_rate=float(
                        device["default_samplerate"]
                    ),

                    is_default=(
                        index == default_id
                    )
                )
            )

        return microphones

    # ======================================
    # Validate Microphone
    # ======================================

    @staticmethod
    def validate_device(
        device_id: int
    ) -> dict:

        device = sd.query_devices(
            device_id,
            kind="input"
        )

        if device["max_input_channels"] < 1:

            raise ValueError(
                "Selected device has no input channels."
            )

        return dict(device)

    # ======================================
    # Resolve Configured Device
    # ======================================

    def resolve_device(self) -> int:

        if MICROPHONE_DEVICE.lower() == "default":

            device_id = self.get_default_device()

            if device_id is None:

                raise RuntimeError(
                    "No default microphone found."
                )

        else:

            device_id = int(
                MICROPHONE_DEVICE
            )

        self.validate_device(device_id)

        return device_id

    # ======================================
    # Display Microphones
    # ======================================

    def display_microphones(self):

        microphones = self.list_microphones()

        if not microphones:

            print("No microphones found.")

            return

        print("\nAVAILABLE MICROPHONES")

        print("-" * 60)

        for device in microphones:

            label = (
                " [DEFAULT]"
                if device.is_default
                else ""
            )

            print(
                f"\nDevice ID: {device.device_id}"
                f"{label}"
            )

            print("Name:", device.name)

            print("Host API:", device.host_api)

            print(
                "Sample rate:",
                device.default_sample_rate
            )

            print(
                "Input channels:",
                device.max_input_channels
            )

    # ======================================
    # Select Microphone
    # ======================================

    def select_device(self) -> int:

        self.display_microphones()

        choice = input(

            "\nEnter microphone device ID "

            "(Enter for configured default): "

        ).strip()

        if not choice:

            return self.resolve_device()

        device_id = int(choice)

        self.validate_device(device_id)

        return device_id