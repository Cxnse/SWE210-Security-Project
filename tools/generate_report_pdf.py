from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "report" / "report_8page.txt"
DEFAULT_OUTPUT = ROOT / "report" / "SWE210_Project_Report_8pages.pdf"


def _try_register_fonts() -> None:
    """
    Optional: improve TR character rendering if a TTF exists.
    We keep it best-effort to avoid breaking generation on Windows.
    """
    candidates = [
        Path(os.environ.get("WINDIR", r"C:\Windows"))
        / "Fonts"
        / "arial.ttf",
        Path(os.environ.get("WINDIR", r"C:\Windows"))
        / "Fonts"
        / "calibri.ttf",
    ]
    for ttf in candidates:
        if ttf.exists():
            pdfmetrics.registerFont(TTFont("BodyFont", str(ttf)))
            return


def _page_decor(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillGray(0.4)
    footer = f"Premium Municipal Reservation System — SWE210  |  {datetime.now().strftime('%Y-%m-%d')}  |  Page {doc.page}"
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, footer)
    canvas.restoreState()


def build_pdf(input_path: Path, output_path: Path) -> None:
    _try_register_fonts()

    styles = getSampleStyleSheet()
    base_font = "BodyFont" if "BodyFont" in pdfmetrics.getRegisteredFontNames() else "Helvetica"

    title = ParagraphStyle(
        "Title",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        spaceAfter=12,
    )
    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        spaceBefore=10,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontName=base_font,
        fontSize=10.5,
        leading=14,
        spaceAfter=6,
    )
    bullet = ParagraphStyle(
        "Bullet",
        parent=body,
        leftIndent=14,
        bulletIndent=6,
    )
    mono = ParagraphStyle(
        "Mono",
        parent=body,
        fontName="Courier",
        fontSize=9.5,
        leading=12,
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.0 * cm,
        topMargin=2.2 * cm,
        bottomMargin=1.8 * cm,
        title="SWE210 Project Report",
        author="Premium Municipal Reservation System",
    )

    story: list = []
    raw = input_path.read_text(encoding="utf-8")
    pages = [p.strip() for p in raw.split("PAGEBREAK")]

    for page_idx, page_text in enumerate(pages):
        if not page_text:
            continue
        lines = [ln.rstrip() for ln in page_text.splitlines()]

        # First non-empty line as title for page 1
        first_nonempty = next((ln for ln in lines if ln.strip()), "")
        if page_idx == 0 and first_nonempty:
            story.append(Paragraph(first_nonempty, title))
            lines = lines[1:]

        for ln in lines:
            if not ln.strip():
                story.append(Spacer(1, 6))
                continue
            if ln.startswith("SWE210") and page_idx != 0:
                story.append(Paragraph(ln, h1))
                continue
            if ln[0].isdigit() and ln[1:3] == ". ":
                story.append(Paragraph(ln, h1))
                continue
            if ln.startswith("- "):
                story.append(Paragraph(ln[2:], bullet, bulletText="•"))
                continue
            if ln.startswith("```") or ln.startswith("    "):
                story.append(Paragraph(ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), mono))
                continue
            story.append(Paragraph(ln, body))

        if page_idx != len(pages) - 1:
            story.append(PageBreak())

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story, onFirstPage=_page_decor, onLaterPages=_page_decor)


if __name__ == "__main__":
    inp = Path(os.environ.get("REPORT_INPUT", str(DEFAULT_INPUT)))
    out = Path(os.environ.get("REPORT_OUTPUT", str(DEFAULT_OUTPUT)))
    build_pdf(inp, out)
    print(f"Wrote: {out}")

