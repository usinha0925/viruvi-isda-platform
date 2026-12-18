"""Validated agreement data and the persistent ground-truth record."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import JSON, Date, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

Currency = Literal["USD", "EUR", "JPY", "HKD"]


class Scenario(StrEnum):
    CLEAN_ONBOARDING = "CLEAN_ONBOARDING"
    UMBRELLA_LEI_MISMATCH = "UMBRELLA_LEI_MISMATCH"
    COUNTERPARTY_NOVATION = "COUNTERPARTY_NOVATION"
    ASYMMETRIC_TRIGGERS = "ASYMMETRIC_TRIGGERS"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PartyProfile(StrictModel):
    legal_name: str
    jurisdiction: str
    governing_law: str
    currency: Currency
    lei: str = Field(strict=True, min_length=20, max_length=20)
    automatic_early_termination: bool = False


class EligibleCollateralItem(StrictModel):
    description: str
    currency: Currency
    valuation_percentage: Decimal = Field(gt=0, le=100)
    maturity_limit_years: int | None = Field(default=None, gt=0)


class InterestRateBenchmark(StrictModel):
    currency: Currency
    benchmark: str
    day_count_convention: Literal["ACTUAL_360", "ACTUAL_365"]


class CSAParagraph13(StrictModel):
    base_currency: Currency
    eligible_collateral: tuple[EligibleCollateralItem, ...]
    eligible_currencies: tuple[Currency, ...] = ("USD", "EUR", "JPY", "HKD")
    party_a_threshold: Decimal = Field(ge=0)
    party_b_threshold: Decimal = Field(ge=0)
    party_a_mta: Decimal = Field(ge=0)
    party_b_mta: Decimal = Field(ge=0)
    party_a_independent_amount: Decimal = Field(ge=0)
    party_b_independent_amount: Decimal = Field(ge=0)
    rounding_unit: Decimal = Field(default=Decimal(1000), gt=0)
    collateral_transfer_method: Literal["SECURITY_INTEREST", "TITLE_TRANSFER"]
    rights_of_use: Literal["LIMITED", "FULL"]
    interest_rate_benchmarks: tuple[InterestRateBenchmark, ...]
    valuation_date_convention: str = "EACH_LOCAL_BUSINESS_DAY"
    notification_time: str = "13:00"
    valuation_time: str = "close of business in the Valuation Agent's location"
    valuation_agent: str = "Party A"
    transfer_timing: str = "next Local Business Day after a demand received before 13:00"
    dispute_timing: str = "notify by 13:00 on the next Local Business Day"
    dispute_resolution_days: int = Field(default=2, gt=0)
    independent_dealer_quote_count: int = Field(default=3, gt=0)
    substitution_permitted: bool = True
    custodian: str = "Benchmark Custody Services"


class PartyNoticeDetails(StrictModel):
    address: str
    attention: str
    email: str
    fax: str


class ScheduleDocumentDelivery(StrictModel):
    delivering_party: Literal["PARTY_A", "PARTY_B", "BOTH", "PARTY_B_IF_FUND"]
    document_type: Literal[
        "CORPORATE_AUTHORITY",
        "TAX_DOCUMENTATION",
        "AUDITED_FINANCIAL_STATEMENTS",
        "FUND_NAV_STATEMENT",
        "LEI_AND_REGULATORY_INFORMATION",
    ]
    timing: str
    section_3d_covered: bool = True


class SchedulePart1Fields(StrictModel):
    party_a_specified_entities: tuple[str, ...] = ()
    party_b_specified_entities: tuple[str, ...] = ()
    specified_transaction_categories: tuple[str, ...] = (
        "RATES",
        "CURRENCY",
        "CREDIT",
        "EQUITY",
        "COMMODITY",
    )
    specified_indebtedness_scope: Literal["BORROWED_MONEY", "NONE"] = "BORROWED_MONEY"
    party_a_cross_default_applies: bool = True
    party_b_cross_default_applies: bool = True
    party_a_credit_event_upon_merger: bool = True
    party_b_credit_event_upon_merger: bool = True
    termination_currency: Currency = "USD"
    additional_termination_event_codes: tuple[
        Literal["PARTY_B_RATING_DOWNGRADE", "FUND_NAV_DECLINE"], ...
    ] = ()


class SchedulePart2Fields(StrictModel):
    party_a_payer_tax_representation: bool = True
    party_b_payer_tax_representation: bool = True
    party_a_payee_tax_representation: bool = True
    party_b_payee_tax_representation: bool = True
    party_a_tax_jurisdiction: str
    party_b_tax_jurisdiction: str


class SchedulePart3Fields(StrictModel):
    document_deliveries: tuple[ScheduleDocumentDelivery, ...]


class SchedulePart4Fields(StrictModel):
    party_a_notice: PartyNoticeDetails
    party_b_notice: PartyNoticeDetails
    party_a_process_agent: str | None
    party_b_process_agent: str | None
    party_a_office: str
    party_b_office: str
    party_a_is_multibranch: bool = False
    party_b_is_multibranch: bool = False
    calculation_agent: Literal["PARTY_A", "PARTY_B"] = "PARTY_A"
    party_a_credit_support_document: str = "PARAGRAPH_13_CSA"
    party_b_credit_support_document: str = "PARAGRAPH_13_CSA"
    party_a_credit_support_provider: str | None = None
    party_b_credit_support_provider: str | None = None
    governing_law: str
    court_jurisdiction: Literal["NEW_YORK", "ENGLAND_AND_WALES"]
    same_date_currency_payment_netting: bool = True
    affiliate_treatment: Literal["CONTROL_DETERMINED"] = "CONTROL_DETERMINED"


class SchedulePart5Fields(StrictModel):
    regulatory_cooperation: bool = True
    conversation_recording_consent: bool = True
    post_termination_setoff: bool = True
    severability: bool = True
    jury_trial_waiver: bool = True


class ScheduleFieldMap(StrictModel):
    part_1: SchedulePart1Fields
    part_2: SchedulePart2Fields
    part_3: SchedulePart3Fields
    part_4: SchedulePart4Fields
    part_5: SchedulePart5Fields


class ISDASchedule(StrictModel):
    agreement_id: str
    scenario: Scenario
    execution_date: date
    party_a: PartyProfile
    party_b: PartyProfile
    stated_party_b_lei: str
    umbrella_fund_name: str | None = None
    transferee: PartyProfile | None = None
    novation_date: date | None = None
    csa: CSAParagraph13
    party_a_cross_default: Decimal = Field(gt=0)
    party_b_cross_default: Decimal = Field(gt=0)
    party_b_rating_trigger: str | None = None
    schedule_fields: ScheduleFieldMap
    scanned: bool
    expected_audit_flags: tuple[str, ...] = ()

    @model_validator(mode="after")
    def consistent_elections(self) -> ISDASchedule:
        if self.csa.base_currency != self.party_a.currency:
            raise ValueError("CSA base currency must match the booking entity")
        if self.scenario == Scenario.COUNTERPARTY_NOVATION:
            if self.transferee is None or self.novation_date is None:
                raise ValueError("Novation requires a transferee and effective date")
        elif self.transferee is not None or self.novation_date is not None:
            raise ValueError("Only novation scenarios may specify a transferee")
        if self.scenario == Scenario.UMBRELLA_LEI_MISMATCH:
            if self.stated_party_b_lei == self.party_b.lei or not self.umbrella_fund_name:
                raise ValueError("Umbrella scenario requires an identifiable LEI mismatch")
        elif self.stated_party_b_lei != self.party_b.lei:
            raise ValueError("Unexpected LEI mismatch")
        return self


class Base(DeclarativeBase):
    pass


class GroundTruthRecord(Base):
    __tablename__ = "isda_ground_truth"

    agreement_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    scenario_type: Mapped[str] = mapped_column(String(40))
    execution_date: Mapped[date] = mapped_column(Date)
    base_currency: Mapped[str] = mapped_column(String(3))
    party_a_legal_name: Mapped[str] = mapped_column(String(200))
    party_b_legal_name: Mapped[str] = mapped_column(String(200))
    scanned: Mapped[bool]
    ground_truth: Mapped[dict[str, Any]] = mapped_column(JSON)
    pdf_path: Mapped[str] = mapped_column(String(500))
    pdf_sha256: Mapped[str] = mapped_column(String(64))
    alfresco_node_id: Mapped[str | None] = mapped_column(String(80), nullable=True)


class SyntheticEntityCrosswalkRecord(Base):
    __tablename__ = "synthetic_entity_crosswalk"

    real_lei: Mapped[str] = mapped_column(String(20), primary_key=True)
    synthetic_lei: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    real_legal_name: Mapped[str] = mapped_column(String(255), nullable=False)
    synthetic_legal_name: Mapped[str] = mapped_column(String(255), nullable=False)
    real_jurisdiction: Mapped[str] = mapped_column(String(80), nullable=False)
    synthetic_jurisdiction: Mapped[str] = mapped_column(String(80), nullable=False)
    governing_law: Mapped[str] = mapped_column(String(80), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    automatic_early_termination: Mapped[bool] = mapped_column(nullable=False, default=False)
    source_status: Mapped[str] = mapped_column(String(20), nullable=False)
    name_check_status: Mapped[str] = mapped_column(String(40), nullable=False)
    name_check_source: Mapped[str] = mapped_column(String(80), nullable=False)
    name_check_date: Mapped[date] = mapped_column(Date, nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(40), nullable=False)
