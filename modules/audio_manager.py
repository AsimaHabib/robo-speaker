"""Playback and file export."""
import os
import shutil
import wave
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


def save_audio(source: Path, target: Path):
    """Save a WAV file as WAV or MP3, based on the target extension."""
    suffix = target.suffix.lower()
    if suffix not in (".wav", ".mp3"):
        raise ValueError("Choose a .wav or .mp3 file name.")
    target.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".wav":
        shutil.copyfile(source, target)
        return target
    import lameenc
    with wave.open(str(source), "rb") as wav:
        if wav.getsampwidth() != 2:
            raise ValueError("MP3 export needs 16-bit audio. Save as WAV.")
        encoder = lameenc.Encoder()
        encoder.set_bit_rate(128)
        encoder.set_in_sample_rate(wav.getframerate())
        encoder.set_channels(wav.getnchannels())
        pcm = wav.readframes(wav.getnframes())
    target.write_bytes(bytes(encoder.encode(pcm) + encoder.flush()))
    return target


class Player:
    """Thin wrapper around pygame's mixer."""

    def __init__(self):
        self._channel = None

    def play(self, path: Path):
        import pygame
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        self.stop()
        self._channel = pygame.mixer.Sound(str(path)).play()

    def stop(self):
        if self._channel:
            self._channel.stop()

    @property
    def busy(self):
        return bool(self._channel and self._channel.get_busy())
