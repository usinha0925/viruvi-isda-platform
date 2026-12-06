"""Shared legal drafting for PDF and editable Word documents."""

from __future__ import annotations

from decimal import Decimal

from .models import ISDASchedule, PartyProfile


def registered_office(party: PartyProfile) -> str:
    """Fictional registered-office fixture addresses, never live contact instructions."""
    return {
        "United States": "100 Benchmark Plaza, Suite 2400, New York, NY 10005, United States",
        "Ireland": "20 Benchmark Quay, Dublin 2, D02 AB12, Ireland",
        "Japan": "1-2-3 Benchmark Marunouchi, Chiyoda-ku, Tokyo 100-0005, Japan",
        "Hong Kong SAR": "Level 28, Benchmark House, 88 Finance Road, Central, Hong Kong SAR",
        "England and Wales": "40 Benchmark Square, London EC2N 1AA, United Kingdom",
        "Switzerland": "10 Benchmarkstrasse, 8001 Zurich, Switzerland",
    }[party.jurisdiction]


def threshold_definition(
    amount: Decimal, currency: str, nav_percentage: Decimal | None = None
) -> str:
    """Retain the numeric ground-truth amount as the fixed floor in NAV elections."""
    fixed = f"{currency} {amount:,.0f}"
    if nav_percentage is None:
        return fixed + ", or its equivalent in another currency"
    return (
        f"the greater of {fixed} and {nav_percentage}% of Net Asset Value as shown in "
        "the latest administrator-certified monthly statement, converted into the "
        "Termination Currency at the Calculation Agent's prevailing spot rate"
    )


def incorporation_clause() -> str:
    return (
        "The 2002 ISDA Master Agreement identified above is incorporated by reference. "
        "This Schedule forms part of that agreement."
    )


def legal_sections(s: ISDASchedule) -> list[tuple[str, str]]:
    """Original fixture drafting; no claim that these elections reproduce an ISDA form."""
    c = s.csa
    a, b = s.party_a, s.party_b
    ny = a.governing_law == "State of New York"
    fund = s.umbrella_fund_name is not None
    aet_a = "will apply" if a.automatic_early_termination else "will not apply"
    aet_b = "will apply" if b.automatic_early_termination else "will not apply"
    trigger = (
        f"An Additional Termination Event shall occur if Party B's senior unsecured long-term "
        f"debt rating falls {s.party_b_rating_trigger} and Party B fails to provide replacement "
        "collateral reasonably acceptable to Party A within five Local Business Days following "
        "written notice. Party B shall be the sole Affected Party and all Transactions shall "
        "be Affected Transactions. No corresponding downgrade event applies to Party A."
        if s.party_b_rating_trigger
        else "Except as expressly elected below, no Additional Termination Event is specified. "
        "Nothing in this election limits an Event of Default or Termination Event otherwise "
        "arising under the Agreement."
    )
    if fund:
        trigger += (
            f" For the designated fund, {s.umbrella_fund_name}, a further Additional Termination "
            "Event shall occur if its administrator-certified Net Asset Value declines by "
            "30% or more from the immediately preceding month-end or by 50% or more from "
            "the preceding financial year-end, excluding reductions solely attributable to "
            "distributions already notified to Party A. Party B shall deliver the supporting "
            "statement within five Local Business Days and shall be the sole Affected Party; "
            "all Transactions booked for that fund shall be Affected Transactions. Net Asset "
            "Value means assets less liabilities determined consistently under the fund's "
            "published valuation policy. No managed fund thereby becomes a party or guarantor."
        )
    csa_form = (
        "New York Law - Bilateral Security Interest"
        if ny
        else "English Law - Bilateral Title Transfer"
    )
    sections = [
        (
            "Preamble",
            (
                f"This Schedule is entered into as of {s.execution_date.strftime('%d %B %Y')} by "
                f"{a.legal_name}, an entity incorporated or organised under the laws of "
                f"{a.jurisdiction}, having its registered office at {registered_office(a)} "
                f"(LEI {a.lei}), referred to as Party A, and {b.legal_name}, an entity incorporated "
                f"or organised under the laws of {b.jurisdiction}, having its registered office at "
                f"{registered_office(b)} (LEI {b.lei}), referred to as Party B.\n\n"
                "WHEREAS the parties contemplate entering into privately negotiated derivative "
                "transactions from time to time and wish to establish the terms governing their "
                "relationship; NOW, THEREFORE, in consideration of their mutual undertakings, the "
                "parties agree that this Schedule supplements and forms part of their 2002 ISDA "
                "Master Agreement (the Agreement). Capitalised terms not defined herein have the "
                "meanings assigned in the Agreement. In the event of inconsistency, this Schedule "
                f"prevails over the printed Master Agreement. Agreement reference: {s.agreement_id}."
            ),
        ),
        (
            "Part 1. Termination Provisions",
            (
                "(a) Specified Entity. For Party A and Party B, Specified Entity means none for "
                "Section 5(a)(v) (Default under Specified Transaction), none for Section 5(a)(vi) "
                "(Cross-Default), none for Section 5(a)(vii) (Bankruptcy), and none for Section "
                "5(b)(v) (Credit Event Upon Merger). References to a party in those provisions "
                "continue to include that party itself notwithstanding this election.\n\n"
                "(b) Specified Transaction. Specified Transaction has the meaning assigned in "
                "Section 14 and includes any privately negotiated rate, currency, credit, equity "
                "or commodity derivative entered into between the parties, whether or not "
                "documented under this Agreement. Exchange-traded contracts are excluded unless "
                "expressly incorporated by written agreement.\n\n"
                "(c) Cross-Default. Section 5(a)(vi) applies to both parties. Specified Indebtedness "
                "means any present or future obligation, whether principal, surety or otherwise, "
                "in respect of borrowed money, including bonds, notes and guarantees of borrowed "
                "money, but excluding deposits received in the ordinary course of banking and "
                "ordinary trade payables. A payment failure caused solely by an administrative "
                "error shall be disregarded if funds were available and payment is made within "
                "three Local Business Days after notice. Threshold Amount means, for Party A, "
                f"{threshold_definition(s.party_a_cross_default, c.base_currency)}; and for Party B, "
                f"{threshold_definition(s.party_b_cross_default, c.base_currency, Decimal(3) if fund else None)}. "
                "Amounts of relevant indebtedness shall be aggregated without double counting "
                "the same obligation under a guarantee and its underlying debt.\n\n"
                "(d) Credit Event Upon Merger. Section 5(b)(v) applies to Party A and Party B. "
                "The relevant successor, surviving entity or transferee shall be assessed after "
                "giving effect to the merger or transfer and any contemporaneous credit support; "
                "a permitted reorganisation does not by itself displace that assessment.\n\n"
                f"(e) Automatic Early Termination. Section 6(a) {aet_a} to Party A and {aet_b} "
                "to Party B. Where applicable, the determination of the Early Termination Date "
                "shall be made in accordance with the bankruptcy provisions of that Section.\n\n"
                f"(f) Termination Currency. The Termination Currency shall be {c.base_currency}. "
                "Close-out Amount shall be determined under the 2002 Master Agreement using "
                "commercially reasonable procedures and information available at the relevant time.\n\n"
                f"(g) Additional Termination Event. {trigger}"
            ),
        ),
        (
            "Part 2. Tax Representations",
            (
                "(a) Payer Tax Representation. For Section 3(e), each party represents that, "
                "apart from interest subject to Section 9(h), it is not required by applicable "
                "law, as modified by the practice of the relevant revenue authority, to deduct "
                "or withhold Tax from payments to the other party under the Agreement. In making "
                "this representation it may rely on the other party's representations under "
                "Section 3(f), delivery of the documents specified in Part 3 and compliance with "
                "Section 4(a), except to the extent it knows that reliance to be unwarranted.\n\n"
                f"(b) Payee Tax Representation. For Section 3(f), Party A represents that it is "
                f"organised in {a.jurisdiction}, and Party B represents that it is organised in "
                f"{b.jurisdiction}. Each party represents that it receives payments as principal "
                "and beneficial owner, and not as agent, nominee or intermediary for an undisclosed "
                "person. Each shall promptly notify the other of a material change affecting "
                "those representations and furnish reasonably requested tax documentation. "
                "No treaty entitlement or exemption is represented unless supported by the "
                "applicable certificate delivered under Part 3. Withholding and gross-up remain "
                "subject to Section 2(d) and applicable mandatory law."
            ),
        ),
        (
            "Part 3. Agreement to Deliver Documents",
            (
                "For Sections 4(a)(i) and 4(a)(ii), each party shall deliver the following "
                "documents to the other in a form reasonably satisfactory to the recipient. "
                "A replacement shall be supplied promptly if any document expires, becomes "
                "inaccurate or ceases to be effective. A copy may be provided electronically "
                "unless an original is reasonably required by applicable law."
            ),
        ),
        (
            "Part 4. Miscellaneous",
            f"(a) Addresses for Notices. Party A: {registered_office(a)}; Attention: Head of "
            "Derivatives Legal; Email: party-a-legal@example.invalid; Fax: +1 212 555 0100. "
            f"Party B: {registered_office(b)}; Attention: General Counsel, Markets; "
            "Email: party-b-legal@example.invalid; Fax: +1 212 555 0101. Notices under Sections "
            "5 or 6 must be served by a method permitted by Section 12 and may not be served "
            "solely by email. Either party may change its notice details by effective written "
            "notice; operational messages do not constitute a change of address.\n\n"
            "(b) Process Agent. Each party organised outside the governing-law jurisdiction "
            "appoints Benchmark Process Services, at 50 Benchmark Square, London EC2N 1AA "
            "for English proceedings, or 100 Benchmark Plaza, New York, NY 10005 for New York "
            "proceedings, to receive process. It shall maintain that appointment and appoint "
            "a replacement within thirty days if the agent ceases to act.\n\n"
            f"(c) Offices. Party A acts through its {a.jurisdiction} office and Party B through "
            f"its {b.jurisdiction} office. Section 10(a) applies. A change of Office requires "
            "prior written consent if it would adversely affect the other party's tax or "
            "regulatory position.\n\n"
            "(d) Multibranch Party. Neither party is a Multibranch Party for Section 10(c). "
            "No additional branch is authorised by the delivery of a Confirmation alone.\n\n"
            "(e) Calculation Agent. Party A shall be Calculation Agent unless a Confirmation "
            "expressly provides otherwise. It shall act in good faith and in a commercially "
            "reasonable manner and, upon reasonable request, provide sufficient detail to "
            "explain its calculation without disclosing confidential third-party information.\n\n"
            "(f) Credit Support Document. Each party's obligations under the Credit Support "
            "Annex executed with this Schedule are designated as a Credit Support Document "
            "for that party. No other instrument is so designated without written agreement.\n\n"
            "(g) Credit Support Provider. None is specified for either party. No parent, "
            "investment manager or Affiliate becomes a guarantor by reason of this Schedule.\n\n"
            f"(h) Governing Law and Jurisdiction. The Agreement is governed by "
            f"{a.governing_law}. "
            + (
                "Each party submits to the non-exclusive jurisdiction of the courts of the "
                "State of New York and the United States District Court located in Manhattan. "
                if ny
                else "Each party submits to the jurisdiction of the English courts in "
                "accordance with Section 13(b), subject to any mandatory jurisdictional rules. "
            )
            + "Each waives objections based on inconvenient forum to the extent permitted by law.\n\n"
            "(i) Netting of Payments. Multiple Transaction Payment Netting under Section "
            "2(c) applies to all Transactions between the same Offices for amounts due on "
            "the same date in the same currency. Amounts due in different currencies are "
            "not payment-netted by this election.\n\n"
            "(j) Affiliate. Affiliate has the meaning in Section 14. Neither a managed "
            "fund nor its investment manager is deemed an Affiliate solely by reason of "
            "the management relationship; control must be established under that definition.",
        ),
        (
            "Part 5. Other Provisions",
            (
                "(a) Regulatory Cooperation. The parties shall exchange information reasonably "
                "required for applicable Dodd-Frank and EMIR reporting, portfolio reconciliation "
                "and dispute-notification duties, subject to confidentiality and data protection "
                "law. Any ISDA March 2013 Dodd-Frank Protocol terms apply only where both parties "
                "have adhered and have matched the relevant questionnaires; this Schedule does "
                "not constitute adherence or delegate reporting. Any reporting delegation must "
                "be separately agreed and does not discharge a non-delegable statutory duty.\n\n"
                "(b) Recording of Conversations. Each party consents, to the extent permitted "
                "by law, to recording communications relating to Transactions and shall obtain "
                "necessary employee consents. Recordings may be used as evidence subject to "
                "applicable evidentiary rules and shall be retained under lawful retention policies.\n\n"
                "(c) Set-off. Following designation of an Early Termination Date, the party "
                "entitled to an Early Termination Amount may set off a matured amount owed by "
                "it to the other party against a matured amount owed by that other party to it, "
                "in each case in the same capacity. Currency conversion shall use a commercially "
                "reasonable spot rate. The exercising party shall give prompt particulars; no "
                "right is created against a managed fund or Affiliate which is not a party.\n\n"
                "(d) Severability. If a provision is held invalid, the remaining provisions "
                "remain effective to the extent lawful. The parties shall negotiate in good faith "
                "a valid replacement preserving the commercial purpose without altering the "
                "single-agreement or close-out netting provisions beyond what law requires.\n\n"
                "(e) Waiver of Jury Trial. EACH PARTY KNOWINGLY WAIVES, TO THE EXTENT PERMITTED "
                "BY APPLICABLE LAW, TRIAL BY JURY IN PROCEEDINGS ARISING OUT OF THE AGREEMENT "
                "OR A TRANSACTION. No waiver of another right is implied. This Schedule may be "
                "executed in counterparts, including authenticated electronic counterparts."
            ),
        ),
        (
            "Paragraph 13. Elections to the Credit Support Annex",
            f"{csa_form}. This Annex is entered into as of {s.execution_date.strftime('%d %B %Y')} "
            f"between {a.legal_name} and {b.legal_name} under Agreement {s.agreement_id}. "
            + (
                "Each party, as Pledgor, grants to the other, as Secured Party, a continuing "
                "security interest in Posted Collateral securing its Obligations, subject to "
                "the agreed release and return provisions. Title is not transferred merely "
                "by delivery under this security-interest arrangement. "
                if ny
                else "Each transfer of collateral conveys full legal and beneficial title to the "
                "Transferee. The Transferor retains a contractual right to delivery of equivalent "
                "collateral, not a proprietary interest in the assets delivered. No security "
                "interest or trust is intended. "
            )
            + "The parties agree the following elections and variables as Paragraph 13 of "
            "this Annex. These elections prevail over inconsistent general provisions "
            "of the Annex to the extent of the inconsistency.\n\n"
            f"(a) Base Currency and Eligible Currency. Base Currency is {c.base_currency}. "
            "USD, EUR, JPY and HKD are Eligible Currencies. The Valuation Agent converts "
            "non-base currency amounts at its prevailing spot rate on each Valuation Date. "
            "Delivery and Return Amounts shall reflect Exposure, Independent Amounts, "
            "Thresholds and the Value of collateral already transferred, without double counting.",
        ),
        (
            "Paragraph 13(b)(ii). Eligible Collateral",
            (
                "Only the assets set out below qualify as Eligible Collateral for either party. "
                "Securities must be freely transferable, unencumbered and deliverable through "
                "an agreed settlement system. A further 8 percentage-point currency mismatch "
                "haircut applies where collateral is denominated outside the Base Currency. "
                "Equities, structured notes and obligations of either party or its Affiliates "
                "are ineligible. Value shall be market value multiplied by the applicable "
                "Valuation Percentage, after any additional haircut."
            ),
        ),
        (
            "Paragraph 13(b)(iv). Credit Support Elections",
            (
                "The following elections apply separately to each party in the Base Currency. "
                "Independent Amount is additional credit support and shall not be treated as "
                "a Threshold. No transfer is required below the applicable Minimum Transfer "
                "Amount; once exceeded, the full amount, subject to rounding, shall be transferred."
            ),
        ),
        (
            "Paragraph 13(c). Valuation and Timing",
            (
                f"Valuation Agent is {c.valuation_agent}; Valuation Date is each Local Business "
                f"Day; Valuation Time is {c.valuation_time}. Notification Time is 13:00 in the "
                "Valuation Agent's location. A demand received by that time shall be satisfied "
                f"on the {c.transfer_timing}; later demands are treated as received on the next "
                "Local Business Day. The Valuation Agent shall provide a statement of Exposure, "
                "collateral balances, prices and foreign exchange rates sufficient to reconcile "
                "the demand, using commercially reasonable valuation sources."
            ),
        ),
        (
            "Paragraph 13(d). Conditions Precedent",
            (
                "Each obligation to transfer collateral or equivalent collateral is subject to "
                "the condition that no Event of Default, Potential Event of Default or Specified "
                "Condition is continuing with respect to the recipient and that no Early "
                "Termination Date has occurred or been effectively designated for which related "
                "obligations remain unsettled. Suspension does not extinguish the obligation; "
                "performance resumes when the condition is satisfied, subject to close-out rights."
            ),
        ),
        (
            "Paragraph 13(e). Substitution",
            (
                "The delivering party may request substitution by prior written notice identifying "
                "the proposed replacement assets. The recipient shall not unreasonably withhold "
                "consent where the replacement is Eligible Collateral of equal or greater Value. "
                "Replacement collateral must settle before release of the existing collateral "
                "unless the parties agree delivery-versus-delivery arrangements. No substitution "
                "may cause a shortfall or impair an existing security interest where applicable."
            ),
        ),
        (
            "Paragraph 13(f). Dispute Resolution",
            (
                f"A disputing party shall {c.dispute_timing} and identify the disputed calculation "
                "with supporting detail. The undisputed portion shall be transferred when due. "
                "The parties shall consult promptly; if unresolved after two Local Business Days, "
                "the Valuation Agent shall seek quotations from three independent market dealers "
                "and use the arithmetic mean of available firm quotations, disregarding manifest "
                "error. If none is available, it shall determine Value in good faith by a "
                "commercially reasonable method and explain its basis. Any resulting adjustment "
                "shall be transferred on the next Local Business Day."
            ),
        ),
        (
            "Paragraph 13(g). Holding and Using Posted Collateral",
            (
                "The Secured Party may hold Posted Collateral with Benchmark Custody Services "
                "in an account subject to its control, provided that any custodian acknowledges "
                "the agreed security arrangements. Rights of use are permitted only to the "
                "extent consistent with applicable law and the obligation to return equivalent "
                "collateral. "
                if ny
                else "The Transferee may hold transferred assets through Benchmark Custody Services "
                "and may use or dispose of them as owner, remaining obliged to deliver equivalent "
                "collateral when due. Custody does not create a trust or segregation right for "
                "the Transferor. "
            )
            + "The custodian may be replaced on prior notice by a regulated institution with "
            "equivalent operational capability. Interest Rate means the relevant overnight "
            "benchmark: SOFR for USD, euro short-term rate for EUR, TONA for JPY and HONIA "
            "for HKD, without a contractual zero floor. Cash interest accrues daily on actual "
            "balances using actual/360 for USD and EUR and actual/365 for JPY and HKD. "
            "Transfer of Interest shall occur on the first Local Business Day of the following "
            "month, subject to netting and applicable withholding. Securities distributions "
            "shall be replaced by equivalent distributions on the next Local Business Day.",
        ),
    ]
    if s.umbrella_fund_name:
        sections.append(
            (
                "Annex. Principal Identification and Fund Information",
                (
                    f"The onboarding cover sheet identifies {s.umbrella_fund_name} with LEI "
                    f"{s.stated_party_b_lei}. The executing principal remains {b.legal_name}, LEI "
                    f"{b.lei}. The fund identifier shall not replace the principal's identifier in "
                    "the legal-entity register. Party B shall provide administrator-certified "
                    "statements for the NAV-based elections in Part 1. No separate fund liability "
                    "or guarantee is created. The principal/umbrella discrepancy must be resolved "
                    "before onboarding approval."
                ),
            )
        )
    if s.transferee:
        sections.append(
            (
                "Exhibit A. Three-Party Novation Agreement",
                (
                    f"THIS NOVATION AGREEMENT is made as of {s.novation_date} between "
                    f"{a.legal_name} (Remaining Party), {b.legal_name}, LEI {b.lei} (Transferor), "
                    f"and {s.transferee.legal_name}, incorporated in {s.transferee.jurisdiction}, "
                    f"registered office {registered_office(s.transferee)}, LEI {s.transferee.lei} "
                    f"(Transferee), in respect of Agreement {s.agreement_id}.\n\n"
                    "1. Transferred Transactions. All outstanding Transactions recorded in the "
                    "jointly reconciled confirmation register under the Agreement immediately "
                    "before the Effective Time are transferred; no subsequent transaction is "
                    "included without written consent of all three parties. The Effective Time "
                    f"is 09:00 in the Remaining Party's booking location on {s.novation_date}.\n\n"
                    "2. Release and Assumption. At the Effective Time, the Remaining Party and "
                    "Transferor release one another from future performance of the Transferred "
                    "Transactions, and the Transferee assumes those rights and obligations as "
                    "principal in substitution for the Transferor. Accrued amounts payable before "
                    "the Effective Time remain for the Transferor's account unless expressly "
                    "discharged in the reconciliation statement. No release extends to fraud "
                    "or a breach occurring before the Effective Time.\n\n"
                    "3. Credit Support. The existing CSA elections continue for the transferred "
                    "relationship. Collateral balances shall be reconciled at the Effective Time; "
                    "required transfers, releases and perfection steps shall be completed without "
                    "double counting. This instrument alone does not transfer a third-party "
                    "custody account or override applicable security-perfection requirements.\n\n"
                    "4. Conditions and Representations. Effectiveness requires execution by all "
                    "three parties, completion of the Transferee's onboarding and delivery of "
                    "corporate authority and tax documents. Each party represents that it has "
                    "capacity and authority to execute and perform this instrument. Failure of "
                    "a condition leaves the original Transactions in force pending written agreement.\n\n"
                    f"5. Governing Law. This instrument is governed by {a.governing_law} and "
                    "the jurisdiction election in Part 4 applies. It may be executed in counterparts; "
                    "no amendment is effective unless signed by all three parties."
                ),
            )
        )
    return sections


def document_delivery_rows() -> list[list[str]]:
    return [
        [
            "Party required to deliver",
            "Form / Document / Certificate",
            "Date by which to be delivered",
            "Covered by Section 3(d)",
        ],
        [
            "Party A and Party B",
            (
                "Constitutional documents and certified evidence of "
                "authority; specimen signatures of authorised signatories."
            ),
            "Upon execution and on any material change.",
            "Yes",
        ],
        [
            "Party A and Party B",
            (
                "Applicable IRS Form W-9 or W-8 series, or equivalent "
                "tax-residence certificate supporting the claimed treatment."
            ),
            "Before first payment; renew before expiry and upon request.",
            "Yes",
        ],
        [
            "Party A and Party B",
            "Most recent audited annual financial statements.",
            "Within 120 days after financial year-end.",
            "Yes",
        ],
        [
            "Party B (where a designated fund is elected)",
            ("Administrator-certified monthly NAV statement and notice of material redemptions."),
            "Within 15 Local Business Days after month-end; prompt event notice.",
            "Yes",
        ],
        [
            "Party A and Party B",
            (
                "LEI reference record and regulatory classification "
                "information reasonably required for reporting."
            ),
            "Upon execution and promptly following any change.",
            "Yes",
        ],
    ]


def collateral_rows(schedule: ISDASchedule) -> list[list[str]]:
    return [
        ["Asset Type", "Remaining Maturity", "Valuation Percentage"],
        *[
            [
                f"{item.description} ({item.currency})",
                f"Not more than {item.maturity_limit_years} years"
                if item.maturity_limit_years
                else "Not applicable - cash",
                f"{item.valuation_percentage}%",
            ]
            for item in schedule.csa.eligible_collateral
        ],
    ]


def election_rows(schedule: ISDASchedule) -> list[list[str]]:
    c = schedule.csa

    def amount(value: Decimal) -> str:
        return f"{c.base_currency} {value:,.0f}"

    return [
        ["Election", "Party A", "Party B"],
        ["Threshold", amount(c.party_a_threshold), amount(c.party_b_threshold)],
        ["Minimum Transfer Amount", amount(c.party_a_mta), amount(c.party_b_mta)],
        [
            "Independent Amount",
            amount(c.party_a_independent_amount),
            amount(c.party_b_independent_amount),
        ],
        [
            "Rounding",
            "Delivery up / Return down to 1,000 Base Currency units",
            "Delivery up / Return down to 1,000 Base Currency units",
        ],
    ]
