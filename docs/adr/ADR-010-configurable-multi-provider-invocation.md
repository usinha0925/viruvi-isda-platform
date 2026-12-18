# ADR-010: Configurable Multi-Provider Invocation

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

Viruvi needs controlled comparisons across models and providers without duplicating
the extraction workflow for each provider API.

## Decision

Use LiteLLM as the provider boundary with explicit, configurable model selection and
inference parameters. Keep provider invocation separate from document fetching,
evaluation and escalation policy. Read secrets and service configuration from the
environment according to repository rules.

Record requested and returned model identifiers where available, effective invocation
configuration, latency and reported token usage. Record cost with its calculation
basis when available; do not represent unavailable measurements as zero. Verify
provider and installed-library compatibility during implementation, including native
structured output support. Unsupported capabilities must remain explicit.

## Consequences

- **Positive:** Centralizes invocation concerns and supports comparable experiments
  without coupling domain extraction to one provider SDK.
- **Trade-off:** An abstraction cannot equalize provider capabilities, supported
  parameters, usage reporting or model behavior. Compatibility requires verification.
