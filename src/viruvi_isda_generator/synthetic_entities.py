"""Reversible, test-only aliases for public LEI entities."""

from __future__ import annotations

import base64
import hashlib
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from .models import Currency, PartyProfile, SyntheticEntityCrosswalkRecord

ALGORITHM_VERSION = "correlated-words-v1"
NAME_CHECK_DATE = date(2026, 12, 10)
NAME_CHECK_SOURCE = "GLEIF public LEI records"
NAME_CHECK_STATUS = "NO_EXACT_MATCH"


class EntitySeed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    real_lei: str = Field(strict=True, min_length=20, max_length=20, pattern=r"^[A-Z0-9]{20}$")
    real_legal_name: str = Field(min_length=1, max_length=255)
    real_jurisdiction: str = Field(min_length=1, max_length=80)
    synthetic_jurisdiction: str = Field(min_length=1, max_length=80)
    governing_law: str = Field(min_length=1, max_length=80)
    currency: Currency
    source_status: Literal["ACTIVE"] = "ACTIVE"
    automatic_early_termination: bool = False


class SyntheticEntityAlias(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    real_lei: str
    synthetic_lei: str
    real_legal_name: str
    synthetic_legal_name: str
    real_jurisdiction: str
    synthetic_jurisdiction: str
    governing_law: str
    currency: Currency
    source_status: Literal["ACTIVE"]
    automatic_early_termination: bool
    name_check_status: Literal["NO_EXACT_MATCH"]
    name_check_source: Literal["GLEIF public LEI records"]
    name_check_date: date
    algorithm_version: Literal["correlated-words-v1"]

    def party_profile(self) -> PartyProfile:
        return PartyProfile(
            legal_name=self.synthetic_legal_name,
            jurisdiction=self.synthetic_jurisdiction,
            governing_law=self.governing_law,
            currency=self.currency,
            lei=self.synthetic_lei,
            automatic_early_termination=self.automatic_early_termination,
        )


class RealEntityProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    lei: str
    legal_name: str
    jurisdiction: str
    status: Literal["ACTIVE"]


_NAME_REPLACEMENTS = (
    ("BlackRock Financial Management", "Onyx Ridge Asset Management"),
    ("Citadel Enterprise", "Rampart Markets"),
    ("JPMorgan Chase Bank", "Cedarbridge Bank"),
    ("Goldman Sachs", "Auric Summit"),
    ("Credit Suisse", "Alpine Harbor Credit"),
    ("UBS", "Meridian Financial"),
)
_LEI_PATTERN = re.compile(r"^[A-Z0-9]{20}$")

ENTITY_SEEDS = (
    EntitySeed(
        real_lei="529900VCJBAHTHGRDK15",
        real_legal_name="BlackRock Financial Management, Inc.",
        real_jurisdiction="US-DE",
        synthetic_jurisdiction="United States",
        governing_law="English Law",
        currency="USD",
    ),
    EntitySeed(
        real_lei="549300YY2DLUAENFBW67",
        real_legal_name="CITADEL ENTERPRISE AMERICAS LLC",
        real_jurisdiction="US-DE",
        synthetic_jurisdiction="United States",
        governing_law="English Law",
        currency="USD",
    ),
    EntitySeed(
        real_lei="7H6GLXDRUGQFU57RNE97",
        real_legal_name="JPMorgan Chase Bank, National Association",
        real_jurisdiction="US",
        synthetic_jurisdiction="United States",
        governing_law="English Law",
        currency="USD",
    ),
    EntitySeed(
        real_lei="W22LROWP2IHZNBB6K528",
        real_legal_name="GOLDMAN SACHS INTERNATIONAL",
        real_jurisdiction="GB",
        synthetic_jurisdiction="England and Wales",
        governing_law="English Law",
        currency="USD",
    ),
    EntitySeed(
        real_lei="E58DKGMJYYYJLN8C3868",
        real_legal_name="CREDIT SUISSE INTERNATIONAL",
        real_jurisdiction="GB",
        synthetic_jurisdiction="England and Wales",
        governing_law="English Law",
        currency="USD",
    ),
    EntitySeed(
        real_lei="BFM8T61CT2L1QCEMIK50",
        real_legal_name="UBS AG",
        real_jurisdiction="CH",
        synthetic_jurisdiction="Switzerland",
        governing_law="English Law",
        currency="USD",
    ),
)


def lei_checksum_valid(lei: str) -> bool:
    expanded = "".join(str(ord(char) - 55) if char.isalpha() else char for char in lei)
    remainder = 0
    for digit in expanded:
        remainder = (remainder * 10 + int(digit)) % 97
    return remainder == 1


def synthetic_lei_for(real_lei: str) -> str:
    normalized = real_lei.strip().upper()
    if not _LEI_PATTERN.fullmatch(normalized) or not lei_checksum_valid(normalized):
        raise ValueError("A valid, checksum-verified real LEI is required")
    digest = hashlib.sha256(f"viruvi-synthetic-entity:{normalized}".encode()).digest()
    body = "SYN" + base64.b32encode(digest).decode("ascii")[:15]
    expanded_body = "".join(str(ord(char) - 55) if char.isalpha() else char for char in body)
    remainder = 0
    for digit in expanded_body + "00":
        remainder = (remainder * 10 + int(digit)) % 97
    valid_check_digits = 98 - remainder
    invalid_check_digits = 99 if valid_check_digits == 98 else valid_check_digits + 1
    result = f"{body}{invalid_check_digits:02d}"
    if len(result) != 20 or lei_checksum_valid(result):
        raise RuntimeError("Synthetic identifier generation failed")
    return result


def synthetic_legal_name(real_legal_name: str) -> str:
    for real_prefix, synthetic_prefix in _NAME_REPLACEMENTS:
        if real_legal_name.casefold().startswith(real_prefix.casefold()):
            suffix = real_legal_name[len(real_prefix) :]
            name = f"{synthetic_prefix}{suffix}".title()
            return name.replace(" Llc", " LLC").replace(" Ag", " AG").replace(" N.a.", " N.A.")
    raise ValueError("No correlated synthetic-name transformation is defined")


def build_alias(seed: EntitySeed) -> SyntheticEntityAlias:
    return SyntheticEntityAlias(
        real_lei=seed.real_lei,
        synthetic_lei=synthetic_lei_for(seed.real_lei),
        real_legal_name=seed.real_legal_name,
        synthetic_legal_name=synthetic_legal_name(seed.real_legal_name),
        real_jurisdiction=seed.real_jurisdiction,
        synthetic_jurisdiction=seed.synthetic_jurisdiction,
        governing_law=seed.governing_law,
        currency=seed.currency,
        source_status=seed.source_status,
        automatic_early_termination=seed.automatic_early_termination,
        name_check_status=NAME_CHECK_STATUS,
        name_check_source=NAME_CHECK_SOURCE,
        name_check_date=NAME_CHECK_DATE,
        algorithm_version=ALGORITHM_VERSION,
    )


ENTITY_ALIASES = tuple(build_alias(seed) for seed in ENTITY_SEEDS)
if len({alias.synthetic_lei for alias in ENTITY_ALIASES}) != len(ENTITY_ALIASES):
    raise RuntimeError("Synthetic LEI collision in entity seed data")


def _record_values(alias: SyntheticEntityAlias) -> dict[str, object]:
    return {
        "real_lei": alias.real_lei,
        "synthetic_lei": alias.synthetic_lei,
        "real_legal_name": alias.real_legal_name,
        "synthetic_legal_name": alias.synthetic_legal_name,
        "real_jurisdiction": alias.real_jurisdiction,
        "synthetic_jurisdiction": alias.synthetic_jurisdiction,
        "governing_law": alias.governing_law,
        "currency": alias.currency,
        "automatic_early_termination": alias.automatic_early_termination,
        "source_status": alias.source_status,
        "name_check_status": alias.name_check_status,
        "name_check_source": alias.name_check_source,
        "name_check_date": alias.name_check_date,
        "algorithm_version": alias.algorithm_version,
    }


def seed_entity_crosswalk(engine: Engine) -> None:
    with Session(engine) as session, session.begin():
        for alias in ENTITY_ALIASES:
            values = _record_values(alias)
            existing = session.get(SyntheticEntityCrosswalkRecord, alias.real_lei)
            if existing is not None:
                if any(getattr(existing, key) != value for key, value in values.items()):
                    raise RuntimeError(
                        "Existing synthetic entity mapping conflicts with generated data"
                    )
                continue
            duplicate = session.scalar(
                select(SyntheticEntityCrosswalkRecord).where(
                    SyntheticEntityCrosswalkRecord.synthetic_lei == alias.synthetic_lei
                )
            )
            if duplicate is not None:
                raise RuntimeError("Synthetic LEI is already mapped to a different real entity")
            session.add(SyntheticEntityCrosswalkRecord(**values))


def synthetic_entity_for_real_lei(engine: Engine, real_lei: str) -> PartyProfile | None:
    normalized = real_lei.strip().upper()
    with Session(engine) as session:
        record = session.get(SyntheticEntityCrosswalkRecord, normalized)
        if record is None:
            return None
        return PartyProfile(
            legal_name=record.synthetic_legal_name,
            jurisdiction=record.synthetic_jurisdiction,
            governing_law=record.governing_law,
            currency=record.currency,
            lei=record.synthetic_lei,
            automatic_early_termination=record.automatic_early_termination,
        )


def real_entity_for_synthetic_lei(engine: Engine, synthetic_lei: str) -> RealEntityProfile | None:
    normalized = synthetic_lei.strip().upper()
    with Session(engine) as session:
        record = session.scalar(
            select(SyntheticEntityCrosswalkRecord).where(
                SyntheticEntityCrosswalkRecord.synthetic_lei == normalized
            )
        )
        if record is None:
            return None
        return RealEntityProfile(
            lei=record.real_lei,
            legal_name=record.real_legal_name,
            jurisdiction=record.real_jurisdiction,
            status=record.source_status,
        )
