"""Audio transcoding helpers for TTS narration."""

import io
import logging
import shutil
import subprocess
import wave

from apps.quests.services.providers.base import TTSSynthesisError

logger = logging.getLogger(__name__)

_MP3_BITRATE = "96k"


def pcm_to_wav(pcm: bytes, sample_rate: int, channels: int) -> bytes:
    """Wrap headerless 16-bit linear PCM into a WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buf.getvalue()


def wav_to_mp3(wav_bytes: bytes) -> bytes:
    """Transcode PCM WAV bytes to MP3 using ffmpeg.

    Raises :class:`TTSSynthesisError` when ffmpeg is missing or the conversion
    fails, so callers can fall back gracefully.
    """
    if shutil.which("ffmpeg") is None:
        raise TTSSynthesisError("ffmpeg introuvable pour la conversion audio")
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-f",
            "mp3",
            "-b:a",
            _MP3_BITRATE,
            "pipe:1",
        ],
        input=wav_bytes,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        logger.error(
            "ffmpeg wav->mp3 failed rc=%s stderr=%s",
            proc.returncode,
            proc.stderr.decode(errors="ignore"),
        )
        raise TTSSynthesisError("Échec de conversion audio (ffmpeg)")
    return proc.stdout
