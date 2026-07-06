"""Push-to-talk слушатель: зажал хоткей → on_press, отпустил → on_release."""
from pynput import keyboard
from pynput.keyboard import Key


def _resolve_key(name: str):
    """'alt_r' → Key.alt_r, 'f5' → Key.f5; одиночный символ — как есть."""
    try:
        return Key[name]
    except KeyError:
        if len(name) == 1:
            return keyboard.KeyCode.from_char(name)
        raise ValueError(
            f"Неизвестный хоткей '{name}'. Допустимо: alt_r, alt_l, f5, "
            f"caps_lock и другие имена pynput.keyboard.Key, либо один символ."
        )


class HotkeyListener:
    """Следит за клавишей: press → on_press (один раз), release → on_release."""

    def __init__(self, hotkey_name: str, on_press, on_release):
        self._key = _resolve_key(hotkey_name)
        self._on_press = on_press
        self._on_release = on_release
        self._pressed = False
        self._listener = keyboard.Listener(
            on_press=self._handle_press, on_release=self._handle_release
        )

    def _matches(self, key) -> bool:
        if key == self._key:
            return True
        # На некоторых раскладках alt_r приходит как KeyCode с vk 61
        return (
            self._key == Key.alt_r
            and isinstance(key, keyboard.KeyCode)
            and getattr(key, "vk", None) == 61
        )

    def _handle_press(self, key):
        if self._matches(key) and not self._pressed:
            self._pressed = True
            self._on_press()

    def _handle_release(self, key):
        if self._matches(key) and self._pressed:
            self._pressed = False
            self._on_release()

    def start(self):
        self._listener.start()

    def stop(self):
        self._listener.stop()
