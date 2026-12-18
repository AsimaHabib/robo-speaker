"""Text-to-speech synthesis.

pyttsx3 runs in a separate process: its engine can hang when reused across
threads, and ending a process is a reliable way to stop it immediately.
"""
import multiprocessing as mp
import threading
from pathlib import Path


class SpeechError(Exception):
    """A problem that can be shown to the user."""


class Cancelled(Exception):
    """The job was stopped by the user."""


def _render(text, path, voice_id, rate, volume):
    import pyttsx3
    engine = pyttsx3.init()
    if voice_id:
        engine.setProperty("voice", voice_id)
    engine.setProperty("rate", rate)
    engine.setProperty("volume", volume)
    engine.save_to_file(text, path)
    engine.runAndWait()


def validate(text, max_chars):
    text = (text or "").strip()
    if not text:
        raise SpeechError("Type some text first.")
    if len(text) > max_chars:
        raise SpeechError(f"Keep text under {max_chars} characters.")
    return text


class Speaker:
    def __init__(self):
        self._lock = threading.Lock()
        self._process = None
        self.job = 0

    def stop(self):
        """Cancel any current or pending synthesis."""
        with self._lock:
            self.job += 1
            if self._process and self._process.is_alive():
                self._process.terminate()

    def synthesize(self, job, text, path: Path, voice_id, rate, volume):
        """Write speech to a WAV file. Blocks, so call from a worker thread."""
        with self._lock:
            if job != self.job:
                raise Cancelled
            process = mp.Process(
                target=_render, daemon=True,
                args=(text, str(path), voice_id, rate, volume))
            self._process = process
            process.start()
        process.join(timeout=120)
        if process.is_alive():
            process.terminate()
            raise SpeechError("Speech engine timed out.")
        if job != self.job:
            raise Cancelled
        if process.exitcode != 0 or not path.exists() or path.stat().st_size <= 44:
            raise SpeechError("Could not create speech. Try another voice.")
        return path
