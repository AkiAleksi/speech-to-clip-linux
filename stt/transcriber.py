"""OpenAI audio transcription (whisper-1 / gpt-4o-transcribe)."""

from __future__ import annotations

import io
import wave

import numpy as np
from openai import OpenAI


class Transcriber:
    def __init__(
        self,
        model: str = "whisper-1",
        api_key: str | None = None,
        sample_rate: int = 16000,
    ) -> None:
        self.model = model
        self.sample_rate = sample_rate
        # If api_key is None, the SDK falls back to OPENAI_API_KEY env var.
        self._client = OpenAI(api_key=api_key) if api_key else OpenAI()

    def _ensure_loaded(self) -> None:
        # No-op for API backend; kept for interface parity with the local variant.
        return None

    def _to_wav_bytes(self, audio: np.ndarray) -> bytes:
        # float32 [-1, 1] mono → PCM16 WAV in memory.
        pcm = np.clip(audio, -1.0, 1.0)
        pcm = (pcm * 32767.0).astype(np.int16)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(pcm.tobytes())
        buf.seek(0)
        return buf.getvalue()

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe mono float32 audio @ 16 kHz. Returns stripped text."""
        if audio.size == 0:
            return ""
        wav_bytes = self._to_wav_bytes(audio)
        resp = self._client.audio.transcriptions.create(
            model=self.model,
            file=("audio.wav", wav_bytes, "audio/wav"),
            language=language,
            response_format="text",
        )
        # response_format="text" returns a plain string.
        return (resp if isinstance(resp, str) else getattr(resp, "text", "")).strip()
