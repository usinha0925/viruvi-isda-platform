"""Extraction response schema composed from generator-owned domain models."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from viruvi_isda_generator.models import CSAParagraph13, ScheduleFieldMap


class ISDAExtractionFieldMap(BaseModel):
    """Nested extraction schema for the complete Schedule and Paragraph 13 elections."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    csa_elections: CSAParagraph13
    schedule_fields: ScheduleFieldMap

class ISDAExtraction(BaseModel):
    """Extraction response schema for the complete Schedule and Paragraph 13 elections."""
    model_config = ConfigDict(extra="forbid")
    party_a_legal_name: str | None
    party_b_legal_name: str | None
    governing_law: str | None
    party_a_aet: bool | None
    party_b_aet: bool | None
