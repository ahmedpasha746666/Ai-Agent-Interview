# Archived: command-line voice interview

These files ran the interview in a terminal using the **server's own microphone
and speakers** (sounddevice recording, server-side voice activity detection,
pyttsx3 playback).

The web application replaces them: the browser records the answer
(MediaRecorder + Web Audio silence detection) and the backend transcribes it
with Faster Whisper (`POST /api/interviews/voice-answer`).

They are kept for reference only and are not part of the application. They
import modules from the project root and were written for the old CLI scripts,
which have been removed, so they will not run as-is.
