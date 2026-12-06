# Modular synthetic Schedule and DOCX/PDF generator specification

Keep the generator modular and preserve its existing Pydantic schema, PostgreSQL
ground-truth mapping, and Alfresco upload pipeline.

1. `models.py`: own scenario, party, Schedule, CSA, and ground-truth models.
2. `catalog.py`: own synthetic booking entities, counterparties, scenario allocation,
   and Schedule generation.
3. `drafting.py`: provide original synthetic Schedule Parts 1-5, Paragraph 13 CSA
   elections, tables, execution blocks, and novation content.
4. `pdf_renderer.py`: render only the synthetic Schedule and Paragraph 13 CSA.
   Begin with the Schedule masthead and a concise incorporation-by-reference clause;
   never read, copy, or embed the Master Agreement reference DOCX or PDF. Use 10pt
   Times New Roman body text, 1-inch margins, hanging-indent clauses, bordered tables,
   execution blocks, the image-only diagonal watermark, and gray footer. Preserve
   scanned image-only PDF simulation when selected.
5. `docx_renderer.py`: produce an editable Word document with matching masthead,
   typography, margins, hanging-indent layouts, tables, execution blocks, footer,
   and the applicable novation exhibit.
6. `repository.py`: encapsulate ground-truth persistence and Alfresco uploads.
7. `generator.py`: provide `--count`, `--seed`, `--format`, and `--skip-upload`.

Run `.venv/Scripts/python.exe -m viruvi_isda.generator --count 3 --format both
--skip-upload` with `PYTHONPATH=src`. Verify the generated PDF and DOCX files and
run the project tests.
