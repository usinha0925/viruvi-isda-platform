from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = ROOT / "data" / "templates"
SOURCE_PDF = TEMPLATE_DIR / "2002-ISDA-Master-Agreement.pdf"
OUTPUT_DOCX = TEMPLATE_DIR / "2002-ISDA-Master-Agreement-template.docx"
FIELD_MANIFEST = TEMPLATE_DIR / "2002-ISDA-Master-Agreement-fields.json"

PLACEHOLDER_FIELDS = (
    "agreement_id",
    "execution_date",
    "party_a_legal_name",
    "party_a_jurisdiction",
    "party_a_governing_law",
    "party_a_currency",
    "party_a_lei",
    "party_b_legal_name",
    "party_b_jurisdiction",
    "party_b_governing_law",
    "party_b_currency",
    "party_b_lei",
    "stated_party_b_lei",
    "umbrella_fund_name",
    "transferee_legal_name",
    "novation_date",
    "csa_base_currency",
    "party_a_threshold",
    "party_b_threshold",
    "party_a_mta",
    "party_b_mta",
    "party_b_independent_amount",
    "valuation_agent",
    "valuation_time",
    "party_b_rating_trigger",
    "scenario",
)


def add_field_row(table: object, label: str, placeholder: str) -> None:
    row = table.add_row()  # type: ignore[attr-defined]
    row.cells[0].text = label
    row.cells[1].text = f"{{{{{placeholder}}}}}"
    for run in row.cells[1].paragraphs[0].runs:
        run.font.name = "Courier New"
        run.font.color.rgb = RGBColor(31, 78, 121)


def field_manifest() -> dict[str, object]:
    properties: dict[str, object] = {
        "agreement_id": {"type": "string", "description": "Synthetic document identifier"},
        "execution_date": {"type": "string", "format": "date"},
        "scenario": {
            "type": "string",
            "enum": [
                "CLEAN_ONBOARDING",
                "UMBRELLA_LEI_MISMATCH",
                "COUNTERPARTY_NOVATION",
                "ASYMMETRIC_TRIGGERS",
            ],
        },
        "party_a_legal_name": {"type": "string"},
        "party_a_jurisdiction": {"type": "string"},
        "party_a_governing_law": {"type": "string"},
        "party_a_currency": {"type": "string", "enum": ["USD", "EUR", "JPY", "HKD"]},
        "party_a_lei": {"type": "string", "pattern": "^.{20}$"},
        "party_b_legal_name": {"type": "string"},
        "party_b_jurisdiction": {"type": "string"},
        "party_b_governing_law": {"type": "string"},
        "party_b_currency": {"type": "string", "enum": ["USD", "EUR", "JPY", "HKD"]},
        "party_b_lei": {"type": "string", "pattern": "^.{20}$"},
        "stated_party_b_lei": {"type": "string", "pattern": "^.{20}$"},
        "umbrella_fund_name": {"type": ["string", "null"]},
        "transferee_legal_name": {"type": ["string", "null"]},
        "novation_date": {"type": ["string", "null"], "format": "date"},
        "csa_base_currency": {"type": "string", "enum": ["USD", "EUR", "JPY", "HKD"]},
        "party_a_threshold": {"type": "number", "minimum": 0},
        "party_b_threshold": {"type": "number", "minimum": 0},
        "party_a_mta": {"type": "number", "minimum": 0},
        "party_b_mta": {"type": "number", "minimum": 0},
        "party_b_independent_amount": {"type": "number", "minimum": 0},
        "valuation_agent": {"type": "string"},
        "valuation_time": {"type": "string"},
        "party_b_rating_trigger": {"type": ["string", "null"]},
    }
    required = list(properties)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Synthetic ISDA Template Extraction",
        "type": "object",
        "additionalProperties": False,
        "required": required,
        "properties": properties,
    }


def main() -> None:
    if not SOURCE_PDF.is_file():
        raise FileNotFoundError(SOURCE_PDF)

    reader = PdfReader(SOURCE_PDF)
    if len(reader.pages) != 36:
        raise ValueError(f"Expected 36-page template source, found {len(reader.pages)} pages")

    document = Document()
    section = document.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    styles = document.styles
    styles["Normal"].font.name = "Times New Roman"
    styles["Normal"].font.size = Pt(9)
    styles["Normal"].paragraph_format.space_after = Pt(4)
    styles["Title"].font.name = "Times New Roman"
    styles["Title"].font.size = Pt(18)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    header_run = header.add_run("SYNTHETIC ISDA TEMPLATE — MACHINE-READABLE")
    header_run.font.size = Pt(7)
    header_run.font.color.rgb = RGBColor(128, 128, 128)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("{{agreement_id}}    Page ")
    page_field = OxmlElement("w:fldSimple")
    page_field.set(qn("w:instr"), "PAGE")
    footer._p.append(page_field)

    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("2002 ISDA Master Agreement").bold = True
    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Synthetic generation and extraction template")

    document.add_heading("Machine-readable key attributes", level=1)
    table = document.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "Attribute"
    table.rows[0].cells[1].text = "Placeholder"
    for label in table.rows[0].cells:
        for run in label.paragraphs[0].runs:
            run.bold = True
    for placeholder in PLACEHOLDER_FIELDS:
        add_field_row(table, placeholder, placeholder)

    document.add_heading("Source document text", level=1)
    document.add_paragraph(
        "The following native text was extracted directly from "
        "2002-ISDA-Master-Agreement.pdf. It is included for later LLM extraction and "
        "template-driven generation; no image OCR was used."
    )

    for page_number, page in enumerate(reader.pages, start=1):
        document.add_page_break()
        document.add_heading(f"Source page {page_number} of 36", level=2)
        text = page.extract_text()
        if not text:
            document.add_paragraph(
                "[No native text layer found on this page. OCR is required for this page.]"
            )
            continue
        for block in text.split("\n\n"):
            block = " ".join(block.split())
            if block:
                document.add_paragraph(block)

    document.core_properties.title = "Synthetic 2002 ISDA Master Agreement Template"
    document.core_properties.subject = "Native-text template with machine-readable placeholders"
    document.core_properties.author = "Viruvi Capital - Synthetic Benchmark"
    document.save(OUTPUT_DOCX)

    FIELD_MANIFEST.write_text(
        json.dumps(field_manifest(), indent=2) + "\n",
        encoding="utf-8",
    )

    print(str(OUTPUT_DOCX))
    print(str(FIELD_MANIFEST))


if __name__ == "__main__":
    main()
