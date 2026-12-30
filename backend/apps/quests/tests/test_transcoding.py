import shutil
import subprocess

import pytest

from apps.quests.services.providers.base import TTSSynthesisError
from apps.quests.services.transcoding import wav_to_mp3


def _fake_run(returncode, stdout=b"", stderr=b""):
    def run(cmd, input, capture_output, check):
        run.last_cmd = cmd
        run.last_input = input
        return type(
            "R", (), {"returncode": returncode, "stdout": stdout, "stderr": stderr}
        )()

    return run


def test_wav_to_mp3_returns_mp3_bytes(monkeypatch):
    run = _fake_run(0, stdout=b"fake-mp3")
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(subprocess, "run", run)

    result = wav_to_mp3(b"RIFF....WAVE....")

    assert result == b"fake-mp3"
    assert "-f" in run.last_cmd
    assert "mp3" in run.last_cmd
    assert run.last_input == b"RIFF....WAVE...."


def test_wav_to_mp3_requires_ffmpeg(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(TTSSynthesisError):
        wav_to_mp3(b"data")


def test_wav_to_mp3_raises_on_ffmpeg_failure(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(subprocess, "run", _fake_run(1, stderr=b"boom"))
    with pytest.raises(TTSSynthesisError):
        wav_to_mp3(b"data")


def test_synthesize_transcodes_provider_output(monkeypatch):
    from apps.quests.services import tts as tts_module

    class FakeProvider:
        def synthesize(self, text):
            return b"WAV"

    monkeypatch.setattr(tts_module, "tts_available", lambda: True)
    monkeypatch.setattr(tts_module, "provider_name", lambda cap: "qwen")
    monkeypatch.setattr(tts_module, "get_provider", lambda cap: FakeProvider())
    monkeypatch.setattr(tts_module, "wav_to_mp3", lambda wav: b"MP3")

    audio, usage = tts_module.synthesize("Bonjour")
    assert audio == b"MP3"
    assert usage.estimated_chars == len("Bonjour")
    assert usage.total_tokens > 0
