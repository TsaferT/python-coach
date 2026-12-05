"""Apply the deck font and add a source note to the embedded chart workbook."""

from copy import copy
from io import BytesIO
from pathlib import Path
from sys import argv
from zipfile import ZipFile

from openpyxl import load_workbook


if __name__ == "__main__":
    deck = Path(argv[1])
    staged = deck.with_suffix(".styled.pptx")
    with ZipFile(deck) as source, ZipFile(staged, "w") as output:
        for member in source.infolist():
            data = source.read(member)
            if "/embeddings/" in member.filename and member.filename.endswith(".xlsx"):
                workbook = load_workbook(BytesIO(data))
                sheet = workbook.active
                sheet.cell(sheet.max_row + 2, 1, "Источник — report.md, стартовые цены из анонсов Raspberry Pi (USD).")
                sheet.column_dimensions["A"].width = 28
                sheet.column_dimensions["B"].width = 18
                for row in sheet.iter_rows():
                    for cell in row:
                        if cell.value is not None:
                            font = copy(cell.font)
                            font.name = "Arial"
                            font.scheme = None
                            cell.font = font
                buffer = BytesIO()
                workbook.save(buffer)
                data = buffer.getvalue()
            output.writestr(member, data)
    staged.replace(deck)
