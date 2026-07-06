"""Захват микрофона: 16 кГц mono float32 в память."""
import threading

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000

_lock = threading.Lock()
_chunks: list[np.ndarray] = []
_stream: sd.InputStream | None = None


def _callback(indata, frames, time_info, status):
    with _lock:
        _chunks.append(indata.copy())


def start_recording() -> None:
    """Начать запись с микрофона. Повторный вызов при активной записи игнорируется."""
    global _stream
    with _lock:
        if _stream is not None:
            return
        _chunks.clear()
    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        callback=_callback,
    )
    stream.start()
    with _lock:
        _stream = stream


def stop_recording() -> np.ndarray:
    """Остановить запись и вернуть аудио как np.float32 массив (mono, 16 кГц)."""
    global _stream
    with _lock:
        stream = _stream
        _stream = None
    if stream is None:
        return np.zeros(0, dtype=np.float32)
    stream.stop()
    stream.close()
    with _lock:
        if not _chunks:
            return np.zeros(0, dtype=np.float32)
        audio = np.concatenate(_chunks).flatten()
        _chunks.clear()
    return audio
