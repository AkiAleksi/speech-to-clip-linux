"""Microphone capture using sounddevice. Yields mono float32 @ 16 kHz."""

from __future__ import annotations

import queue
import threading
from typing import Callable

import numpy as np
import sounddevice as sd


class Recorder:
    def __init__(
        self,
        sample_rate: int = 16000,
        on_amplitude: Callable[[float], None] | None = None,
    ) -> None:
        self.sample_rate = sample_rate
        self.on_amplitude = on_amplitude
        self._q: queue.Queue[np.ndarray] = queue.Queue()
        self._stream: sd.InputStream | None = None
        self._stop = threading.Event()

    def _callback(self, indata, frames, time_info, status) -> None:
        if status:
            # Overruns/underruns — non-fatal; keep recording.
            pass
        chunk = indata[:, 0].copy()
        self._q.put(chunk)
        if self.on_amplitude is not None:
            rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))
            self.on_amplitude(rms)

    def start(self) -> None:
        if self._stream is not None:
            return
        self._stop.clear()
        self._stream = sd.InputStream(
            channels=1,
            samplerate=self.sample_rate,
            dtype="float32",
            callback=self._callback,
        )
        self._stream.start()

    def stop(self) -> np.ndarray:
        """Stop recording and return the full audio buffer as float32 mono."""
        if self._stream is None:
            return np.zeros(0, dtype=np.float32)
        self._stream.stop()
        self._stream.close()
        self._stream = None
        chunks: list[np.ndarray] = []
        while not self._q.empty():
            chunks.append(self._q.get_nowait())
        if not chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(chunks).astype(np.float32, copy=False)
