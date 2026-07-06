"""Вставка текста в активное окно: буфер обмена + Cmd+V, буфер восстанавливается."""
import time

import pyperclip
from pynput.keyboard import Controller, Key

_keyboard = Controller()


def paste_text(text: str) -> None:
    if not text:
        return
    old_clipboard = None
    try:
        old_clipboard = pyperclip.paste()
    except Exception:
        pass
    pyperclip.copy(text)
    time.sleep(0.05)  # дать буферу обновиться
    with _keyboard.pressed(Key.cmd):
        _keyboard.press("v")
        _keyboard.release("v")
    if old_clipboard is not None:
        time.sleep(0.3)  # дать приложению прочитать буфер до восстановления
        try:
            pyperclip.copy(old_clipboard)
        except Exception:
            pass
