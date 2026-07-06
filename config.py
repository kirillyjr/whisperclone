"""Загрузка и сохранение настроек из config.yaml.

Пользовательские данные (config.yaml, скачанная модель) живут в
~/Library/Application Support/WhisperClone — так надо для .app-бандла
(его собственная папка read-only после подписи) и это стандартное место
для macOS-приложений. Модель качается туда при первом запуске.
"""
import os
import shutil

import yaml

APP_SUPPORT_DIR = os.path.expanduser("~/Library/Application Support/WhisperClone")
CONFIG_PATH = os.path.join(APP_SUPPORT_DIR, "config.yaml")
MODELS_DIR = os.path.join(APP_SUPPORT_DIR, "models")

# Папка исходников (dev-режим: python3 main.py из репозитория)
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULTS = {
    # Хоткей push-to-talk: alt_r, alt_l, f5, caps_lock и т.п. (имена pynput Key)
    "hotkey": "alt_r",
    # Имя файла модели в MODELS_DIR (или абсолютный путь)
    "model_path": "ggml-large-v3-turbo.bin",
    "model_url": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin",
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


def _migrate_legacy_config() -> None:
    """Разовый перенос config.yaml из папки репозитория (старый dev-режим)."""
    legacy = os.path.join(_SCRIPT_DIR, "config.yaml")
    if os.path.exists(legacy) and not os.path.exists(CONFIG_PATH):
        shutil.copy(legacy, CONFIG_PATH)


def _migrate_legacy_model() -> None:
    legacy = os.path.join(_SCRIPT_DIR, "models", "ggml-large-v3-turbo.bin")
    target = os.path.join(MODELS_DIR, "ggml-large-v3-turbo.bin")
    if os.path.exists(legacy) and not os.path.exists(target):
        shutil.copy(legacy, target)


def load() -> dict:
    os.makedirs(APP_SUPPORT_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    _migrate_legacy_config()
    _migrate_legacy_model()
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
        path = os.path.join(MODELS_DIR, path)
    return path
