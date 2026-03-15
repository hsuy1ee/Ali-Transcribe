from __future__ import annotations

import queue
import threading
from typing import Optional

import sounddevice as sd


class AudioCapture:
    def __init__(self, sample_rate: int = 16000, block_ms: int = 100) -> None:
        self.sample_rate = sample_rate
        self.block_ms = block_ms
        self.blocksize = int(sample_rate * block_ms / 1000)
        self._queue: queue.Queue[bytes] = queue.Queue(maxsize=64)
        self._stream: Optional[sd.RawInputStream] = None
        self._running = threading.Event()

    def _callback(self, indata: bytes, frames: int, time_info, status) -> None:  # noqa: ANN001
        if not self._running.is_set():
            return
        try:
            self._queue.put_nowait(bytes(indata))
        except queue.Full:
            # Drop overflow blocks to keep real-time behavior.
            pass

    def start(self) -> None:
        if self._running.is_set():
            return
        self._running.set()
        self._stream = sd.RawInputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=self.blocksize,
            callback=self._callback,
        )
        self._stream.start()

    def read_chunk(self, timeout: float = 0.2) -> Optional[bytes]:
        if not self._running.is_set():
            return None
        try:
            return self._queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def stop(self) -> None:
        if not self._running.is_set():
            return
        self._running.clear()
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
