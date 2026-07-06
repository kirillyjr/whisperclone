"""WhisperClone — офлайн голосовая диктовка в любое окно (меню-бар)."""
import os

# py2app сам прописывает SSL_CERT_FILE на заведомо несуществующий путь
# ("openssl.ca/no-such-file" в __boot__.py) — из-за этого `import ollama`
# падает на SSL при создании клиента на уровне модуля. Перезаписываем
# на настоящий bundle сертификатов ДО первого импорта сетевых библиотек.
try:
    import certifi
    os.environ["SSL_CERT_FILE"] = certifi.where()
    os.environ.pop("SSL_CERT_DIR", None)
except ImportError:
    pass

import queue
import threading
import time

import rumps

import audio
import config
import inject
import model_fetch
import postprocess
import transcribe
from hotkey import HotkeyListener

ICON_IDLE = "⚪"
ICON_RECORDING = "🔴"
ICON_BUSY = "⏳"
ICON_OFF = "⏸"


class WhisperCloneApp(rumps.App):
    def __init__(self):
        super().__init__("WhisperClone", title=ICON_IDLE, quit_button=None)
        self.cfg = config.load()
        # Колбэки хоткея должны возвращаться мгновенно (медленный колбэк
        # CGEventTap заставляет macOS отключить tap) — вся работа в воркере.
        self._events: queue.Queue[str] = queue.Queue()
        self._recording = False
        threading.Thread(target=self._worker, daemon=True).start()

        self.item_toggle = rumps.MenuItem("Диктовка включена", callback=self.toggle_enabled)
        self.item_toggle.state = self.cfg["enabled"]
        self.lang_items = {
            "auto": rumps.MenuItem("Авто", callback=self.set_lang),
            "ru": rumps.MenuItem("Русский", callback=self.set_lang),
            "en": rumps.MenuItem("English", callback=self.set_lang),
        }
        lang_menu = rumps.MenuItem("Язык")
        for item in self.lang_items.values():
            lang_menu.add(item)
        self._sync_lang_checks()
        self.item_llm = rumps.MenuItem("Пост-обработка LLM", callback=self.toggle_llm)
        self.item_llm.state = self.cfg["llm_enabled"]
        self.menu = [
            self.item_toggle,
            lang_menu,
            self.item_llm,
            None,
            rumps.MenuItem("Выход", callback=self.quit_app),
        ]

        # Модель грузится один раз при старте и живёт в памяти.
        # Если модели ещё нет (первый запуск .app) — качаем с прогрессом в меню-баре.
        model_path = config.resolve_model_path(self.cfg)
        if not os.path.exists(model_path):
            self.title = "⬇️ 0%"
            rumps.notification(
                "WhisperClone", "Скачиваю модель",
                "Первый запуск: ggml-large-v3-turbo.bin (~1.5 ГБ). Это займёт пару минут.",
            )
            model_fetch.ensure_model(
                model_path, self.cfg["model_url"],
                on_progress=lambda f: setattr(self, "title", f"⬇️ {int(f * 100)}%"),
            )
        transcribe.load_model(model_path, self.cfg["whisper_cli"])

        self.listener = HotkeyListener(
            self.cfg["hotkey"], self.on_hotkey_press, self.on_hotkey_release
        )
        self.listener.start()
        self.title = ICON_IDLE if self.cfg["enabled"] else ICON_OFF
        print("WhisperClone: готов, хоткей активен", flush=True)

    # --- push-to-talk ---

    def on_hotkey_press(self):
        self._events.put("press")

    def on_hotkey_release(self):
        self._events.put("release")

    def _worker(self):
        """Обрабатывает события хоткея последовательно, вне колбэка tap."""
        while True:
            event = self._events.get()
            if event == "press" and self.cfg["enabled"] and not self._recording:
                try:
                    audio.start_recording()
                    self._recording = True
                    self.title = ICON_RECORDING
                except Exception as e:
                    rumps.notification(
                        "WhisperClone", "Микрофон недоступен",
                        f"Проверь разрешение Микрофон в настройках. {str(e)[:100]}",
                    )
            elif event == "release" and self._recording:
                self._recording = False
                audio_np = audio.stop_recording()
                if audio_np.size:
                    self.title = ICON_BUSY
                    t0 = time.time()
                    self._process(audio_np)
                    print(f"WhisperClone: {audio_np.size / 16000:.1f}с аудио "
                          f"обработано за {time.time() - t0:.2f}с", flush=True)
                self.title = ICON_IDLE if self.cfg["enabled"] else ICON_OFF

    def _process(self, audio_np):
        try:
            text = transcribe.transcribe(audio_np, self.cfg["language"])
            if text and self.cfg["llm_enabled"]:
                text = postprocess.clean(
                    text, self.cfg["llm_model"], self.cfg["llm_timeout"]
                )
            if text:
                inject.paste_text(text)
        except Exception as e:
            rumps.notification("WhisperClone", "Ошибка", str(e)[:200])

    # --- меню ---

    def toggle_enabled(self, sender):
        self.cfg["enabled"] = not self.cfg["enabled"]
        sender.state = self.cfg["enabled"]
        self.title = ICON_IDLE if self.cfg["enabled"] else ICON_OFF
        config.save(self.cfg)

    def set_lang(self, sender):
        for code, item in self.lang_items.items():
            if item is sender:
                self.cfg["language"] = code
        self._sync_lang_checks()
        config.save(self.cfg)

    def _sync_lang_checks(self):
        for code, item in self.lang_items.items():
            item.state = self.cfg["language"] == code

    def toggle_llm(self, sender):
        self.cfg["llm_enabled"] = not self.cfg["llm_enabled"]
        sender.state = self.cfg["llm_enabled"]
        config.save(self.cfg)

    def quit_app(self, _):
        self.listener.stop()
        rumps.quit_application()


if __name__ == "__main__":
    WhisperCloneApp().run()
