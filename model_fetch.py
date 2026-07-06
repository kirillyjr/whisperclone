"""Скачивание модели whisper при первом запуске (для .app-бандла)."""
import os
import urllib.request


def ensure_model(model_path: str, model_url: str, on_progress=None) -> None:
    """Скачать модель, если её ещё нет. on_progress(fraction: float) — опционально."""
    if os.path.exists(model_path):
        return
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    tmp_path = model_path + ".part"

    def _report(block_num, block_size, total_size):
        if on_progress and total_size > 0:
            on_progress(min(1.0, block_num * block_size / total_size))

    urllib.request.urlretrieve(model_url, tmp_path, reporthook=_report)
    os.replace(tmp_path, model_path)
