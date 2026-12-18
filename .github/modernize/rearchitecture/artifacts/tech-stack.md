# Tech Stack

## Language and build

- Python `>=3.12`, declared by `pyproject.toml`.
- `uv` project/lock workflow and `uv_build>=0.13.13,<0.14.0`.
- The project uses a `src/` layout with `viruvi_isda_generator` and `viruvi_isda_extractor` packages. The declared console script `viruvi-isda-platform` targets the extractor package's greeting-only `main`; batch generation is invoked with `python -m viruvi_isda_generator.generator`.

## Declared runtime dependencies

The versions below are the lower bounds in `pyproject.toml`, not a claim about the currently installed environment:

- CLI: standard-library `argparse`.
- Validation/schema: Pydantic `>=2.14.4`.
- ORM and database: SQLAlchemy `>=2.1.10`, `psycopg[binary]>=3.3.9`, PostgreSQL.
- HTTP and configuration: `httpx>=0.29.0`, `python-dotenv>=1.2.4`.
- PDF: `pypdf>=7.2.0`, `pypdfium2>=5.15.2`, ReportLab `>=5.1.3`, Pillow `>=13.0.0`.
- DOCX: `python-docx>=1.2.0`, `docxtpl>=0.20.2`.
- AI package declared: LiteLLM `>=1.112.2`; source search found no runtime import or invocation. An extraction prompt file exists but is not wired into the generator.

## Development dependencies

- pytest `>=9.2.0`.
- Ruff `>=0.17.6`.

## External configuration and runtime constraints

- Repository mode reads `DATABASE_URL`, `ALFRESCO_URL`, `ALFRESCO_USER`, and `ALFRESCO_PASS` from the repository-root `.env`; secret values are not part of this inventory.
- `--skip-upload` disables PostgreSQL and Alfresco operations and allows local-only rendering.
- The PDF renderer registers installed Windows Times New Roman font files and uses ReportLab, PDFium, Pillow, and pypdf; every third generated agreement is rasterized to an image-only PDF.
- `build_isda_template.py` separately requires a local 36-page PDF at `data/templates/2002-ISDA-Master-Agreement.pdf`. This path is not a dependency of the Schedule/CSA batch renderers and its text-copying behavior conflicts with the user's no-reproduction requirement.
