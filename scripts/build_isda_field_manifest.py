"""Extend the extraction manifest with the typed Schedule and CSA field mapping."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "templates" / "2002-ISDA-Master-Agreement-fields.json"


def main() -> None:
    sys.path.insert(0, str(ROOT / "src"))
    from viruvi_isda_extractor.models import ISDAExtractionFieldMap

    manifest: dict[str, Any] = json.loads(MANIFEST.read_text(encoding="utf-8"))
    field_schema = ISDAExtractionFieldMap.model_json_schema()
    properties = manifest["properties"]
    properties.update(field_schema["properties"])
    manifest["required"] = list(dict.fromkeys([*manifest["required"], *field_schema["required"]]))
    manifest["$defs"] = field_schema.get("$defs", {})
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
