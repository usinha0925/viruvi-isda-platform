"""Editable institutional Schedule, collateral elections, and novation documents."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from docx import Document
from docx.document import Document as WordDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

from .drafting import (
    collateral_rows,
    document_delivery_rows,
    election_rows,
    incorporation_clause,
    legal_sections,
)
from .models import ISDASchedule

MIME_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
CSA_SOURCE_TITLE = "Paragraph 13. Elections to the Credit Support Annex"
CSA_DISPLAY_TITLE = "PARAGRAPH 13. ELECTIONS AND VARIABLES TO THE CREDIT SUPPORT ANNEX"
CSA_DEFINED_TERM_PATTERN = re.compile(
    r"\b(?:Eligible Currencies|Eligible Currency|Minimum Transfer Amount|"
    r"Independent Amounts|Independent Amount|Base Currency|Thresholds|Threshold|"
    r"Valuation Agent|Valuation Date|Valuation Time|Notification Time|Custodian|"
    r"Interest Rate|Rounding)\b",
    re.IGNORECASE,
)


def add_formatted_text(
    paragraph: Paragraph, text: str, *, bold_defined_terms: bool = False
) -> None:
    if not bold_defined_terms:
        paragraph.add_run(text)
        return
    position = 0
    for match in CSA_DEFINED_TERM_PATTERN.finditer(text):
        if match.start() > position:
            paragraph.add_run(text[position : match.start()])
        run = paragraph.add_run(match.group(0))
        run.bold = True
        position = match.end()
    if position < len(text):
        paragraph.add_run(text[position:])


def set_table_borders(
    table: Table, *, color: str = "6B7280", size: str = "4", border_value: str = "single"
) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{edge}")
        border.set(qn("w:val"), border_value)
        if border_value != "nil":
            border.set(qn("w:sz"), size)
            border.set(qn("w:space"), "0")
            border.set(qn("w:color"), color)
        borders.append(border)
    tbl_pr.append(borders)


def add_grid(doc: WordDocument, rows: list[list[str]], *, bold_defined_terms: bool = False) -> None:
    table = doc.add_table(rows=0, cols=len(rows[0]))
    table.style = "Table Grid"
    set_table_borders(table)
    table.autofit = False
    for column in table.columns:
        column.width = Inches(6.5 / len(rows[0]))
    for i, values in enumerate(rows):
        row = table.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, value in zip(row.cells, values):
            cell.text = ""
            for paragraph in cell.paragraphs:
                add_formatted_text(paragraph, value, bold_defined_terms=bold_defined_terms)
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(10)
            if i == 0:
                shading = OxmlElement("w:shd")
                shading.set(qn("w:fill"), "F3F4F6")
                cell._tc.get_or_add_tcPr().append(shading)
                for run in cell.paragraphs[0].runs:
                    run.bold = True
        if i == 0:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    doc.add_paragraph()


def add_signatures(doc: WordDocument, parties: list[tuple[str, str]]) -> None:
    p = doc.add_paragraph(
        "IN WITNESS WHEREOF, the parties have caused this instrument to be "
        "executed by their duly authorised representatives."
    )
    p.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1, cols=len(parties))
    table.autofit = False
    set_table_borders(table)
    for column in table.columns:
        column.width = Inches(6.5 / len(parties))
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    for cell, (role, name) in zip(table.rows[0].cells, parties):
        cell.width = Inches(6.5 / len(parties))
        role_run = cell.paragraphs[0].add_run(role)
        role_run.font.name = "Times New Roman"
        role_run.font.size = Pt(10)
        role_run.bold = True
        name_run = cell.add_paragraph(name).runs[0]
        name_run.font.name = "Times New Roman"
        name_run.font.size = Pt(10)
        signature = cell.add_paragraph("By: __________________________")
        signature.paragraph_format.space_before = Pt(44)
        signature.runs[0].font.name = "Times New Roman"
        signature.runs[0].font.size = Pt(10)
        for label in ("Name", "Title", "Date"):
            run = cell.add_paragraph(f"{label}: ________________________").runs[0]
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)


def add_schedule_masthead(doc: WordDocument, schedule: ISDASchedule) -> None:
    execution_date = (
        f"dated as of {schedule.execution_date.strftime('%B')} "
        f"{schedule.execution_date.day}, {schedule.execution_date.year}"
    )
    lines = (
        ("SCHEDULE", 11, True),
        ("to the", 10, False),
        ("2002 ISDA Master Agreement", 11, True),
        (execution_date, 10, True),
        ("between", 10, True),
        (f'{schedule.party_a.legal_name.upper()} ("Party A")', 10, True),
        ("and", 10, False),
        (f'{schedule.party_b.legal_name.upper()} ("Party B")', 10, True),
    )
    for text, size, bold in lines:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.space_after = Pt(1)
        run = paragraph.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.bold = bold
    clause = doc.add_paragraph(incorporation_clause())
    clause.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    clause.paragraph_format.space_before = Pt(10)
    clause.paragraph_format.space_after = Pt(12)


def add_hanging_row(
    doc: WordDocument, label: str, text: str, *, bold_defined_terms: bool = False
) -> None:
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    set_table_borders(table, border_value="nil")
    widths = (Inches(0.45), Inches(6.05))
    for column, width in zip(table.columns, widths):
        column.width = width
    for index, (cell, value) in enumerate(zip(table.rows[0].cells, (label, text))):
        cell.width = widths[index]
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if index else WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.space_after = Pt(7)
        add_formatted_text(
            paragraph,
            value,
            bold_defined_terms=bold_defined_terms and index == 1,
        )
        for run in paragraph.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)


def validate_docx(path: Path) -> None:
    """Check ZIP integrity, every XML part, and that Word's document model opens."""
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("DOCX ZIP integrity check failed")
        for name in archive.namelist():
            if name.endswith((".xml", ".rels")):
                ElementTree.fromstring(archive.read(name))
    doc = Document(path)
    if not doc.tables or not any("SCHEDULE" == p.text for p in doc.paragraphs):
        raise ValueError("DOCX is missing its Schedule or election tables")


def render_docx(schedule: ISDASchedule, path: Path) -> None:
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = Inches(1)
    section.left_margin = section.right_margin = Inches(1)
    for name in ("Normal", "Title", "Heading 1", "Heading 2", "Header", "Footer"):
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(10)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_after = Pt(6)
    for name in ("Heading 1", "Heading 2"):
        doc.styles[name].font.bold = True
        doc.styles[name].paragraph_format.keep_with_next = True
        doc.styles[name].paragraph_format.space_before = Pt(10)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.05
    section.header.paragraphs[0].text = ""
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.space_after = Pt(0)
    footer_run = footer.add_run(f"SYNTHETIC TEST AGREEMENT | {schedule.agreement_id} | Page ")
    footer_run.font.name = "Times New Roman"
    footer_run.font.size = Pt(7.5)
    footer_run.font.color.rgb = RGBColor.from_string("808080")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    add_schedule_masthead(doc, schedule)
    for title, body in legal_sections(schedule):
        if title == "Preamble":
            continue
        if title.startswith("Paragraph 13."):
            add_signatures(
                doc,
                [
                    ("Party A", schedule.party_a.legal_name),
                    ("Party B", schedule.party_b.legal_name),
                ],
            )
            doc.add_page_break()
        elif title.startswith("Exhibit A"):
            doc.add_page_break()
        display_title = CSA_DISPLAY_TITLE if title == CSA_SOURCE_TITLE else title
        heading = doc.add_heading(
            display_title,
            level=1 if title.startswith(("Part ", "Paragraph 13.", "Exhibit")) else 2,
        )
        if title == CSA_SOURCE_TITLE:
            for run in heading.runs:
                run.bold = True
        for text in body.split("\n\n"):
            label = re.match(r"^(\([a-z]\))\s+(.*)$", text)
            if label and title.startswith(("Part ", "Paragraph 13")):
                add_hanging_row(
                    doc,
                    label[1],
                    label[2],
                    bold_defined_terms=title.startswith("Paragraph 13"),
                )
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_formatted_text(
                    p,
                    text,
                    bold_defined_terms=title.startswith("Paragraph 13"),
                )
        if title.startswith("Part 3"):
            add_grid(doc, document_delivery_rows())
        elif title.startswith("Paragraph 13(b)(ii)"):
            add_grid(doc, collateral_rows(schedule), bold_defined_terms=True)
        elif title.startswith("Paragraph 13(b)(iv)"):
            add_grid(doc, election_rows(schedule), bold_defined_terms=True)
        elif title.startswith("Paragraph 13(g)"):
            add_signatures(
                doc,
                [
                    ("Party A", schedule.party_a.legal_name),
                    ("Party B", schedule.party_b.legal_name),
                ],
            )
        elif title.startswith("Exhibit A") and schedule.transferee:
            add_signatures(
                doc,
                [
                    ("Remaining Party", schedule.party_a.legal_name),
                    ("Transferor", schedule.party_b.legal_name),
                    ("Transferee", schedule.transferee.legal_name),
                ],
            )
    doc.core_properties.title = "ISDA Schedule and Credit Support Annex"
    doc.core_properties.author = "Viruvi Capital - Synthetic Benchmark"
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    validate_docx(path)
