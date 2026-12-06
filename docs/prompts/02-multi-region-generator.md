# Multi-region generator specification

Implement `src/viruvi_isda/generator.py` following `AGENTS.md`,
`alfresco_model/viruviModel.xml`, and `.env`.

1. Define Pydantic v2 models (`PartyProfile`, `EligibleCollateralItem`,
   `CSAParagraph13`, `ISDASchedule`) supporting currencies USD, EUR, JPY, HKD and
   these booking entities:
   - Viruvi Capital LLC (United States, State of New York, USD, LEI 549300VIRUVICAP00001)
   - Viruvi Capital Europe DAC (Ireland, English Law, EUR, LEI 549300VIRUVIEUR00003)
   - Viruvi Securities Japan Co., Ltd. (Japan, English Law, JPY, AET=True,
     LEI 549300VIRUVIJPN00004)
   - Viruvi Capital Asia Limited (Hong Kong SAR, English Law, HKD,
     LEI 549300VIRUVIHKG00005)
2. Use realistic institutional counterparties (BlackRock, Citadel, JPMorgan,
   Goldman Sachs, and Credit Suisse International novating to UBS AG) across
   CLEAN_ONBOARDING (40%), UMBRELLA_LEI_MISMATCH (23%), COUNTERPARTY_NOVATION
   (20%), and ASYMMETRIC_TRIGGERS (17%).
3. Generate realistic legal text for 2002 ISDA Schedule Parts 1 and 4, CSA
   Paragraph 13 elections, and Exhibit A Novation notices. Render two-thirds as
   clean digital PDFs via reportlab and one-third as slightly rotated/blurred
   grayscale scanned PDFs via pypdfium2 and Pillow into `data/synthetic_150/`.
4. Persist ground-truth rows into PostgreSQL table `isda_ground_truth` via
   SQLAlchemy 2.0 (`db.merge`). Upload each PDF to Alfresco
   `/Shared/Viruvi-ISDA-Repository` as `nodeType="viruvi:isdaAgreement"`, with
   `viruvi:agreementId` and `viruvi:leiVerificationStatus="PENDING"`.
5. Accept `--count` (default 10, scalable to 150). Run
   `uv run python src/viruvi_isda/generator.py --count 10` and verify the ten
   PostgreSQL rows and ten Alfresco nodes.

This is an engineering specification, separate from runtime LLM extraction prompts
in `src/viruvi_isda/prompts/`.

## Implementation notes

- Run `uv run python src/viruvi_isda/generator.py --count 10` (default) or use
  `--count 150`. Configuration is loaded from the project-root `.env`.
- Counterparty names are institutional examples; their LEIs and all contractual
  elections are explicitly synthetic. Booking entity identifiers preserve this specification.
- Largest-remainder allocation yields 4/2/2/2 scenarios for 10 documents and
  60/35/30/25 for 150. Every third document is scanned (3/10 or 50/150).
- Ground truth includes the expected principal LEI, stated LEI, novation details,
  CSA elections, and expected audit flags. The documents expose the corresponding facts.
- The Japan booking entity has Party A AET enabled; Party B AET is recorded separately
  in the Alfresco model's `viruvi:automaticEarlyTerminationB` property.
- Agreement IDs are stable for each seed and index. Repeating the same command updates
  its existing rows and nodes. A larger count may reallocate earlier scenarios under
  those same IDs; use a different `--seed` for an independent dataset.
- Database and Alfresco writes are not an atomic cross-service transaction. Pending
  ground-truth rows are committed before uploading, and reruns reconcile existing nodes.
- Successful runs write `data/synthetic_150/verification.json` after checking database
  truth, repository parent/type/properties, and downloaded PDF SHA-256 checksums.
