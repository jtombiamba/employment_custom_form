"""Lazy, cached OpenAI SDK clients for OpenAI-compatible providers.

Both Qwen (DashScope compatible-mode) and Gemini (OpenAI compatibility layer)
expose OpenAI-compatible endpoints, so a single SDK covers both transports.
"""

import httpx
from django.conf import settings
from openai import OpenAI

_clients: dict = {}

# TTS is fired in bursts (narration + hint per challenge), so give the client
# more retry headroom than the OpenAI SDK default (2) to ride out DashScope
# 429 rate-limit waves. A generous read timeout covers slow synthesis jobs.
_TTS_MAX_RETRIES = 5
_TTS_TIMEOUT = httpx.Timeout(60.0, connect=10.0)

# Vision recognition serves a live child answer, so it must fail fast rather
# than pin a worker for the SDK default (600s). A hung call should surface as
# a quick error the child can skip instead of freezing the whole request.
_VISION_TIMEOUT = httpx.Timeout(15.0, connect=5.0)


def qwen_client() -> OpenAI:
    if "qwen" not in _clients:
        _clients["qwen"] = OpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_BASE_URL,
        )
    return _clients["qwen"]


def qwen_vision_client() -> OpenAI:
    if "qwen_vision" not in _clients:
        _clients["qwen_vision"] = OpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_BASE_URL,
            timeout=_VISION_TIMEOUT,
        )
    return _clients["qwen_vision"]


def qwen_embedding_client() -> OpenAI:
    if "qwen_embedding" not in _clients:
        _clients["qwen_embedding"] = OpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_EMBEDDING_BASE_URL,
        )
    return _clients["qwen_embedding"]


def qwen_tts_client() -> OpenAI:
    if "qwen_tts" not in _clients:
        _clients["qwen_tts"] = OpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_TTS_BASE_URL,
            max_retries=_TTS_MAX_RETRIES,
            timeout=_TTS_TIMEOUT,
        )
    return _clients["qwen_tts"]


def gemini_client() -> OpenAI:
    if "gemini" not in _clients:
        _clients["gemini"] = OpenAI(
            api_key=settings.GEMINI_API_KEY,
            base_url=settings.GEMINI_OPENAI_BASE_URL,
        )
    return _clients["gemini"]


def gemini_vision_client() -> OpenAI:
    if "gemini_vision" not in _clients:
        _clients["gemini_vision"] = OpenAI(
            api_key=settings.GEMINI_API_KEY,
            base_url=settings.GEMINI_OPENAI_BASE_URL,
            timeout=_VISION_TIMEOUT,
        )
    return _clients["gemini_vision"]
