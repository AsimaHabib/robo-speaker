import wave

import pytest

from modules.audio_manager import save_audio
from modules.speaker import Cancelled, Speaker, SpeechError, validate
from modules.speech_recognition import parse_command
from modules.voice_manager import make_label


@pytest.fixture
def wav_file(tmp_path):
    path = tmp_path / "a.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(22050)
        wav.writeframes(b"\x00\x00" * 2205)
    return path


@pytest.mark.parametrize("text", ["", "   ", "x" * 11])
def test_invalid_text(text):
    with pytest.raises(SpeechError):
        validate(text, 10)


def test_commands():
    assert parse_command("Stop.") == "stop"
    assert parse_command("please do not stop") is None


def test_voice_label():
    assert make_label("Zira", ["en-US"]) == "Zira (en-US)"


def test_save_wav(wav_file, tmp_path):
    out = save_audio(wav_file, tmp_path / "out" / "b.wav")
    assert out.read_bytes() == wav_file.read_bytes()


def test_save_mp3(wav_file, tmp_path):
    pytest.importorskip("lameenc")
    assert save_audio(wav_file, tmp_path / "b.mp3").stat().st_size > 0


def test_bad_extension(wav_file, tmp_path):
    with pytest.raises(ValueError):
        save_audio(wav_file, tmp_path / "b.txt")


def test_stopped_job_never_starts(tmp_path):
    speaker = Speaker()
    job = speaker.job
    speaker.stop()
    with pytest.raises(Cancelled):
        speaker.synthesize(job, "hi", tmp_path / "c.wav", None, 175, 1.0)
