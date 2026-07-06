"""Загрузка и сохранение настроек из config.yaml."""
import os

import yaml

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")

DEFAULTS = {
    # Хоткей push-to-talk: alt_r, alt_l, f5, caps_lock и т.п. (имена pynput Key)
    "hotkey": "alt_r",
    # Путь к модели whisper (относительно папки проекта или абсолютный)
    "model_path": "models/ggml-large-v3-turbo.bin",
    # Язык: null/auto — автоопределение, либо "ru" / "en"
    "language": "auto",
    # Пост-обработка текста через Ollama
    "llm_enabled": True,
    "llm_model": "qwen2.5:3b",
    "llm_timeout": 10,
    # Диктовка включена
    "enabled": True,
    # Фолбэк: путь к бинарнику whisper-cli (если pywhispercpp не собрался)
    "whisper_cli": "whisper-cli",
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH) as f:
            data = yaml.safe_load(f) or {}
        cfg.update({k: v for k, v in data.items() if k in DEFAULTS})
    return cfg


def save(cfg: dict) -> None:
    with open(CONFIG_PATH, "w") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)


def resolve_model_path(cfg: dict) -> str:
    path = cfg["model_path"]
    if not os.path.isabs(path):
        path = os.path.join(BASE_DIR, path)
    return path
