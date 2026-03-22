import pytest

from decision_engine import DecisionEngine
from persons import Person, add_person, remove_person


@pytest.fixture(autouse=True)
def mock_extra_persons():
    # low modifier that can never reach MIN_LOAN_AMOUNT even at 60 months
    # e.g., 10 * 60 = 600 € (< 2000 € limit)
    add_person(
        Person(personal_code="ext_low_modifier", has_debt=False, credit_modifier=10)
    )

    # modifier that hits exactly 2000 at maximum allowed period (60) minus some edge cases
    # e.g., ceil(2000 / 34) = 59 months. (34 * 59 = 2006)
    add_person(
        Person(
            personal_code="ext_almost_max_period", has_debt=False, credit_modifier=34
        )
    )

    yield  # run the test

    # cleanup the mock DB after tests complete
    remove_person("ext_low_modifier")
    remove_person("ext_almost_max_period")


@pytest.fixture
def engine():
    """Supply a fresh instance of the DecisionEngine to each test."""
    return DecisionEngine()


# input validations
@pytest.mark.parametrize(
    "code, amount, period",
    [
        # invalid personal codes (valid amount & period)
        ("", 5000, 24),
        ("nonexistent", 5000, 24),
        # invalid amounts (valid code & period)
        ("49002010987", DecisionEngine.MIN_LOAN_AMOUNT - 1, 24),
        ("49002010987", DecisionEngine.MAX_LOAN_AMOUNT + 1, 24),
        # invalid periods (valid code & amount)
        ("49002010987", 5000, DecisionEngine.MIN_LOAN_PERIOD - 1),
        ("49002010987", 5000, DecisionEngine.MAX_LOAN_PERIOD + 1),
    ],
)
def test_input_validations(engine, code, amount, period):
    with pytest.raises(ValueError):
        engine.decide_loan(code, amount, period)


# rejection scenarios
def test_rejection_customer_with_debt(engine):
    """Test that someone with debt is outright rejected without generating an offer."""

    res = engine.decide_loan("49002010965", 5000, 24)

    assert res.approved is False
    assert res.amount is None
    assert res.period is None
    assert "existing debt" in res.reason


def test_rejection_max_period_exceeded(engine):
    """
    Test scenario where the formula requires extending the loan period
    beyond the 60 months limit to reach the 2000€ minimum.
    """
    # Using 'ext_low_modifier' (modifier=10).
    # modifier=10 -> needs 200 months to reach 2000€. Max is 60.
    res = engine.decide_loan("ext_low_modifier", 5000, 12)

    assert res.approved is False
    assert res.amount is None
    assert res.period is None

    assert "within the allowed period range" in res.reason


# approval scenarios
# req_amount doesn't affect the calculation outcome since we always find the absolute max,
# so let's just fix the valid input at a normal value of 5000.
@pytest.mark.parametrize(
    "code, req_period, req_amount, expected_amount, expected_period",
    [
        # Normal tests (Standard Scenarios)
        # modifier=300: 300 * 24 = 7200 (within limits) -> Offer exact sum
        ("49002010987", 24, 5000.0, 7200.0, 24),
        # modifier=300: 300 * 12 = 3600 (within limits, at min period)
        ("49002010987", 12, 5000.0, 3600.0, 12),
        # Max Amount Clamping tests
        # modifier=1000: 1000 * 24 = 24000 -> clamped down to 10000 limit
        ("49002010998", 24, 5000.0, 10000.0, 24),
        # Period Extension tests
        # modifier=100: requested 12 -> 100 * 12 = 1200 (< 2000). Needs 2000/100 = 20 months.
        ("49002010976", 12, 5000.0, 2000.0, 20),
    ],
)
def test_successful_loan_approval(
    engine, code, req_period, req_amount, expected_amount, expected_period
):
    """
    Test logic across different branches:
    - Normal computation without hitting constraints
    - Clamping amount to 10000€
    - Extending requested period to satisfy the 2000€ minimum amount
    """

    res = engine.decide_loan(code, loan_amount=req_amount, loan_period=req_period)

    assert res.approved is True
    assert res.amount == expected_amount
    assert res.period == expected_period

    # check that extension messaging works as expected
    if req_period != expected_period:
        assert "Period extended from" in res.reason
        assert f"to {expected_period} months" in res.reason
    else:
        assert "Period extended" not in res.reason
