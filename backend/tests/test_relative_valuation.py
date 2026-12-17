import math
import pytest

from relative_valuation import calculate_relative_valuation


def test_comparable_valuation_uses_median_peer_multiples_and_units():
    result = calculate_relative_valuation(
        company_metrics={
            "eps": 20,
            "book_value_per_share": 100,
            "ebitda_crore": 500,
            "revenue_crore": 2000,
            "net_debt_crore": 300,
            "shares_outstanding_crore": 100,
        },
        peer_multiples={
            "pe": [10, 12, 14],
            "pb": [2, 3, 4],
            "ev_ebitda": [8, 10, 12],
            "ev_sales": [1, 2, 3],
        },
    )
    rows = result["results"]
    assert rows["pe"]["peer_median_multiple"] == 12
    assert rows["pe"]["implied_value_per_share_inr"] == 240
    assert rows["pb"]["peer_median_multiple"] == 3
    assert rows["pb"]["implied_value_per_share_inr"] == 300
    assert rows["ev_ebitda"]["implied_enterprise_value_crore"] == 5000
    assert rows["ev_ebitda"]["implied_equity_value_crore"] == 4700
    assert rows["ev_ebitda"]["implied_value_per_share_inr"] == 47
    assert math.isclose(rows["ev_sales"]["implied_value_per_share_inr"], 37)


def test_comparable_valuation_leaves_missing_peer_data_unavailable():
    result = calculate_relative_valuation(
        company_metrics={"eps": 10, "shares_outstanding_crore": 50},
        peer_multiples={},
    )
    assert result["results"]["pe"]["status"] == "unavailable"
    assert result["results"]["pe"]["implied_value_per_share_inr"] is None


def test_comparable_valuation_requires_net_debt_for_ev_methods():
    result = calculate_relative_valuation(
        company_metrics={
            "ebitda_crore": 100,
            "revenue_crore": 500,
            "shares_outstanding_crore": 10,
        },
        peer_multiples={"ev_ebitda": [8], "ev_sales": [2]},
    )
    assert result["results"]["ev_ebitda"]["reason"].startswith("Net debt is required")
    assert result["results"]["ev_sales"]["reason"].startswith("Net debt is required")


def test_comparable_valuation_rejects_negative_peer_multiple():
    with pytest.raises(ValueError, match="must be positive"):
        calculate_relative_valuation(
            company_metrics={"eps": 10, "shares_outstanding_crore": 10},
            peer_multiples={"pe": [10, -2]},
        )


def test_comparable_valuation_rejects_zero_shares():
    with pytest.raises(ValueError, match="shares_outstanding_crore"):
        calculate_relative_valuation(
            company_metrics={"shares_outstanding_crore": 0},
            peer_multiples={},
        )
