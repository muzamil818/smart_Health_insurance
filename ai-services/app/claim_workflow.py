from dataclasses import dataclass, field

ANNUAL_LIMIT = 5000
REQUIRED_DOCS = [
    "itemized hospital bill",
    "discharge summary",
    "proof of identity",
    "completed claim form",
]


@dataclass
class Claim:
    claim_id: str
    amount: float
    documents: list
    bill_number: str = ""
    previous_bill_numbers: list = field(default_factory=list)
    claims_this_year: int = 0
    amount_used_this_year: float = 0.0


def check_documents(documents):
    submitted = {d.strip().lower() for d in documents}
    return [d for d in REQUIRED_DOCS if d not in submitted]


def find_indicators(claim):
    """Potential fraud indicators. These are NOT proof of fraud."""
    found = []
    if claim.bill_number and claim.bill_number in claim.previous_bill_numbers:
        found.append("Bill number matches a previously submitted claim")
    if claim.claims_this_year >= 3:
        found.append(f"{claim.claims_this_year} claims already filed this policy year")
    if claim.amount > ANNUAL_LIMIT:
        found.append(f"Claimed amount ${claim.amount:,.0f} is above the ${ANNUAL_LIMIT:,} annual limit")
    return found


def assess_claim(claim):
    missing = check_documents(claim.documents)
    indicators = find_indicators(claim)
    remaining = max(ANNUAL_LIMIT - claim.amount_used_this_year, 0)

    if missing:
        status = "NEEDS_DOCUMENTS"
        action = ("Request the missing documents before completing the claim "
                  "assessment: " + ", ".join(missing) + ".")
    elif indicators:
        status = "HUMAN_REVIEW"
        action = "Refer to an authorized human reviewer."
    else:
        status = "READY_FOR_ASSESSMENT"
        action = "All required documents received. Proceed to eligibility assessment."

    return {
        "claim_id": claim.claim_id,
        "status": status,
        "missing_documents": missing,
        "potential_fraud_indicators": indicators,
        "requires_human_review": bool(indicators),
        "remaining_annual_limit": remaining,
        "next_action": action,
        "note": "Indicators are not proof of fraud. A person makes the final decision.",
    }