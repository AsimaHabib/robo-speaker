"""Microphone input and voice commands."""
COMMANDS = {
    "speak": "speak", "read it": "speak", "stop": "stop",
    "clear": "clear", "clear text": "clear", "save": "save",
    "save audio": "save", "play": "play",
    "dark mode": "dark", "light mode": "light",
}


def parse_command(phrase):
    """Return an action only when the whole phrase is a command."""
    return COMMANDS.get(phrase.lower().strip(" .!?"))


def listen(language="en-US"):
    """Record one phrase and transcribe it (needs internet)."""
    import speech_recognition as sr
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=6, phrase_time_limit=15)
        return recognizer.recognize_google(audio, language=language)
    except sr.WaitTimeoutError:
        raise RuntimeError("No speech heard. Try again.")
    except sr.UnknownValueError:
        raise RuntimeError("Could not understand that. Try again.")
    except sr.RequestError:
        raise RuntimeError("Recognition service unreachable. Check internet.")
    except (OSError, AttributeError):
        raise RuntimeError("Microphone unavailable. Check PyAudio and permissions.")
