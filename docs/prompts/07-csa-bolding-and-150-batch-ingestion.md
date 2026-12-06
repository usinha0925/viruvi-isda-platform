# CSA defined-term styling and 150-agreement ingestion

Polish the synthetic CSA rendering and run the complete generated dataset through
PDF, DOCX, PostgreSQL, and Alfresco.

## CSA styling

- Render the CSA section title in bold uppercase as
  `PARAGRAPH 13. ELECTIONS AND VARIABLES TO THE CREDIT SUPPORT ANNEX`.
- Bold these inline defined terms throughout Paragraph 13 in both PDF and DOCX:
  Base Currency, Eligible Currency, Threshold, Minimum Transfer Amount,
  Independent Amount, Rounding, Valuation Agent, Valuation Date, Valuation Time,
  Notification Time, Custodian, and Interest Rate.
- Preserve the document's existing Schedule-first layout and synthetic content.

## Batch generation and verification

Run `.venv/Scripts/python.exe -m viruvi_isda.generator --count 150 --format both`
with `PYTHONPATH=src`. The completed seed-42 run generated 150 PDFs and 150 DOCX
files, including 50 scanned PDFs, and verified 150 PostgreSQL `isda_ground_truth`
rows plus 300 Alfresco artifacts in `Viruvi-ISDA-Repository`.

The concise run summary is retained in
[`data/synthetic_150/verification.json`](../../data/synthetic_150/verification.json).
Verify code behavior with `uv run pytest -q tests` and lint with
`uv run ruff check --config "line-length=100" src/viruvi_isda/docx_renderer.py
src/viruvi_isda/pdf_renderer.py tests/test_generator.py`.
