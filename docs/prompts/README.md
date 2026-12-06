# AI coding prompt history

These files record the engineering prompts and milestone decisions for the synthetic
ISDA Schedule and CSA project. They are historical setup notes; runtime LLM extraction
prompts belong in `src/viruvi_isda/prompts/`.

| # | Prompt | AI tool | Target modules and artifacts | Milestone verification |
|---|---|---|---|---|
| 01 | [Alfresco content model](./01-alfresco-content-model.md) | Codex | `alfresco_model/viruviModel.xml`; Alfresco model/type | Validate the XML against the Alfresco model schema; confirm `viruvi:isdaAgreement` is available through the Alfresco type endpoint. |
| 02 | [Multi-region generator](./02-multi-region-generator.md) | Codex (pre-Copilot handoff) | `models.py`, `catalog.py`, `generator.py`, `repository.py`; PostgreSQL and Alfresco | Run `uv run pytest -q tests`; run a small local generation and verify scenario allocation and artifacts. |
| 03 | [Realistic Schedule layout](./03-realistic-isda-layout.md) | GitHub Copilot | `drafting.py`, `docx_renderer.py`, `pdf_renderer.py`, `tests/test_generator.py` | Run `uv run pytest -q tests`; verify the masthead, typography, tables, footer, watermark, and scan behavior. |
| 04 | [Full Master Agreement request](./04-full-master-agreement-layout.md) | GitHub Copilot | Historical request affecting `docx_renderer.py` and `pdf_renderer.py`; superseded by the no-reproduction decision | Confirm rendered files contain only the synthetic Schedule/CSA and incorporate the Master Agreement by reference. |
| 05 | [Modular PDF/DOCX generator](./05-modular-generator-pdf-docx.md) | GitHub Copilot | `models.py`, `catalog.py`, `drafting.py`, both renderers, `repository.py`, `generator.py` | Run `uv run pytest -q tests` and a local three-document PDF/DOCX generation. |
| 06 | [Expanded Schedule/CSA field mapping](./06-expanded-isda-csa-field-mapping.md) | GitHub Copilot | `models.py`, `catalog.py`, `drafting.py`, `scripts/build_isda_field_manifest.py`, extraction manifest and prompt | Run `uv run pytest -q tests`; check the manifest's typed Parts 1–5 and CSA definitions. |
| 07 | [CSA bolding and 150-batch ingestion](./07-csa-bolding-and-150-batch-ingestion.md) | GitHub Copilot | `docx_renderer.py`, `pdf_renderer.py`, `generator.py`, `repository.py`, `tests/test_generator.py`, `data/synthetic_150/verification.json` | Run the 150-agreement generator; verify 150 database rows, 300 Alfresco artifacts, and run tests/Ruff. |

## Attribution note

The initial Git history contains one scaffolding commit whose message references
Codex; it includes prompt 01. Prompt 02 predates the Copilot handoff described in the
conversation. Prompts 03–07 document the later GitHub Copilot work. The repository has
no per-prompt commit history, so these labels reflect that commit, file chronology,
and the user's handoff rather than independent authorship metadata.
