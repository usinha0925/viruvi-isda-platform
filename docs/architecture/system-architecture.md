# System & Agentic Architecture

## Python Package Boundaries

- `src/viruvi_isda_generator/` owns synthetic entity/catalog data, ISDA domain and
  ground-truth models, document rendering, and repository persistence.
- `src/viruvi_isda_extractor/` owns the runtime extraction prompt and response schema.
  It currently has only a starter CLI; extraction and compliance execution remain target
  architecture. The extraction schema composes the generator-owned schedule and CSA models.

## End-to-End Platform Architecture

```mermaid
flowchart TB
    subgraph Phase1["Phase 1: Synthetic Benchmark & ECM Seeding (Implemented)"]
        CAT["catalog.py & drafting.py<br/>(4 Viruvi Entities, 4 Risk Scenarios)"]
        REN["pdf_renderer.py & docx_renderer.py<br/>(2/3 Digital, 1/3 Rotated/Blurred Scan)"]
        PG[("PostgreSQL<br/>isda_ground_truth + synthetic_entity_crosswalk")]
        ALF[("Alfresco Community 26.2<br/>ISDA Contracts / Executed Contracts<br/>restricted folder; type: viruvi:isdaAgreement")]
        CAT --> REN
        CAT -->|"SQLAlchemy 2.0 db.merge"| PG
        REN -->|"Alfresco v1 REST API<br/>leiVerificationStatus=PENDING"| ALF
    end

    subgraph Phase2["Phase 2: Agentic Extraction & Risk Audit (Target Architecture)"]
        ORCH["Coordinator Workflow<br/>(Bounded State Machine)"]
        OCR["Document Parser / Vision-OCR Router<br/>(Digital Text vs. Scanned PDF Path)"]
        EXT["Clause & CSA Extractor Agent<br/>(Pydantic v2 Schema Enforcement)"]
        LEI["LEI & Novation Verifier Tool<br/>(MCP Server -> GLEIF / Entity Registry)"]
        AUD["Risk & Audit Flag Evaluator<br/>(AET Asymmetry, Umbrella LEI, Thresholds)"]
        HITL["Human-in-the-Loop Queue<br/>(Triggered if Audit Flag Count > 0)"]

        ALF -->|"Fetch Pending Nodes"| ORCH
        ORCH --> OCR
        OCR --> EXT
        EXT --> LEI
        LEI --> AUD
        AUD -->|"Audit Flags == 0 (Auto-Approve)"| ALF
        AUD -->|"Audit Flags > 0 (Escalate)"| HITL
        HITL -->|"Verified Metadata + Audit Count"| ALF
        AUD -.->|"Benchmark Eval Harness"| PG
    end
```

## Multi-Scenario Risk & Verification Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Reviewer as Legal / Credit Ops
    participant Orch as Orchestrator
    participant Alfresco as Alfresco ECM (v1 API)
    participant Extractor as Extraction Agent (LLM)
    participant MCP as Entity & LEI MCP Server

    Orch->>Alfresco: GET /nodes (status = PENDING)
    Alfresco-->>Orch: Agreement PDF + viruvi:agreementId
    Orch->>Extractor: Extract Schedule Parts 1-5 & CSA Para 13 (Strict JSON Schema)
    Extractor-->>Orch: Typed ISDASchedule & CSAParagraph13 Payload

    par Parallel Compliance Checks
        Orch->>MCP: Verify Party B LEI & Check Umbrella Fund Hierarchy
        MCP-->>Orch: Flag UMBRELLA_LEI_MISMATCH if Fund LEI != Principal LEI
    and
        Orch->>MCP: Inspect Exhibit A Novation & Transferor/Transferee LEIs
        MCP-->>Orch: Validate Credit Suisse -> UBS Novation Chain
    and
        Orch->>Orch: Check AET Asymmetry (e.g., Viruvi Japan Party A vs Party B)
    end

    alt Audit Flag Count > 0
        Orch->>Alfresco: PUT /nodes/{id} (status=REVIEW_REQUIRED, auditFlagCount=N)
        Orch->>Reviewer: Surface Extracted Clauses + Page Citations + Risk Flags
        Reviewer->>Alfresco: Approve / Override -> leiVerificationStatus=VERIFIED
    else Clean Onboarding (0 Flags)
        Orch->>Alfresco: PUT /nodes/{id} (Populate viruvi:collateralTerms, status=VERIFIED)
    end
```
