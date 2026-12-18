# Project Structure

## Project type

Python 3.12+ command-line application with an importable package, two standalone maintenance scripts, and optional PostgreSQL/Alfresco persistence. The package uses the `src/` layout.

## Packages and layers

- `src/viruvi_isda_generator/` — synthetic domain schemas, deterministic synthetic data, document drafting/rendering, command orchestration, repository integration, and paths.
- `src/viruvi_isda_extractor/` — extraction response schema and runtime prompt; the configured console-script target still prints a greeting and does not invoke batch generation.
- `scripts/` — two directly runnable builders: `build_isda_template.py` and `build_isda_field_manifest.py`.
- `tests/` — generator and synthetic-entity test modules covering generation, model validation, PDF/DOCX output, watermark behavior, manifest shape, Alfresco upload requests, local-only mode, and crosswalk behavior.

## Entry points

- `python -m viruvi_isda_generator.generator` is the batch-generation CLI; `generator.run(...)` is the callable batch API.
- `python scripts/build_isda_template.py` builds a separate DOCX from a configured local PDF and writes the base extraction manifest.
- `python scripts/build_isda_field_manifest.py` projects `ISDAExtractionFieldMap` into the existing manifest.
- `viruvi-isda-platform` is declared in `pyproject.toml` and targets `viruvi_isda_extractor:main`, which prints only a greeting.

## Batch data flow

`generator.run` obtains deterministic `ISDASchedule` instances from `catalog.generate_schedules`, uses `drafting.legal_sections` for shared document content, and renders selected PDF and/or editable DOCX outputs under `data/synthetic_150/`. Both renderers produce the Schedule and Paragraph 13 CSA with matching Times New Roman typography, two-column election layouts, tables, execution blocks, and a synthetic footer; the PDF renderer also applies a non-text diagonal watermark. It writes `verification.json`. Unless `--skip-upload` is set, each schedule and its artifacts are persisted through PostgreSQL and Alfresco, then verified.

At count 150, the deterministic allocation is 60 clean-onboarding, 35 umbrella-LEI-mismatch, 30 counterparty-novation, and 25 asymmetric-trigger agreements; every third output is a scanned PDF. The recorded verification file confirms 150 PDFs, 150 DOCX files, 50 scanned PDFs, 150 PostgreSQL rows, and 300 Alfresco nodes.

## Data and prompts

- `data/templates/2002-ISDA-Master-Agreement-fields.json` is the JSON Schema extraction manifest, including the expanded Pydantic Schedule Parts 1–5 and CSA Paragraph 13 definitions.
- `alfresco_model/viruviModel.xml` declares the `viruvi:isdaAgreement` content type and `viruvi:collateralTerms` aspect.
- `src/viruvi_isda_extractor/prompts/isda-template-extraction.txt` is a prompt asset; no runtime extractor or LiteLLM invocation is wired into the batch-generation path.
- PDF/DOCX batch renderers generate the synthetic Schedule and CSA; they do not consume the local Master Agreement source document.
