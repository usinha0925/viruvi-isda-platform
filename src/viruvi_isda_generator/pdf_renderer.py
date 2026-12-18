"""Render original synthetic Schedule and Credit Support Annex PDF fixtures."""

from __future__ import annotations

import os
import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from xml.sax.saxutils import escape

import pypdfium2 as pdfium
from PIL import ImageFilter
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .drafting import (
    collateral_rows,
    document_delivery_rows,
    election_rows,
    incorporation_clause,
    legal_sections,
)
from .models import ISDASchedule

FONT_REGULAR = "ISDA-Times-New-Roman"
FONT_BOLD = "ISDA-Times-New-Roman-Bold"
FONT_ITALIC = "ISDA-Times-New-Roman-Italic"
FONT_BOLD_ITALIC = "ISDA-Times-New-Roman-Bold-Italic"
PAGE_WIDTH = 612
PAGE_HEIGHT = 792
CONTENT_WIDTH = 468
CSA_SOURCE_TITLE = "Paragraph 13. Elections to the Credit Support Annex"
CSA_DISPLAY_TITLE = "PARAGRAPH 13. ELECTIONS AND VARIABLES TO THE CREDIT SUPPORT ANNEX"
CSA_DEFINED_TERM_PATTERN = re.compile(
    r"\b(?:Eligible Currencies|Eligible Currency|Minimum Transfer Amount|"
    r"Independent Amounts|Independent Amount|Base Currency|Thresholds|Threshold|"
    r"Valuation Agent|Valuation Date|Valuation Time|Notification Time|Custodian|"
    r"Interest Rate|Rounding)\b",
    re.IGNORECASE,
)


def format_csa_terms(text: str) -> str:
    parts: list[str] = []
    position = 0
    for match in CSA_DEFINED_TERM_PATTERN.finditer(text):
        parts.append(escape(text[position : match.start()]))
        parts.append(f"<b>{escape(match.group(0))}</b>")
        position = match.end()
    parts.append(escape(text[position:]))
    return "".join(parts)


@lru_cache(maxsize=1)
def register_isda_fonts() -> None:
    """Register installed Times New Roman faces for both body text and headings."""
    font_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    font_paths = {
        FONT_REGULAR: font_dir / "times.ttf",
        FONT_BOLD: font_dir / "timesbd.ttf",
        FONT_ITALIC: font_dir / "timesi.ttf",
        FONT_BOLD_ITALIC: font_dir / "timesbi.ttf",
    }
    missing = [path for path in font_paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "Times New Roman fonts are required to render the ISDA PDF: "
            + ", ".join(str(path) for path in missing)
        )
    for font_name, font_path in font_paths.items():
        pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
    pdfmetrics.registerFontFamily(
        FONT_REGULAR,
        normal=FONT_REGULAR,
        bold=FONT_BOLD,
        italic=FONT_ITALIC,
        boldItalic=FONT_BOLD_ITALIC,
    )


@lru_cache(maxsize=1)
def watermark_image() -> bytes:
    """Create the diagonal watermark as a translucent image, never as PDF text."""
    import reportlab
    from PIL import Image, ImageDraw, ImageFont

    font_path = Path(reportlab.__file__).parent / "fonts" / "VeraBd.ttf"
    font = ImageFont.truetype(str(font_path), 96)
    text = "SYNTHETIC TEST AGREEMENT"
    bounds = font.getbbox(text)
    image = Image.new("RGBA", (bounds[2] + 12, bounds[3] - bounds[1] + 12), (0, 0, 0, 0))
    ImageDraw.Draw(image).text((6, 6 - bounds[1]), text, font=font, fill=(229, 231, 235, 60))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    image.close()
    return buffer.getvalue()


def apply_watermark(writer: PdfWriter) -> None:
    """Stamp the non-text watermark on every page of the completed PDF."""
    overlay = BytesIO()
    canvas = Canvas(overlay, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    canvas.saveState()
    canvas.translate(PAGE_WIDTH / 2, PAGE_HEIGHT / 2)
    canvas.rotate(38)
    canvas.drawImage(
        ImageReader(BytesIO(watermark_image())),
        -265,
        -17,
        width=530,
        height=34,
        mask="auto",
    )
    canvas.restoreState()
    canvas.save()
    watermark_page = PdfReader(overlay).pages[0]
    for page in writer.pages:
        page.merge_page(watermark_page)


def agreement_footer(canvas: Canvas, agreement_id: str, page_number: int) -> None:
    register_isda_fonts()
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#808080"))
    canvas.setFont(FONT_REGULAR, 7.5)
    canvas.drawCentredString(
        PAGE_WIDTH / 2,
        34,
        f"SYNTHETIC TEST AGREEMENT | {agreement_id} | Page {page_number}",
    )
    canvas.restoreState()


def render_pdf(schedule: ISDASchedule, path: Path) -> None:
    """Publish completed output atomically, including when a reader holds the old PDF open."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".pdf", delete=False) as stream:
        pending = Path(stream.name)
    try:
        _render_pdf(schedule, pending)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def _render_pdf(schedule: ISDASchedule, path: Path) -> None:
    register_isda_fonts()
    styles = getSampleStyleSheet()
    styles["BodyText"].fontName = FONT_REGULAR
    styles["BodyText"].fontSize = 10
    styles["BodyText"].leading = 12
    styles["BodyText"].alignment = TA_JUSTIFY
    styles["BodyText"].spaceAfter = 7
    styles["Heading2"].fontName = FONT_BOLD
    styles["Heading2"].fontSize = 10
    styles["Heading2"].leading = 12
    styles["Heading2"].spaceBefore = 10
    styles["Heading2"].spaceAfter = 6
    styles["Normal"].fontName = FONT_REGULAR
    styles["Normal"].fontSize = 10
    styles["Normal"].leading = 12

    masthead_regular = ParagraphStyle(
        "MastheadRegular",
        parent=styles["BodyText"],
        fontName=FONT_REGULAR,
        fontSize=10,
        leading=12,
        alignment=TA_CENTER,
        spaceAfter=1,
    )
    masthead_bold = ParagraphStyle(
        "MastheadBold",
        parent=masthead_regular,
        fontName=FONT_BOLD,
    )
    masthead_title = ParagraphStyle(
        "MastheadTitle",
        parent=masthead_bold,
        fontSize=11,
        leading=13,
    )

    def para(text: str, style: str = "BodyText", *, bold_defined_terms: bool = False) -> Paragraph:
        markup = format_csa_terms(text) if bold_defined_terms else escape(text)
        return Paragraph(markup, styles[style])

    def grid(
        rows: list[list[str]], widths: list[float], *, bold_defined_terms: bool = False
    ) -> Table:
        table = Table(
            [
                [para(cell, "Normal", bold_defined_terms=bold_defined_terms) for cell in row]
                for row in rows
            ],
            colWidths=[CONTENT_WIDTH * width / sum(widths) for width in widths],
            repeatRows=1,
            hAlign="LEFT",
        )
        table.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#6B7280")),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return table

    def signatures(parties: list[tuple[str, str]]) -> KeepTogether:
        cells = [
            Paragraph(
                f"<b>{escape(role)}</b><br/>{escape(name)}<br/><br/>"
                "By: _________________________<br/><br/>Name: ______________________"
                "<br/><br/>Title: _______________________<br/><br/>Date: _______________________",
                styles["Normal"],
            )
            for role, name in parties
        ]
        table = Table([cells], colWidths=[CONTENT_WIDTH / len(parties)] * len(parties))
        style_commands: list[tuple[Any, ...]] = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]
        for column in range(len(parties)):
            style_commands.append(
                ("BOX", (column, 0), (column, 0), 0.5, colors.HexColor("#6B7280"))
            )
        table.setStyle(TableStyle(style_commands))
        return KeepTogether(
            [
                para(
                    "IN WITNESS WHEREOF, the parties have caused this instrument "
                    "to be executed by their duly authorised representatives."
                ),
                table,
            ]
        )

    story: list[Any] = []
    execution_date = (
        f"dated as of {schedule.execution_date.strftime('%B')} "
        f"{schedule.execution_date.day}, {schedule.execution_date.year}"
    )
    masthead = (
        ("SCHEDULE", masthead_title),
        ("to the", masthead_regular),
        ("2002 ISDA Master Agreement", masthead_title),
        (execution_date, masthead_bold),
        ("between", masthead_bold),
        (f'{schedule.party_a.legal_name.upper()} ("Party A")', masthead_bold),
        ("and", masthead_regular),
        (f'{schedule.party_b.legal_name.upper()} ("Party B")', masthead_bold),
    )
    for text, style in masthead:
        story.append(Paragraph(escape(text), style))
    story.append(Spacer(1, 10))
    story.append(para(incorporation_clause()))
    story.append(Spacer(1, 8))

    for title, body in legal_sections(schedule):
        if title == "Preamble":
            continue
        if title.startswith("Paragraph 13."):
            story.append(
                signatures(
                    [
                        ("Party A", schedule.party_a.legal_name),
                        ("Party B", schedule.party_b.legal_name),
                    ]
                )
            )
            story.append(PageBreak())
        elif title.startswith("Exhibit A"):
            story.append(PageBreak())
        display_title = CSA_DISPLAY_TITLE if title == CSA_SOURCE_TITLE else title
        story.append(para(display_title, "Heading2"))

        for section_text in body.split("\n\n"):
            label = (
                re.match(r"^(\([a-z]\))\s+(.*)$", section_text)
                if title.startswith(("Part ", "Paragraph 13"))
                else None
            )
            if label:
                row = Table(
                    [
                        [
                            para(label[1]),
                            para(
                                label[2],
                                bold_defined_terms=title.startswith("Paragraph 13"),
                            ),
                        ]
                    ],
                    colWidths=[0.45 * 72, 6.05 * 72],
                    hAlign="LEFT",
                )
                row.setStyle(
                    TableStyle(
                        [
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("TOPPADDING", (0, 0), (-1, -1), 0),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ]
                    )
                )
                story.append(row)
            else:
                story.append(
                    para(
                        section_text,
                        bold_defined_terms=title.startswith("Paragraph 13"),
                    )
                )

        if title.startswith("Part 3"):
            story.append(grid(document_delivery_rows(), [85, 199, 143, 77]))
        elif title.startswith("Paragraph 13(b)(ii)"):
            story.append(grid(collateral_rows(schedule), [247, 139, 118], bold_defined_terms=True))
        elif title.startswith("Paragraph 13(b)(iv)"):
            story.append(grid(election_rows(schedule), [176, 164, 164], bold_defined_terms=True))
        elif title.startswith("Paragraph 13(g)"):
            story.append(
                signatures(
                    [
                        ("Party A", schedule.party_a.legal_name),
                        ("Party B", schedule.party_b.legal_name),
                    ]
                )
            )
        elif title.startswith("Exhibit A") and schedule.transferee:
            story.append(
                signatures(
                    [
                        ("Remaining Party", schedule.party_a.legal_name),
                        ("Transferor", schedule.party_b.legal_name),
                        ("Transferee", schedule.transferee.legal_name),
                    ]
                )
            )

    def footer(canvas: Canvas, doc: SimpleDocTemplate) -> None:
        agreement_footer(canvas, schedule.agreement_id, doc.page)

    buffer = BytesIO()
    SimpleDocTemplate(
        buffer,
        pagesize=(PAGE_WIDTH, PAGE_HEIGHT),
        leftMargin=72,
        rightMargin=72,
        topMargin=72,
        bottomMargin=72,
        title="ISDA Schedule and Credit Support Annex",
        author="Viruvi Capital - Synthetic Benchmark",
    ).build(story, onFirstPage=footer, onLaterPages=footer)

    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(buffer.getvalue())))
    apply_watermark(writer)
    writer.add_metadata(
        {
            "/Title": "ISDA Schedule and Credit Support Annex",
            "/Author": "Viruvi Capital - Synthetic Benchmark",
        }
    )
    digital_buffer = BytesIO()
    writer.write(digital_buffer)
    writer.close()
    digital = digital_buffer.getvalue()

    if not schedule.scanned:
        path.write_bytes(digital)
        return

    canvas = Canvas(str(path), pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    canvas.setTitle("Synthetic ISDA Schedule and Credit Support Annex")
    canvas.setAuthor("Viruvi Capital - Synthetic Benchmark")
    with pdfium.PdfDocument(digital) as document:
        for index in range(len(document)):
            page = document[index]
            bitmap = page.render(scale=2)
            image = bitmap.to_pil().convert("L")
            image = image.rotate(
                0.45 if index % 2 == 0 else -0.35,
                resample=3,
                expand=False,
                fillcolor=255,
            ).filter(ImageFilter.GaussianBlur(0.45))
            canvas.drawImage(ImageReader(image), 0, 0, width=PAGE_WIDTH, height=PAGE_HEIGHT)
            canvas.showPage()
            image.close()
            bitmap.close()
            page.close()
    canvas.save()


def validate_pdf(path: Path) -> None:
    """Parse every page without rendering images."""
    reader = PdfReader(path, strict=True)
    if not reader.pages:
        raise ValueError("PDF is missing its Schedule and collateral elections")
    for page in reader.pages:
        if page.mediabox.width <= 0 or page.mediabox.height <= 0:
            raise ValueError("PDF has an invalid page box")
        page.get_contents().get_data()
    with pdfium.PdfDocument(path) as document:
        if len(document) != len(reader.pages):
            raise ValueError("PDF readers disagree on the document page count")
