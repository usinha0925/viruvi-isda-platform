# ADR-009: Synchronous Extraction and Resumable Batches

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

The immediate workload is a finite benchmark corpus. Failed batches should resume
without intentionally repeating completed, potentially billable model invocations.
Repeatability experiments must still be able to run the same document intentionally.

## Decision

Expose synchronous extraction for one document. A batch runner invokes it and records
per-document execution state and results to support resumption. Distinguish document
identity and content version, extraction configuration, and intentional execution
identity. Retrying an execution and requesting a new experimental repetition must
remain distinguishable.

Defer queues and messaging infrastructure. Bounded parallel processing may be added
later. Exact idempotency-key construction, checkpoint storage and crash recovery
semantics remain unresolved. This MVP scope complements the later orchestration
target in ADR-003.

## Consequences

- **Positive:** Enables useful batch experiments and resumption with limited
  infrastructure while retaining a source-independent single-document boundary.
- **Trade-off:** A crash after inference but before persistence can still cause a
  duplicate charge; idempotency does not guarantee exactly-once external inference.
