#!/bin/bash
# WhisperClone: установка окружения, зависимостей и модели Whisper.
set -e
cd "$(dirname "$0")"

echo "== 1/4 Виртуальное окружение =="
if [ ! -d venv ]; then
    python3 -m venv venv
fi
source venv/bin/activate

echo "== 2/4 Зависимости pip =="
pip install --upgrade pip
if ! pip install -r requirements.txt; then
    echo "⚠️  Полная установка не удалась (вероятно pywhispercpp)."
    echo "   Ставлю остальное; для транскрипции будет нужен бинарник whisper-cli:"
    echo "   brew install whisper-cpp"
    grep -v pywhispercpp requirements.txt | pip install -r /dev/stdin
fi

echo "== 3/4 Модель Whisper =="
MODEL=models/ggml-large-v3-turbo.bin
mkdir -p models
if [ ! -f "$MODEL" ]; then
    echo "Качаю ggml-large-v3-turbo.bin (~1.6 ГБ)..."
    curl -L --fail -o "$MODEL" \
        https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
else
    echo "Модель уже на месте."
fi

echo "== 4/4 Ollama (опционально, для пост-обработки) =="
if command -v ollama >/dev/null 2>&1; then
    if ollama list 2>/dev/null | grep -q "qwen2.5:3b"; then
        echo "Ollama и qwen2.5:3b на месте."
    else
        echo "Ollama есть, модели нет. Качаю qwen2.5:3b..."
        ollama pull qwen2.5:3b || echo "⚠️  Не удалось скачать qwen2.5:3b — LLM-обработка будет пропускаться."
    fi
else
    echo "⚠️  Ollama не установлена — пост-обработка LLM будет пропускаться."
    echo "   Установить: brew install ollama && ollama pull qwen2.5:3b"
fi

echo
echo "Готово. Запуск:  source venv/bin/activate && python3 main.py"
echo "Не забудь выдать разрешения (Микрофон, Универсальный доступ, Мониторинг ввода) — см. README.md"
