# ADR-004: Prompt Isolation and Schema-Enforced Extraction

- **Status:** Accepted (Enforced via `AGENTS.md`)
- **Date:** 2026-12-09

## Context

Mixing engineering/coding-agent instructions with production LLM extraction prompts causes prompt drift, accidental leakage of internal notes into runtime context, and fragile parsing.

## Decision

Strictly separate engineering prompt history (`docs/prompts/`) from runtime extraction prompts (`src/viruvi_isda/prompts/isda-template-extraction.txt`), and validate all model outputs against strict Pydantic v2 schemas (`ISDASchedule`, `CSAParagraph13`) with automated retry-on-validation-error before touching Alfresco or PostgreSQL.

## Consequences

- **Positive:** Prompts are versioned, testable artifacts; malformed JSON or invalid enum values (such as currency codes or governing law) are caught deterministically before persistence.
- **Trade-off:** Adds validation latency when a model fails schema constraints on degraded scanned PDFs, requiring fallback routing to a higher-capability vision model.
