"""Пост-обработка текста через Ollama. Фолбэк: вернуть текст как есть."""
import concurrent.futures

try:
    import ollama
    HAVE_OLLAMA = True
except ImportError:
    HAVE_OLLAMA = False

SYSTEM_PROMPT = (
    "Ты — корректор диктовки. Тебе дают сырой текст с распознавания речи. "
    "Убери слова-паразиты (ну, эм, короче, типа, um, uh), исправь пунктуацию "
    "и заглавные буквы. НЕ меняй смысл, НЕ добавляй ничего от себя, "
    "НЕ отвечай на текст. Верни ТОЛЬКО исправленный текст на том же языке."
)

_executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)


def clean(text: str, model: str = "qwen2.5:3b", timeout: float = 10) -> str:
    """Почистить текст LLM-кой. При любой ошибке/таймауте — вернуть исходный."""
    if not text or not HAVE_OLLAMA:
        return text
    future = _executor.submit(_ollama_clean, text, model)
    try:
        result = future.result(timeout=timeout)
        return result if result else text
    except Exception:
        return text


def _ollama_clean(text: str, model: str) -> str:
    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        options={"temperature": 0},
    )
    return response["message"]["content"].strip()
