# ADR-011: Native Structured Outputs and Defensive Validation

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

Prompt instructions requesting JSON do not themselves enforce the extraction schema.
ADR-004 establishes prompt isolation and application validation; generation-time
schema enforcement is a separate capability.

## Decision

Extend ADR-004 by deriving the provider-facing JSON Schema from the extraction models
in ADR-007. Request native schema enforcement where the selected provider and model
support the required schema. Validate returned data with Pydantic before downstream use.

Record the effective enforcement mode: native strict schema, JSON mode or prompt-only.
Do not silently downgrade enforcement during an experiment. Unsupported schemas,
refusals, truncation and validation failures are explicit outcomes. Exact retry limits
and fallback routing remain unresolved and must be bounded before implementation.

Schema compliance establishes structure, not factual accuracy. Business validation
and ground-truth evaluation remain separate responsibilities.

## Consequences

- **Positive:** Uses the extraction contract for both generation constraints and
  defensive validation while making enforcement differences visible in benchmarks.
- **Trade-off:** Supported schema subsets vary. Even structurally valid responses
  may contain unsupported or incorrect contractual values.
