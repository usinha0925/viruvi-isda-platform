# Expanded ISDA Schedule and CSA field mapping

Expand the synthetic ground-truth and extraction mapping across Schedule Parts 1–5
and CSA Paragraph 13. Keep agreement wording original and all generated party details,
elections, identifiers, and values synthetic. This prompt describes typed data mapping;
it does not authorize extracting or reproducing Master Agreement text.

## Mapping scope

- **Part 1 — Termination:** specified entities and transactions, borrowed-money scope,
  cross-default and merger elections, termination currency, automatic early termination,
  and scenario-driven additional termination events.
- **Part 2 — Tax:** payer and payee tax representations and each party's tax jurisdiction.
- **Part 3 — Delivery:** document types, delivering parties, timing, and Section 3(d)
  coverage.
- **Part 4 — Miscellaneous:** notices, process agents, offices, multibranch status,
  calculation agent, credit support documents/providers, governing law, court
  jurisdiction, payment netting, and affiliate treatment.
- **Part 5 — Other provisions:** regulatory cooperation, recording consent, post-
  termination set-off, severability, and jury-trial waiver.
- **CSA Paragraph 13:** base and eligible currencies, collateral assets and haircuts,
  thresholds, minimum transfer amounts, independent amounts, rounding, transfer method,
  rights of use, valuation elections, timing, dispute resolution, substitution, custody,
  and benchmark interest rates.

## Implementation and verification

Use the typed Pydantic models in `src/viruvi_isda/models.py` as the schema source.
Populate scenario-specific values in `catalog.py`, render the corresponding elections
in `drafting.py`, and regenerate
`data/templates/2002-ISDA-Master-Agreement-fields.json` with
`scripts/build_isda_field_manifest.py`. Runtime extraction instructions remain in
`src/viruvi_isda/prompts/`.

Verify the model and manifest with `uv run pytest -q tests`. The focused tests check
Parts 1–5, CSA elections, and the manifest's nested `schedule_fields` and `csa_elections`
definitions.
