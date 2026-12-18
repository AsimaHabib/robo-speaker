"""Discover the voices installed on this computer."""
from dataclasses import dataclass


@dataclass
class Voice:
    id: str
    label: str


def make_label(name, languages=(), gender=None):
    parts = []
    for lang in languages or ():
        if isinstance(lang, bytes):
            lang = lang.decode(errors="ignore")
        parts.append(lang.strip("\x00\x05"))
    if gender:
        parts.append(str(gender).replace("VoiceGender", ""))
    extra = ", ".join(p for p in parts if p)
    return f"{name} ({extra})" if extra else name


def list_voices():
    """Return installed voices, or an empty list if the engine fails."""
    try:
        import pyttsx3
        voices = pyttsx3.init().getProperty("voices")
        return [Voice(v.id, make_label(v.name, v.languages, v.gender))
                for v in voices]
    except Exception as error:  # driver errors differ between systems
        print(f"Voice lookup failed: {error}")
        return []
