"""PostgreSQL truth persistence and Alfresco document storage."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from dotenv import dotenv_values
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from .models import Base, GroundTruthRecord, ISDASchedule
from .paths import ROOT

MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def alfresco_properties(s: ISDASchedule) -> dict[str, str | float | int | bool]:
    return {
        "viruvi:agreementId": s.agreement_id,
        "viruvi:scenarioType": s.scenario.value,
        "viruvi:executionDate": f"{s.execution_date.isoformat()}T00:00:00.000Z",
        "viruvi:governingLaw": s.party_a.governing_law,
        "viruvi:baseCurrency": s.csa.base_currency,
        "viruvi:partyALegalName": s.party_a.legal_name,
        "viruvi:partyBLegalName": s.party_b.legal_name,
        "viruvi:partyBLei": s.stated_party_b_lei,
        "viruvi:transfereeLei": s.transferee.lei if s.transferee else "",
        "viruvi:leiVerificationStatus": "PENDING",
        "viruvi:partyAThreshold": float(s.csa.party_a_threshold),
        "viruvi:partyBThreshold": float(s.csa.party_b_threshold),
        "viruvi:partyAMta": float(s.csa.party_a_mta),
        "viruvi:partyBMta": float(s.csa.party_b_mta),
        "viruvi:partyBIndependentAmount": float(s.csa.party_b_independent_amount),
        "viruvi:automaticEarlyTerminationB": s.party_b.automatic_early_termination,
        "viruvi:extractionModel": "synthetic-ground-truth-v1",
        "viruvi:auditFlagCount": len(s.expected_audit_flags),
    }


def api(client: httpx.Client, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
    response = client.request(method, path, **kwargs)
    if response.is_error:
        # Never log request URLs, auth, connection strings, or server stack traces.
        raise RuntimeError(f"Alfresco {method} {path.split('?')[0]}: HTTP {response.status_code}")
    return response.json()


def repository_folder(client: httpx.Client) -> str:
    # Resolve from Company Home; never accidentally create Shared under user home.
    shared = api(client, "GET", "nodes/-root-", params={"relativePath": "Shared"})["entry"]
    response = client.get(
        f"nodes/{shared['id']}", params={"relativePath": "Viruvi-ISDA-Repository"}
    )
    if response.status_code == 404:
        return str(
            api(
                client,
                "POST",
                f"nodes/{shared['id']}/children",
                json={"name": "Viruvi-ISDA-Repository", "nodeType": "cm:folder"},
            )["entry"]["id"]
        )
    response.raise_for_status()
    entry = response.json()["entry"]
    if not entry["isFolder"]:
        raise RuntimeError("Repository destination is not a folder")
    return str(entry["id"])


def upload(client: httpx.Client, folder: str, s: ISDASchedule, path: Path) -> str:
    mime_type = MIME_TYPES[path.suffix]
    existing = client.get(f"nodes/{folder}", params={"relativePath": path.name})
    properties = alfresco_properties(s)
    if existing.status_code == 200:
        entry = existing.json()["entry"]
        if (
            entry["nodeType"] != "viruvi:isdaAgreement"
            or entry.get("properties", {}).get("viruvi:agreementId") != s.agreement_id
        ):
            raise RuntimeError("Refusing to overwrite a node with a different identity")
        node_id = str(entry["id"])
        api(client, "PUT", f"nodes/{node_id}", json={"properties": properties})
        api(
            client,
            "PUT",
            f"nodes/{node_id}/content",
            content=path.read_bytes(),
            headers={"Content-Type": mime_type},
        )
        return node_id
    if existing.status_code != 404:
        raise RuntimeError(f"Alfresco lookup failed: HTTP {existing.status_code}")
    with path.open("rb") as stream:
        entry = api(
            client,
            "POST",
            f"nodes/{folder}/children",
            data={
                "name": path.name,
                "nodeType": "viruvi:isdaAgreement",
                **{
                    key: str(value).lower() if isinstance(value, bool) else str(value)
                    for key, value in properties.items()
                },
            },
            files={"filedata": (path.name, stream, mime_type)},
        )["entry"]
    return str(entry["id"])


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@dataclass
class Repository:
    engine: Engine
    client: httpx.Client
    folder: str

    def save(self, schedule: ISDASchedule, paths: list[Path]) -> list[tuple[Path, str]]:
        # Legacy pdf_* columns refer to the primary artifact: PDF, or DOCX in DOCX-only mode.
        primary = paths[0]
        row = GroundTruthRecord(
            agreement_id=schedule.agreement_id,
            scenario_type=schedule.scenario.value,
            execution_date=schedule.execution_date,
            base_currency=schedule.csa.base_currency,
            party_a_legal_name=schedule.party_a.legal_name,
            party_b_legal_name=schedule.party_b.legal_name,
            scanned=schedule.scanned,
            ground_truth=schedule.model_dump(mode="json"),
            pdf_path=str(primary.relative_to(ROOT)),
            pdf_sha256=digest(primary),
        )
        with Session(self.engine) as db, db.begin():
            previous = db.get(GroundTruthRecord, schedule.agreement_id)
            row.alfresco_node_id = previous.alfresco_node_id if previous else None
            db.merge(row)
        uploaded = [(path, upload(self.client, self.folder, schedule, path)) for path in paths]
        with Session(self.engine) as db, db.begin():
            row.alfresco_node_id = uploaded[0][1]
            db.merge(row)
        return uploaded

    def verify(
        self, schedules: list[ISDASchedule], uploads: dict[str, list[tuple[Path, str]]]
    ) -> dict[str, int | str]:
        expected = {s.agreement_id: s for s in schedules}
        with Session(self.engine) as db:
            rows = list(
                db.scalars(
                    select(GroundTruthRecord).where(GroundTruthRecord.agreement_id.in_(expected))
                )
            )
            if len(rows) != len(expected):
                raise RuntimeError("PostgreSQL row count verification failed")
            for row in rows:
                if row.ground_truth != expected[row.agreement_id].model_dump(mode="json"):
                    raise RuntimeError("PostgreSQL ground-truth verification failed")
                primary, node_id = uploads[row.agreement_id][0]
                if (
                    row.pdf_sha256 != digest(primary)
                    or row.alfresco_node_id != node_id
                    or row.pdf_path != str(primary.relative_to(ROOT))
                ):
                    raise RuntimeError("PostgreSQL primary artifact verification failed")
        verified = 0
        for agreement_id, entries in uploads.items():
            for path, node_id in entries:
                entry = api(self.client, "GET", f"nodes/{node_id}")["entry"]
                props = entry.get("properties", {})
                if (
                    entry["nodeType"] != "viruvi:isdaAgreement"
                    or props.get("viruvi:agreementId") != agreement_id
                    or props.get("viruvi:leiVerificationStatus") != "PENDING"
                    or entry["parentId"] != self.folder
                    or entry["content"]["mimeType"] != MIME_TYPES[path.suffix]
                ):
                    raise RuntimeError("Alfresco document metadata verification failed")
                response = self.client.get(f"nodes/{node_id}/content")
                response.raise_for_status()
                if hashlib.sha256(response.content).hexdigest() != digest(path):
                    raise RuntimeError("Alfresco document checksum verification failed")
                verified += 1
        return {
            "verified_database_rows": len(rows),
            "verified_alfresco_nodes": verified,
            "folder_id": self.folder,
        }


@contextmanager
def connected_repository() -> Iterator[Repository]:
    cfg = dotenv_values(ROOT / ".env")
    required = ("DATABASE_URL", "ALFRESCO_URL", "ALFRESCO_USER", "ALFRESCO_PASS")
    if any(not cfg.get(key) for key in required):
        raise ValueError("Missing required .env settings: " + ", ".join(required))
    engine = create_engine(str(cfg["DATABASE_URL"]), hide_parameters=True)
    try:
        if engine.dialect.name != "postgresql":
            raise ValueError("DATABASE_URL must select PostgreSQL")
        with httpx.Client(
            base_url=str(cfg["ALFRESCO_URL"]).rstrip("/") + "/",
            auth=(str(cfg["ALFRESCO_USER"]), str(cfg["ALFRESCO_PASS"])),
            timeout=60,
        ) as client:
            api(client, "GET", "types/viruvi:isdaAgreement")
            Base.metadata.create_all(engine)
            yield Repository(engine, client, repository_folder(client))
    finally:
        engine.dispose()
