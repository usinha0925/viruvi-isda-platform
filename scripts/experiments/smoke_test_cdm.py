from __future__ import annotations

import importlib.metadata
import sys
from decimal import Decimal
from typing import Any

from rune.runtime.conditions import ConditionViolationError
from finos.cdm.base.math.UnitType import UnitType
from finos.cdm.base.staticdata.asset.common.ISOCurrencyCodeEnum import ISOCurrencyCodeEnum
from finos.cdm.base.staticdata.party.CounterpartyRoleEnum import CounterpartyRoleEnum
from finos.cdm.base.staticdata.party.Party import Party
from finos.cdm.base.staticdata.party.PartyIdentifier import PartyIdentifier
from finos.cdm.legaldocumentation.common.AgreementName import AgreementName
from finos.cdm.legaldocumentation.common.LegalAgreement import LegalAgreement
from finos.cdm.legaldocumentation.common.LegalAgreementIdentification import (
    LegalAgreementIdentification,
)
from finos.cdm.legaldocumentation.common.LegalAgreementTypeEnum import LegalAgreementTypeEnum
from finos.cdm.legaldocumentation.csa.BaseAndEligibleCurrency import BaseAndEligibleCurrency
from finos.cdm.legaldocumentation.csa.CreditSupportAgreementLegacyElections import (
    CreditSupportAgreementLegacyElections,
)
from finos.cdm.legaldocumentation.csa.CreditSupportAmount import CreditSupportAmount
from finos.cdm.legaldocumentation.csa.CreditSupportAmountEnum import CreditSupportAmountEnum
from finos.cdm.legaldocumentation.csa.CSADeliveryAmount import CSADeliveryAmount
from finos.cdm.legaldocumentation.csa.CSAReturnAmount import CSAReturnAmount
from finos.cdm.legaldocumentation.csa.CSAValuationDate import CSAValuationDate
from finos.cdm.legaldocumentation.csa.CollateralRounding import CollateralRounding
from finos.cdm.legaldocumentation.csa.CreditSupportObligationsLegacy import (
    CreditSupportObligationsLegacy,
)
from finos.cdm.legaldocumentation.csa.CreditSupportDocument import CreditSupportDocument
from finos.cdm.legaldocumentation.csa.CreditSupportDocumentElection import (
    CreditSupportDocumentElection,
)
from finos.cdm.legaldocumentation.csa.CreditSupportProvider import CreditSupportProvider
from finos.cdm.legaldocumentation.csa.CreditSupportProviderElection import (
    CreditSupportProviderElection,
)
from finos.cdm.legaldocumentation.csa.DeliveryReturnAmountEnum import DeliveryReturnAmountEnum
from finos.cdm.legaldocumentation.csa.DemandsAndNotices import DemandsAndNotices
from finos.cdm.legaldocumentation.csa.DisputeResolution import DisputeResolution
from finos.cdm.legaldocumentation.csa.EligibleCollateralElection import EligibleCollateralElection
from finos.cdm.legaldocumentation.csa.EligibleCreditSupport import EligibleCreditSupport
from finos.cdm.legaldocumentation.csa.FinalReturns import FinalReturns
from finos.cdm.legaldocumentation.csa.LegacyIndependentAmount import LegacyIndependentAmount
from finos.cdm.legaldocumentation.csa.LegacyIndependentAmountParty import (
    LegacyIndependentAmountParty,
)
from finos.cdm.legaldocumentation.csa.MinimumTransferAmount import MinimumTransferAmount
from finos.cdm.legaldocumentation.csa.MinimumTransferAmountElection import (
    MinimumTransferAmountElection,
)
from finos.cdm.legaldocumentation.csa.NotificationTime import NotificationTime
from finos.cdm.legaldocumentation.csa.NotificationTimeElection import NotificationTimeElection
from finos.cdm.base.math.RoundingModeEnum import RoundingModeEnum
from finos.cdm.legaldocumentation.csa.Threshold import Threshold
from finos.cdm.legaldocumentation.csa.ThresholdElection import ThresholdElection
from finos.cdm.legaldocumentation.csa.ThresholdMinimumTransferAmountFixedAmount import (
    ThresholdMinimumTransferAmountFixedAmount,
)
from finos.cdm.legaldocumentation.csa.ValuationAgent import ValuationAgent
from finos.cdm.legaldocumentation.csa.ValuationTime import ValuationTime
from finos.cdm.legaldocumentation.master.MasterAgreementClause import MasterAgreementClause
from finos.cdm.legaldocumentation.master.MasterAgreementClauseIdentifierEnum import (
    MasterAgreementClauseIdentifierEnum,
)
from finos.cdm.legaldocumentation.master.MasterAgreementClauseVariant import (
    MasterAgreementClauseVariant,
)
from finos.cdm.legaldocumentation.master.MasterAgreementSchedule import MasterAgreementSchedule
from finos.cdm.legaldocumentation.master.MasterAgreementVariantIdentifierEnum import (
    MasterAgreementVariantIdentifierEnum,
)
from finos.cdm.legaldocumentation.master.isda.AdditionalTerminationEvent import (
    AdditionalTerminationEvent,
)
from finos.cdm.legaldocumentation.master.isda.AdditionalTerminationEventElection import (
    AdditionalTerminationEventElection,
)
from finos.cdm.legaldocumentation.master.isda.AutomaticEarlyTermination import (
    AutomaticEarlyTermination,
)
from finos.cdm.legaldocumentation.master.isda.AutomaticEarlyTerminationElection import (
    AutomaticEarlyTerminationElection,
)
from finos.cdm.legaldocumentation.master.isda.CreditEventUponMerger import CreditEventUponMerger
from finos.cdm.legaldocumentation.master.isda.GoverningLaw import GoverningLaw
from finos.cdm.legaldocumentation.master.isda.IsdaMasterGoverningLawEnum import (
    IsdaMasterGoverningLawEnum,
)
from finos.cdm.legaldocumentation.master.isda.IsdaCalculationAgent import IsdaCalculationAgent
from finos.cdm.legaldocumentation.master.isda.IsdaCalculationAgentElection import (
    IsdaCalculationAgentElection,
)
from finos.cdm.legaldocumentation.master.isda.MasterAgreement import MasterAgreement
from finos.cdm.legaldocumentation.master.isda.SpecifiedEntities import SpecifiedEntities
from finos.cdm.legaldocumentation.master.isda.SubstituteCalculationAgentElection import (
    SubstituteCalculationAgentElection,
)
from finos.cdm.legaldocumentation.master.isda.TerminationCurrency import TerminationCurrency
from finos.cdm.observable.asset.Money import Money
from finos.cdm.product.collateral.CollateralValuationTreatment import (
    CollateralValuationTreatment,
)


def verify_rune_round_trip(model: Any) -> None:
    model.validate_model()
    model.validate_conditions()
    serialized = model.rune_serialize()
    restored = type(model).rune_deserialize(serialized)
    if restored.rune_serialize() != serialized:
        raise AssertionError(f"Rune round trip changed {type(model).__name__}")


def fixed_amount(value: str) -> ThresholdMinimumTransferAmountFixedAmount:
    return ThresholdMinimumTransferAmountFixedAmount(
        zeroEvent=False,
        amount=Money(value=Decimal(value), unit=UnitType(currency="USD")),
    )


def main() -> None:
    print(f"Python {sys.version.split()[0]}")
    for distribution in ("finos-cdm", "pydantic", "litellm", "rune.runtime"):
        print(f"{distribution} {importlib.metadata.version(distribution)}")

    party_a = Party(partyId=[PartyIdentifier(identifier="VIRUVI-PARTY-A")])
    party_b = Party(partyId=[PartyIdentifier(identifier="VIRUVI-PARTY-B")])
    agreement = LegalAgreement(
        legalAgreementIdentification=LegalAgreementIdentification(
            agreementName=AgreementName(agreementType=LegalAgreementTypeEnum("MasterAgreement"))
        ),
        contractualParty=[party_a, party_b],
    )
    verify_rune_round_trip(agreement)
    print("PASS legal agreement validate/serialize/deserialize")

    currency = BaseAndEligibleCurrency(
        baseCurrency=ISOCurrencyCodeEnum.USD,
        baseCurrencyTerminationCurrency=False,
        eligibleCurrency=[ISOCurrencyCodeEnum.USD],
        eligibleCurrencyInclBaseCurrency=True,
    )
    verify_rune_round_trip(currency)
    print("PASS CSA currency election validate/serialize/deserialize")

    collateral_value = CollateralValuationTreatment(
        haircutPercentage=Decimal("0.02"),
    )
    verify_rune_round_trip(collateral_value)
    verify_rune_round_trip(CollateralValuationTreatment(marginPercentage=Decimal("1.04")))
    print("PASS collateral haircut/margin percentage validation and round trips")

    amount = fixed_amount("100000")
    threshold = Threshold(
        partyElection=[
            ThresholdElection(party=role, fixedAmount=amount)
            for role in CounterpartyRoleEnum
        ]
    )
    minimum_transfer = MinimumTransferAmount(
        partyElection=[
            MinimumTransferAmountElection(party=role, fixedAmount=amount)
            for role in CounterpartyRoleEnum
        ]
    )
    verify_rune_round_trip(threshold)
    verify_rune_round_trip(minimum_transfer)
    print("PASS threshold and minimum-transfer amount elections")

    csa = CreditSupportAgreementLegacyElections(
        baseAndEligibleCurrency=currency,
        disputeResolution=DisputeResolution(),
        finalReturns=FinalReturns(applicable=False),
        creditSupportObligations=CreditSupportObligationsLegacy(
            deliveryAmount=CSADeliveryAmount(deliveryAmount=DeliveryReturnAmountEnum("Standard")),
            returnAmount=CSAReturnAmount(returnAmount=DeliveryReturnAmountEnum("Standard")),
            minimumTransferAmount=minimum_transfer,
            threshold=threshold,
            rounding=CollateralRounding(
                deliveryAmount=Decimal("100"),
                deliveryDirection=RoundingModeEnum("Up"),
                returnAmount=Decimal("100"),
                returnDirection=RoundingModeEnum("Down"),
                currency=ISOCurrencyCodeEnum.USD,
            ),
            independentAmount=LegacyIndependentAmount(
                partyElection=[]
            ),
            creditSupportAmount=CreditSupportAmount(
                creditSupportAmount=CreditSupportAmountEnum("Standard")
            ),
            eligibleCreditSupport=EligibleCreditSupport(
                partyElection=[
                    EligibleCollateralElection(
                        party=role,
                        asPermitted=True,
                        otherEligibleSupport="None specified",
                    )
                    for role in CounterpartyRoleEnum
                ]
            ),
        ),
        calculationAndTiming={
            "notificationTime": NotificationTime(
                partyElections=[
                    NotificationTimeElection(party=role, customNotification="10:00")
                    for role in CounterpartyRoleEnum
                ]
            ),
            "valuationDate": CSAValuationDate(additionalLanguage="Each business day"),
            "valuationTime": ValuationTime(additionalLanguage="Close of business"),
            "valuationAgent": ValuationAgent(additionalLanguage="As specified by the parties"),
        },
    )
    verify_rune_round_trip(csa)
    print("PASS complete legacy CSA elections validate/serialize/deserialize")

    invalid_independent_amount = LegacyIndependentAmountParty(
        party=next(iter(CounterpartyRoleEnum)),
        isApplicable=False,
    )
    try:
        invalid_independent_amount.validate_model()
    except ConditionViolationError as error:
        print(f"EXPECTED CDM VALIDATION FAILURE independent amount: {error}")
    else:
        raise AssertionError("Expected the pinned CDM legacy IA one-of condition to fail")

    aet = AutomaticEarlyTermination(
        fallbackAET=False,
        indemnity=False,
        partyElection=[
            AutomaticEarlyTerminationElection(party=party_a, isApplicable=True),
            AutomaticEarlyTerminationElection(party=party_b, isApplicable=False),
        ],
    )
    governing_law = GoverningLaw(
        governingLaw=next(iter(IsdaMasterGoverningLawEnum)),
        includesNonContractualObligations=False,
    )
    verify_rune_round_trip(aet)
    verify_rune_round_trip(governing_law)
    print("PASS ISDA termination and governing-law election components")

    specified_clause = SpecifiedEntities.model_fields["specifiedEntityClause"].annotation
    master_agreement = MasterAgreement(
        automaticEarlyTermination=aet,
        terminationCurrency=TerminationCurrency(statedTerminationCurrency={"statedCurrency": "USD"}),
        addressForNotices=DemandsAndNotices(partyElection=[], deemedEffectiveNextLBD=False),
        nonContractualObligations=False,
        creditSupportDocument=CreditSupportDocument(creditSupportDocumentElection=[]),
        creditSupportProvider=CreditSupportProvider(creditSupportProviderElection=[]),
        specifiedEntities=[
            SpecifiedEntities(
                specifiedEntityClause=specified_clause("CrossDefault"),
                specifiedEntity=[],
            )
        ],
        creditEventUponMerger=CreditEventUponMerger(),
        governingLaw=governing_law,
        additionalTerminationEvent=AdditionalTerminationEvent(
            partyElection=[
                AdditionalTerminationEventElection(party=role, isApplicable=False)
                for role in CounterpartyRoleEnum
            ]
        ),
        calculationAgent=IsdaCalculationAgent(
            asSpecifiedInConfirmation=True,
            noEvent=IsdaCalculationAgentElection(isApplicable=False),
            substituteCalculationAgent=SubstituteCalculationAgentElection(
                methodologyForSubstitutionExists=False
            ),
        ),
    )
    verify_rune_round_trip(master_agreement)
    print("PASS minimal ISDA MasterAgreement validate/serialize/deserialize")

    schedule = MasterAgreementSchedule(
        clause=[
            MasterAgreementClause(
                identifer=next(iter(MasterAgreementClauseIdentifierEnum)),
                variant=[
                    MasterAgreementClauseVariant(
                        identifier=next(iter(MasterAgreementVariantIdentifierEnum))
                    )
                ],
            )
        ]
    )
    verify_rune_round_trip(schedule)
    print("PASS GMSLA-shaped generic schedule example")


if __name__ == "__main__":
    main()
