# Viruvi ISDA Platform — Enterprise AI & Legacy ECM Modernization

An enterprise reference architecture for **agentic legal document extraction, counterparty risk auditing, and Alfresco ECM modernization**. Built around 2002 ISDA Master Agreement Schedules and Paragraph 13 Credit Support Annexes (CSAs), the platform pairs a deterministic synthetic benchmark generator with a bounded AI extraction and verification workflow.

## Architecture Overview

See [System & Agentic Architecture](./docs/architecture/system-architecture.md) for the full end-to-end architecture and compliance sequence diagrams.

```mermaid
flowchart LR
    GEN["Synthetic Corpus Generator<br/>(150 Contracts: Digital + Scanned)"] --> PG[("PostgreSQL<br/>Ground Truth")]
    GEN --> ALF[("Alfresco 26.2 ECM<br/>viruvi:isdaAgreement")]
    ALF --> ORCH["Bounded State Machine<br/>(Extract -> Verify -> Route)"]
    ORCH --> MCP["LEI & Entity MCP Server"]
    ORCH --> HITL["HITL Review Queue<br/>(auditFlagCount > 0)"]
    ORCH --> ALF
    ORCH -.->|"Eval Harness"| PG
```

## Key Capabilities & Benchmark Scope

* **Alfresco Custom Content Model (`alfresco_model/viruviModel.xml`):** Extends `cm:content` with `viruvi:isdaAgreement` and mandatory aspect `viruvi:collateralTerms` to store extracted CSA elections, LEI verification status, model provenance, and audit flag counts alongside the legal binary.
* **Multi-Region & Multi-Scenario Benchmark (`src/viruvi_isda_generator/`):** Generates 150 deterministic synthetic agreements across 4 booking entities (US/NY Law, Ireland/English Law, Japan/English Law, Hong Kong/English Law) and 4 risk scenarios:
  * `CLEAN_ONBOARDING` (40%)
  * `UMBRELLA_LEI_MISMATCH` (23%)
  * `COUNTERPARTY_NOVATION` (20% — Exhibit A Credit Suisse to UBS novations)
  * `ASYMMETRIC_TRIGGERS` (17% — Automatic Early Termination asymmetry)
* **Degraded OCR Simulation:** Renders two-thirds as born-digital PDFs and one-third as rotated, blurred grayscale image-only PDFs to test vision/OCR fallback paths against PostgreSQL ground truth (`isda_ground_truth`).
* **Synthetic LEI Crosswalk:** Uses fictional, checksum-invalid identifiers in generated agreements and persists a separate two-way real-to-synthetic mapping in PostgreSQL for explicit synthetic/test lookups. The linkage table should be access-restricted and must not be exposed to the extraction path.

## Architecture Decision Records (ADRs)

| ADR | Decision | Status |
| :--- | :--- | :--- |
| [ADR-001](./docs/adr/ADR-001-synthetic-benchmark-and-degraded-ocr-corpus.md) | Synthetic Benchmark and Degraded OCR Corpus | Accepted |
| [ADR-002](./docs/adr/ADR-002-alfresco-custom-content-model-and-aspect-separation.md) | Alfresco Custom Content Model and Aspect Separation | Accepted |
| [ADR-003](./docs/adr/ADR-003-bounded-state-machine-vs-autonomous-agent.md) | Bounded State Machine vs. Autonomous Agent Loop | Proposed |
| [ADR-004](./docs/adr/ADR-004-prompt-isolation-and-schema-enforced-extraction.md) | Prompt Isolation and Schema-Enforced Extraction | Accepted |
| [ADR-005](./docs/adr/ADR-005-restricted-alfresco-isda-repository.md) | Restricted Alfresco ISDA Repository Access | Accepted |
| [ADR-006](./docs/adr/ADR-006-reversible-synthetic-lei-crosswalk.md) | Reversible Synthetic LEI Crosswalk | Accepted |

## Repository Layout

```text
├── alfresco_model/        # Alfresco 26.2 custom dictionary model (viruviModel.xml)
├── data/synthetic_150/    # Seed-42 benchmark outputs & verification.json checksums
├── docs/
│   ├── adr/               # Architecture Decision Records
│   ├── architecture/      # Mermaid C4 & sequence diagrams
│   └── prompts/           # Historical coding-agent engineering notes
├── src/
│   ├── viruvi_isda_generator/ # Phase 1: Synthetic generator, PDF/DOCX renderers, Alfresco & PG sync
│   └── viruvi_isda_extractor/ # Phase 2 target: extraction prompt/schema and starter CLI
└── tests/                 # Pytest suite for schema, layout, and repository verification
```

`viruvi_isda_extractor` currently contains the runtime extraction prompt, extraction response
schema, and a starter CLI only; extraction and compliance workflows remain target architecture.
