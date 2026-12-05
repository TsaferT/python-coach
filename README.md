# Практическая работа в OpenCode

Проект показывает, как автоматизировать типовые учебные операции в OpenCode. В примере собраны сведения о трёх моделях Raspberry Pi, обработаны выданные преподавателем фотографии, CSV и PDF и проверена презентация из 10 слайдов.

## Готовые материалы

- [Отчёт о Raspberry Pi](practice/report/report.md) с датами данных и ссылками на официальные анонсы.
- [Презентация PowerPoint](practice/report/presentation.pptx) со сравнительной таблицей, диаграммой и источниками.
- [Итоги продаж](practice/tables/summary.csv), [саммари статей](practice/tools/pdf_summaries.json) и [соответствие имён фотографий](practice/data/photo_index.csv).
- [Чек-лист проверки](practice/report/checklist.md) и [журнал выполнения в OpenCode](practice/report/opencode-session.json).

## Как получить полный комплект

Понадобятся Git, Python 3 и доступ к GitVerse. Для запуска через интерфейс также установи [OpenCode](https://opencode.ai/docs/#cli).

```sh
git clone https://github.com/TsaferT/opencode-practice.git
cd opencode-practice
python -m pip install -r requirements.txt
python practice/tools/reproduce.py
```

В Linux и macOS команда Python может называться `python3`. Скрипт загружает 18 исходных файлов из закреплённого коммита преподавателя, сверяет SHA-256 и создаёт `practice/data/original/`, `practice/data/resized/`, `practice/tables/all_sales.csv` и три `practice/docs/*.txt`. Затем он сверяет результаты и обновляет чек-лист. [Манифест исходников](practice/tools/input_manifest.json)

Чтобы выполнить те же операции через OpenCode, после установки зависимостей перейди в `practice`, запусти `opencode`, нажми `!` для режима оболочки и введи `python tools/reproduce.py`. OpenCode покажет команду, результат и код завершения. [Режим оболочки OpenCode](https://opencode.ai/docs/cli/tui/#shell)

Разбор работы, названия слайдов и материал для домашнего задания собраны в [инструкции к практической](practice/README.md).

## Источники и лицензия

Готовый код и документация распространяются по [лицензии MIT](LICENSE). Фотографии и статьи берутся из репозитория курса при воспроизведении. [Материалы преподавателя на GitVerse](https://gitverse.ru/AShukhman/Open_Code_lab)
