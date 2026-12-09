# ADR-001: Synthetic Benchmark and Degraded OCR Corpus

- **Status:** Accepted (Implemented in `viruvi_isda`)
- **Date:** 2026-12-09

## Context

Real ISDA Master Agreements and Schedules contain confidential counterparty credit terms (thresholds, independent amounts, cross-default triggers) and cannot be safely committed to public repositories or sent to third-party endpoints without governance. Furthermore, enterprise ECM repositories contain a mix of born-digital PDFs and legacy scanned agreements.

## Decision

Build a deterministic, seed-controlled generator (`catalog.py`, `pdf_renderer.py`, `docx_renderer.py`) producing 150 synthetic agreements across 4 booking entities and 4 injected risk scenarios (`CLEAN_ONBOARDING` 40%, `UMBRELLA_LEI_MISMATCH` 23%, `COUNTERPARTY_NOVATION` 20%, `ASYMMETRIC_TRIGGERS` 17%), degrading one-third into rotated/blurred grayscale image PDFs while persisting exact ground truth in PostgreSQL (`isda_ground_truth`).

## Consequences

- **Positive:** Enables automated, zero-leakage regression testing of extraction accuracy across both digital and degraded scanned documents.
- **Trade-off:** Synthetic layouts represent clean Schedule-first structures and must be periodically expanded with noisier multi-amendment edge cases.
