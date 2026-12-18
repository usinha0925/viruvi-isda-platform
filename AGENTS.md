# Engineering rules

These rules apply throughout this repository.

- Use Python 3.12 and strict type annotations for all Python code.
- Run all Python commands through `uv run`; use `uv run pytest` for tests.
- Use Pydantic v2 models for data validation and serialization.
- Use SQLAlchemy 2.0-style declarative mappings with typed `Mapped` attributes and
  `mapped_column`.
- Format and lint with Ruff, using a 100-character line limit:
  `uv run ruff format --line-length 100 .` and
  `uv run ruff check --config "line-length=100" .`.
- Never hardcode secrets or service URLs. Read configuration from `.env`, and never
  expose secret values in source code, documentation, logs, or command output.
  Fixed XML namespace identifiers belong in the model definition; they are not service URLs.
- Keep runtime LLM extraction prompts in `src/viruvi_isda_extractor/prompts/`.
  Keep engineering prompt records and setup notes in `docs/prompts/`; runtime code must
  not load extraction prompts from that directory.
- Execute Python commands directly via .venv/Scripts/python.exe 
  (or python when .venv is active) instead of uv run inside sandboxed shells.
- Do not render or visually inspect PDF page images unless explicitly asked; verify via pytest and text/schema assertions.