"""Check the deliverables and record the time the automatic check takes."""

import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

from PIL import Image, ImageOps
from pptx import Presentation
from pypdf import PdfReader

from run_lab import DOCUMENTS, INPUTS, MONTHS, verify_source


ROOT = Path(__file__).resolve().parents[1]


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def check_report(products):
    report = (ROOT / "report/report.md").read_text(encoding="utf-8")
    assert len([line for line in report.splitlines() if line.startswith("| Raspberry Pi ")]) == 3
    assert "| Название | Основная информация | Ключевые цифры | Источник (ссылка) | Дата данных |" in report
    assert report.count("## Источники") == 1
    for product in products:
        assert report.count(product["source"]) == 2
        assert product["date"] in report
    return "Три строки, пять колонок, три ссылки на анонсы и три даты данных."


def check_photos():
    originals = ROOT / "data/original"
    resized = ROOT / "data/resized"
    names = [f"photo_{index:03}.jpg" for index in range(1, 13)]
    assert sorted(p.name for p in originals.glob("*.jpg")) == names
    assert sorted(p.name for p in resized.glob("*.jpg")) == names
    index = load_csv(ROOT / "data/photo_index.csv")
    assert [row["Новое имя"] for row in index] == names
    sources = [row["Исходное имя"] for row in index]
    assert sources == sorted(INPUTS["files"]["data"], key=str.casefold)
    narrow = 0
    animated = 0
    for row in index:
        name = row["Новое имя"]
        verify_source(originals / name, "data", row["Исходное имя"])
        with Image.open(originals / name) as original, Image.open(resized / name) as output:
            source = ImageOps.exif_transpose(original)
            assert original.format == row["Формат исходника"]
            assert getattr(original, "n_frames", 1) == int(row["Кадров"])
            assert source.size == (int(row["Ширина"]), int(row["Высота"]))
            assert output.format == "JPEG"
            assert output.size == (1280, round(source.height * 1280 / source.width))
            narrow += source.width < 1280
            animated += original.format == "GIF"
    return ("12 исходников совпадают с GitVerse по SHA-256. У 12 JPEG-копий ширина 1280 px. "
            f"Увеличены {narrow} узких снимков. Для {animated} GIF-копий взят первый кадр.")


def check_sales():
    tables = ROOT / "tables"
    combined = load_csv(tables / "all_sales.csv")
    expected = []
    for month, label in MONTHS.items():
        source = tables / f"sales_2026-{month}.csv"
        verify_source(source, "tables")
        expected.extend({**row, "Месяц": label} for row in load_csv(source))
    assert combined == expected
    totals = defaultdict(Decimal)
    for row in expected:
        totals[row["Месяц"]] += Decimal(row["Кол-во"]) * Decimal(row["Цена_руб"])
    summary = {row["Месяц"]: Decimal(row["Общий доход, руб."]) for row in load_csv(tables / "summary.csv")}
    assert len(combined) == 30 and len(totals) == 3 and summary == dict(totals)
    amounts = ", ".join(f"{month.lower()} — {value:,.0f}".replace(",", " ") for month, value in totals.items())
    return f"30 строк из исходных CSV. Итоги перепроверены по количеству и цене. Суммы в рублях — {amounts}."


def check_documents():
    docs = ROOT / "docs"
    assert len(list(docs.glob("*.pdf"))) == len(list(docs.glob("*.txt"))) == 3
    for filename, details in DOCUMENTS.items():
        pdf = docs / filename
        verify_source(pdf, "docs")
        output = pdf.with_suffix(".txt").read_text(encoding="utf-8")
        body, summary = output.split("\n\nСаммари\n")
        pages = [(page.extract_text() or "").strip() for page in PdfReader(pdf).pages]
        for page_number, labels in details.get("image_labels", {}).items():
            position = int(page_number) - 1
            assert not pages[position]
            pages[position] = labels
        assert all(pages) and body == "\n\n".join(pages)
        assert summary.strip().splitlines() == details["summary"]
        assert len(details["summary"]) == 3 and all(line.endswith(".") for line in details["summary"])
    return ("Текст из трёх PDF преподавателя сверён с TXT. Надписи двух страниц со схемами "
            "перенесены вручную. В каждом файле три предложения саммари.")


def check_presentation(products):
    file = ROOT / "report/presentation.pptx"
    deck = Presentation(file)
    assert 10 <= len(deck.slides) <= 12
    assert any(shape.has_table for shape in deck.slides[5].shapes)
    assert any(shape.has_chart for shape in deck.slides[6].shapes)
    with ZipFile(file) as package:
        assert package.testzip() is None
        source_links = package.read("ppt/slides/_rels/slide10.xml.rels").decode("utf-8")
        assert all(product["source"] in source_links for product in products)
    return f"{len(deck.slides)} слайдов, таблица, диаграмма и три внешние ссылки на слайде «Источники»."


if __name__ == "__main__":
    start = perf_counter()
    products = json.loads((ROOT / "tools/research.json").read_text(encoding="utf-8"))
    results = [
        ("Отчёт", check_report(products)), ("Фотографии", check_photos()),
        ("Продажи", check_sales()), ("PDF и TXT", check_documents()),
        ("Презентация", check_presentation(products)),
    ]
    elapsed = perf_counter() - start
    lines = ["# Проверка папки перед сдачей", "", "| Результат | Что проверено |", "| --- | --- |"]
    lines.extend(f"| {label} | {detail} |" for label, detail in results)
    lines.extend(["", f"Скрипт выполнил пять групп проверок за {elapsed:.3f} с без учёта запуска OpenCode."])
    (ROOT / "report/checklist.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"LAB_VERIFIED: {len(results)} groups in {elapsed:.3f} s.", flush=True)
