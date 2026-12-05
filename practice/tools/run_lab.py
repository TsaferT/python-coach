"""Build the sourced report and batch-process the course inputs."""

import csv
import json
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from urllib.parse import quote

from PIL import Image, ImageOps
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = json.loads((ROOT / "tools/research.json").read_text(encoding="utf-8"))
INPUTS = json.loads((ROOT / "tools/input_manifest.json").read_text(encoding="utf-8"))
DOCUMENTS = json.loads((ROOT / "tools/pdf_summaries.json").read_text(encoding="utf-8"))
MONTHS = {"01": "Январь", "02": "Февраль", "03": "Март"}
WIDTH = 1280


def verify_source(path, folder, source_name=None):
    filename = source_name or path.name
    digest = INPUTS["files"][folder].get(filename)
    if not digest or sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Input does not match the GitVerse manifest: {filename}")


def build_report():
    lines = [
        "# Три одноплатных компьютера Raspberry Pi",
        "",
        "Сравнение моделей Zero 2 W, 4 Model B и 5 по официальным анонсам производителя.",
        "Дата данных — дата публикации анонса. Цены в долларах США относятся к стартовой конфигурации.",
        "Источники проверены 5 декабря 2026 года.",
        "",
        "| Название | Основная информация | Ключевые цифры | Источник (ссылка) | Дата данных |",
        "| --- | --- | --- | --- | --- |",
    ]
    for product in PRODUCTS:
        figures = (f"4 ядра {product['cpu']}, {product['ghz']} ГГц. "
                   f"ОЗУ при анонсе — {product['ram']}. Стартовая цена — {product['price']} USD.")
        lines.append(f"| {product['name']} | {product['info']} | {figures} | "
                     f"[Анонс Raspberry Pi]({product['source']}) | {product['date']} |")
    lines.extend(["", "## Источники", ""])
    for product in PRODUCTS:
        lines.append(f"- [{product['name']}]({product['source']}) — официальный анонс, {product['date']}.")
    lines.extend(["", "## Краткий вывод", "",
                  "Из трёх моделей у Zero 2 W самая низкая стартовая цена. Pi 4 Model B подходит для работы с двумя дисплеями и USB-периферией. Pi 5 предлагает наибольшую заявленную тактовую частоту и PCIe для расширения.",
                  "",
                  "Для сравнения производительности в конкретной задаче нужны одинаковые тесты. «Нет данных» обозначает показатель, которого нет в источнике."])
    (ROOT / "report").mkdir(exist_ok=True)
    path = ROOT / "report/report.md"
    if not path.exists():
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Report: 3 products; 3 official announcement links.", flush=True)


def process_photos():
    data = ROOT / "data"
    originals = data / "original"
    resized = data / "resized"
    photos = sorted(data.glob("*.jpg"), key=lambda path: path.name.casefold())
    names = [f"photo_{index:03}.jpg" for index in range(1, 13)]
    originals.mkdir(exist_ok=True)
    resized.mkdir(exist_ok=True)
    index = data / "photo_index.csv"
    if not index.exists():
        if len(photos) != len(names):
            raise ValueError(f"Expected 12 input photos, got {len(photos)}")
        manifest = []
        for photo, name in zip(photos, names):
            verify_source(photo, "data")
            with Image.open(photo) as opened:
                if opened.format not in {"JPEG", "GIF"}:
                    raise ValueError(f"Unexpected source image format: {photo.name}")
                image_format = opened.format
                frames = getattr(opened, "n_frames", 1)
                width, height = ImageOps.exif_transpose(opened).size
            source_url = f"{INPUTS['input_directory']}/data/{quote(photo.name)}"
            manifest.append([photo.name, name, width, height, image_format, frames, source_url])
        write_csv(index, ["Исходное имя", "Новое имя", "Ширина", "Высота",
                          "Формат исходника", "Кадров", "Источник"], manifest)

    with index.open(encoding="utf-8-sig", newline="") as handle:
        manifest = list(csv.DictReader(handle))
    if ([row["Новое имя"] for row in manifest] != names or
            [row["Исходное имя"] for row in manifest] != sorted(INPUTS["files"]["data"], key=str.casefold)):
        raise ValueError("The photo index does not match the 12 expected filenames.")
    for row in manifest:
        filename = row["Исходное имя"]
        source = data / filename
        target = originals / row["Новое имя"]
        if source.exists() and not target.exists():
            verify_source(source, "data")
            source.rename(target)
        elif source.exists() or not target.exists():
            raise ValueError(f"Conflicting or missing copy of {filename}")
        else:
            verify_source(target, "data", filename)

    start = perf_counter()
    for name in names:
        with Image.open(originals / name) as opened:
            source = ImageOps.exif_transpose(opened).convert("RGB")
            height = round(source.height * WIDTH / source.width)
            result = source.resize((WIDTH, height), Image.Resampling.LANCZOS)
            result.save(resized / name, quality=91, optimize=True)
        with Image.open(resized / name) as exported:
            if exported.size != (WIDTH, height):
                raise ValueError(f"Unexpected resized dimensions for {name}")
    elapsed = perf_counter() - start
    narrow = sum(int(row["Ширина"]) < WIDTH for row in manifest)
    animated = sum(int(row["Кадров"]) > 1 for row in manifest)
    print(f"Photos: {len(names)} originals, {len(names)} JPEG copies at {WIDTH}px. "
          f"{narrow} upscaled, first frame used for {animated} GIFs. Resize {elapsed:.2f} s.", flush=True)


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def process_sales():
    tables = ROOT / "tables"
    combined = []
    summary = []
    header = None
    for month, label in MONTHS.items():
        path = tables / f"sales_2026-{month}.csv"
        verify_source(path, "tables")
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            header = header or reader.fieldnames
            if not header or reader.fieldnames != header:
                raise ValueError(f"Unexpected CSV columns for {label}")
            rows = list(reader)
        income = sum((Decimal(row["Сумма_руб"]) for row in rows), Decimal(0))
        for row in rows:
            expected = Decimal(row["Кол-во"]) * Decimal(row["Цена_руб"])
            if expected != Decimal(row["Сумма_руб"]):
                raise ValueError(f"Income mismatch for {row['Товар']} on {row['Дата']}")
            combined.append([row[field] for field in header] + [label])
        summary.append([label, f"{income:.2f}"])
    write_csv(tables / "all_sales.csv", header + ["Месяц"], combined)
    write_csv(tables / "summary.csv", ["Месяц", "Общий доход, руб."], summary)
    print(f"Sales: {len(combined)} rows in 3 source CSV files. Monthly totals "
          + "/".join(row[1] for row in summary) + " RUB.", flush=True)


def process_documents():
    docs = ROOT / "docs"
    for filename, details in DOCUMENTS.items():
        pdf = docs / filename
        verify_source(pdf, "docs")
        pages = PdfReader(pdf).pages
        content = []
        for number, page in enumerate(pages, 1):
            layer = (page.extract_text() or "").strip()
            page_labels = details.get("image_labels", {}).get(str(number), "")
            if not layer and not page_labels:
                raise ValueError(f"Missing text in {pdf.name}, page {number}")
            content.append(layer or page_labels)
        content = "\n\n".join(content)
        summary = "\n".join(details["summary"])
        pdf.with_suffix(".txt").write_text(f"{content}\n\nСаммари\n{summary}\n", encoding="utf-8")
        print(f"Document: {filename}, {len(pages)} pages and 3 summary sentences.", flush=True)


if __name__ == "__main__":
    build_report()
    process_photos()
    process_sales()
    process_documents()
    print("LAB_REPORT_AND_BATCH_OK", flush=True)
