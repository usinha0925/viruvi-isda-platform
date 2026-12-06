"""Synthetic institutional entities and deterministic scenario allocation."""

from __future__ import annotations

import math
import random
from datetime import date, timedelta
from decimal import Decimal

from .drafting import registered_office
from .models import (
    CSAParagraph13,
    EligibleCollateralItem,
    InterestRateBenchmark,
    ISDASchedule,
    PartyNoticeDetails,
    PartyProfile,
    Scenario,
    ScheduleDocumentDelivery,
    ScheduleFieldMap,
    SchedulePart1Fields,
    SchedulePart2Fields,
    SchedulePart3Fields,
    SchedulePart4Fields,
    SchedulePart5Fields,
)

BOOKING_ENTITIES = (
    PartyProfile(
        legal_name="Viruvi Capital LLC",
        jurisdiction="United States",
        governing_law="State of New York",
        currency="USD",
        lei="549300VIRUVICAP00001",
    ),
    PartyProfile(
        legal_name="Viruvi Capital Europe DAC",
        jurisdiction="Ireland",
        governing_law="English Law",
        currency="EUR",
        lei="549300VIRUVIEUR00003",
    ),
    PartyProfile(
        legal_name="Viruvi Securities Japan Co., Ltd.",
        jurisdiction="Japan",
        governing_law="English Law",
        currency="JPY",
        lei="549300VIRUVIJPN00004",
        automatic_early_termination=True,
    ),
    PartyProfile(
        legal_name="Viruvi Capital Asia Limited",
        jurisdiction="Hong Kong SAR",
        governing_law="English Law",
        currency="HKD",
        lei="549300VIRUVIHKG00005",
    ),
)


def counterparty(name: str, jurisdiction: str, code: int) -> PartyProfile:
    """Identifiers are intentionally synthetic, never represented as verified GLEIF data."""
    return PartyProfile(
        legal_name=name,
        jurisdiction=jurisdiction,
        governing_law="English Law",
        currency="USD",
        lei=f"999900{code:012d}00",
    )


def process_agent(jurisdiction: str, governing_law: str) -> str | None:
    if governing_law == "State of New York" and jurisdiction == "United States":
        return None
    if governing_law == "English Law" and jurisdiction == "England and Wales":
        return None
    location = "New York" if governing_law == "State of New York" else "London"
    return f"Benchmark Process Services - {location}"


COUNTERPARTIES = (
    counterparty("BlackRock Financial Management, Inc.", "United States", 1),
    counterparty("Citadel Enterprise Americas LLC", "United States", 2),
    counterparty("JPMorgan Chase Bank, N.A.", "United States", 3),
    counterparty("Goldman Sachs International", "England and Wales", 4),
)
CREDIT_SUISSE = counterparty("Credit Suisse International", "England and Wales", 5)
UBS = counterparty("UBS AG", "Switzerland", 6)
WEIGHTS = (40, 23, 20, 17)


def scenario_counts(count: int) -> list[int]:
    """Largest-remainder quotas avoid losing rare scenarios in small batches."""
    quotas = [count * weight / 100 for weight in WEIGHTS]
    result = [math.floor(q) for q in quotas]
    order = sorted(range(4), key=lambda i: (quotas[i] - result[i], -i), reverse=True)
    for index in order[: count - sum(result)]:
        result[index] += 1
    return result


def generate_schedules(count: int, seed: int = 42) -> list[ISDASchedule]:
    rng = random.Random(seed)
    scenarios = [s for s, n in zip(Scenario, scenario_counts(count)) for _ in range(n)]
    rng.shuffle(scenarios)
    schedules: list[ISDASchedule] = []
    # Every third agreement is scanned: 3/10 and exactly 50/150.
    for i, scenario in enumerate(scenarios):
        a = BOOKING_ENTITIES[i % 4]
        b = CREDIT_SUISSE if scenario == Scenario.COUNTERPARTY_NOVATION else COUNTERPARTIES[i % 4]
        scale = {"USD": 1, "EUR": 1, "JPY": 150, "HKD": 8}[a.currency]
        asymmetric = scenario == Scenario.ASYMMETRIC_TRIGGERS
        mismatch = scenario == Scenario.UMBRELLA_LEI_MISMATCH
        execution = date(2024, 1, 2) + timedelta(days=rng.randrange(330))
        flags = ("UMBRELLA_LEI_MISMATCH",) if mismatch else ()
        if asymmetric:
            flags = ("ASYMMETRIC_THRESHOLDS", "PARTY_B_ONLY_DOWNGRADE_TRIGGER")
        schedules.append(
            ISDASchedule(
                agreement_id=f"VIRUVI-SYN-{seed}-{i + 1:04d}",
                scenario=scenario,
                execution_date=execution,
                party_a=a,
                party_b=b,
                stated_party_b_lei="999900UMBRELLA000001" if mismatch else b.lei,
                umbrella_fund_name="Institutional Global Umbrella Fund - Credit Sub-Fund"
                if mismatch
                else None,
                transferee=UBS if scenario == Scenario.COUNTERPARTY_NOVATION else None,
                novation_date=execution + timedelta(days=30)
                if scenario == Scenario.COUNTERPARTY_NOVATION
                else None,
                csa=CSAParagraph13(
                    base_currency=a.currency,
                    eligible_collateral=tuple(
                        EligibleCollateralItem(
                            description="Cash", currency=c, valuation_percentage=Decimal(100)
                        )
                        for c in ("USD", "EUR", "JPY", "HKD")
                    )
                    + (
                        EligibleCollateralItem(
                            description="US Treasury bills and notes",
                            currency="USD",
                            valuation_percentage=Decimal(98),
                            maturity_limit_years=5,
                        ),
                    ),
                    party_a_threshold=Decimal(25_000_000 * scale if asymmetric else 0),
                    party_b_threshold=Decimal(0),
                    party_a_mta=Decimal(500_000 * scale),
                    party_b_mta=Decimal(250_000 * scale if asymmetric else 500_000 * scale),
                    party_a_independent_amount=Decimal(0),
                    party_b_independent_amount=Decimal(5_000_000 * scale if asymmetric else 0),
                    collateral_transfer_method=(
                        "SECURITY_INTEREST"
                        if a.governing_law == "State of New York"
                        else "TITLE_TRANSFER"
                    ),
                    rights_of_use=("LIMITED" if a.governing_law == "State of New York" else "FULL"),
                    interest_rate_benchmarks=(
                        InterestRateBenchmark(
                            currency="USD",
                            benchmark="SOFR",
                            day_count_convention="ACTUAL_360",
                        ),
                        InterestRateBenchmark(
                            currency="EUR",
                            benchmark="EURO_SHORT_TERM_RATE",
                            day_count_convention="ACTUAL_360",
                        ),
                        InterestRateBenchmark(
                            currency="JPY",
                            benchmark="TONA",
                            day_count_convention="ACTUAL_365",
                        ),
                        InterestRateBenchmark(
                            currency="HKD",
                            benchmark="HONIA",
                            day_count_convention="ACTUAL_365",
                        ),
                    ),
                ),
                party_a_cross_default=Decimal(100_000_000 * scale),
                party_b_cross_default=Decimal((10_000_000 if asymmetric else 100_000_000) * scale),
                party_b_rating_trigger="below BBB- by S&P or Baa3 by Moody's"
                if asymmetric
                else None,
                schedule_fields=ScheduleFieldMap(
                    part_1=SchedulePart1Fields(
                        termination_currency=a.currency,
                        additional_termination_event_codes=(
                            ("FUND_NAV_DECLINE",)
                            if mismatch
                            else ("PARTY_B_RATING_DOWNGRADE",)
                            if asymmetric
                            else ()
                        ),
                    ),
                    part_2=SchedulePart2Fields(
                        party_a_tax_jurisdiction=a.jurisdiction,
                        party_b_tax_jurisdiction=b.jurisdiction,
                    ),
                    part_3=SchedulePart3Fields(
                        document_deliveries=(
                            ScheduleDocumentDelivery(
                                delivering_party="BOTH",
                                document_type="CORPORATE_AUTHORITY",
                                timing="AT_EXECUTION_AND_ON_MATERIAL_CHANGE",
                            ),
                            ScheduleDocumentDelivery(
                                delivering_party="BOTH",
                                document_type="TAX_DOCUMENTATION",
                                timing="BEFORE_FIRST_PAYMENT_AND_BEFORE_EXPIRY",
                            ),
                            ScheduleDocumentDelivery(
                                delivering_party="BOTH",
                                document_type="AUDITED_FINANCIAL_STATEMENTS",
                                timing="WITHIN_120_DAYS_AFTER_FISCAL_YEAR_END",
                            ),
                            *(
                                (
                                    ScheduleDocumentDelivery(
                                        delivering_party="PARTY_B_IF_FUND",
                                        document_type="FUND_NAV_STATEMENT",
                                        timing="WITHIN_15_LOCAL_BUSINESS_DAYS_AFTER_MONTH_END",
                                    ),
                                )
                                if mismatch
                                else ()
                            ),
                            ScheduleDocumentDelivery(
                                delivering_party="BOTH",
                                document_type="LEI_AND_REGULATORY_INFORMATION",
                                timing="AT_EXECUTION_AND_PROMPTLY_AFTER_CHANGE",
                            ),
                        )
                    ),
                    part_4=SchedulePart4Fields(
                        party_a_notice=PartyNoticeDetails(
                            address=registered_office(a),
                            attention="Head of Derivatives Legal",
                            email="party-a-legal@example.invalid",
                            fax="+1 212 555 0100",
                        ),
                        party_b_notice=PartyNoticeDetails(
                            address=registered_office(b),
                            attention="General Counsel, Markets",
                            email="party-b-legal@example.invalid",
                            fax="+1 212 555 0101",
                        ),
                        party_a_process_agent=process_agent(a.jurisdiction, a.governing_law),
                        party_b_process_agent=process_agent(b.jurisdiction, a.governing_law),
                        party_a_office=a.jurisdiction,
                        party_b_office=b.jurisdiction,
                        governing_law=a.governing_law,
                        court_jurisdiction=(
                            "NEW_YORK"
                            if a.governing_law == "State of New York"
                            else "ENGLAND_AND_WALES"
                        ),
                    ),
                    part_5=SchedulePart5Fields(),
                ),
                scanned=(i + 1) % 3 == 0,
                expected_audit_flags=flags,
            )
        )
    return schedules
