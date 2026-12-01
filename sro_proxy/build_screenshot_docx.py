"""Put the two SRO result screenshots into one separate Word document."""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "word_reports" / "Скриншоты СРО-11 и СРО-12.docx"


def main() -> None:
    document = Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    section.top_margin = Cm(1.4)
    section.bottom_margin = Cm(1.4)
    section.left_margin = Cm(1.4)
    section.right_margin = Cm(1.4)
    document.styles["Normal"].font.name = "Arial"
    document.styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    document.styles["Normal"].font.size = Pt(10)

    items = [
        ("СРО 11 — нагрузочное тестирование прокси-сервера", ROOT / "sro11/results/screenshots/sro11-report.png"),
        ("СРО 12 — проверка безопасности (OWASP ZAP)", ROOT / "sro12/results/screenshots/sro12-report.png"),
    ]
    for index, (title, image_path) in enumerate(items):
        heading = document.add_paragraph()
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = heading.add_run(title)
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(16)
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
        image_paragraph = document.add_paragraph()
        image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        image_paragraph.add_run().add_picture(str(image_path), width=Cm(26.6))
        if index == 0:
            document.add_page_break()

    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    document.save(DESTINATION)
    print(DESTINATION)


if __name__ == "__main__":
    main()
