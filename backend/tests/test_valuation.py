import math
import pytest

from valuation import calculate_dcf


def test_dcf_calculates_enterprise_equity_and_per_share_values():
    result = calculate_dcf(
        free_cash_flows=[100, 110],
        wacc=0.10,
        terminal_growth_rate=0.02,
        cash_and_equivalents=50,
        total_debt=20,
        minority_interest=0,
        shares_outstanding=10,
        market_price=120,
    )

    # Independent hand calculation:
    # PV(FCF) = 100/1.10 + 110/(1.10^2)
    # PV(TV) = ((110*1.02)/(0.10-0.02))/(1.10^2)
    expected_ev = (100 / 1.10) + (110 / (1.10 ** 2)) + (((110 * 1.02) / 0.08) / (1.10 ** 2))
    expected_equity = expected_ev + 50 - 20

    assert math.isclose(result["enterprise_value"], expected_ev, rel_tol=1e-10)
    assert math.isclose(result["equity_value"], expected_equity, rel_tol=1e-10)
    assert math.isclose(
        result["intrinsic_value_per_share"],
        expected_equity / 10,
        rel_tol=1e-10,
    )
    assert result["margin_of_safety"] is not None
    assert result["status"] == "calculated_from_user_inputs"


def test_dcf_rejects_wacc_not_above_terminal_growth():
    with pytest.raises(ValueError, match="below wacc"):
        calculate_dcf([100], 0.08, 0.08, 0, 0, 0, 10)


def test_dcf_requires_positive_share_count():
    with pytest.raises(ValueError, match="shares_outstanding"):
        calculate_dcf([100], 0.10, 0.02, 0, 0, 0, 0)


def test_dcf_rejects_non_finite_inputs():
    with pytest.raises(ValueError, match="finite number"):
        calculate_dcf([float("nan")], 0.10, 0.02, 0, 0, 0, 10)


def test_dcf_does_not_assume_market_price_when_missing():
    result = calculate_dcf([100], 0.10, 0.02, 0, 0, 0, 10)
    assert result["assumptions"]["market_price"] is None
    assert result["margin_of_safety"] is None
