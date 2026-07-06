"""Транскрипция через pywhispercpp (whisper.cpp + Metal).

Модель загружается ОДИН раз (load_model) и держится резидентно.
Фолбэк: если pywhispercpp недоступен — бинарник whisper-cli через subprocess.
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

try:
    from pywhispercpp.model import Model as _WhisperModel
    HAVE_PYWHISPERCPP = True
except ImportError:
    _WhisperModel = None
    HAVE_PYWHISPERCPP = False

_model = None
_model_path = None
_whisper_cli = "whisper-cli"


def load_model(model_path: str, whisper_cli: str = "whisper-cli") -> None:
    """Загрузить модель в память один раз при старте."""
    global _model, _model_path, _whisper_cli
    _model_path = model_path
    _whisper_cli = whisper_cli
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Модель не найдена: {model_path}")
    if HAVE_PYWHISPERCPP:
        _model = _WhisperModel(model_path, print_realtime=False, print_progress=False)
        # Прогрев: первая транскрипция компилирует Metal-граф (~2 сек),
        # делаем это на тишине при старте, а не на первой диктовке
        _model.transcribe(np.zeros(16000, dtype=np.float32), audio_ctx=512)


def transcribe(audio_np: np.ndarray, language: str = "auto") -> str:
    """Транскрибировать float32 mono 16кГц аудио. language: 'auto'/'ru'/'en'."""
    if audio_np.size < 16000 // 10:  # < 0.1 сек — шум, не транскрибируем
        return ""
    lang = None if language in (None, "auto", "") else language
    if _model is not None:
        segments = _model.transcribe(
            audio_np, language=lang or "auto", audio_ctx=_audio_ctx(audio_np)
        )
        text = " ".join(s.text.strip() for s in segments)
    else:
        text = _transcribe_cli(audio_np, lang)
    return _clean_whisper_text(text)


def _audio_ctx(audio_np: np.ndarray) -> int:
    """Контекст энкодера по длине аудио (1500 = 30 сек) — сильно ускоряет
    короткие фразы. Ниже 512 ломается качество, поэтому 512 — пол; шаг 256,
    чтобы не плодить разные compute-графы Metal."""
    need = int(audio_np.size / 16000 * 50) + 128
    bucket = ((max(need, 512) + 255) // 256) * 256
    return min(1500, bucket)


def _clean_whisper_text(text: str) -> str:
    text = " ".join(text.split())
    # Whisper на тишине галлюцинирует служебные метки
    for junk in ("[BLANK_AUDIO]", "[MUSIC]", "(музыка)", "[typing]"):
        text = text.replace(junk, "")
    return text.strip()


def _transcribe_cli(audio_np: np.ndarray, lang: str | None) -> str:
    """Фолбэк: whisper-cli из whisper.cpp через subprocess."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        wav_path = f.name
    try:
        pcm = (np.clip(audio_np, -1, 1) * 32767).astype(np.int16)
        with wave.open(wav_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes(pcm.tobytes())
        cmd = [
            _whisper_cli, "-m", _model_path, "-f", wav_path,
            "-l", lang or "auto", "-nt", "--no-prints",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            raise RuntimeError(f"whisper-cli: {result.stderr.strip()[:500]}")
        return result.stdout.strip()
    finally:
        os.unlink(wav_path)
