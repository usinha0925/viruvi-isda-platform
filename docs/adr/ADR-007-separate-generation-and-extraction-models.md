# ADR-007: Separate Generation and Extraction Models

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

Synthetic generation models may supply defaults to construct complete agreements.
Reusing those defaults during extraction could silently fill omitted attributes and
award benchmark credit for information the model never extracted.

## Decision

Define separate Pydantic v2 extraction models. Contractual attributes must be required
and nullable, without extraction defaults. An omitted attribute is a validation
failure; an explicit null means the value could not be established. False and zero
remain meaningful extracted values. Reject unexpected fields.

Keep generation models and their existing defaults separate. Do not infer contractual
values merely to satisfy the extraction schema. Whether evidence and exception metadata
are represented per field or separately remains unresolved.

## Consequences

- **Positive:** Distinguishes missing extraction, invalid responses and explicit
  contractual values without allowing generation defaults to conceal failures.
- **Trade-off:** Separate models require deliberate maintenance of corresponding
  fields and evaluation mappings. Null alone does not explain why extraction failed.
