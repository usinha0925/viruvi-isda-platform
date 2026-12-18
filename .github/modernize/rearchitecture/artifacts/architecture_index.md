# Architecture Index

## Implementation Guide

This index is not the full contract. Do not implement from this file alone; follow the artifact paths below.

### Global artifacts

- `unit_graph.yaml`
  - who reads: all implementation workers
  - use for: externally triggerable units, their source anchors, exported signatures, and shared references
  - consume: locate the assigned unit; source anchors prove behavior exists but are not rewrite targets
- `wire_contracts.yaml`
  - who reads: workers touching command output, generated files, PostgreSQL, Alfresco, or the extraction manifest
  - use for: outward contracts, file shapes, error semantics, and serialization differences
  - consume: filter `contracts` by the assigned unit
- `shared_modules.yaml`
  - who reads: units that reference shared code
  - use for: shared fields and types in `viruvi_isda_generator.models`, used by batch generation and the extraction response schema
  - consume: filter modules where `used_by_units` contains the assigned unit; honor `shared_refs[].used_fields` as the field whitelist, including the extractor-owned schema row for field-manifest generation
- `cross_unit_state.yaml`
  - who reads: the template-build and field-manifest-build workers
  - use for: shared manifest-file flow and invocation-order caveat
  - consume: filter `flows` where `writer.unit` or `reader.unit` matches the assigned unit
- `project-structure.md`, `tech-stack.md`, `data-model.md`
  - who reads: all implementation workers
  - use for: package layout, declared dependencies/runtime, validated schemas, persistence, and external model

### Unit: `cli-batch-generation`

- external trigger: `python -m viruvi_isda_generator.generator --count ... --format ...`
- must read:
  - `units/cli-batch-generation/behavior.yaml` — generation, rendering, repository effects, branch and failure behavior, transaction scope
  - `units/cli-batch-generation/bindings.yaml` — argparse options and repository-mode `.env` settings
  - `units/cli-batch-generation/unit_decomposition.yaml` — candidate splits only; not a committed target structure
- relevant global rows:
  - `wire_contracts.yaml` contracts with `unit: cli-batch-generation`
  - `shared_modules.yaml` modules whose `used_by_units` includes `cli-batch-generation`
  - `cross_unit_state.yaml` flows touching `cli-batch-generation` (none identified)
- before DONE report: list artifact paths read, confirm each `must_preserve: true` behavior, identify unresolved external contracts, and provide pytest plus requested runtime evidence.

### Unit: `console-entrypoint-stub`

- external trigger: installed `viruvi-isda-platform` console command
- must read:
  - `units/console-entrypoint-stub/behavior.yaml` — current stdout-only placeholder behavior
  - `units/console-entrypoint-stub/bindings.yaml` — setuptools entry-point mapping
  - `units/console-entrypoint-stub/unit_decomposition.yaml` — candidate splits only
- relevant global rows: filter `wire_contracts.yaml` by unit; there are no shared-module or cross-unit-state references.
- before DONE report: list artifacts read, preserve or explicitly resolve the placeholder behavior, and provide a command-level verification result.

### Unit: `template-build`

- external trigger: `python scripts/build_isda_template.py`
- must read:
  - `units/template-build/behavior.yaml` — source-PDF dependency, file outputs, page-count guard, and text-extraction behavior
  - `units/template-build/bindings.yaml` — direct Python script invocation and fixed input/output paths
  - `units/template-build/unit_decomposition.yaml` — candidate split only
- relevant global rows:
  - filter `wire_contracts.yaml` by `unit: template-build`
  - filter `cross_unit_state.yaml` where `writer.unit` or `reader.unit` is `template-build`
- before DONE report: list artifacts read, state how the no-reproduction constraint is honored, identify the manifest overwrite/order risk, and provide isolated file/schema checks. Do not run this script against the working template assets without explicit authorization.

### Unit: `field-manifest-build`

- external trigger: `python scripts/build_isda_field_manifest.py`
- must read:
  - `units/field-manifest-build/behavior.yaml` — Pydantic-to-JSON-Schema projection and in-place manifest update
  - `units/field-manifest-build/bindings.yaml` — direct Python script invocation
  - `units/field-manifest-build/unit_decomposition.yaml` — candidate splits only
- relevant global rows:
  - filter `wire_contracts.yaml` by `unit: field-manifest-build`
  - read the generator-model and extractor-schema shared-module rows and only use `shared_refs[].used_fields`
  - filter `cross_unit_state.yaml` where `writer.unit` or `reader.unit` is `field-manifest-build`
- before DONE report: list artifacts read, confirm required `csa_elections`/`schedule_fields` definitions remain present, identify shared-file ordering risks, and provide schema/test evidence.

### Observed batch evidence

`data/synthetic_150/verification.json` records a completed run with 150 agreements, 150 PDFs, 150 DOCX files, 50 scanned PDFs, 150 verified PostgreSQL rows, and 300 verified Alfresco nodes. The file also records artifact references; do not copy those identifiers into source or logs.
