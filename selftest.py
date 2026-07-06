"""Живая проверка end-to-end после выдачи разрешений macOS.

Запуск:  source venv/bin/activate && python3 selftest.py

Что делает:
1. Пишет ~4 сек с микрофона, параллельно проигрывая тестовую фразу через
   динамик (микрофон её слышит) — проверка Микрофона.
2. Транскрибирует запись — проверка whisper + латентности.
3. Открывает собственное окно и вставляет текст туда через реальный Cmd+V —
   проверка Универсального доступа (Accessibility); результат сверяется.
"""
import subprocess
import sys
import threading
import time
import tkinter as tk

from AppKit import NSApplicationActivateIgnoringOtherApps, NSRunningApplication

import audio
import config
import inject
import transcribe

PHRASE = "Привет, это живая проверка диктовки."


def main():
    cfg = config.load()
    print("1/3 Загружаю модель...")
    transcribe.load_model(config.resolve_model_path(cfg), cfg["whisper_cli"])

    print("2/3 Запись с микрофона (фраза играет через динамик)...")
    aiff = "/tmp/whisperclone_selftest.aiff"
    subprocess.run(["say", "-v", "Milena", "-o", aiff, PHRASE], check=False)
    audio.start_recording()
    subprocess.run(["afplay", aiff])
    time.sleep(0.5)
    audio_np = audio.stop_recording()
    level = float(abs(audio_np).max()) if audio_np.size else 0.0
    print(f"   записано {audio_np.size / 16000:.1f} сек, уровень {level:.3f}")
    if audio_np.size == 0 or level < 0.005:
        print("❌ Микрофон молчит. Проверь разрешение Микрофон и громкость динамика.")
        sys.exit(1)

    t0 = time.time()
    text = transcribe.transcribe(audio_np, cfg["language"])
    dt = time.time() - t0
    print(f"   транскрипция за {dt:.2f} сек: {text!r}")
    if not text:
        print("❌ Пустая транскрипция.")
        sys.exit(1)

    print("3/3 Вставка через Cmd+V в тестовое окно...")
    root = tk.Tk()
    root.title("WhisperClone selftest")
    root.geometry("560x120+200+200")
    widget = tk.Text(root)
    widget.pack(fill="both", expand=True)
    widget.focus_set()
    result = {}

    def do_paste():
        time.sleep(0.5)
        NSRunningApplication.currentApplication().activateWithOptions_(
            NSApplicationActivateIgnoringOtherApps
        )
        time.sleep(1.0)
        widget.focus_force()
        time.sleep(0.3)
        inject.paste_text(text)
        time.sleep(1.5)
        result["pasted"] = widget.get("1.0", "end").strip()
        root.after(0, root.destroy)

    threading.Thread(target=do_paste, daemon=True).start()
    root.after(15000, root.destroy)  # страховка
    root.mainloop()

    pasted = result.get("pasted", "")
    print(f"   в окне: {pasted!r}")
    if pasted == text:
        print(f"\n✅ END-TO-END OK: запись → транскрипция ({dt:.2f}с) → вставка. "
              f"Теперь запускай main.py и диктуй правым Option.")
    else:
        print("\n❌ Текст не вставился. Проверь Универсальный доступ (Accessibility).")
        sys.exit(1)


if __name__ == "__main__":
    main()
