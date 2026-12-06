# Alfresco ISDA content model

## Model setup

The model source is [viruviModel.xml](../../alfresco_model/viruviModel.xml), targeting
Alfresco Community 26.2. Model `viruvi:isdaModel` (version `1.1`) defines the custom
namespace `viruvi` with URI `http://viruvicapital.com`.

The XML default namespace and the `d` import use
`http://www.alfresco.org/model/dictionary/1.0`. The `cm` import uses
`http://www.alfresco.org/model/content/1.0`. These are fixed namespace identifiers.
The corrected file passed validation against Alfresco's official `modelSchema.xsd`;
the existing element order was already valid, including properties before mandatory aspects.

Type `viruvi:isdaAgreement` extends `cm:content`. It stores a mandatory text
`viruvi:agreementId`, scenario, execution date, governing law, base currency, party
legal names, party B and transferee LEIs, and LEI verification status (default `PENDING`).

The type requires aspect `viruvi:collateralTerms`, which stores party thresholds,
minimum transfer amounts, party B independent amount, automatic early termination
(default `false`), extraction model, and audit flag count (default `0`). Monetary
fields currently use `d:double`.

## Upload and activation

Read the Alfresco API base URL and credentials from `.env`: `ALFRESCO_URL`,
`ALFRESCO_USER`, and `ALFRESCO_PASS`. Do not copy their values into documentation
or source code. The paths below are relative to the public Alfresco v1 API base
configured by `ALFRESCO_URL`.

The deployed model node is `0dd486fe-84c2-4e2d-9486-fe84c29e2de0`, named
`viruviModel.xml`, with node type `cm:dictionaryModel`.

1. Read `GET /nodes/0dd486fe-84c2-4e2d-9486-fe84c29e2de0` to confirm the target.
2. Upload the XML bytes with
   `PUT /nodes/0dd486fe-84c2-4e2d-9486-fe84c29e2de0/content`, using content type
   `application/xml`.
3. Activate with `PUT /nodes/0dd486fe-84c2-4e2d-9486-fe84c29e2de0` and JSON body:

   ```json
   {"properties": {"cm:modelActive": true}}
   ```

4. Read the node again and confirm `properties["cm:modelActive"]` is `true`.
5. Request `GET /types/viruvi:isdaAgreement`; expect HTTP 200, entry ID
   `viruvi:isdaAgreement`, and parent ID `cm:content`.

The upload and activation completed successfully in this session. Both PUT requests
returned HTTP 200, the node readback confirmed activation, and the type endpoint
returned HTTP 200 with the expected ID and parent.

## Prompt placement

This directory contains engineering records. Runtime LLM extraction prompts belong
in `src/viruvi_isda/prompts/`, separate from these notes.
