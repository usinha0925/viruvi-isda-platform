# ADR-012: Deterministic Escalation with Versioned YAML Policies

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

Economical models may be sufficient for some documents, while others may benefit from
a more capable model. Business criticality varies by field, so raw completeness alone
is an inadequate escalation policy.

## Decision

Separate deterministic escalation evaluation from model invocation. The orchestrator
owns any subsequent invocation. Maintain versioned YAML policies for field weights,
applicable mandatory fields and escalation thresholds, validated against the extraction
schema and permitted configuration ranges.

Use weighted missing-field percentage as an initial policy design: missing applicable
field weights divided by all applicable field weights, multiplied by 100. Applicable
mandatory-field failures can trigger escalation independently. Applicability rules,
zero-denominator behavior, thresholds and weights require definition and calibration.
Decision audit details should identify the policy and triggering reasons; the exact
return interface remains to be finalized.

Establish individual-model baselines before implementing cascading. Compare measured
cascade accuracy and total cost against a more capable model used alone. A complete
response can still be wrong, and a legitimate null need not require escalation.

## Consequences

- **Positive:** Keeps business rules independently testable without model calls and
  supports policy changes without embedding weights in prompts or extraction models.
- **Trade-off:** Missing-field rules cannot detect every incorrect populated value.
  Poor applicability rules or thresholds can increase cost without improving accuracy.
