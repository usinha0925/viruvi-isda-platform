# ADR-008: Source-Independent Document Input

- **Status:** Proposed
- **Date:** 2026-12-10

## Context

Extraction must support documents retrieved from local disk, Alfresco or S3 without
embedding repository access or credentials in the extraction engine. Document parsers
may require random access to binary content.

## Decision

Use a source-independent DocumentInput containing a seekable binary stream, document
identity, content type, an optional filename and an execution idempotency key.
Source adapters retrieve content and provide a seekable stream, buffering when needed.
Document processing handles parsing or OCR before model extraction as appropriate.

Keep source fetching outside extraction. Define stream ownership, buffering limits
and format detection responsibilities before implementing the interface; these details
are not settled by this record.

## Consequences

- **Positive:** Supports in-memory tests and multiple repositories through a stable
  extraction boundary, analogous to a Java InputStream with document metadata.
- **Trade-off:** Non-seekable responses require memory or temporary-file buffering,
  with explicit resource management needed for large documents.
