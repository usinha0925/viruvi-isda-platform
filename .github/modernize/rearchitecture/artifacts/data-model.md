# Data Model

## Validated Pydantic model

`src/viruvi_isda_generator/models.py` defines immutable, extra-forbidden domain Pydantic models. Monetary elections use `Decimal`; currency and several election values use `Literal` constraints. `src/viruvi_isda_extractor/models.py` defines `ISDAExtractionFieldMap`, composing the generator-owned CSA and Schedule models.

- `Scenario`: `CLEAN_ONBOARDING`, `UMBRELLA_LEI_MISMATCH`, `COUNTERPARTY_NOVATION`, or `ASYMMETRIC_TRIGGERS`.
- `PartyProfile`: legal name, jurisdiction, governing law, currency, exactly 20-character strict LEI, and automatic early-termination election.
- `EligibleCollateralItem`: description, currency, valuation percentage in `(0, 100]`, and optional positive maturity limit.
- `InterestRateBenchmark`: currency, benchmark, and ACTUAL/360 or ACTUAL/365 day-count convention.
- `CSAParagraph13`: base and eligible currencies; collateral items; bilateral thresholds, MTAs, independent amounts, and rounding unit; transfer method and rights of use; benchmark elections; valuation, notification, transfer/dispute timing; quote count; substitution and custodian settings.
- `ScheduleDocumentDelivery`: delivering party, document type, timing, and Section 3D coverage.
- `PartyNoticeDetails`: address, attention, email, and fax.
- `ScheduleFieldMap`: required nested `part_1` through `part_5` models:
  - Part 1: specified entities and transaction scope, indebtedness scope, bilateral cross-default/merger elections, termination currency, and additional termination-event codes.
  - Part 2: payer/payee tax representations and each party's tax jurisdiction.
  - Part 3: document-delivery entries.
  - Part 4: notice details, process agents, offices, multibranch elections, calculation agent, credit-support documents/providers, governing law/court, same-day netting, and affiliate treatment.
  - Part 5: regulatory cooperation, recording consent, post-termination setoff, severability, and jury-trial waiver.
- `ISDASchedule`: agreement identity, scenario/date, Party A/B, stated Party B LEI, optional umbrella/novation fields, CSA, cross-default amounts, rating trigger, Schedule field map, scanned flag, and expected audit flags. Its after-validator enforces currency/booking-entity consistency, scenario-specific novation completeness, and the umbrella LEI mismatch rule.

`ISDAExtractionFieldMap` is the extraction-facing nested object requiring both `csa_elections` (`CSAParagraph13`) and `schedule_fields` (`ScheduleFieldMap`).

The test suite checks the field map against all five Schedule parts and compares the JSON Schema `$defs` to the Pydantic `ScheduleFieldMap` and `CSAParagraph13` model fields.

## PostgreSQL mapping

`GroundTruthRecord` maps to `isda_ground_truth`; `agreement_id` is the only declared primary key. No additional indexes or foreign-key relationships are declared in the model.

| Column | SQLAlchemy type / role |
|---|---|
| `agreement_id` | `String(80)`, primary key |
| `scenario_type` | `String(40)` |
| `execution_date` | `Date` |
| `base_currency` | `String(3)` |
| `party_a_legal_name`, `party_b_legal_name` | `String(200)` |
| `scanned` | Boolean mapping |
| `ground_truth` | JSON serialization of the complete schedule |
| `pdf_path` | `String(500)`, primary artifact path (PDF, or DOCX in DOCX-only mode) |
| `pdf_sha256` | `String(64)`, primary artifact digest |
| `alfresco_node_id` | nullable `String(80)`, first uploaded artifact node |

`repository.save` performs one PostgreSQL merge transaction, uploads each artifact to Alfresco, then performs a second PostgreSQL transaction to save the first Alfresco node ID. These operations are not a distributed atomic transaction. Verification compares schedule JSON, primary artifact path/digest, Alfresco identity/metadata/MIME type, parent folder, and remote content digest.

## Alfresco model

`alfresco_model/viruviModel.xml` declares type `viruvi:isdaAgreement` extending `cm:content`, with mandatory aspect `viruvi:collateralTerms`. Agreement properties include agreement/scenario identity, execution date, governing law, base currency, party names, Party B/transferee LEIs, and LEI verification status. The collateral aspect defines bilateral thresholds and MTAs, Party B independent amount, Party B automatic early termination, extraction model, and audit-flag count. `repository.alfresco_properties` supplies these values and the upload/verification code targets this type and aspect.

## Extraction manifest and artifact links

`data/templates/2002-ISDA-Master-Agreement-fields.json` combines flat synthetic identity/election fields with required `csa_elections` and `schedule_fields` properties and `$defs` for the nested Pydantic models. `scripts/build_isda_field_manifest.py` derives the nested schema from `ISDAExtractionFieldMap.model_json_schema()`.

Each `ISDASchedule` contains nested Party, CSA, and Schedule models; the renderers consume it to produce PDF/DOCX files, and repository mode persists the same validated schedule as JSON. No ORM relationship maps the Pydantic entities to one another; nesting is value composition.
