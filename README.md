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
* **Multi-Region & Multi-Scenario Benchmark (`src/viruvi_isda/`):** Generates 150 deterministic synthetic agreements across 4 booking entities (US/NY Law, Ireland/English Law, Japan/English Law, Hong Kong/English Law) and 4 risk scenarios:
  * `CLEAN_ONBOARDING` (40%)
  * `UMBRELLA_LEI_MISMATCH` (23%)
  * `COUNTERPARTY_NOVATION` (20% — Exhibit A Credit Suisse to UBS novations)
  * `ASYMMETRIC_TRIGGERS` (17% — Automatic Early Termination asymmetry)
* **Degraded OCR Simulation:** Renders two-thirds as born-digital PDFs and one-third as rotated, blurred grayscale image-only PDFs to test vision/OCR fallback paths against PostgreSQL ground truth (`isda_ground_truth`).

## Architecture Decision Records (ADRs)

| ADR | Decision | Status |
| :--- | :--- | :--- |
| [ADR-001](./docs/adr/ADR-001-synthetic-benchmark-and-degraded-ocr-corpus.md) | Synthetic Benchmark and Degraded OCR Corpus | Accepted |
| [ADR-002](./docs/adr/ADR-002-alfresco-custom-content-model-and-aspect-separation.md) | Alfresco Custom Content Model and Aspect Separation | Accepted |
| [ADR-003](./docs/adr/ADR-003-bounded-state-machine-vs-autonomous-agent.md) | Bounded State Machine vs. Autonomous Agent Loop | Proposed |
| [ADR-004](./docs/adr/ADR-004-prompt-isolation-and-schema-enforced-extraction.md) | Prompt Isolation and Schema-Enforced Extraction | Accepted |

## Repository Layout

```text
├── alfresco_model/        # Alfresco 26.2 custom dictionary model (viruviModel.xml)
├── data/synthetic_150/    # Seed-42 benchmark outputs & verification.json checksums
├── docs/
│   ├── adr/               # Architecture Decision Records
│   ├── architecture/      # Mermaid C4 & sequence diagrams
│   └── prompts/           # Historical coding-agent engineering notes
├── src/
│   ├── viruvi_isda/       # Phase 1: Synthetic generator, PDF/DOCX renderers, Alfresco & PG sync
│   └── viruvi_isda_platform/ # Phase 2: Agentic extraction, compliance rules, & eval harness
└── tests/                 # Pytest suite for schema, layout, and repository verification
```
