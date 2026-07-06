"""Сборка WhisperClone.app через py2app.

Запуск:  source venv/bin/activate && python3 setup_app.py py2app

Модель НЕ включается в бандл — она качается в
~/Library/Application Support/WhisperClone при первом запуске (см. config.py,
model_fetch.py). Поэтому .app получается лёгким (~150 МБ).
"""
from setuptools import setup

APP = ["main.py"]
DATA_FILES = []
OPTIONS = {
    "argv_emulation": False,
    "plist": {
        "CFBundleName": "WhisperClone",
        "CFBundleDisplayName": "WhisperClone",
        "CFBundleIdentifier": "com.kirill.whisperclone",
        "CFBundleShortVersionString": "1.0.0",
        "LSUIElement": True,  # только меню-бар, без иконки в Dock
        "NSMicrophoneUsageDescription":
            "WhisperClone записывает голос с микрофона для локальной транскрипции.",
        "NSAppleEventsUsageDescription":
            "WhisperClone вставляет распознанный текст через Cmd+V в активное окно.",
    },
    "packages": [
        "rumps", "pynput", "sounddevice", "_sounddevice_data", "numpy",
        "pywhispercpp", "ollama", "pyperclip", "yaml", "certifi", "config",
        "audio", "transcribe", "postprocess", "inject", "hotkey", "model_fetch",
    ],
    "iconfile": None,
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
