import math
from typing import Optional

from pydantic import BaseModel

from persons import get_person


class LoanDecision(BaseModel):
    approved: bool
    amount: Optional[float] = None
    period: Optional[int] = None
    reason: str


class DecisionEngine:
    """
    Core engine that validates credit applications against bounded metrics.
    """

    MIN_LOAN_AMOUNT = 2000  # €
    MAX_LOAN_AMOUNT = 10000  # €
    MIN_LOAN_PERIOD = 12  # months
    MAX_LOAN_PERIOD = 60  # months

    def decide_loan(
        self,
        personal_code: str,
        loan_amount: float,
        loan_period: int,
    ) -> LoanDecision:
        """
        Calculates maximum possible loan given bounds and extendable periods.
        """
        # validate inputs
        if not (self.MIN_LOAN_AMOUNT <= loan_amount <= self.MAX_LOAN_AMOUNT):
            raise ValueError(
                f"loan_amount must be between {self.MIN_LOAN_AMOUNT} and {self.MAX_LOAN_AMOUNT}, "
                f"got {loan_amount}"
            )
        if not (self.MIN_LOAN_PERIOD <= loan_period <= self.MAX_LOAN_PERIOD):
            raise ValueError(
                f"loan_period must be between {self.MIN_LOAN_PERIOD} and {self.MAX_LOAN_PERIOD}, "
                f"got {loan_period}"
            )

        # lookup person
        person = get_person(personal_code)

        if person.has_debt:
            return LoanDecision(
                approved=False,
                amount=None,
                period=None,
                reason="Applicant has existing debt. No loan can be approved.",
            )

        # minimum period where credit_modifier * period >= MIN_LOAN_AMOUNT,
        # derived directly: period >= ceil(MIN_LOAN_AMOUNT / credit_modifier)
        min_valid_period = math.ceil(self.MIN_LOAN_AMOUNT / person.credit_modifier)

        # respect the customer's requested period - only extend, never shrink
        approved_period = max(loan_period, min_valid_period)

        if approved_period > self.MAX_LOAN_PERIOD:
            return LoanDecision(
                approved=False,
                amount=None,
                period=None,
                reason="No suitable loan amount could be found within the allowed period range",
            )

        # can approve at most max loan amount
        approved_amount = float(
            min(person.credit_modifier * approved_period, self.MAX_LOAN_AMOUNT)
        )

        return LoanDecision(
            approved=True,
            amount=approved_amount,
            period=approved_period,
            reason=(
                f"Approved for the maximum eligible amount of {approved_amount:.0f} € "
                f"over {approved_period} months."
                + (
                    f" (Period extended from {loan_period} to {approved_period} months "
                    f"to find a suitable offer)."
                    if approved_period != loan_period
                    else ""
                )
            ),
        )
