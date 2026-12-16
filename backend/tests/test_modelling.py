import math
import pytest

from modelling import build_three_statement_model


def sample_inputs():
    historical = {
        "income_statement": {"revenue": 500},
        "balance_sheet": {
            "cash": 100,
            "accounts_receivable": 100,
            "inventory": 50,
            "other_current_assets": 10,
            "ppe_net": 200,
            "other_non_current_assets": 40,
            "accounts_payable": 70,
            "accrued_liabilities": 20,
            "short_term_debt": 30,
            "long_term_debt": 80,
            "other_liabilities": 20,
            "share_capital": 100,
            "retained_earnings": 150,
            "other_equity": 30,
        },
    }
    assumptions = {
        "revenue_growth": [0.10, 0.08],
        "gross_margin": [0.40, 0.41],
        "ebitda_margin": [0.18, 0.19],
        "da_pct_revenue": 0.04,
        "capex_pct_revenue": 0.05,
        "ar_pct_revenue": 0.20,
        "inventory_pct_cogs": 0.20,
        "other_current_assets_pct_revenue": 0.02,
        "ap_pct_cogs": 0.25,
        "accrued_liabilities_pct_revenue": 0.04,
        "tax_rate": 0.25,
        "interest_rate": 0.08,
        "debt_issuance": [0, 0],
        "debt_repayment": [5, 5],
        "dividend_payout_ratio": 0.20,
    }
    return historical, assumptions


def test_three_statements_link_and_balance_for_each_forecast_year():
    historical, assumptions = sample_inputs()
    result = build_three_statement_model(historical, assumptions, years=2)

    assert result["status"] == "calculated_from_user_inputs"
    assert len(result["projections"]) == 2

    for row in result["projections"]:
        is_ = row["income_statement"]
        cf = row["cash_flow_statement"]
        bs = row["balance_sheet"]

        assert math.isclose(is_["ebitda"] - is_["depreciation_amortisation"], is_["ebit"])
        assert math.isclose(cf["net_income"], is_["net_income"])
        assert math.isclose(cf["closing_cash"], bs["cash"])
        assert row["checks"]["balance_sheet_balances"] is True
        assert row["checks"]["cash_roll_forward_balances"] is True
        assert abs(row["checks"]["balance_sheet_difference"]) < 1e-8


def test_three_statement_rejects_unbalanced_opening_balance_sheet():
    historical, assumptions = sample_inputs()
    historical["balance_sheet"]["cash"] = 99
    with pytest.raises(ValueError, match="does not balance"):
        build_three_statement_model(historical, assumptions, years=2)


def test_three_statement_rejects_invalid_assumption_array_length():
    historical, assumptions = sample_inputs()
    assumptions["revenue_growth"] = [0.1]
    with pytest.raises(ValueError, match="exactly 2 values"):
        build_three_statement_model(historical, assumptions, years=2)


def test_three_statement_rejects_debt_repayments_above_debt():
    historical, assumptions = sample_inputs()
    assumptions["debt_repayment"] = [1000, 0]
    with pytest.raises(ValueError, match="exceed available long-term debt"):
        build_three_statement_model(historical, assumptions, years=2)
