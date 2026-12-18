"""Generate institutional synthetic ISDA PDF and DOCX benchmarking fixtures."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Literal

from .catalog import generate_schedules
from .docx_renderer import render_docx
from .paths import OUTPUT_DIR
from .pdf_renderer import render_pdf, validate_pdf
from .repository import connected_repository


def run(
    count: int,
    seed: int = 42,
    format: Literal["pdf", "docx", "both"] = "both",
    skip_upload: bool = False,
) -> dict[str, Any]:
    if not 1 <= count <= 150:
        raise ValueError("count must be between 1 and 150")
    if format not in ("pdf", "docx", "both"):
        raise ValueError("format must be pdf, docx, or both")
    schedules = generate_schedules(count, seed)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, list[Path]] = {}
    for schedule in schedules:
        paths: list[Path] = []
        if format in ("pdf", "both"):
            path = OUTPUT_DIR / f"{schedule.agreement_id}.pdf"
            render_pdf(schedule, path)
            validate_pdf(path)
            paths.append(path)
        if format in ("docx", "both"):
            path = OUTPUT_DIR / f"{schedule.agreement_id}.docx"
            render_docx(schedule, path)
            paths.append(path)
        artifacts[schedule.agreement_id] = paths
        print(f"Rendered {schedule.agreement_id}: {format}", flush=True)
    verification: dict[str, Any] = {"verified_database_rows": 0, "verified_alfresco_nodes": 0}
    uploaded: dict[str, list[tuple[Path, str]]] = {}
    # Local-only mode has no configuration or network dependencies and makes no external writes.
    if not skip_upload:
        with connected_repository() as repository:
            for schedule in schedules:
                uploaded[schedule.agreement_id] = repository.save(
                    schedule, artifacts[schedule.agreement_id]
                )
            verification = repository.verify(schedules, uploaded)
    summary = {
        "count": count,
        "format": format,
        "skip_upload": skip_upload,
        "pdf_count": sum(p.suffix == ".pdf" for paths in artifacts.values() for p in paths),
        "docx_count": sum(p.suffix == ".docx" for paths in artifacts.values() for p in paths),
        "scanned": sum(s.scanned for s in schedules) if format != "docx" else 0,
        "scenarios": dict(Counter(s.scenario.value for s in schedules)),
        **verification,
        "artifacts": [
            {
                "agreement_id": agreement_id,
                "path": str(path),
                "node_id": next(
                    (node for p, node in uploaded.get(agreement_id, []) if p == path), None
                ),
            }
            for agreement_id, paths in artifacts.items()
            for path in paths
        ],
    }
    (OUTPUT_DIR / "verification.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=10, choices=range(1, 151), metavar="1..150")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--format", choices=("pdf", "docx", "both"), default="both")
    parser.add_argument(
        "--skip-upload",
        action="store_true",
        help="Render local files only; skip PostgreSQL and Alfresco writes",
    )
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.count, args.seed, args.format, args.skip_upload), indent=2))
    except Exception as exc:  # noqa: BLE001 - sanitize third-party connection errors
        message = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else type(exc).__name__
        parser.exit(1, f"Generator failed: {message}\n")


if __name__ == "__main__":
    main()
