# ADR-003: Bounded State Machine vs. Autonomous Agent Loop

- **Status:** Proposed (Phase 2 Target)
- **Date:** 2026-12-09

## Context

Financial contract onboarding requires deterministic audit trails, predictable latency, and strict adherence to compliance checks (LEI verification, novation chain validation, AET asymmetry). An unconstrained autonomous agent loop risks non-deterministic tool ordering, runaway token spend, or skipped compliance checks.

## Decision

Implement orchestration as a **bounded state machine** (Extract -> Schema Validate -> Parallel Compliance Tool Calls -> Risk Routing) rather than an open-ended autonomous loop, exposing external lookups (LEI registry, internal entity hierarchy) via a read-only Model Context Protocol (MCP) server.

## Consequences

- **Positive:** Guarantees every agreement undergoes identical compliance verification steps, bounds worst-case token cost per document, and produces deterministic audit logs.
- **Trade-off:** Less flexible for ad-hoc exploratory legal Q&A, which should be handled by a separate read-only conversational query path.
