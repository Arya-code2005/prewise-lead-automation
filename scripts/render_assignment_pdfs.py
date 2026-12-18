"""Render assignment Markdown documents as simple, reproducible A4 PDFs."""

from __future__ import annotations

import re
import textwrap
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE_WIDTH = 595.276
PAGE_HEIGHT = 841.89
LEFT = 48
RIGHT = 48
TOP = 54
BOTTOM = 52


def ascii_text(value: str) -> str:
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = value.replace("**", "").replace("`", "")
    value = value.replace("×", "x").replace("−", "-").replace("–", "-").replace("—", "-")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return value.replace("\t", " ").strip()


class Document:
    def __init__(self, title: str, font_size: float = 9.1) -> None:
        self.title = title
        self.font_size = font_size
        self.leading = font_size * 1.28
        self.pages: list[list[str]] = [[]]
        self.y = PAGE_HEIGHT - TOP

    @property
    def stream(self) -> list[str]:
        return self.pages[-1]

    def new_page(self) -> None:
        self.pages.append([])
        self.y = PAGE_HEIGHT - TOP

    def ensure_space(self, height: float) -> None:
        if self.y - height < BOTTOM:
            self.new_page()

    @staticmethod
    def _literal(text: str) -> str:
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def text(self, x: float, y: float, value: str, size: float, bold: bool = False) -> None:
        face = "F2" if bold else "F1"
        self.stream.append(
            f"0 0 0 rg BT /{face} {size:.2f} Tf 1 0 0 1 {x:.2f} {y:.2f} Tm "
            f"({self._literal(ascii_text(value))}) Tj ET"
        )

    def paragraph(
        self, value: str, size: float | None = None, bold: bool = False, indent: float = 0
    ) -> None:
        size = size or self.font_size
        leading = size * 1.3
        max_chars = max(30, int((PAGE_WIDTH - LEFT - RIGHT - indent) / (size * 0.49)))
        clean = ascii_text(value)
        lines = textwrap.wrap(clean, width=max_chars, break_long_words=False) or [""]
        self.ensure_space(len(lines) * leading + 2)
        for line in lines:
            self.text(LEFT + indent, self.y, line, size, bold)
            self.y -= leading
        self.y -= 3

    def heading(self, value: str, level: int) -> None:
        size = 16 if level == 1 else 12 if level == 2 else 10
        self.ensure_space(size + 15)
        self.y -= 3
        self.text(LEFT, self.y, value, size, True)
        self.y -= size * 1.45

    def table(self, rows: list[list[str]]) -> None:
        if not rows:
            return
        columns = max(len(row) for row in rows)
        widths = (
            [132, 52, PAGE_WIDTH - LEFT - RIGHT - 184]
            if columns == 3
            else [145, PAGE_WIDTH - LEFT - RIGHT - 145]
        )
        if len(widths) != columns:
            widths = [(PAGE_WIDTH - LEFT - RIGHT) / columns] * columns
        size = 7.6 if self.font_size <= 8.6 else 7.9
        leading = size * 1.25
        x_positions = [LEFT]
        for width in widths[:-1]:
            x_positions.append(x_positions[-1] + width)
        for index, row in enumerate(rows):
            if row and all(re.fullmatch(r"[-: ]+", cell or "-") for cell in row):
                continue
            row = (row + [""] * columns)[:columns]
            wrapped: list[list[str]] = []
            for cell, width in zip(row, widths):
                clean = ascii_text(cell)
                char_width = max(12, int((width - 9) / (size * 0.48)))
                wrapped.append(
                    textwrap.wrap(clean, width=char_width, break_long_words=False) or [""]
                )
            height = max(len(lines) for lines in wrapped) * leading + 9
            self.ensure_space(height)
            y_bottom = self.y - height + 3
            if index == 0:
                self.stream.append(
                    f"0.89 0.93 0.94 rg {LEFT:.2f} {y_bottom:.2f} "
                    f"{sum(widths):.2f} {height:.2f} re f"
                )
            self.stream.append("0.72 0.77 0.78 RG 0.45 w")
            self.stream.append(f"{LEFT:.2f} {y_bottom:.2f} {sum(widths):.2f} {height:.2f} re S")
            for x in x_positions[1:]:
                self.stream.append(f"{x:.2f} {y_bottom:.2f} m {x:.2f} {self.y + 3:.2f} l S")
            for col, lines in enumerate(wrapped):
                for line_no, line in enumerate(lines):
                    self.text(
                        x_positions[col] + 4,
                        self.y - size - line_no * leading,
                        line,
                        size,
                        bold=(index == 0),
                    )
            self.y = y_bottom - 3
        self.y -= 12


def parse_markdown(source: Path, font_size: float) -> Document:
    lines = source.read_text(encoding="utf-8").splitlines()
    first_heading = next(
        (line.lstrip("# ") for line in lines if line.startswith("# ")), source.stem
    )
    doc = Document(first_heading, font_size)
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            if (
                source.name == "mini_prd.md"
                and heading.group(2) == "Success measures and acceptance"
            ):
                doc.new_page()
            doc.heading(heading.group(2), len(heading.group(1)))
            index += 1
            continue
        if line.startswith("|"):
            rows: list[list[str]] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append([cell.strip() for cell in lines[index].strip().strip("|").split("|")])
                index += 1
            doc.table(rows)
            continue
        if line.startswith("-"):
            doc.paragraph("- " + line[1:].strip(), indent=8)
            index += 1
            continue
        if re.match(r"^\d+\.\s", line):
            doc.paragraph(line, indent=8)
            index += 1
            continue
        if line.startswith("---"):
            doc.y -= 4
            index += 1
            continue
        paragraph = [line]
        index += 1
        while index < len(lines):
            next_line = lines[index].strip()
            if (
                not next_line
                or next_line.startswith(("#", "|", "- "))
                or re.match(r"^\d+\.\s", next_line)
            ):
                break
            paragraph.append(next_line)
            index += 1
        doc.paragraph(" ".join(paragraph))
    return doc


def write_pdf(doc: Document, destination: Path) -> None:
    object_data: list[bytes] = []

    def add(data: bytes) -> int:
        object_data.append(data)
        return len(object_data)

    catalog_id = add(b"")
    pages_id = add(b"")
    font_regular_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    page_ids: list[int] = []
    for page_number, commands in enumerate(doc.pages, start=1):
        commands = [
            "0.16 0.25 0.31 rg",
            f"BT /F2 7 Tf 1 0 0 1 {LEFT} 30 Tm (Prewise Digital | Assignment document) Tj ET",
            f"BT /F1 7 Tf 1 0 0 1 {PAGE_WIDTH - RIGHT - 58} 30 Tm (Page {page_number}) Tj ET",
            *commands,
        ]
        stream = "\n".join(commands).encode("ascii", "replace")
        content_id = add(
            b"<< /Length "
            + str(len(stream)).encode("ascii")
            + b" >>\nstream\n"
            + stream
            + b"\nendstream"
        )
        page_id = add(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R "
                f"/MediaBox [0 0 {PAGE_WIDTH:.3f} {PAGE_HEIGHT:.3f}] "
                f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)
    object_data[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")
    kids = " ".join(f"{item} 0 R" for item in page_ids)
    object_data[pages_id - 1] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>"
    ).encode("ascii")

    destination.parent.mkdir(parents=True, exist_ok=True)
    result = bytearray(b"%PDF-1.4\n%ASCII\n")
    offsets = [0]
    for number, data in enumerate(object_data, start=1):
        offsets.append(len(result))
        result.extend(f"{number} 0 obj\n".encode("ascii"))
        result.extend(data)
        result.extend(b"\nendobj\n")
    xref_offset = len(result)
    result.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    result.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    result.extend(
        f"trailer\n<< /Size {len(offsets)} /Root {catalog_id} 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    destination.write_bytes(result)


def main() -> None:
    documents = (
        (ROOT / "docs/one_page_scoring_rubric.md", ROOT / "docs/scoring_rubric.pdf", 8.6),
        (ROOT / "docs/mini_prd.md", ROOT / "docs/mini_prd.pdf", 8.5),
    )
    for source, destination, size in documents:
        document = parse_markdown(source, size)
        write_pdf(document, destination)
        print(f"{source.relative_to(ROOT)} -> {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
