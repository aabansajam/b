"""Input-driven, linked annual three-statement projection engine.

All monetary amounts are INR crore. This is a simplified planning model, not a
substitute for company-specific statutory statement mapping. Historical base
balances and all forecast assumptions must be supplied by the caller.
"""
import math
from typing import Any


BALANCE_SHEET_FIELDS = [
    "cash",
    "accounts_receivable",
    "inventory",
    "other_current_assets",
    "ppe_net",
    "other_non_current_assets",
    "accounts_payable",
    "accrued_liabilities",
    "short_term_debt",
    "long_term_debt",
    "other_liabilities",
    "share_capital",
    "retained_earnings",
    "other_equity",
]


def _number(name: str, value: Any) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a finite number")
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def _series(name: str, value: Any, years: int, default=None):
    if value is None:
        value = default
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        values = [value] * years
    elif isinstance(value, (list, tuple)):
        values = list(value)
        if len(values) != years:
            raise ValueError(f"{name} must contain exactly {years} values")
    else:
        raise ValueError(f"{name} must be a number or a list of {years} numbers")
    return [_number(f"{name}[{index}]", item) for index, item in enumerate(values)]


def _ratio(name: str, value: float, minimum=0.0, maximum=1.0):
    number = _number(name, value)
    if number < minimum or number > maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return number


def _balance_sheet_totals(bs: dict):
    assets = (
        bs["cash"]
        + bs["accounts_receivable"]
        + bs["inventory"]
        + bs["other_current_assets"]
        + bs["ppe_net"]
        + bs["other_non_current_assets"]
    )
    liabilities = (
        bs["accounts_payable"]
        + bs["accrued_liabilities"]
        + bs["short_term_debt"]
        + bs["long_term_debt"]
        + bs["other_liabilities"]
    )
    equity = bs["share_capital"] + bs["retained_earnings"] + bs["other_equity"]
    return assets, liabilities, equity


def build_three_statement_model(
    historical: dict,
    assumptions: dict,
    years: int = 5,
    tolerance: float = 0.01,
):
    """Build linked annual statements and explicitly report balance checks."""
    if not isinstance(historical, dict) or not isinstance(assumptions, dict):
        raise ValueError("historical and assumptions must be objects")
    if not isinstance(years, int) or isinstance(years, bool) or not 1 <= years <= 10:
        raise ValueError("years must be an integer between 1 and 10")
    tolerance = _number("tolerance", tolerance)
    if tolerance < 0:
        raise ValueError("tolerance cannot be negative")

    historical_is = historical.get("income_statement")
    historical_bs = historical.get("balance_sheet")
    if not isinstance(historical_is, dict) or not isinstance(historical_bs, dict):
        raise ValueError("historical must contain income_statement and balance_sheet objects")

    base_revenue = _number("historical.income_statement.revenue", historical_is.get("revenue"))
    if base_revenue < 0:
        raise ValueError("Historical revenue cannot be negative")

    missing = [field for field in BALANCE_SHEET_FIELDS if field not in historical_bs]
    if missing:
        raise ValueError("Missing historical balance sheet fields: " + ", ".join(missing))

    opening_bs = {
        field: _number(f"historical.balance_sheet.{field}", historical_bs[field])
        for field in BALANCE_SHEET_FIELDS
    }
    nonnegative_bs = [
        field for field in BALANCE_SHEET_FIELDS
        if field not in {"retained_earnings", "other_equity"}
    ]
    for field in nonnegative_bs:
        if opening_bs[field] < 0:
            raise ValueError(f"historical.balance_sheet.{field} cannot be negative")

    opening_assets, opening_liabilities, opening_equity = _balance_sheet_totals(opening_bs)
    opening_check = opening_assets - opening_liabilities - opening_equity
    if abs(opening_check) > tolerance:
        raise ValueError(
            f"Opening balance sheet does not balance: difference is {opening_check:.6f} INR crore"
        )

    required = [
        "revenue_growth",
        "gross_margin",
        "ebitda_margin",
        "da_pct_revenue",
        "capex_pct_revenue",
        "ar_pct_revenue",
        "inventory_pct_cogs",
        "other_current_assets_pct_revenue",
        "ap_pct_cogs",
        "accrued_liabilities_pct_revenue",
        "tax_rate",
        "interest_rate",
        "debt_issuance",
        "debt_repayment",
        "dividend_payout_ratio",
    ]
    missing_assumptions = [name for name in required if name not in assumptions]
    if missing_assumptions:
        raise ValueError("Missing assumptions: " + ", ".join(missing_assumptions))

    revenue_growth = _series("revenue_growth", assumptions["revenue_growth"], years)
    gross_margin = _series("gross_margin", assumptions["gross_margin"], years)
    ebitda_margin = _series("ebitda_margin", assumptions["ebitda_margin"], years)
    da_pct = _series("da_pct_revenue", assumptions["da_pct_revenue"], years)
    capex_pct = _series("capex_pct_revenue", assumptions["capex_pct_revenue"], years)
    issuance = _series("debt_issuance", assumptions["debt_issuance"], years)
    repayment = _series("debt_repayment", assumptions["debt_repayment"], years)

    ratio_assumptions = {
        "ar_pct_revenue": _ratio("ar_pct_revenue", assumptions["ar_pct_revenue"], 0, 10),
        "inventory_pct_cogs": _ratio("inventory_pct_cogs", assumptions["inventory_pct_cogs"], 0, 10),
        "other_current_assets_pct_revenue": _ratio(
            "other_current_assets_pct_revenue",
            assumptions["other_current_assets_pct_revenue"], 0, 10
        ),
        "ap_pct_cogs": _ratio("ap_pct_cogs", assumptions["ap_pct_cogs"], 0, 10),
        "accrued_liabilities_pct_revenue": _ratio(
            "accrued_liabilities_pct_revenue",
            assumptions["accrued_liabilities_pct_revenue"], 0, 10
        ),
        "tax_rate": _ratio("tax_rate", assumptions["tax_rate"], 0, 1),
        "interest_rate": _ratio("interest_rate", assumptions["interest_rate"], 0, 1),
        "dividend_payout_ratio": _ratio(
            "dividend_payout_ratio", assumptions["dividend_payout_ratio"], 0, 1
        ),
    }

    for index in range(years):
        if revenue_growth[index] <= -1:
            raise ValueError("revenue_growth must be greater than -1")
        _ratio(f"gross_margin[{index}]", gross_margin[index], 0, 1)
        if ebitda_margin[index] < -1 or ebitda_margin[index] > gross_margin[index]:
            raise ValueError(
                f"ebitda_margin[{index}] must be between -1 and gross_margin[{index}]"
            )
        if da_pct[index] < 0 or capex_pct[index] < 0:
            raise ValueError("D&A and capex percentages cannot be negative")
        if issuance[index] < 0 or repayment[index] < 0:
            raise ValueError("Debt issuance and repayment assumptions cannot be negative")

    base_nwc = (
        opening_bs["accounts_receivable"]
        + opening_bs["inventory"]
        + opening_bs["other_current_assets"]
        - opening_bs["accounts_payable"]
        - opening_bs["accrued_liabilities"]
    )
    previous_nwc = base_nwc
    previous_revenue = base_revenue
    previous_bs = dict(opening_bs)
    projections = []

    for index in range(years):
        year = index + 1
        revenue = previous_revenue * (1 + revenue_growth[index])
        cogs = revenue * (1 - gross_margin[index])
        gross_profit = revenue - cogs
        ebitda = revenue * ebitda_margin[index]
        operating_expenses = gross_profit - ebitda
        depreciation = revenue * da_pct[index]
        capex = revenue * capex_pct[index]
        ebit = ebitda - depreciation

        opening_debt = previous_bs["short_term_debt"] + previous_bs["long_term_debt"]
        closing_long_term_debt = (
            previous_bs["long_term_debt"] + issuance[index] - repayment[index]
        )
        if closing_long_term_debt < -tolerance:
            raise ValueError(f"Debt repayments exceed available long-term debt in forecast year {year}")
        closing_long_term_debt = max(0.0, closing_long_term_debt)
        closing_debt = previous_bs["short_term_debt"] + closing_long_term_debt
        average_debt = (opening_debt + closing_debt) / 2
        interest_expense = average_debt * ratio_assumptions["interest_rate"]
        profit_before_tax = ebit - interest_expense
        tax_expense = max(0.0, profit_before_tax * ratio_assumptions["tax_rate"])
        net_income = profit_before_tax - tax_expense
        dividends = max(0.0, net_income) * ratio_assumptions["dividend_payout_ratio"]

        accounts_receivable = revenue * ratio_assumptions["ar_pct_revenue"]
        inventory = cogs * ratio_assumptions["inventory_pct_cogs"]
        other_current_assets = revenue * ratio_assumptions["other_current_assets_pct_revenue"]
        accounts_payable = cogs * ratio_assumptions["ap_pct_cogs"]
        accrued_liabilities = revenue * ratio_assumptions["accrued_liabilities_pct_revenue"]
        net_working_capital = (
            accounts_receivable + inventory + other_current_assets
            - accounts_payable - accrued_liabilities
        )
        change_in_nwc = net_working_capital - previous_nwc

        ppe_net = previous_bs["ppe_net"] + capex - depreciation
        if ppe_net < -tolerance:
            raise ValueError(f"Forecast depreciation exceeds available net PPE in year {year}")
        ppe_net = max(0.0, ppe_net)

        net_cash_from_operations = net_income + depreciation - change_in_nwc
        net_cash_from_investing = -capex
        net_cash_from_financing = issuance[index] - repayment[index] - dividends
        net_change_in_cash = (
            net_cash_from_operations
            + net_cash_from_investing
            + net_cash_from_financing
        )
        cash = previous_bs["cash"] + net_change_in_cash

        closing_bs = {
            "cash": cash,
            "accounts_receivable": accounts_receivable,
            "inventory": inventory,
            "other_current_assets": other_current_assets,
            "ppe_net": ppe_net,
            "other_non_current_assets": previous_bs["other_non_current_assets"],
            "accounts_payable": accounts_payable,
            "accrued_liabilities": accrued_liabilities,
            "short_term_debt": previous_bs["short_term_debt"],
            "long_term_debt": closing_long_term_debt,
            "other_liabilities": previous_bs["other_liabilities"],
            "share_capital": previous_bs["share_capital"],
            "retained_earnings": previous_bs["retained_earnings"] + net_income - dividends,
            "other_equity": previous_bs["other_equity"],
        }
        total_assets, total_liabilities, total_equity = _balance_sheet_totals(closing_bs)
        balance_check = total_assets - total_liabilities - total_equity
        cash_roll_forward_check = (
            cash - previous_bs["cash"] - net_change_in_cash
        )

        if abs(balance_check) > tolerance:
            raise ArithmeticError(
                f"Balance sheet failed to balance in year {year}: {balance_check:.6f}"
            )
        if abs(cash_roll_forward_check) > tolerance:
            raise ArithmeticError(
                f"Cash flow roll-forward failed in year {year}: {cash_roll_forward_check:.6f}"
            )

        projections.append({
            "forecast_year": f"FY+{year}",
            "income_statement": {
                "revenue": revenue,
                "revenue_growth": revenue_growth[index],
                "cost_of_goods_sold": cogs,
                "gross_profit": gross_profit,
                "gross_margin": gross_margin[index],
                "operating_expenses_before_da": operating_expenses,
                "ebitda": ebitda,
                "ebitda_margin": ebitda_margin[index],
                "depreciation_amortisation": depreciation,
                "ebit": ebit,
                "interest_expense": interest_expense,
                "profit_before_tax": profit_before_tax,
                "tax_expense": tax_expense,
                "net_income": net_income,
            },
            "cash_flow_statement": {
                "net_income": net_income,
                "depreciation_amortisation": depreciation,
                "change_in_net_working_capital": change_in_nwc,
                "cash_from_operations": net_cash_from_operations,
                "capital_expenditure": capex,
                "cash_from_investing": net_cash_from_investing,
                "debt_issuance": issuance[index],
                "debt_repayment": repayment[index],
                "dividends": dividends,
                "cash_from_financing": net_cash_from_financing,
                "net_change_in_cash": net_change_in_cash,
                "opening_cash": previous_bs["cash"],
                "closing_cash": cash,
            },
            "balance_sheet": {
                **closing_bs,
                "total_assets": total_assets,
                "total_liabilities": total_liabilities,
                "total_equity": total_equity,
                "total_liabilities_and_equity": total_liabilities + total_equity,
            },
            "checks": {
                "balance_sheet_difference": balance_check,
                "cash_roll_forward_difference": cash_roll_forward_check,
                "balance_sheet_balances": abs(balance_check) <= tolerance,
                "cash_roll_forward_balances": abs(cash_roll_forward_check) <= tolerance,
                "funding_shortfall": cash < 0,
            },
        })

        previous_nwc = net_working_capital
        previous_revenue = revenue
        previous_bs = closing_bs

    return {
        "status": "calculated_from_user_inputs",
        "currency": "INR",
        "unit": "INR_CRORE",
        "model_type": "simplified_integrated_three_statement",
        "historical_base_revenue": base_revenue,
        "historical_balance_sheet_check": opening_check,
        "assumptions": assumptions,
        "methodology_notes": [
            "Forecasts use caller-supplied assumptions; no company data is retrieved.",
            "Taxes are floored at zero; tax-loss carryforwards are not modelled.",
            "Interest expense uses average opening and closing total debt.",
            "Other non-current assets, other liabilities, short-term debt, share capital and other equity are held constant.",
            "Cash shortfalls are flagged and are not automatically funded with new debt.",
            "This is a simplified planning model; detailed company-specific schedules are not included.",
        ],
        "projections": projections,
    }
