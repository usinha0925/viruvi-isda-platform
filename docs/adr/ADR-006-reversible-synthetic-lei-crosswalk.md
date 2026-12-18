# ADR-006: Reversible Synthetic LEI Crosswalk

- **Status:** Accepted
- **Date:** 2026-12-10

## Context

The benchmark currently uses real-world counterparty names with placeholder identifiers.
That makes synthetic extraction examples look like real entities while preventing
reliable entity lookup. The benchmark needs stable, fictional identities that can be
resolved back to source entities for controlled test evaluation.

## Decision

Maintain a separate `synthetic_entity_crosswalk` PostgreSQL table containing the
verified real LEI and legal name, a deterministic synthetic identifier, and a
correlated fictional name. Synthetic aliases replace identifying name tokens while
retaining broad business/legal descriptors. Persist aliases once and reject conflicting
re-seeding. Lookups from real LEI to synthetic profile and synthetic LEI to real
identity are explicit operations intended for synthetic/test workflows only.

Synthetic identifiers are deterministic 20-character values that intentionally fail
the LEI checksum and must never be submitted to GLEIF as real LEIs. Generated ISDA
documents and ground-truth records use only synthetic names and identifiers; source
identities remain in the crosswalk. The crosswalk therefore enables re-identification
and must not be included in public benchmark fixtures or exposed to the LLM extraction
path.

The fictional names were checked for exact legal-name matches in GLEIF's public LEI
records on 2026-12-10. No exact matches were found. This is not a guarantee that the
names are unused by entities outside that registry.

## Consequences

- **Positive:** Synthetic agreements no longer assert real-world entity names against
  fake LEIs, and the evaluation harness can resolve either identifier direction.
- **Trade-off:** The crosswalk is sensitive linkage data and requires database access
  controls. GLEIF name checks are point-in-time and limited to exact registry matches.
