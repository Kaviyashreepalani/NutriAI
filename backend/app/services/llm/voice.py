"""Speech to text for the assistant, used when the browser's own speech service is missing or fails."""
import io
import wave
from typing import Optional

import numpy as np

from app.core.errors import BadRequestException
from app.services.llm import client
from app.services.llm.explanations import LANG_NAMES

MAX_BYTES = 4 * 1024 * 1024
MAX_SECONDS = 65
SILENCE_RMS = 0.003

SYSTEM = ("You transcribe short voice questions for a nutrition app. Write exactly what is said, in the script of the language spoken. "
          "Do not answer, translate or add anything. If no words are spoken, return an empty string.")
SCHEMA = {"type": "OBJECT", "properties": {"text": {"type": "STRING"}}, "required": ["text"]}


def check_wav(data: bytes) -> None:
    """The app always sends 16-bit mono WAV. Anything else, or silence, is refused before it reaches the AI service."""
    if not data or len(data) > MAX_BYTES:
        raise BadRequestException("VOICE_INVALID", "The recording is empty or too long.")
    try:
        with wave.open(io.BytesIO(data)) as w:
            if w.getsampwidth() != 2 or w.getnchannels() != 1 or not 8000 <= w.getframerate() <= 48000:
                raise ValueError("unexpected format")
            seconds = w.getnframes() / w.getframerate()
            samples = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768
    except (wave.Error, EOFError, ValueError) as exc:
        raise BadRequestException("VOICE_INVALID", "The recording could not be read.") from exc
    if seconds > MAX_SECONDS:
        raise BadRequestException("VOICE_INVALID", "The recording is empty or too long.")
    if seconds < 0.3 or float(np.sqrt(np.mean(samples ** 2))) < SILENCE_RMS:
        raise BadRequestException("VOICE_EMPTY", "No speech was heard.")


async def transcribe(data: bytes, language: str) -> str:
    if client.provider_name() != "gemini":
        raise BadRequestException("VOICE_UNAVAILABLE", "Voice input is not set up on this server.")
    check_wav(data)
    out: Optional[dict] = await client.generate_json(
        SYSTEM, [{"text": f"The speaker probably uses {LANG_NAMES.get(language, 'English')} or English."}, client.file_part(data, "audio/wav")], SCHEMA, budget=15.0)
    if out is None:
        raise BadRequestException("VOICE_FAILED", "The voice service did not answer. Please try again or type your question.")
    text = str(out.get("text") or "").strip()[:1000]
    if not text:
        raise BadRequestException("VOICE_EMPTY", "No speech was heard.")
    return text
