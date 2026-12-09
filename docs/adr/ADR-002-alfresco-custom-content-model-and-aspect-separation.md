# ADR-002: Alfresco Custom Content Model and Aspect Separation

- **Status:** Accepted (Implemented in `alfresco_model/viruviModel.xml`)
- **Date:** 2026-12-09

## Context

Storing AI-extracted contract terms solely inside an external vector or relational database breaks enterprise ECM governance, searchability, and records management workflows.

## Decision

Model `viruvi:isdaAgreement` extending `cm:content` for core agreement identity and LEI verification state (`PENDING`, `VERIFIED`, `REVIEW_REQUIRED`), and attach mandatory aspect `viruvi:collateralTerms` for CSA Paragraph 13 financial elections, extraction model provenance, and `auditFlagCount`.

## Consequences

- **Positive:** Keeps extracted structured metadata co-located with the immutable legal binary in Alfresco while isolating collateral properties into a reusable aspect.
- **Trade-off:** Monetary properties currently use `d:double`; downstream financial calculations must normalize currency precision and rounding rules in Python (`Decimal`) before write-back.
