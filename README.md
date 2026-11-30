# Python Coach для OpenCode

Python Coach — русскоязычный наставник для тех, кто начинает изучать Python 3. Он объясняет синтаксис на коротких примерах, даёт упражнения с ожидаемым результатом и разбирает код, который ты присылаешь. В одном диалоге можно попросить объяснение, решить задачу и получить подсказку или разбор.

## Быстрый запуск

Установи [OpenCode 2 CLI](https://opencode.ai/docs/#cli) и [Ollama](https://ollama.com/download) для Windows, macOS или Linux. Запусти Ollama. Если он установлен только как CLI и ещё не запущен, выполни `ollama serve` в отдельном терминале.

В другом терминале выполни команды.

```sh
git clone https://github.com/TsaferT/python-coach.git
cd python-coach
ollama pull qwen2.5-coder:1.5b
opencode mini --agent python-coach --model ollama/qwen2.5-coder:1.5b
```

Модель загружается один раз и отвечает на твоём компьютере без ключа API. Для одного ответа в терминале используй `run` вместо `mini`.

```sh
opencode run --agent python-coach --model ollama/qwen2.5-coder:1.5b "Объясни цикл for на коротком примере."
```

Если у тебя уже подключена модель в OpenCode, можно запустить `opencode` из папки проекта и выбрать её через `/models`. Чтобы открыть агента, выбери `python-coach` в `/agents`. [Модели Ollama в OpenCode](https://opencode.ai/docs/providers/#ollama) · [Команды OpenCode](https://opencode.ai/docs/cli/commands/)

## Переносимый запуск на Windows x64

Этот вариант использует OpenCode 2 и переносимый llama.cpp. Скрипт находит установленный OpenCode Desktop или `opencode` в `PATH`. Скачай проект или клонируй его и выполни из его папки.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Setup-PythonCoach.ps1
.\Start-PythonCoach.cmd
```

Первая команда загружает и проверяет по SHA-256 движок и компактную модель Qwen2.5 0.5B, всего около 425 МБ. При прерывании повтори команду установки. Затем `Start-PythonCoach.cmd` можно открывать двойным щелчком. Он запускает модель на `127.0.0.1:18641` и останавливает её при выходе из OpenCode. [Сборка llama.cpp для Windows](https://github.com/ggml-org/llama.cpp/releases/tag/b12728) · [Модель Qwen2.5 0.5B](https://ollama.com/library/qwen2.5:0.5b)

## Что спросить у агента

- «Объясни разницу между списком и кортежем на двух примерах».
- «Дай упражнение на `for` с примером входных данных и ожидаемым результатом».
- «Вот моё решение. Найди первую ошибку и дай подсказку, как исправить».

Агент разбирает код по тексту диалога. Модель может ошибиться в объяснении или ожидаемом выводе, поэтому сверяй результат с запуском в Python.

## Как это устроено

- [Инструкции агента](.opencode/agents/python-coach.md) задают роль, язык ответов и разрешения инструментов.
- [Конфигурация OpenCode](opencode.json) регистрирует агента по умолчанию и локальную модель для переносимого запуска на Windows.
- Скрипты Windows скачивают зависимости в `.local-runtime` и управляют запуском локального сервера модели.

Код и документация распространяются по [лицензии MIT](LICENSE). OpenCode, llama.cpp и модели распространяются по лицензиям своих авторов.
