"""Small Markdown-to-Word renderer for the SRO submission reports."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

STUDENT = "Абинсериков Нурасыл, АЖ-41"


def inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    return text.strip()


def _font(run, size: int = 12, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold


def _add_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    table = doc.add_table(rows=len(rows), cols=max(map(len, rows)))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row_index, row in enumerate(rows):
        for column_index in range(len(table.columns)):
            cell = table.cell(row_index, column_index)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell.text = inline(row[column_index]) if column_index < len(row) else ""
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.first_line_indent = Cm(0)
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if row_index == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for run in paragraph.runs:
                    _font(run, 10, bold=row_index == 0)


def markdown_to_docx(markdown_files: list[Path], destination: Path) -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    doc.styles["Normal"].font.size = Pt(12)
    student = doc.add_paragraph()
    student.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(student.add_run(STUDENT), 14, bold=True)
    doc.add_paragraph()

    for markdown_file in markdown_files:
        lines = markdown_file.read_text(encoding="utf-8").splitlines()
        index = 0
        while index < len(lines):
            line = lines[index].strip()
            if not line or line == "---":
                index += 1
                continue
            if line.startswith("|"):
                table_rows = []
                while index < len(lines) and lines[index].strip().startswith("|"):
                    cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                    if not all(re.fullmatch(r":?-+:?", cell.replace(" ", "")) for cell in cells):
                        table_rows.append(cells)
                    index += 1
                _add_table(doc, table_rows)
                doc.add_paragraph()
                continue
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                paragraph = doc.add_paragraph(style="Heading 1" if level == 1 else "Heading 2")
                _font(paragraph.add_run(inline(line[level:].strip())), 14 if level == 1 else 12, bold=True)
            elif line.startswith(("- ", "* ")):
                paragraph = doc.add_paragraph()
                paragraph.paragraph_format.left_indent = Cm(0.7)
                paragraph.paragraph_format.first_line_indent = Cm(0)
                _font(paragraph.add_run("• " + inline(line[2:])))
            else:
                paragraph = doc.add_paragraph()
                paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                _font(paragraph.add_run(inline(line)))
            index += 1

    destination.parent.mkdir(parents=True, exist_ok=True)
    doc.save(destination)
