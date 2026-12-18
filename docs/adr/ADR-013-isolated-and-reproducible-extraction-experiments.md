# ADR-013: Isolated and Reproducible Extraction Experiments

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

The synthetic corpus provides expected values for measuring extraction. Those values
would invalidate the experiment if exposed to the extraction path. Model comparisons
also require traceability and deliberate repeated invocations.

## Decision

Keep ground truth and the reversible synthetic identity crosswalk outside extraction
inputs, consistent with ADR-001 and ADR-006. Compare outputs with ground truth only
in the evaluation layer. Process each document with an independent request, without
conversation history from other documents.

Version runtime prompts separately from engineering notes as required by ADR-004.
Record document identity and content hash, prompt and schema versions, model/provider
identifiers, effective inference settings and enforcement mode, execution identity,
outputs, failures, latency, token usage and available cost measurements. Record the
pricing basis for estimated cost and distinguish estimates from reported charges.

Measure accuracy, completeness, schema compliance and repeatability separately,
including field-level results and digital versus scanned document performance.
Use low temperature where supported as a baseline setting, without claiming identical
outputs are guaranteed. Retain failed experiments and configuration changes rather
than silently replacing their results. Define scoring, normalization, null handling
and repetition counts before benchmarking.

## Consequences

- **Positive:** Enables traceable comparisons and records both successes and failures
  without leaking expected answers into inference.
- **Trade-off:** Requires experiment metadata and explicit scoring rules. Recorded
  configuration improves reproducibility but cannot freeze provider infrastructure
  or guarantee identical model responses.
