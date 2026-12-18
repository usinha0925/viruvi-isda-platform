# FINOS CDM Integration Investigation

**Investigation date:** 2026-12-17  
**Scope:** Existing Viruvi ISDA/CSA extraction and benchmark architecture, FINOS CDM 7.13.0, and a backward-compatible integration path.  
**Changes made:** This report and isolated experiment artifacts under `tmp/finos_cdm_7_13_0_experiment/`. No application code, dependency manifest, database schema, synthetic document, ground-truth record, or existing ADR was changed.

## Executive summary

FINOS CDM is a relevant canonical representation for normalized legal-agreement, ISDA Master Agreement, and collateral concepts. It is not a replacement for the extraction contract or the benchmark's ground truth.

The recommended boundary is:

```text
document + extraction instructions
    -> independently versioned, evidence-bearing extraction DTO
    -> deterministic, versioned adapter
    -> FINOS CDM 7.x object(s) + Viruvi extension/sidecar for unmapped data
    -> versioned persistence and an Alfresco search projection
```

The LLM must continue to produce only the extraction DTO. CDM objects must be built and validated after extraction, by deterministic application code. Keep the existing generator and `isda_ground_truth` records as the benchmark's immutable expected values; persist future extraction results and CDM projections separately.

The principal compatibility issue is already visible in the repository: `ISDAExtractionFieldMap` directly imports generator-owned `CSAParagraph13` and `ScheduleFieldMap`, despite ADR-007's separation decision. CDM adoption should not reinforce that coupling. First split the extraction schema from the generation model as a separately reviewed implementation task; do not alter the current fixtures or ground truth as part of this investigation.

### Findings at a glance

| Topic | Finding |
|---|---|
| Current corpus | `verification.json` records 150 agreement IDs, 150 PDFs, 150 DOCX files, 50 scanned PDFs, 150 verified database rows, and 300 Alfresco nodes. This is a stored verification result, not a fresh database or Alfresco query. |
| Ground truth | `ISDASchedule` is a strict, frozen Pydantic model. PostgreSQL persistence stores its JSON-mode dump in a SQLAlchemy `JSON` column and repeats selected values in scalar columns. |
| Current extraction contract | There is a five-field `ISDAExtraction`, a separate `ISDAExtractionFieldMap` that reuses generator classes, and a checked-in static JSON Schema manifest. The five-field model and static manifest are not the same contract. |
| Official Python distribution | PyPI's official distribution is `finos-cdm==7.13.0`. Its downloaded wheel was inspected and imported successfully in the isolated experiment. |
| Runtime dependencies | Wheel metadata declares `pydantic>=2.10.3` and `rune.runtime>=3.1.0,<4.0.0`; the isolated resolver selected Pydantic 2.14.4 and Rune runtime 3.2.0 alongside LiteLLM 1.112.2. `pip check` passed. |
| CDM model coverage | Generated legal-agreement, ISDA election, legacy CSA, threshold/MTA and collateral valuation classes import and pass focused Rune round trips. The generic Schedule identifiers are ISLA/GMSLA-only, not a ready ISDA Schedule mapping. |
| Important gaps | Provenance, field-level evidence, source page/span, model confidence, extraction run data, scan state, scenario labels, and application audit flags are not CDM financial-domain fields. Keep them in an application-owned envelope/sidecar. |
| Persistence | The current ORM uses SQLAlchemy `JSON`, not an explicitly declared PostgreSQL `JSONB`; there are no reviewed migrations in the inspected source. Avoid changing the existing ground-truth column or applying schema changes during initial integration. |
| ADR direction | Proceed with ADR-014 as an in-process deterministic adapter boundary, subject to the known legacy independent-amount limitation, explicit ISDA Schedule extension handling, legal/license review, and Python 3.12 CI verification. |

## 1. Repository inventory

### 1.1 Models and schemas

**Generator / expected-value models** are in `src/viruvi_isda_generator/models.py`:

- Shared strict base: `StrictModel` (`extra="forbid"`, `frozen=True`).
- Parties and identity: `PartyProfile`, `PartyNoticeDetails`.
- Collateral: `EligibleCollateralItem`, `InterestRateBenchmark`, `CSAParagraph13`.
- Schedule: `ScheduleDocumentDelivery`, `SchedulePart1Fields` through `SchedulePart5Fields`, `ScheduleFieldMap`.
- Benchmark record: `ISDASchedule`, including scenario invariants and test-only fields.
- ORM mappings: `GroundTruthRecord` (`isda_ground_truth`) and `SyntheticEntityCrosswalkRecord` (`synthetic_entity_crosswalk`).

`ISDASchedule` includes agreement identity/date, two parties, stated Party B LEI, optional umbrella fund, optional novation/transferee, CSA terms, cross-default amounts, optional rating trigger, Schedule elections, scanned status, and expected audit flags. Its validator enforces scenario consistency, including novation fields and the synthetic LEI-mismatch scenario.

**Extraction models** are in `src/viruvi_isda_extractor/models.py`:

- `ISDAExtraction` contains only `party_a_legal_name`, `party_b_legal_name`, `governing_law`, `party_a_aet`, and `party_b_aet`. Each is nullable and required by absence of a default; it explicitly sets `extra="forbid"`.
- `ISDAExtractionFieldMap` contains `csa_elections` and `schedule_fields`, but imports the generator-owned `CSAParagraph13` and `ScheduleFieldMap`. The inner map is frozen and forbids extras.

These are not yet one complete, isolated extraction contract. Neither model currently puts evidence, confidence, source location, or reason-for-null data next to extracted values.

**JSON Schema inventory:**

- A checked-in JSON Schema exists at `data/templates/2002-ISDA-Master-Agreement-fields.json` (Draft 2020-12, 22,300 bytes at inspection). It has a flat 28-property top-level extraction contract and nested `$defs` for `csa_elections` and `schedule_fields`.
- `scripts/build_isda_field_manifest.py` reads that base manifest, merges in Pydantic's `ISDAExtractionFieldMap.model_json_schema()` properties/definitions, and writes the file back. `tests/test_generator.py` checks only that the nested definitions' property names match the generator-owned CSA/Schedule models.
- The static schema is not generated from the five-field `ISDAExtraction` model. It requires metadata and source fields including `agreement_id` and `scenario`, alongside the detailed party/CSA/Schedule values; it also duplicates selected CSA values at top level. This conflicts with a pure “document-text-only” extraction contract and leaves duplicated values that could disagree.
- The extraction prompt refers to this checked-in manifest as its response contract. Preserve it during this investigation, but resolve ownership, regeneration, and schema/model alignment before using it for production structured output.

**Prompt inventory:**

- Runtime prompt: `src/viruvi_isda_extractor/prompts/isda-template-extraction.txt`. It asks for Schedule Parts 1–5 and CSA Paragraph 13, prohibits inference/defaulting, and calls for explicit nulls and validation issues.
- Engineering mapping note: `docs/prompts/06-expanded-isda-csa-field-mapping.md`. It covers the same Schedule and CSA scope but references former module paths (`src/viruvi_isda/...`) that do not match the current package layout.
- Other engineering notes include synthetic layout, generator, and batch-ingestion prompts. They are not runtime extraction prompts.
- The runtime prompt's referenced manifest, the static schema's flat fields, `ISDAExtraction`'s five-field shape, and `ISDAExtractionFieldMap`'s nested map do not align as one end-to-end response contract.

### 1.2 Synthetic corpus and ground truth

`data/synthetic_150/verification.json` records:

- 150 agreements, 150 PDFs, and 150 DOCX files;
- 50 scanned PDFs;
- 60 clean, 35 umbrella-LEI-mismatch, 30 novation, and 25 asymmetric-trigger agreements;
- 150 verified database rows and 300 Alfresco nodes.

The checked-in synthetic directory contains the generated documents and a verification summary. `src/viruvi_isda_generator/catalog.py` defines deterministic seed-controlled generation; `ISDASchedule.model_dump(mode="json")` is the payload compared against persisted `ground_truth`. The corpus and generator are expected-value assets: an adapter must not update them in place or send the expected-value payload through the inference path.

The verification summary is evidence from a prior run only. This investigation did not read `.env`, connect to PostgreSQL or Alfresco, regenerate artifacts, or re-verify the remote rows/nodes.

### 1.3 Database structures

The ORM in `src/viruvi_isda_generator/models.py` declares:

| Table | Current shape / use |
|---|---|
| `isda_ground_truth` | `agreement_id` primary key; scalar scenario/date/currency/party names/scanned columns; `ground_truth` as SQLAlchemy `JSON`; PDF path/hash; optional Alfresco node ID. |
| `synthetic_entity_crosswalk` | Separate real-to-synthetic identity linkage and verification metadata. ADR-006 restricts this data from the extraction path. |

`src/viruvi_isda_generator/repository.py` saves the full generator model's JSON-mode dump into `ground_truth`, then verifies exact equality against a fresh model dump. It creates tables using `Base.metadata.create_all(engine)`. No migration history or explicit JSONB mapping was found in the inspected source. Do not query or expose the crosswalk to extraction or CDM adapters.

### 1.4 Alfresco model and persistence projection

`alfresco_model/viruviModel.xml` declares:

- `viruvi:isdaAgreement` extending `cm:content`, with agreement ID, scenario, execution date, governing law, base currency, party names/LEI, transferee LEI, and LEI verification status.
- Mandatory `viruvi:collateralTerms` aspect with thresholds, MTAs, Party B independent amount, AET, extraction model, and audit flag count.
- CSA amounts currently use `d:double`.

`alfresco_properties()` in `repository.py` projects these values into Alfresco and converts Decimal values to Python `float`. The current projection omits eligible collateral lists, eligibility currencies, valuation percentage/haircut, Party A independent amount, detailed election structures, and source evidence. It sets an `extractionModel` marker but does not persist schema/adapter/CDM versions or source-page evidence.

## 2. FINOS CDM and Python distribution verification

### 2.1 Sources and version

Primary sources were checked on 2026-12-17:

- [FINOS Common Domain Model repository](https://github.com/finos/common-domain-model)
- [FINOS CDM releases](https://github.com/finos/common-domain-model/releases)
- [FINOS CDM 7.13.0 Python distribution README](https://github.com/finos/common-domain-model/blob/7.13.0/python/README.md)
- [PyPI `finos-cdm` 7.13.0 metadata](https://pypi.org/pypi/finos-cdm/7.13.0/json)
- [CDM legal-agreements documentation](https://cdm.finos.org/docs/legal-agreements)
- Pinned 7.13.0 Rune source files linked in the mapping and sources below.

**Verified:** GitHub lists stable release 7.13.0, released 2026-12-11; its release page also shows 8.0.0 development prereleases. The PyPI distribution version 7.13.0 is associated with that stable CDM release. Use the stable, explicitly pinned line for an initial integration; do not adopt the 8.0.0 development line by default.

### 2.2 Package availability, compatibility, and dependencies

**Verified PyPI wheel metadata for `finos-cdm==7.13.0`:**

- Distribution name: `finos-cdm`; this is the FINOS CDM package name, not `cdm`.
- Python requirement: `>=3.11`; classifiers list Python 3.11, 3.12, and 3.13.
- Declared runtime dependencies: `pydantic>=2.10.3` and `rune.runtime>=3.1.0,<4.0.0`.
- The project requires Python `>=3.12`; its lock resolves Pydantic 2.14.4, LiteLLM 1.112.2, and SQLAlchemy 2.1.10. The isolated experiment installed CDM with the locked Pydantic and LiteLLM versions without a dependency conflict. This is a dependency-resolution/behavior check, not a full application integration test.
- The PyPI README says the distribution contains generated Pydantic v2 Rune types, advertises `rune_serialize()` / `rune_deserialize()`, and warns that some Java-native functions are stubs.

**Verified discrepancy:** The README embedded in the 7.13.0 distribution describes `rune.runtime>=2.0.0,<3.0.0`, but the inspected wheel's `Requires-Dist` metadata says `>=3.1.0,<4.0.0`. Pip followed the wheel metadata and resolved `rune.runtime==3.2.0`. Treat the mismatch as a release/documentation risk and use the exact wheel metadata, not the README range, when resolving the pin.

The PyPI project named `cdm` is an unrelated “Charzeh Download Manager” package (0.1.17 in the checked response), not FINOS CDM. Do not add it.

### 2.3 Generated class evidence

The 7.13.0 Python README states that Rune DSL model types are generated as Python Pydantic v2 classes and gives `finos.cdm.event.common.TradeState.TradeState` as an example. The isolated experiment independently downloaded the wheel, inspected its generated wrapper modules and metadata, imported the legal/CSA classes, inspected their Pydantic schemas, constructed examples, and exercised Rune validation and round trips. The importable wrapper modules lazily resolve generated classes from `finos._bundle`; a source scan for direct `class` declarations in each wrapper therefore does not identify the generated implementation.

### 2.4 Focused dependency and compatibility experiment

The experiment is isolated under `tmp/finos_cdm_7_13_0_experiment/`; it changes no main-project dependency, application module, database schema, ADR, or synthetic document. Its scripts and wheel are retained there for reproduction.

**Environment and dependency result:**

| Item | Observed value |
|---|---|
| Project venv base interpreter | CPython 3.12, as identified by `.venv/pyvenv.cfg`; exact patch version is unverified. |
| Project installed package versions | Not verified. Querying the project `.venv` interpreter for its runtime and installed dependency versions was denied by the sandbox and was not retried. `uv.lock` records Pydantic 2.14.4, LiteLLM 1.112.2, and SQLAlchemy 2.1.10; these are locked versions, not confirmation of installed versions. |
| Experiment interpreter | Python 3.14.3 |
| Project constraint | `requires-python >=3.12` |
| CDM wheel | `finos_cdm-7.13.0-py3-none-any.whl`, SHA-256 `b1cec2d7a0aa45c7c0ad7a61bb53642926fb8107879ce8cf4157fa0a5a8f3f16` |
| Experiment distributions | `finos-cdm 7.13.0`, `pydantic 2.14.4`, `litellm 1.112.2`, `rune-runtime 3.2.0` |
| Other project lock | SQLAlchemy 2.1.10; not installed in the isolated CDM experiment because `finos-cdm` does not declare SQLAlchemy. No SQLAlchemy integration was exercised. |
| Wheel requirements | Python `>=3.11`; `pydantic>=2.10.3`; `rune.runtime>=3.1.0,<4.0.0` |
| Classifiers | Python 3.11, 3.12, and 3.13; Python 3.14 is allowed by `Requires-Python` but is not listed as a classifier. |
| Resolver check | `pip check`: `No broken requirements found.` |
| Wheel modules | 2,559 Python modules under `finos/cdm/` |
| License metadata | `License-Expression: Community-Spec-1.0`; no license text file was present in the wheel. The license review remains open. |

Reproducible Windows commands from the repository root (the Python executable is the experiment venv, not a global installation):

```powershell
py -3.14 -m venv tmp\finos_cdm_7_13_0_experiment\.venv
tmp\finos_cdm_7_13_0_experiment\.venv\Scripts\python.exe -m pip download --only-binary=:all: --no-deps --dest tmp\finos_cdm_7_13_0_experiment\dist finos-cdm==7.13.0
tmp\finos_cdm_7_13_0_experiment\.venv\Scripts\python.exe -m pip install finos-cdm==7.13.0 pydantic==2.14.4 litellm==1.112.2 rune.runtime==3.2.0
tmp\finos_cdm_7_13_0_experiment\.venv\Scripts\python.exe -m pip check
Get-FileHash tmp\finos_cdm_7_13_0_experiment\dist\finos_cdm-7.13.0-py3-none-any.whl -Algorithm SHA256
tmp\finos_cdm_7_13_0_experiment\.venv\Scripts\python.exe tmp\finos_cdm_7_13_0_experiment\inspect_cdm_wheel.py
tmp\finos_cdm_7_13_0_experiment\.venv\Scripts\python.exe tmp\finos_cdm_7_13_0_experiment\inspect_cdm_models.py
tmp\finos_cdm_7_13_0_experiment\.venv\Scripts\python.exe tmp\finos_cdm_7_13_0_experiment\smoke_test_cdm.py
```

In the recorded experiment, pip reported that the requested wheel was already downloaded; its hash above was computed from that official package-tool download.

**Verified imports:**

- `finos.cdm.legaldocumentation.common.LegalAgreement.LegalAgreement`
- `finos.cdm.legaldocumentation.master.isda.MasterAgreement.MasterAgreement`
- `finos.cdm.legaldocumentation.csa.CreditSupportAgreementLegacyElections.CreditSupportAgreementLegacyElections`
- `finos.cdm.product.collateral.CollateralValuationTreatment.CollateralValuationTreatment`
- Additional imports used for `BaseAndEligibleCurrency`, fixed-amount `Threshold` and `MinimumTransferAmount` elections, `AutomaticEarlyTermination`, `GoverningLaw`, and generic `MasterAgreementSchedule`.

These are generated Pydantic classes. `model_json_schema()` and `model_fields` confirmed, among others:

- `LegalAgreement` has 10 schema properties; `legalAgreementIdentification` and `contractualParty` are required.
- ISDA `MasterAgreement` has 11 required fields: automatic early termination, termination currency, notices, non-contractual obligations, credit support document/provider, specified entities, credit event upon merger, governing law, additional termination event, and calculation agent.
- `CreditSupportAgreementLegacyElections` has 18 properties and five required groups: base/eligible currency, dispute resolution, final returns, credit support obligations, and calculation/timing.
- Legacy credit-support obligations require delivery and return amounts, MTA, threshold, rounding, independent amount, credit-support amount, and eligible credit support. The MTA and threshold each use party-election lists with optional fixed-amount/rating alternatives.
- `CollateralValuationTreatment` has four optional Decimal properties; Rune conditions require exactly one of haircut or margin percentage. Haircut values are decimal fractions and satisfy `0 <= haircut < 1`; margin percentage must be `>= 1`. Validated examples `haircutPercentage=0.02` and `marginPercentage=1.04`; the attempted `haircutPercentage=2.00` plus `marginPercentage=98.00` failed the one-of condition.

**Object and serialization results:** `smoke_test_cdm.py` constructed Pydantic-validated legal-agreement identity/parties, a minimally populated full ISDA `MasterAgreement` (including AET party elections, stated USD termination currency, and governing law), base and eligible currencies, collateral valuation treatment, fixed-amount threshold and MTA elections, a minimally populated legacy CSA election object, and a generic schedule object. These deterministic test objects passed `validate_model()`, `validate_conditions()`, `rune_serialize()`, and `rune_deserialize()` round trips. They are schema/runtime examples, not legal interpretations or complete production elections. The legacy CSA example uses an empty independent-amount party-election list; this does not verify an actual party-specific independent amount.

**Observed model limitation:** a non-empty legacy independent-amount party election failed Rune condition `LegacyIAMethod`. In the generated 7.13.0 `LegacyIndependentAmountParty`, `fixedAmount`, `ratingsBased`, and `ratingsXExposure` are each typed as `None`, while the condition requires exactly one of them. As generated, the class appears unable to carry any of its documented methods. Do not silently omit this data or bypass validation with `model_construct`; obtain FINOS clarification/fix or use a reviewed Viruvi extension and regression case before mapping a non-empty legacy independent amount.

**Schedule limitation:** `MasterAgreementClauseIdentifierEnum` contains 56 members and `MasterAgreementVariantIdentifierEnum` contains 172; the inspected values are all `ISLA_GMSLA_*`. The generic schedule classes can construct an ISLA/GMSLA-shaped sample but do not provide standard identifiers for the Viruvi ISDA Schedule fields. The generated `MasterAgreementClause` also exposes its required identifier property with the spelling `identifer`. An ISDA Schedule value must remain in an explicit Viruvi extension/sidecar, or await a suitable CDM model contribution; do not mislabel it with a GMSLA identifier.

**Compatibility conclusion:** no package conflict was observed when resolving CDM with the locked Pydantic and LiteLLM versions; the project's SQLAlchemy dependency was not exercised, and CDM declares no SQLAlchemy dependency. A deterministic adapter can be an in-process optional dependency boundary; a separate service/package is not required by dependency compatibility alone. The 3.14.3 experiment does not satisfy the project's production runtime gate: repeat the import, schema, condition, and round-trip tests on project-supported Python 3.12 before adopting the dependency. Keep the CDM package out of the LLM-facing extraction schema.

### 2.5 Licensing and generated artifacts

The CDM repository describes the specification/model assets as Community Specification License 1.0; its Python distribution README describes the runtime binding code as Apache-2.0. The PyPI 7.13.0 metadata's license expression is `Community-Spec-1.0`, so dependency and generated-artifact distribution obligations need review rather than inference from the README badge alone. Prefer depending on the published distribution over copying generated classes into this repository.

## 3. CDM legal and collateral structures relevant to this repository

The following type names and properties are present in FINOS CDM 7.13.0 Rune sources. These are domain structures, not extraction schemas.

### 3.1 Legal agreement and master agreement

- `cdm.legaldocumentation.common.LegalAgreement` extends `LegalAgreementBase`; it carries identification, contractual parties, optional agreement terms, related agreements, and umbrella-agreement terms.
- `AgreementTerms` contains `Agreement`, clause-library flag, and counterparty-role assignments.
- `Agreement` has a one-of choice including `masterAgreementSchedule`, `masterAgreementElections`, or credit-support agreement elections.
- `MasterAgreementSchedule` is a list of `MasterAgreementClause`; each clause has an identifier, optional name, party roles, and one or more variants. A variant may contain `MasterAgreementVariableSet` name/value pairs (and a bounded two-level variable table).
- `MasterAgreementElections.isdaMaster` selects the ISDA-specific `MasterAgreement` elections.
- The ISDA `MasterAgreement` type contains typed elections for automatic early termination, termination currency, notices, non-contractual-obligations, credit support documents/providers, specified entities, credit event upon merger, governing law, additional termination events, and calculation agent.
- `GoverningLaw` has an ISDA governing-law enum, optional “other” text, and a boolean for non-contractual obligations.
- `AutomaticEarlyTermination` has a fallback flag, indemnity flag, and party elections. `CreditEventUponMerger` and `AdditionalTerminationEvent` also expose party-specific elections.

**Coverage caution:** The generated `MasterAgreementClauseIdentifierEnum` and `MasterAgreementVariantIdentifierEnum` values inspected in 7.13.0 are exclusively `ISLA_GMSLA_*`. Therefore, generic clause/variant/variable classes are not a ready fallback for current ISDA Schedule terms. Preserve unsupported ISDA values in an explicitly named Viruvi extension/sidecar until FINOS adds suitable identifiers or the legal-domain owner approves another model.

### 3.2 Credit support and collateral

- `CreditSupportAgreementElections` is a choice across initial-margin, variation-margin, and legacy election branches.
- `CreditSupportAgreementElectionsBase` includes base/eligible currency, dispute resolution, substitution, holding/using posted collateral, custody arrangements, notices/demands, representations, and other terms. Applicable properties vary by branch.
- The legacy, VM, and IM branches have distinct election structures. The source explicitly distinguishes legacy agreements from newer margin agreements.
- Collateral eligibility is represented with `EligibleCollateralSpecification`, `EligibleCollateralCriteria`, and criteria/composition types, and `CollateralProvisions.eligibleCollateral`.
- `CollateralValuationTreatment` models valuation adjustments including haircut percentage and FX/additional haircuts. The source describes haircut as a discount factor expressed in decimal terms (e.g. 0.5% -> 0.005).
- `Collateral` can contain an `IndependentAmount`; the CDM form is more structured than a single scalar (payer/receiver and payment details).
- `BaseAndEligibleCurrency`, credit-support-obligation structures, `CalculationAndTimingLegacy` / branch-specific alternatives, `DisputeResolution`, `Substitution`, `CustodyArrangements`, and transfer/rights structures are candidates for the detailed CSA map.

**Applicability caution:** The generator creates a 2002 Master Agreement Schedule and Paragraph 13 elections but does not identify a CSA publication year/type as a separate field. CDM election class selection depends on the actual CSA type/vintage/jurisdiction and whether the document is legacy, VM, or IM. Do not select a CDM branch solely from `collateral_transfer_method` or governing law.

### 3.3 What CDM is for

FINOS describes CDM as a normalized, machine-readable and machine-executable representation of financial products, trades, lifecycle events, and legal agreements. Its legal-agreement model is intentionally composable and normalizes elections; it is not intended to retain an LLM's entire response envelope, run logs, or page-level provenance.

## 4. Field-level mapping matrix

**Legend:** `Direct` = a corresponding typed CDM concept exists; `Normalized` = deterministic transformation or party-role conversion is required; `Generic` = can be retained in an applicable generic CDM structure, but not as a typed standard election; `Sidecar` = belongs outside the CDM financial-domain object; `Unresolved` = exact branch/path requires source-form/version or legal approval. The pinned wheel paths and requirements noted below were experimentally verified.

CDM namespace/type names below refer to the 7.13.0 Rune source and the Python import paths verified in §2.4 where applicable. When a target is generic or unresolved, the adapter must preserve the source value instead of silently omitting it.

### 4.1 Identity, provenance, and benchmark fields

| Existing source field | Ground-truth representation | CDM target / handling | Coverage |
|---|---|---|---|
| `agreement_id` | `ISDASchedule.agreement_id`; ground-truth primary key and scalar column | `LegalAgreementBase.identifier` (and application document identity) | Normalized |
| `execution_date` | `ISDASchedule.execution_date`; scalar DB column | `LegalAgreementBase.agreementDate`; confirm agreement date vs effective date from document | Direct |
| `party_a`, `party_b` | `PartyProfile` with name, jurisdiction, law, currency, LEI, AET | `LegalAgreementBase.contractualParty`; map each side to `Party1`/`Party2` `Counterparty` consistently; party identifiers use CDM identifier types | Normalized |
| Party legal names | `PartyProfile.legal_name`; duplicated scalar DB columns | CDM `Party` / `LegalEntity` name fields | Direct |
| Party LEIs | `PartyProfile.lei` | CDM party `Identifier` using the applicable LEI scheme; do not validate synthetic checksum as real-world identity | Normalized |
| Party jurisdiction / currency | `PartyProfile.jurisdiction`, `.currency` | Party legal residence/identifier data and currency enums where the target election needs it | Unresolved |
| Extraction `party_a_aet`, `party_b_aet`; ground-truth `PartyProfile.automatic_early_termination` | These fields exist in the five-field `ISDAExtraction`, but not in the checked-in manifest's top-level property list. | `MasterAgreementElections.isdaMaster.automaticEarlyTermination.partyElection[*].isApplicable` | Normalized |
| `stated_party_b_lei` | Ground truth preserves mismatch separately from Party B profile LEI | Party identity/elections may represent umbrella/non-legal entities, but the stated-vs-verified mismatch is an application risk finding; preserve both source value and resolved entity link outside the CDM canonical identity | Sidecar |
| `umbrella_fund_name` | Optional scenario-specific benchmark field | `LegalAgreement.umbrellaAgreement` / `UmbrellaAgreementSet` can represent umbrella party structure when the document supports it; scenario label itself is not a CDM field | Normalized / Sidecar |
| `transferee`, `novation_date` | Optional transferee profile and date in novation scenario | Related agreement/party/novation representation may apply; exact mapping depends on the novation document and CDM lifecycle/contract representation, not just master-agreement elections | Unresolved |
| `scenario` | `Scenario` enum and `scenario_type` scalar | No CDM financial-domain target; retain as benchmark metadata | Sidecar |
| `scanned` | Boolean on `ISDASchedule`; verification summary counts 50 scans | No legal-agreement election target; retain with document-processing/run metadata | Sidecar |
| `expected_audit_flags` | Tuple on expected-value schedule | Never put into LLM inputs or canonical extracted CDM; evaluation-only labels | Sidecar (evaluation only) |
| `pdf_path`, `pdf_sha256`, `alfresco_node_id` | DB columns; document IDs/checksums/nodes in verification summary | CDM `Resource`/`attachment` can describe a document at a high level; retain authoritative content hash, repository IDs, and retrieval lineage in application metadata | Normalized + Sidecar |

### 4.2 Schedule Parts 1–5

| Existing extraction/ground-truth fields | CDM target / handling | Coverage |
|---|---|---|
| Part 1: `party_a_specified_entities`, `party_b_specified_entities` | ISDA `SpecifiedEntities.specifiedEntity[*]`, party role, and `specifiedEntityTerms`; preserve arbitrary entity text/IDs as party references where resolvable | Direct / Normalized |
| Part 1: `specified_transaction_categories` | The ISDA `MasterAgreement` election has no matching typed property; generic schedule enumerations are ISLA/GMSLA-only, so preserve the ISDA value in a Viruvi extension/sidecar | Extension / Unresolved |
| Part 1: `specified_indebtedness_scope` | The typed ISDA `MasterAgreement` source does not expose this exact Viruvi enum; generic schedule identifiers do not cover ISDA. Preserve as a Viruvi extension/sidecar | Extension |
| Part 1: `party_a_cross_default_applies`, `party_b_cross_default_applies` | No exact dedicated field in the inspected ISDA `MasterAgreement`; preserve with party role and original clause context in a Viruvi extension/sidecar | Extension |
| Part 1: `party_a_cross_default`, `party_b_cross_default` (threshold amounts) | No exact typed amount found in the inspected ISDA master election type. Preserve the source amount, currency, unit, party role, and clause context in a Viruvi extension; do not infer currency | Extension / Unresolved |
| Part 1: `party_a_credit_event_upon_merger`, `party_b_credit_event_upon_merger` | `CreditEventUponMerger.partyElection[*]` with `CounterpartyRoleEnum` and `isApplicable` | Direct / Normalized |
| Part 1: `termination_currency` | `TerminationCurrency.statedTerminationCurrency` / `statedCurrency` where the source election supports a stated currency | Direct / Normalized |
| Part 1: `additional_termination_event_codes` | `AdditionalTerminationEvent.partyElection[*]` exposes applicability and further details; map known codes to descriptive details, retain original code in extension | Normalized + Sidecar |
| Part 2: `party_a_payer_tax_representation`, `party_b_payer_tax_representation`, `party_a_payee_tax_representation`, `party_b_payee_tax_representation` | No matching typed field established in the inspected ISDA `MasterAgreement`; current generic schedule identifiers do not cover ISDA. Preserve in a Viruvi extension/sidecar. | Extension |
| Part 2: `party_a_tax_jurisdiction`, `party_b_tax_jurisdiction` | Party information may carry jurisdiction; the Schedule-specific representation/election itself has no direct target confirmed. Preserve source clause/election in an extension. | Normalized / Extension |
| Part 3: `document_deliveries[*].delivering_party` | Preserve the source role and clause context in a Viruvi extension; the generic schedule enumerations are ISLA/GMSLA-only. | Extension |
| Part 3: `document_deliveries[*].document_type` | No typed ISDA target confirmed; preserve source enum and clause reference in an extension. | Extension |
| Part 3: `document_deliveries[*].timing` | Preserve free-form timing text and evidence in a Viruvi extension; do not encode using an unrelated GMSLA identifier. | Extension |
| Part 3: `document_deliveries[*].section_3d_covered` | No direct ISDA target confirmed; preserve in an extension. | Extension |
| Part 4: `party_a_notice`, `party_b_notice` (`address`, `attention`, `email`, `fax`) | ISDA `MasterAgreement.addressForNotices` / CDM notice/contact structures. Map each role explicitly; confirm whether all contact components are supported by the selected type | Direct / Unresolved |
| Part 4: `party_a_process_agent`, `party_b_process_agent` | A process-agent concept exists in credit support terms; the exact master-agreement Schedule role and party-specific representation need confirmation | Unresolved |
| Part 4: `party_a_office`, `party_b_office`, `party_a_is_multibranch`, `party_b_is_multibranch` | Party/branch structures may represent some details; no exact typed ISDA Master Agreement fields confirmed. Preserve Schedule-specific values in an extension. | Extension / Unresolved |
| Part 4: `calculation_agent` | ISDA `IsdaCalculationAgent` has event-specific elections, including `noEvent`; map the current single PARTY_A/PARTY_B choice into role + applicable event only if the document supports it | Normalized / Unresolved |
| Part 4: `party_a_credit_support_document`, `party_b_credit_support_document` | `MasterAgreement.creditSupportDocument` | Direct / Normalized |
| Part 4: `party_a_credit_support_provider`, `party_b_credit_support_provider` | `MasterAgreement.creditSupportProvider` | Direct / Normalized |
| Part 4: `governing_law` | ISDA `GoverningLaw.governingLaw`; use `governingLawIfOther` only for `OTHER` | Direct / Normalized |
| Part 4: `court_jurisdiction` | Distinct from governing law; no exact court-forum target confirmed in the inspected ISDA election type. Preserve as a Viruvi extension/sidecar. | Extension / Sidecar |
| Part 4: `same_date_currency_payment_netting`, `affiliate_treatment` | No exact typed election confirmed in the inspected ISDA `MasterAgreement`; preserve in a Viruvi extension. | Extension |
| Part 5: `regulatory_cooperation`, `conversation_recording_consent`, `post_termination_setoff`, `severability`, `jury_trial_waiver` | No matching typed ISDA target confirmed; preserve in an extension and do not encode as unrelated CDM event logic. | Extension |

### 4.3 CSA Paragraph 13

| Existing extraction/ground-truth fields | CDM target / handling | Coverage |
|---|---|---|
| `base_currency` | `CreditSupportAgreementElectionsBase.baseAndEligibleCurrency` | Direct / Normalized |
| `eligible_currencies` | `BaseAndEligibleCurrency`; preserve the full set and distinguish base currency from eligible currencies | Direct |
| `eligible_collateral[*].description` | `EligibleCollateralSpecification` / `EligibleCollateralCriteria`; free text alone may not identify a CDM asset class | Normalized / Unresolved |
| `eligible_collateral[*].currency` | Currency/asset criteria in eligible-collateral structures | Normalized |
| `eligible_collateral[*].valuation_percentage` | `CollateralValuationTreatment.haircutPercentage` is a discount fraction (`0.02` means 2% haircut); `marginPercentage` instead requires a fraction `>=1` (e.g. `1.04` means 104%). If the document field means recognized collateral value as a whole percent, convert 98 to haircut `0.02` and preserve original value/unit in evidence. The runtime validates these bounds and requires exactly one of haircut or margin. | Normalized; document semantics still require legal confirmation |
| `eligible_collateral[*].maturity_limit_years` | Potential asset maturity criterion, but no exact target confirmed from the inspected source subset; otherwise preserve as extension/generic eligibility criterion | Unresolved |
| `party_a_threshold`, `party_b_threshold` | Verified legacy `CreditSupportObligationsLegacy.threshold.partyElection[*]` with `CounterpartyRoleEnum` and fixed `Money` amount; branch-specific alternative elections remain unresolved | Direct for fixed legacy elections / Unresolved branch |
| `party_a_mta`, `party_b_mta` | Verified legacy `CreditSupportObligationsLegacy.minimumTransferAmount.partyElection[*]` with party role and fixed `Money` amount; branch-specific alternatives remain unresolved | Direct for fixed legacy elections / Unresolved branch |
| `party_a_independent_amount`, `party_b_independent_amount` | General CDM `Collateral.independentAmount` requires payer/receiver references and payment details. The legacy generated party-specific method union in 7.13.0 fails its own one-of Rune condition (see §2.4); do not map non-empty legacy elections until resolved. | Unresolved; extension required if not fixed upstream |
| `rounding_unit` | No matching field verified in the inspected target types; preserve with its currency and rounding semantics in a Viruvi extension. | Extension / Unresolved |
| `collateral_transfer_method` | Represent in the selected CSA/legal-agreement branch and its document form/governing-law classification; not a universal scalar field on `Collateral` | Normalized / Unresolved |
| `rights_of_use` | Candidate: branch-specific `holdingAndUsingPostedCollateral`; translate LIMITED/FULL only after semantics and permitted enum are verified | Unresolved |
| `interest_rate_benchmarks[*].currency`, `.benchmark`, `.day_count_convention` | Rate/index and day-count types exist in CDM, but mapping an interest-on-collateral election into the right CSA branch is not confirmed by the inspected class list | Normalized / Unresolved |
| `valuation_date_convention`, `valuation_time`, `valuation_agent` | Verified `CalculationAndTimingLegacy` requires `CSAValuationDate`, `ValuationTime`, and `ValuationAgent`; each has conditional requirements for an election or additional language. | Direct / Normalized |
| `notification_time`, `transfer_timing` | Candidate calculation/timing and notice/demand terms; current string values may combine time, business-day rule, and condition, so parse only with deterministic, tested rules and preserve source text | Normalized / Unresolved |
| `dispute_timing`, `dispute_resolution_days`, `independent_dealer_quote_count` | `DisputeResolution` is the typed concept; exact timing/number fields and their meaning must be verified for the selected branch. Preserve any unrepresented wording as extension data | Direct / Unresolved |
| `substitution_permitted` | `Substitution` / party elections can express substitution conditions; map the current bool only if it matches the legal election semantics | Normalized |
| `custodian` | `CustodyArrangements` and account/custodian party structures; map to party identity where available, not only a display string | Normalized |

### 4.4 Extraction evidence and application metadata

| Needed attribute | Current state | CDM handling |
|---|---|---|
| Source document identity/hash | Ground-truth persistence has PDF path and SHA-256; no extraction run record yet | Keep in application run/document metadata; a CDM `Resource`/attachment is not the authoritative provenance ledger |
| Page number, page span, text offsets, OCR region | Not represented by current Pydantic extraction fields | Application evidence sidecar keyed by stable extraction field path and document hash |
| Field confidence / calibrated probability | Not represented by current extraction fields or CDM legal elections | Application extraction DTO/sidecar; never map confidence into a financial amount or CDM election |
| Prompt/schema version, provider/model, enforcement mode, retry/failure, latency/tokens/cost | Covered conceptually by ADR-010/011/013; no complete persisted implementation found | Application execution/audit metadata, separate from canonical CDM payload |
| Null reason / ambiguity / human override | Not represented; ADR-007 leaves evidence/exception layout unresolved | Application evidence and review/decision history |
| Benchmark scenario, expected flags, scanned simulation, synthetic crosswalk | Present in generator/benchmark | Keep out of extracted CDM and inference input; scenario/crosswalk remain test-only and access-restricted |

## 5. Deterministic adapter assessment

### Recommendation

Build a pure, deterministic adapter from a versioned extraction DTO to a selected CDM release and an application-owned extension envelope. Treat the adapter as a projection, not as the LLM's response format and not as a replacement for raw extraction data.

### Required behavior

1. **Independent versions:** `extraction_schema_version`, `adapter_version`, and `cdm_model_version` are independent identifiers. A CDM release must not silently change the provider-facing JSON Schema.
2. **No defaults:** Missing required extraction properties fail validation. Explicit null stays null/unknown. `False`, `0`, empty list, and absent remain distinct. Do not copy generator defaults into extraction outputs or CDM objects.
3. **Explicit role mapping:** Define one stable Party A/Party B to CDM Party1/Party2 mapping per agreement and record it. Do not infer identity from array order after serialization.
4. **No lossy mapping:** Every source field must either map to a documented CDM field, be retained in a named extension/sidecar, or produce an explicit unsupported/unmapped result. Never drop unsupported elections silently.
5. **Explicit units:** Keep currency, scale, percentage basis, time zone, date semantics, and business-day convention alongside amounts/times. The 98% valuation example requires a unit conversion; it must not be a bare assignment.
6. **Schema selection:** Determine legal-agreement and CSA branch from documented source form/vintage/law. If that information is missing or contradictory, return a typed adapter error or quarantined result; do not guess a branch.
7. **Validation stages:** Validate the extraction DTO first; build the CDM object; run generated CDM validation/conditions; run Viruvi business invariants; serialize using the pinned Rune-compatible serializer; retain validation diagnostics.
8. **Reproducibility:** Identical validated input, adapter version, CDM version, and reference data yield identical canonical output and stable content hash. Preserve the exact input DTO and evidence separately for replay.
9. **Compatibility:** Keep existing generator types and ground-truth JSON as-is. New readers accept legacy records and new versioned envelopes; new writes use additive tables/records.

### Risks and controls

- **Vocabulary/version drift:** Pin exact `finos-cdm` and `rune.runtime` versions; test generated class imports and schemas in CI; upgrade only through a reviewed model diff and adapter regression run.
- **Unmapped elections:** A typed financial object may appear complete while dropping generic Schedule terms. Add a mapping-coverage report and fail if required source fields are neither mapped nor preserved.
- **Legal interpretation:** Enum conversion and document branch selection require legal/product review. The adapter should not interpret free-form clauses with heuristics.
- **Serialization incompatibility:** The PyPI README describes Rune envelope keys `@type`, `@model`, and `@version`; test exact emitted representation and round-trip behavior with the pinned runtime. Do not assume ordinary Pydantic JSON is interoperable Rune serialization.
- **Package constraints/license:** Resolve dependencies from the wheel metadata (`rune.runtime>=3.1.0,<4.0.0`); keep the conflicting README range documented and review licensing before shipping. Maintain a lockfile and dependency review.

## 6. Alfresco and PostgreSQL implications

### 6.1 Alfresco

Keep Alfresco's custom model a **searchable/document workflow projection**, not the canonical full extraction/CDM database:

- Continue to co-locate stable agreement identifiers, status, selected searchable terms, and links to versioned extraction/CDM records with the content.
- Add future metadata in a backward-compatible way: optional properties or a new versioned aspect, deployed and tested before application writes. Do not make a new property/aspect mandatory for existing nodes until migration and rollback are designed.
- Consider stable identifiers/version stamps such as extraction schema, adapter, CDM model version, and extraction run ID; keep detailed evidence and full JSON in a governed store with a stable reference.
- Add nested collateral eligibility/valuation properties only if Alfresco users need those values for search/workflow. Avoid representing complex CDM objects as a large collection of lossy scalar properties.
- Preserve `Decimal` precision. The current `d:double` plus Python `float` conversion is unsuitable as an authoritative exact-money representation. Keep financial amounts canonical in PostgreSQL/application data and expose only a consciously rounded/search-oriented view in Alfresco.
- Define how null/unknown differs from blank string; `transfereeLei=""` currently collapses absence to an empty string.
- Do not overwrite or repurpose existing `extractionModel`/`auditFlagCount` semantics. Keep model provenance and audit evidence aligned with ADR-002 and ADR-013.

### 6.2 PostgreSQL / JSONB

Do not alter `isda_ground_truth.ground_truth` or repurpose it for extraction/CDM output. It is the existing expected-value record used by generator equality checks.

For implementation, prefer additive versioned persistence with explicit migrations rather than modifying the generator's `create_all` behavior in place. Candidate logical records (final table names are a design choice):

- **Extraction run/result:** agreement/document identity and content hash; run ID; extraction schema and prompt versions; provider/model and effective enforcement mode; raw validated extraction JSON; result/failure status; timestamps and execution metrics.
- **Evidence/review:** field path, page/span, quoted source or OCR coordinates as policy permits, confidence, normalization notes/null reason, reviewer decision, and source document hash.
- **Canonical projection:** agreement ID, CDM model version, adapter version, Rune serialization, validation status/diagnostics, and mapping coverage. Keep the exact original extraction and the canonical projection independently retrievable.

Use PostgreSQL `JSONB` deliberately for queryable result/evidence payloads; the current ORM's generic SQLAlchemy `JSON` declaration is not evidence that the current column is JSONB. Add targeted indexes only for actual queries. Keep amounts exact in source/relational fields or a tested decimal-preserving serialized representation; never round-trip financial values through float.

Migration/rollout must be additive, reversible, and avoid updates to the 150 expected-value objects. Initial CDM records can be backfilled only into new tables and only after mapping decisions are approved; generated fixtures must not be rewritten. Database access controls must continue to isolate `synthetic_entity_crosswalk`.

## 7. ADR reconciliation and proposed amendments

All existing ADRs 001–013 were read. Their current statuses are not changed by this investigation.

| ADR | Reconciliation / proposed amendment |
|---|---|
| ADR-001 — Synthetic benchmark and degraded OCR | Preserve generated artifacts and exact generator-owned ground truth as immutable baseline. Clarify that CDM projections are derived evaluation artifacts, never replacements for expected values. Note corpus count is 50 scanned of 150 (one-third). |
| ADR-002 — Alfresco model/aspect | Clarify Alfresco is an operational/search projection, not the authoritative evidence store or complete CDM serialization store. Add optional version/reference metadata only through backward-compatible model evolution. Record monetary precision and null/blank handling limitations. |
| ADR-003 — Bounded state machine | Add deterministic stage after extraction validation: `extract -> validate extraction DTO -> adapter -> CDM validation -> business checks -> persist/route`. A failed mapping/validation is an explicit state and must not become an approval. |
| ADR-004 — Prompt isolation/schema enforcement | Keep runtime prompt/provider schema tied only to the independently versioned extraction DTO. Never derive an LLM output schema from the CDM class. Align the prompt's manifest path with the actual generated/check-in policy and enforce `extra="forbid"` explicitly. |
| ADR-005 — Restricted Alfresco access | No CDM change required. Preserve folder-scoped access; define a least-privilege service identity for future writes of projection metadata. |
| ADR-006 — Synthetic LEI crosswalk | No change to the crosswalk decision. Adapter/evaluation must not query or expose real identities through the crosswalk to inference; synthetic values remain synthetic. |
| ADR-007 — Separate generation and extraction models | **Amend before implementation.** Keep generation, extraction, and canonical CDM types distinct. Resolve current code's import of generator models from `ISDAExtractionFieldMap`. Add explicit extraction evidence/null reason outside financial values; require independent schema versioning. |
| ADR-008 — Source-independent document input | Add immutable document hash/page identity to evidence records. Source retrieval remains outside both the extractor and CDM adapter. |
| ADR-009 — Synchronous extraction/resumable batches | Add extraction schema, adapter, CDM version, and evidence digest to execution identity/checkpoint data. Re-running a newer adapter must not overwrite an earlier run/result. |
| ADR-010 — Multi-provider invocation | Provider invocation consumes the extraction schema only. CDM conversion/validation is provider-independent and must not be placed in provider adapters. Record package/model versions with each result. |
| ADR-011 — Native structured outputs | Derive provider JSON Schema from extraction DTO only. CDM validation is a subsequent domain-validation stage and does not establish extraction accuracy. Preserve the effective enforcement mode and both failure classes. |
| ADR-012 — Deterministic escalation | Anchor field weights/applicability to versioned extraction-schema paths. CDM mapping failures/unmapped critical terms may be a separate deterministic routing reason, not a model-completeness score. |
| ADR-013 — Reproducible experiments | Record CDM and adapter versions, serialization format, mapping coverage, validation diagnostics, and evidence links. Score extraction against existing ground truth before considering downstream CDM success. |

### Proposed new decision (draft for review)

**ADR-014: Decoupled Extraction Contract and Canonical CDM Projection**

- **Decision:** Maintain three independently versioned types: generator/ground-truth models, probabilistic extraction DTOs with evidence, and FINOS CDM canonical projections. Use a deterministic, versioned adapter between extraction DTO and CDM. Preserve unrepresented legal terms in an application-owned extension/evidence envelope. Do not expose CDM model classes or the ground-truth model to LLM output generation.
- **Persistence:** Keep existing benchmark tables and records unchanged. Store future extraction results, evidence, and CDM serialization as versioned additive records; treat Alfresco as a workflow/search projection.
- **Validation:** Validate extraction DTO, CDM model/conditions, and Viruvi business invariants separately. Fail explicitly on unsupported or ambiguous contractual fields.
- **Compatibility:** Pin a stable CDM and Rune runtime release; retain historical output and support replay with the corresponding adapter/model versions.
- **Consequences:** Better model isolation, auditability, and interoperability; more explicit field mapping, extension governance, dependency management, and versioned persistence work.

This is a proposal, not an accepted decision. Resolve the open choices in §9 before marking it accepted.

**Recommendation after the experiment:** Proceed with ADR-014 in principle and retain it as a proposed decision until the remaining legal-form, extension-ownership, licensing, and Python 3.12 validation gates are approved. The experiment supports an in-process deterministic adapter; it does not support replacing extraction DTOs with CDM classes or treating CDM as a complete ISDA Schedule vocabulary. The generated legacy independent-amount limitation must be represented explicitly in the ADR's known limitations and must block silent lossy conversion.

## 8. Incremental implementation sequence and acceptance criteria

The phases below are sequenced to preserve ground truth and keep each change independently reviewable. No phase requires cloud provisioning.

| Phase | Work | Acceptance criteria |
|---|---|---|
| 0. Freeze baseline | Capture current model/manifest behavior, corpus file hashes and `verification.json`; confirm no generator or expected-value changes are part of integration. | All current synthetic files and ground-truth JSON compare byte/value-identically before and after the integration work; current tests pass without regenerating or uploading documents. |
| 1. Clarify extraction DTO | Implement the ADR-007 correction separately: define extraction-only Pydantic models, explicit `extra="forbid"`, required-nullable values, evidence envelope, and stable field paths. Keep generators unchanged. Generate/provider-test the extraction schema from this DTO. Keep agreement/run identity in request metadata rather than making the LLM infer it; exclude benchmark scenario labels from the inference contract. | Extraction schema no longer imports generation models or CDM classes; missing required field fails, explicit null is accepted, false/zero survive, unknown keys fail; prompt and schema versions/path agree. Prompt-facing fields match the chosen DTO, evidence paths validate, and CDM/generated-model types are absent from the provider schema. Existing ground-truth payload and corpus hashes are unchanged. |
| 2. Verify and pin CDM runtime | The isolated wheel/dependency/import/schema/condition/round-trip experiment is complete on Python 3.14.3. If approved, add a reviewed optional/runtime dependency pin for `finos-cdm==7.13.0` and resolved `rune.runtime`; keep the README/metadata discrepancy documented. | Before production dependency adoption, CI on project Python 3.12 imports selected legal/CSA classes, validates examples including negative conditions, proves Rune round trips, records metadata, and excludes CDM from the LLM response schema. |
| 3. Approve mapping and branch selection | Complete the matrix against installed model fields and legal CSA form/vintage; decide role and unit conversions, explicit ISDA Schedule extension paths, and how the generated legacy IA limitation is handled. | Every extraction field has one disposition: direct, deterministic conversion, named extension/sidecar, or rejected unresolved. No required source field is silently dropped; domain/legal owner approves election semantics and extension ownership. |
| 4. Implement deterministic adapter | Build a pure adapter with versioned config, precise conversions, explicit errors, CDM checks, Viruvi invariant checks, and mapping-coverage diagnostics. | Golden inputs give byte-stable output for pinned versions; null/false/zero, both party roles, Decimal amounts, 98% valuation conversion, unsupported fields, malformed election, and branch ambiguity have focused regression tests. |
| 5. Add evidence and persistence | Add additive PostgreSQL migrations/tables for extraction runs, evidence, and CDM projection; retain existing truth/crosswalk schema and rows. | Migration applies/rolls back in test PostgreSQL; old rows still load; new records link to agreement and document hash; JSONB containment/index behavior is tested; amounts do not pass through float; replays are version-distinct and idempotent. |
| 6. Add Alfresco projection | Add optional, searchable projection fields or a new versioned aspect only after evaluating users' query needs and migration behavior. | Existing nodes remain valid; old clients ignore new optional fields; a projection update does not replace the PDF or full canonical JSON; permissions and precision/null semantics are tested. |
| 7. Shadow evaluation / rollout | Run extraction and adapter in non-mutating evaluation mode on the existing corpus; compare extraction to the original ground truth before comparing CDM output. Keep scanned/digital subsets distinct. | No fixture changes or cloud writes; per-field mapping coverage and failures are reported; extraction accuracy/completeness/schema validity and CDM validation are measured separately; rollout and rollback procedure approved. |

### Regression test suite required before production writes

1. **Existing behavior:** Run `tests/test_generator.py` and `tests/test_synthetic_entities.py`; assert existing agreement counts, scenario quotas, and crosswalk behavior remain unchanged.
2. **Ground-truth preservation:** Compare every persisted expected-value payload/fixture and all PDF/DOCX SHA-256 hashes against the captured baseline. Never regenerate the baseline in the same migration step.
3. **Extraction contract:** Required-vs-nullable semantics, strict unknown-field rejection, false/zero preservation, schema versioning, evidence page/path validation, and absence of CDM/generated-model types in the provider schema.
4. **Adapter semantics:** Party A/B role mapping, currency/amount handling, ISO dates, exact Decimal values, eligible collateral asset criteria, valuation-percent conversion, MTA/threshold/independent amount party assignment, AET, governing law, termination currency, and known unsupported Schedule fields.
5. **CDM library contract:** Imports, `model_fields`/schema inspection, applicable CDM validation conditions, Rune serialization envelope and round trip under exact pinned versions; regression tests must cover the legacy IA one-of failure and prove ISLA/GMSLA Schedule identifiers are not emitted for ISDA Schedule fields.
6. **Loss prevention:** Every input key appears in the mapping report or explicit extension/evidence output; unmapped required fields make conversion fail/quarantine.
7. **Persistence compatibility:** Existing DB records remain untouched; new schema migration is additive and reversible; JSONB query tests; repeated run with same identity is idempotent, new adapter/CDM version creates a distinct result.
8. **Alfresco compatibility:** XML/content model validates, old nodes remain readable, optional property additions do not break writes, full-precision values remain outside `d:double`, and the binary/hash remains unchanged.
9. **Evaluation isolation:** Neither truth records nor `synthetic_entity_crosswalk` are accessible to the inference request; evidence and expected labels remain separate; digital and scanned metrics are reported separately.

## 9. Assumptions and unresolved questions

### Verified facts

- The project uses Python >=3.12, Pydantic v2, SQLAlchemy typed ORM declarations, and has `finos-cdm` absent from the inspected dependency manifest.
- The stable official CDM Python distribution exists as `finos-cdm==7.13.0` and declares generated Pydantic v2 model types.
- The pinned wheel imports and round-trips the legal agreement, legacy CSA, threshold/MTA, collateral percentage, AET, governing-law and generic Schedule examples on Python 3.14.3; its dependency check passes with the locked Pydantic and LiteLLM versions.
- The generated legacy IA party-election type cannot satisfy its one-of condition in the tested 7.13.0 package; the generic Schedule identifiers are restricted to ISLA/GMSLA values.
- The current generator has strict Pydantic schedule/CSA types and persists full JSON-mode output in `isda_ground_truth.ground_truth`.
- The current extraction map imports generator types, while ADR-007 calls for separate extraction models.
- CDM 7.13.0 Rune source provides typed `LegalAgreement`, ISDA Master Agreement elections, CSA election branches, collateral eligibility, and collateral valuation structures.
- The current report's counts are recorded in `verification.json`; no live service was queried during this investigation.

### Assumptions to validate

- The current synthetic Paragraph 13 elections correspond to a specific CDM CSA branch. The current generator does not make the CSA publication vintage/type explicit.
- The experiment verified that CDM haircut and margin percentages use decimal fractions and are mutually exclusive. The interpretation that a synthetic `98` means 98% recognized collateral value (and thus 0.02 haircut) still requires confirmation against the rendered clause and legal terms.
- `Party A`/`Party B` can be deterministically bound to CDM `Party1`/`Party2`; the choice must be stable per agreement and preserved.
- A deployed PostgreSQL instance may use PostgreSQL's mapping of SQLAlchemy `JSON` to a JSON type. This investigation did not inspect the actual database DDL, so it does not claim what is deployed.

### Unresolved decisions

1. Which CSA vintage/document form should be the canonical target for generated agreements (1994/1995 legacy, VM, IM, or another applicable branch)?
2. Which extension representation should carry unsupported ISDA Schedule terms, and who owns its versioned vocabulary? The tested generic schedule enums are ISLA/GMSLA-only and should not be used for ISDA fields.
3. What evidence granularity is required (page only, page plus text offsets, OCR coordinates, source quotes), and what retention/redaction policy applies?
4. Which extraction confidence semantics are intended (raw provider score, calibrated probability, or qualitative confidence), and how will they be calibrated?
5. Should full Rune serialization be stored in PostgreSQL JSONB, in a versioned object/document store, or both? What access/retention controls apply?
6. What is the approved library license interpretation for both the CDM model and the Python runtime distribution?
7. Which versioned Alfresco properties are required for search/workflow, and should they be a new aspect rather than changes to the existing mandatory aspect?
8. Will FINOS correct or clarify the generated `LegacyIndependentAmountParty` one-of shape so a party-specific amount method can be constructed and validated in a future pinned release?

## 10. References

### Repository evidence

- `src/viruvi_isda_generator/models.py`
- `src/viruvi_isda_generator/catalog.py`
- `src/viruvi_isda_generator/repository.py`
- `src/viruvi_isda_extractor/models.py`
- `src/viruvi_isda_extractor/prompts/isda-template-extraction.txt`
- `scripts/build_isda_field_manifest.py`
- `scripts/experiment_five_field_extraction.py`
- `data/synthetic_150/verification.json`
- `alfresco_model/viruviModel.xml`
- `tests/test_generator.py`
- `tests/test_synthetic_entities.py`
- `docs/adr/ADR-001-synthetic-benchmark-and-degraded-ocr-corpus.md` through `ADR-013-isolated-and-reproducible-extraction-experiments.md`
- Isolated experiment scripts and wheel under `tmp/finos_cdm_7_13_0_experiment/`

### Pinned FINOS source

- [CDM 7.13.0 legal-agreement common types](https://github.com/finos/common-domain-model/blob/7.13.0/rosetta-source/src/main/rosetta/legaldocumentation-common-type.rosetta)
- [CDM 7.13.0 ISDA Master Agreement elections](https://github.com/finos/common-domain-model/blob/7.13.0/rosetta-source/src/main/rosetta/legaldocumentation-master-isda-type.rosetta)
- [CDM 7.13.0 credit-support / CSA elections](https://github.com/finos/common-domain-model/blob/7.13.0/rosetta-source/src/main/rosetta/legaldocumentation-csa-type.rosetta)
- [CDM 7.13.0 collateral structures](https://github.com/finos/common-domain-model/blob/7.13.0/rosetta-source/src/main/rosetta/product-collateral-type.rosetta)
- [CDM Python import smoke test](https://github.com/finos/common-domain-model/blob/7.13.0/python/test/test_import_trade_state.py)
- [CDM 7.13.0 release notes](https://github.com/finos/common-domain-model/releases/tag/7.13.0)

## 11. Python 3.12 compatibility verification

**Verification date:** 2026-12-18

The isolated CDM smoke tests were independently reproduced
using the project's Python runtime.

| Component | Verified version |
|---|---|
| Python | 3.12.16 |
| FINOS CDM | 7.13.0 |
| Pydantic | 2.14.4 |
| LiteLLM | 1.112.2 |
| Rune runtime | 3.2.0 |
| Project SQLAlchemy | 2.1.10 |

Results:

- PASS: Legal agreement validation and serialization round trip.
- PASS: CSA currency elections.
- PASS: Collateral haircut and margin percentage validation.
- PASS: Threshold and minimum transfer amount elections.
- PASS: Minimal legacy CSA elections.
- PASS: ISDA termination and governing-law elections.
- PASS: Minimal ISDA Master Agreement round trip.
- PASS: GMSLA-shaped generic schedule example.
- EXPECTED FAILURE: LegacyIndependentAmountParty validation.

Existing application regression tests: 21 passed in 3.93 seconds.

The Python 3.12 compatibility gate is satisfied for the tested
CDM functionality. Full application integration, licensing,
CSA branch selection, and unsupported election handling
remain open.

No CDM dependency has been added to the main project manifest.
ADR-014 remains proposed.
