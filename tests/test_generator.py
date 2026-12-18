from collections import Counter
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import httpx
import pypdfium2 as pdfium
import pytest
from docx import Document
from docx.oxml.ns import qn
from pydantic import ValidationError
from pypdf import PdfReader, PdfWriter

from viruvi_isda_generator.catalog import generate_schedules
from viruvi_isda_generator.docx_renderer import render_docx, validate_docx
from viruvi_isda_generator.drafting import legal_sections, threshold_definition
from viruvi_isda_generator.models import (
    CSAParagraph13,
    ISDASchedule,
    PartyProfile,
    Scenario,
    ScheduleFieldMap,
)
from viruvi_isda_generator.pdf_renderer import apply_watermark, render_pdf, validate_pdf
from viruvi_isda_generator.repository import repository_folder, upload


def test_full_batch_quotas_and_regional_elections() -> None:
    schedules = generate_schedules(150)
    assert Counter(s.scenario for s in schedules) == {
        Scenario.CLEAN_ONBOARDING: 60,
        Scenario.UMBRELLA_LEI_MISMATCH: 35,
        Scenario.COUNTERPARTY_NOVATION: 30,
        Scenario.ASYMMETRIC_TRIGGERS: 25,
    }
    assert sum(s.scanned for s in schedules) == 50
    assert {s.csa.base_currency for s in schedules} == {"USD", "EUR", "JPY", "HKD"}
    assert len({s.agreement_id for s in schedules}) == 150
    for s in schedules:
        assert s.party_a.automatic_early_termination == (s.party_a.currency == "JPY")
        text = " ".join(body for _, body in legal_sections(s))
        assert s.agreement_id in text
        if s.scenario == Scenario.COUNTERPARTY_NOVATION:
            assert s.party_b.legal_name == "Alpine Harbor Credit International"
            assert s.transferee is not None
            assert s.transferee.legal_name == "Meridian Financial AG"
            assert "Exhibit A" in " ".join(title for title, _ in legal_sections(s))
        if s.scenario == Scenario.ASYMMETRIC_TRIGGERS:
            assert s.csa.party_a_threshold > s.csa.party_b_threshold
            assert s.party_b_rating_trigger is not None


def test_novation_requires_transferee() -> None:
    s = next(s for s in generate_schedules(10) if s.scenario == Scenario.COUNTERPARTY_NOVATION)
    payload = s.model_dump()
    payload["transferee"] = None
    with pytest.raises(ValidationError, match="Novation requires"):
        ISDASchedule.model_validate(payload)


def test_smoke_pdf_readability_and_image_only_scan(tmp_path: Path) -> None:
    schedules = generate_schedules(10)
    assert sorted(Counter(s.scenario for s in schedules).values()) == [2, 2, 2, 4]
    assert sum(s.scanned for s in schedules) == 3
    for s in (schedules[0], schedules[2]):
        path = tmp_path / f"{s.agreement_id}.pdf"
        render_pdf(s, path)
        validate_pdf(path)
        with pdfium.PdfDocument(path) as pdf:
            assert 1 < len(pdf) < 28
            text_parts: list[str] = []
            for index in range(len(pdf)):
                page = pdf[index]
                textpage = page.get_textpage()
                text_parts.append(textpage.get_text_range())
                textpage.close()
                assert page.get_width() > 0 and page.get_height() > 0
                page.close()
            text = " ".join(" ".join(text_parts).split())
            if s.scanned:
                assert not text.strip()
            else:
                assert s.agreement_id in text
                assert "Part 4" in text and "Paragraph 13" in text
                for section in ("Part 1.", "Part 2.", "Part 3.", "Part 4.", "Part 5."):
                    assert section in text
                assert "Valuation Percentage" in text
                assert "Covered by Section" in text
                assert "By:" in text and "Name:" in text and "Title:" in text
                assert "Three-Party Novation" in text
        if not s.scanned:
            reader = PdfReader(path)
            first_page = reader.pages[0].extract_text()
            assert "SCHEDULE" in first_page
            assert "Master Agreement identified above is incorporated by reference" in first_page
            assert "ISDA®" not in first_page


def test_pdf_masthead_uses_schedule_typography(tmp_path: Path) -> None:
    schedule = generate_schedules(1)[0]
    path = tmp_path / "schedule.pdf"
    render_pdf(schedule, path)
    page = PdfReader(BytesIO(path.read_bytes())).pages[0]
    found: dict[str, tuple[str, float]] = {}

    def collect_font(
        text: str,
        cm: list[float],
        tm: list[float],
        font_dict: dict[str, str] | None,
        font_size: float,
    ) -> None:
        if not text.strip() or font_dict is None:
            return
        if "SCHEDULE" in text:
            label = "schedule"
        elif text.strip() == "2002 ISDA Master Agreement":
            label = "agreement_title"
        elif text.strip().startswith("dated as of"):
            label = "execution_date"
        elif text.strip() == "to the":
            label = "to_the"
        else:
            return
        found[label] = (str(font_dict["/BaseFont"]), font_size)

    page.extract_text(visitor_text=collect_font)
    assert {label: round(size) for label, (_, size) in found.items()} == {
        "schedule": 11,
        "to_the": 10,
        "agreement_title": 11,
        "execution_date": 10,
    }
    assert all("TimesNewRomanPS" in font_name for font_name, _ in found.values())


def test_pdf_csa_title_and_defined_terms_are_bold(tmp_path: Path) -> None:
    schedule = next(s for s in generate_schedules(10) if not s.scanned)
    path = tmp_path / "csa.pdf"
    render_pdf(schedule, path)
    reader = PdfReader(path)
    all_text = " ".join(page.extract_text() or "" for page in reader.pages)
    assert "PARAGRAPH 13. ELECTIONS AND VARIABLES TO THE CREDIT SUPPORT ANNEX" in all_text

    terms = (
        "Base Currency",
        "Eligible Currency",
        "Eligible Currencies",
        "Threshold",
        "Thresholds",
        "Minimum Transfer Amount",
        "Independent Amount",
        "Independent Amounts",
        "Rounding",
        "Valuation Agent",
        "Valuation Date",
        "Valuation Time",
        "Notification Time",
        "Custodian",
        "Interest Rate",
    )
    bold_text: list[str] = []
    for page in reader.pages:
        page.extract_text(
            visitor_text=lambda text, cm, tm, font, size: (
                bold_text.append(text)
                if font and "Bold" in str(font.get("/BaseFont", ""))
                else None
            )
        )
    normalized_bold_text = " ".join(" ".join(bold_text).split()).casefold()
    assert all(term.casefold() in normalized_bold_text for term in terms)


def test_identifier_lengths_and_nav_elections() -> None:
    for s in generate_schedules(10):
        for lei in (s.party_a.lei, s.party_b.lei, s.stated_party_b_lei):
            assert len(lei) == 20 and lei.isalnum()
        if s.transferee:
            assert len(s.transferee.lei) == 20 and s.transferee.lei.isalnum()
        sections = dict(legal_sections(s))
        assert "SYNTHETIC" not in sections["Preamble"]
        csa = sections["Paragraph 13. Elections to the Credit Support Annex"]
        if s.party_a.currency == "USD":
            assert "New York Law - Bilateral Security Interest" in csa
        else:
            assert "English Law - Bilateral Title Transfer" in csa
        if s.umbrella_fund_name:
            assert "3% of Net Asset Value" in sections["Part 1. Termination Provisions"]
            assert "30%" in sections["Part 1. Termination Provisions"]
    assert "USD 100,000" in threshold_definition(Decimal(100000), "USD")


def test_schedule_field_map_covers_all_schedule_parts_and_csa_terms() -> None:
    schedules = generate_schedules(10)
    assert all(
        set(s.schedule_fields.model_dump()) == {"part_1", "part_2", "part_3", "part_4", "part_5"}
        for s in schedules
    )
    for schedule in schedules:
        fields = schedule.schedule_fields
        assert fields.part_1.termination_currency == schedule.csa.base_currency
        assert fields.part_1.party_a_cross_default_applies
        assert fields.part_1.party_b_cross_default_applies
        assert fields.part_2.party_a_tax_jurisdiction == schedule.party_a.jurisdiction
        assert fields.part_2.party_b_tax_jurisdiction == schedule.party_b.jurisdiction
        assert fields.part_3.document_deliveries
        assert fields.part_4.party_a_notice.email.endswith("@example.invalid")
        assert fields.part_4.party_b_notice.email.endswith("@example.invalid")
        assert fields.part_5.regulatory_cooperation
        if schedule.umbrella_fund_name:
            assert fields.part_1.additional_termination_event_codes == ("FUND_NAV_DECLINE",)
            assert any(
                item.document_type == "FUND_NAV_STATEMENT"
                for item in fields.part_3.document_deliveries
            )
        elif schedule.party_b_rating_trigger:
            assert fields.part_1.additional_termination_event_codes == ("PARTY_B_RATING_DOWNGRADE",)
        else:
            assert fields.part_1.additional_termination_event_codes == ()

        assert schedule.csa.eligible_currencies == ("USD", "EUR", "JPY", "HKD")
        assert schedule.csa.rounding_unit == Decimal(1000)
        assert schedule.csa.dispute_resolution_days == 2
        assert schedule.csa.independent_dealer_quote_count == 3
        assert schedule.csa.party_a_independent_amount == 0
        assert {item.currency for item in schedule.csa.interest_rate_benchmarks} == {
            "USD",
            "EUR",
            "JPY",
            "HKD",
        }
        assert schedule.csa.collateral_transfer_method == (
            "SECURITY_INTEREST"
            if schedule.party_a.governing_law == "State of New York"
            else "TITLE_TRANSFER"
        )


def test_extraction_manifest_includes_typed_schedule_and_csa_mappings() -> None:
    import json

    manifest_path = Path("data/templates/2002-ISDA-Master-Agreement-fields.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    schedule_definition = manifest["properties"]["schedule_fields"]["$ref"].rsplit("/", 1)[-1]
    csa_definition = manifest["properties"]["csa_elections"]["$ref"].rsplit("/", 1)[-1]
    definitions = manifest["$defs"]
    assert set(manifest["$defs"][schedule_definition]["properties"]) == set(
        ScheduleFieldMap.model_fields
    )
    assert set(definitions[csa_definition]["properties"]) == set(CSAParagraph13.model_fields)
    assert {"schedule_fields", "csa_elections"} <= set(manifest["required"])


def test_upload_sends_individual_alfresco_properties(tmp_path: Path) -> None:
    schedule = generate_schedules(10)[0]
    path = tmp_path / f"{schedule.agreement_id}.pdf"
    path.write_bytes(b"%PDF-test")

    def respond(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(404)
        body = request.read()
        assert b'name="viruvi:agreementId"' in body
        assert schedule.agreement_id.encode() in body
        assert b'name="viruvi:leiVerificationStatus"' in body
        assert b"PENDING" in body
        assert b'name="properties"' not in body
        return httpx.Response(201, json={"entry": {"id": "synthetic-node"}})

    # Reserved mock hostname; no network or configured service endpoint is involved.
    with httpx.Client(
        base_url="https://alfresco.invalid/", transport=httpx.MockTransport(respond)
    ) as client:
        assert upload(client, "folder", schedule, path) == "synthetic-node"


def test_repository_folder_uses_configured_folder_node() -> None:
    folder_id = "d6aecc2f-756d-4f67-aecc-2f756d9f6754"

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == f"/nodes/{folder_id}"
        return httpx.Response(200, json={"entry": {"id": folder_id, "isFolder": True}})

    with httpx.Client(
        base_url="https://alfresco.invalid/", transport=httpx.MockTransport(respond)
    ) as client:
        assert repository_folder(client, folder_id) == folder_id


def test_repository_folder_rejects_non_folder_node() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"entry": {"isFolder": False}})

    with (
        httpx.Client(
            base_url="https://alfresco.invalid/", transport=httpx.MockTransport(respond)
        ) as client,
        pytest.raises(RuntimeError, match="not a folder"),
    ):
        repository_folder(client, "not-a-folder")


@pytest.mark.parametrize("lei", ["SHORT", "X" * 21, 12345678901234567890])
def test_party_rejects_invalid_lei(lei: object) -> None:
    payload = generate_schedules(1)[0].party_a.model_dump()
    payload["lei"] = lei
    with pytest.raises(ValidationError):
        PartyProfile.model_validate(payload)


def test_watermark_is_image_only_and_applied_to_every_page() -> None:
    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=612, height=792)
    apply_watermark(writer)
    buffer = BytesIO()
    writer.write(buffer)
    reader = PdfReader(buffer)
    for page in reader.pages:
        assert not page.extract_text().strip()
        assert len(page.images) == 1
        operators = [op for _, op in page.get_contents().operations]
        assert b"Do" in operators
        assert not any(op in (b"Tj", b"TJ", b"'", b'"') for op in operators)


def test_docx_contains_editable_elections_and_novation(tmp_path: Path) -> None:
    schedule = next(
        s for s in generate_schedules(5) if s.scenario == Scenario.COUNTERPARTY_NOVATION
    )
    path = tmp_path / "agreement.docx"
    render_docx(schedule, path)
    validate_docx(path)
    doc = Document(path)
    text = " ".join(
        [p.text for p in doc.paragraphs]
        + [cell.text for table in doc.tables for row in table.rows for cell in row.cells]
    )
    masthead = doc.paragraphs[:8]
    assert [paragraph.text for paragraph in masthead] == [
        "SCHEDULE",
        "to the",
        "2002 ISDA Master Agreement",
        (
            f"dated as of {schedule.execution_date.strftime('%B')} "
            f"{schedule.execution_date.day}, {schedule.execution_date.year}"
        ),
        "between",
        f'{schedule.party_a.legal_name.upper()} ("Party A")',
        "and",
        f'{schedule.party_b.legal_name.upper()} ("Party B")',
    ]
    assert [paragraph.runs[0].font.name for paragraph in masthead] == ["Times New Roman"] * 8
    assert [paragraph.runs[0].font.size.pt for paragraph in masthead] == [
        11,
        10,
        11,
        10,
        10,
        10,
        10,
        10,
    ]
    assert doc.sections[0].top_margin.inches == 1
    assert doc.sections[0].bottom_margin.inches == 1
    assert (
        "Master Agreement identified above is incorporated by reference" in doc.paragraphs[8].text
    )
    csa_title = next(
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.text == "PARAGRAPH 13. ELECTIONS AND VARIABLES TO THE CREDIT SUPPORT ANNEX"
    )
    assert csa_title.runs[0].bold
    all_runs = [run for paragraph in doc.paragraphs for run in paragraph.runs] + [
        run
        for table in doc.tables
        for row in table.rows
        for cell in row.cells
        for paragraph in cell.paragraphs
        for run in paragraph.runs
    ]
    bolded = {run.text for run in all_runs if run.bold}
    assert {
        "Base Currency",
        "Eligible Currency",
        "Eligible Currencies",
        "Threshold",
        "Thresholds",
        "Minimum Transfer Amount",
        "Independent Amount",
        "Independent Amounts",
        "Rounding",
        "Valuation Agent",
        "Valuation Date",
        "Valuation Time",
        "Notification Time",
        "custodian",
        "Interest Rate",
    } <= bolded
    assert "Three-Party Novation" in text and "Paragraph 13" in text
    assert "have entered and/or anticipate" not in text
    grids = [t for t in doc.tables if t.style.name == "Table Grid"]
    assert len(grids) == 3
    assert len(grids[0].columns) == 4
    header_shading = grids[0].cell(0, 0)._tc.tcPr.find(qn("w:shd"))
    assert header_shading is not None and header_shading.get(qn("w:fill")) == "F3F4F6"
    borders = grids[0]._tbl.tblPr.find(qn("w:tblBorders"))
    assert borders is not None and borders.find(qn("w:top")).get(qn("w:sz")) == "4"
    assert (
        grids[2].cell(1, 1).text
        == f"{schedule.csa.base_currency} {schedule.csa.party_a_threshold:,.0f}"
    )
    assert grids[2].cell(3, 1).text == f"{schedule.csa.base_currency} 0"
    hanging = next(
        table for table in doc.tables if len(table.columns) == 2 and table.cell(0, 0).text == "(a)"
    )
    assert round(hanging.columns[0].width.inches, 2) == 0.45
    assert round(hanging.columns[1].width.inches, 2) == 6.05
    signature_blocks = [
        table
        for table in doc.tables
        if len(table.columns) == 2
        and any("By:" in cell.text for row in table.rows for cell in row.cells)
    ]
    assert signature_blocks
    assert any(
        "Meridian Financial AG" in c.text for t in doc.tables for row in t.rows for c in row.cells
    )
    assert not doc.sections[0].header.paragraphs[0].text
    assert "SYNTHETIC" in doc.sections[0].footer.paragraphs[0].text
    footer_run = doc.sections[0].footer.paragraphs[0].runs[0]
    assert footer_run.font.size.pt == 7.5
    assert str(footer_run.font.color.rgb) == "808080"


def test_local_only_mode_avoids_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from viruvi_isda_generator import generator

    monkeypatch.setattr(generator, "OUTPUT_DIR", tmp_path)

    def forbidden() -> None:
        raise AssertionError("Local-only generation must not contact external services")

    monkeypatch.setattr(generator, "connected_repository", forbidden)
    result = generator.run(1, seed=99, format="docx", skip_upload=True)
    assert result["docx_count"] == 1 and result["pdf_count"] == 0
    assert result["verified_alfresco_nodes"] == 0
    assert (tmp_path / "VIRUVI-SYN-99-0001.docx").exists()


def test_isda_template_has_native_text_placeholders() -> None:
    from docx import Document

    template = Path("data/templates/2002-ISDA-Master-Agreement-template.docx")
    manifest = Path("data/templates/2002-ISDA-Master-Agreement-fields.json")
    extraction_prompt = Path("src/viruvi_isda_extractor/prompts/isda-template-extraction.txt")

    assert template.is_file()
    assert manifest.is_file()
    assert extraction_prompt.is_file()

    doc = Document(template)
    text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    text += "\n" + "\n".join(
        cell.text for table in doc.tables for row in table.rows for cell in row.cells
    )
    assert "{{agreement_id}}" in text
    assert "{{party_a_lei}}" in text
    assert "{{csa_base_currency}}" in text
    assert "Source page 36 of 36" in text
