"""Extraction response schema composed from generator-owned domain models."""

from __future__ import annotations
from pydantic import BaseModel, ConfigDict
from decimal import Decimal


class ISDAExtraction(BaseModel):
    """Extraction response schema for the complete Schedule and Paragraph 13 elections."""
    model_config = ConfigDict(extra="forbid")
    party_a_legal_name: str | None
    party_b_legal_name: str | None
    governing_law: str | None
    party_a_aet: bool | None
    party_b_aet: bool | None
    party_a_cross_default: Decimal| None
    party_b_cross_default: Decimal | None
    party_b_rating_trigger: str | None

    # Schedule Part 1 Fields
    party_a_specified_entities: list[str] | None
    party_b_specified_entities: list[str] | None

    specified_transaction_categories: list[str] | None
    specified_indebtedness_scope: str | None

    party_a_cross_default_applies: bool | None
    party_b_cross_default_applies: bool | None

    party_a_credit_event_upon_merger: bool | None
    party_b_credit_event_upon_merger: bool | None

    termination_currency: str | None
    additional_termination_event_codes: list[str] | None