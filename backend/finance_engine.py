"""Provider-independent financial calculations with explicit validation.

All monetary inputs must use one consistent currency and scale (for example INR crore).
Missing values remain missing; this module never fabricates reported financial data.
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Mapping, Sequence


class FinancialInputError(ValueError):
    """Invalid or incomplete financial-model input."""


def _n(name: str, value: Any, minimum: float | None = None,
       maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FinancialInputError(f"{name} must be numeric")
    value = float(value)
    if not math.isfinite(value):
        raise FinancialInputError(f"{name} must be finite")
    if minimum is not None and value < minimum:
        raise FinancialInputError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise FinancialInputError(f"{name} must be <= {maximum}")
    return value


def safe_divide(numerator: float | None, denominator: float | None) -> float | None:
    """A mathematically undefined or unavailable ratio is None, never zero."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    if not math.isfinite(float(numerator)) or not math.isfinite(float(denominator)):
        return None
    return float(numerator) / float(denominator)


def calculate_financial_ratios(facts: Mapping[str, float | None]) -> dict[str, float | None]:
    """Calculate ratios from one period, one reporting scope and consistent units."""
    def v(key: str) -> float | None:
        raw = facts.get(key)
        return None if raw is None else _n(key, raw)

    revenue, ebitda, ebit, pat = (v(k) for k in ("revenue", "ebitda", "ebit", "pat"))
    assets, equity, debt, cash = (v(k) for k in ("total_assets", "total_equity", "total_debt", "cash"))
    ca, cl, inventory = (v(k) for k in ("current_assets", "current_liabilities", "inventory"))
    ocf, capex, interest = (v(k) for k in ("operating_cash_flow", "capex", "interest_expense"))
    shares, market_cap = v("shares_outstanding"), v("market_cap")
    fcf = None if ocf is None or capex is None else ocf - capex
    net_debt = None if debt is None or cash is None else debt - cash
    employed = None if assets is None or cl is None else assets - cl
    return {
        "ebitda_margin": safe_divide(ebitda, revenue),
        "ebit_margin": safe_divide(ebit, revenue),
        "pat_margin": safe_divide(pat, revenue),
        "roe": safe_divide(pat, equity),
        "roa": safe_divide(pat, assets),
        "roce": safe_divide(ebit, employed),
        "debt_to_equity": safe_divide(debt, equity),
        "net_debt_to_ebitda": safe_divide(net_debt, ebitda),
        "current_ratio": safe_divide(ca, cl),
        "quick_ratio": safe_divide(None if ca is None or inventory is None else ca - inventory, cl),
        "interest_coverage": safe_divide(ebit, interest),
        "free_cash_flow": fcf,
        "fcf_conversion": safe_divide(fcf, pat),
        "eps": safe_divide(pat, shares),
        "pe": safe_divide(market_cap, pat) if pat is not None and pat > 0 else None,
    }


def _period(value: float | Sequence[float], count: int, name: str) -> list[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        values = [float(value)] * count
    else:
        values = [_n(f"{name}[{i}]", x) for i, x in enumerate(value)]
    if len(values) != count:
        raise FinancialInputError(f"{name} must have exactly {count} annual values")
    return values


def project_three_statement_model(
    *, opening_balance_sheet: Mapping[str, float], revenue_base: float,
    assumptions: Mapping[str, float | Sequence[float]],
) -> dict[str, Any]:
    """Generate linked annual IS/CF/BS forecasts and reject an unbalanced opening BS.

    Opening BS fields: cash, net_working_capital, net_ppe, other_assets, debt,
    other_liabilities, share_capital, retained_earnings.
    Required assumptions: revenue_growth, cogs_margin, opex_margin, tax_rate,
    capex_pct_revenue, depreciation_pct_revenue, nwc_pct_revenue, interest_rate.
    Optional assumptions: debt_draws, debt_repayments, dividends, equity_issuance.
    All monetary figures use the same currency/unit. Percentages are decimals.
    """
    fields = ("cash", "net_working_capital", "net_ppe", "other_assets", "debt",
              "other_liabilities", "share_capital", "retained_earnings")
    missing_opening = [key for key in fields if key not in opening_balance_sheet]
    if missing_opening:
        raise FinancialInputError("Missing opening balance-sheet fields: " + ", ".join(missing_opening))
    opening = {k: _n(f"opening_balance_sheet.{k}", opening_balance_sheet[k]) for k in fields}
    for key in ("cash", "net_ppe", "other_assets", "debt", "other_liabilities", "share_capital"):
        if opening[key] < 0:
            raise FinancialInputError(f"opening_balance_sheet.{key} cannot be negative")
    assets0 = opening["cash"] + opening["net_working_capital"] + opening["net_ppe"] + opening["other_assets"]
    le0 = opening["debt"] + opening["other_liabilities"] + opening["share_capital"] + opening["retained_earnings"]
    if abs(assets0 - le0) > max(0.01, abs(assets0) * 1e-8):
        raise FinancialInputError("Opening balance sheet does not balance")

    revenue = _n("revenue_base", revenue_base, 0)
    required = ("revenue_growth", "cogs_margin", "opex_margin", "tax_rate",
                "capex_pct_revenue", "depreciation_pct_revenue", "nwc_pct_revenue", "interest_rate")
    missing = [k for k in required if k not in assumptions]
    if missing:
        raise FinancialInputError("Missing assumptions: " + ", ".join(missing))
    growth = list(assumptions["revenue_growth"])
    count = len(growth)
    if not 1 <= count <= 10:
        raise FinancialInputError("Forecast must contain 1 to 10 annual periods")
    values = {k: _period(assumptions[k], count, k) for k in required if k != "revenue_growth"}
    values["revenue_growth"] = [_n(f"revenue_growth[{i}]", x, -0.99) for i, x in enumerate(growth)]
    for key in ("cogs_margin", "opex_margin", "tax_rate", "capex_pct_revenue", "depreciation_pct_revenue", "interest_rate"):
        for x in values[key]:
            if x < 0 or (key in ("cogs_margin", "opex_margin", "tax_rate", "interest_rate") and x > 1):
                raise FinancialInputError(f"{key} must be a decimal between 0 and 1")
    for key in ("debt_draws", "debt_repayments", "dividends", "equity_issuance"):
        values[key] = _period(assumptions.get(key, 0.0), count, key)
        if any(x < 0 for x in values[key]):
            raise FinancialInputError(f"{key} cannot be negative")

    cash, nwc, ppe, debt = (opening[k] for k in ("cash", "net_working_capital", "net_ppe", "debt"))
    share_capital, retained = opening["share_capital"], opening["retained_earnings"]
    income, cashflows, balances = [], [], []
    for i in range(count):
        revenue *= 1 + values["revenue_growth"][i]
        cogs, opex = revenue * values["cogs_margin"][i], revenue * values["opex_margin"][i]
        ebitda = revenue - cogs - opex
        capex = revenue * values["capex_pct_revenue"][i]
        depreciation = min(ppe + capex, revenue * values["depreciation_pct_revenue"][i])
        ebit = ebitda - depreciation
        debt_open = debt
        draw, repayment = values["debt_draws"][i], values["debt_repayments"][i]
        if repayment > debt_open + draw:
            raise FinancialInputError(f"debt_repayments[{i}] exceeds available debt")
        debt = debt_open + draw - repayment
        interest = (debt_open + debt) / 2 * values["interest_rate"][i]
        ebt = ebit - interest
        tax = max(ebt, 0) * values["tax_rate"][i]
        pat = ebt - tax
        nwc_new = revenue * values["nwc_pct_revenue"][i]
        delta_nwc = nwc_new - nwc
        cfo = pat + depreciation - delta_nwc
        dividend, issuance = values["dividends"][i], values["equity_issuance"][i]
        share_capital += issuance
        cash_new = cash + cfo - capex + draw - repayment + issuance - dividend
        ppe_new = ppe + capex - depreciation
        retained += pat - dividend
        total_assets = cash_new + nwc_new + ppe_new + opening["other_assets"]
        total_le = debt + opening["other_liabilities"] + share_capital + retained
        difference = total_assets - total_le
        balanced = abs(difference) <= max(0.01, abs(total_assets) * 1e-8)

        income.append({"year": i + 1, "revenue": revenue, "cogs": cogs,
                       "gross_profit": revenue - cogs, "operating_expenses_ex_da": opex,
                       "ebitda": ebitda, "depreciation_amortisation": depreciation,
                       "ebit": ebit, "interest_expense": interest, "ebt": ebt,
                       "tax": tax, "pat": pat, "ebitda_margin": safe_divide(ebitda, revenue),
                       "ebit_margin": safe_divide(ebit, revenue), "pat_margin": safe_divide(pat, revenue)})
        cashflows.append({"year": i + 1, "pat": pat, "depreciation_amortisation": depreciation,
                          "change_in_net_working_capital": delta_nwc, "cash_from_operations": cfo,
                          "capital_expenditure": capex, "cash_from_investing": -capex,
                          "debt_draws": draw, "debt_repayments": -repayment, "equity_issuance": issuance,
                          "dividends": -dividend, "opening_cash": cash, "closing_cash": cash_new,
                          "net_change_in_cash": cash_new - cash, "free_cash_flow": cfo - capex})
        balances.append({"year": i + 1, "cash": cash_new, "net_working_capital": nwc_new,
                         "net_ppe": ppe_new, "other_assets": opening["other_assets"], "total_assets": total_assets,
                         "debt": debt, "other_liabilities": opening["other_liabilities"],
                         "share_capital": share_capital, "retained_earnings": retained,
                         "total_liabilities_and_equity": total_le, "balance_difference": difference,
                         "balances": balanced, "negative_cash_flag": cash_new < 0})
        cash, nwc, ppe = cash_new, nwc_new, ppe_new

    if not all(row["balances"] for row in balances):
        raise ArithmeticError("Projected balance sheet does not balance")
    return {"income_statement": income, "cash_flow_statement": cashflows, "balance_sheet": balances,
            "checks": {"opening_balance_sheet_balances": True, "projected_balance_sheets_balance": True,
                       "negative_cash_years": [r["year"] for r in balances if r["negative_cash_flag"]]},
            "units": "same currency and scale as opening balance sheet and revenue_base"}


def calculate_wacc(*, cost_of_equity: float, cost_of_debt: float, tax_rate: float,
                   market_value_equity: float, market_value_debt: float) -> float:
    ke = _n("cost_of_equity", cost_of_equity, 0, 1)
    kd = _n("cost_of_debt", cost_of_debt, 0, 1)
    tax = _n("tax_rate", tax_rate, 0, 1)
    equity = _n("market_value_equity", market_value_equity, 0)
    debt = _n("market_value_debt", market_value_debt, 0)
    capital = equity + debt
    if capital <= 0:
        raise FinancialInputError("Market value of total capital must be positive")
    return ke * equity / capital + kd * (1 - tax) * debt / capital


def calculate_dcf(*, free_cash_flows: Sequence[float], wacc: float, terminal_growth: float,
                  cash: float, debt: float, shares_outstanding: float,
                  minority_interest: float = 0, current_price: float | None = None) -> dict[str, Any]:
    """Unlevered FCF DCF with Gordon-growth terminal value; consistent currency/unit."""
    flows = [_n(f"free_cash_flows[{i}]", x) for i, x in enumerate(free_cash_flows)]
    if not flows:
        raise FinancialInputError("At least one forecast free cash flow is required")
    rate = _n("wacc", wacc, 0.000001, 1)
    growth = _n("terminal_growth", terminal_growth, -0.99, 1)
    if rate <= growth:
        raise FinancialInputError("WACC must be greater than terminal growth")
    cash_value = _n("cash", cash, 0)
    debt_value = _n("debt", debt, 0)
    minority = _n("minority_interest", minority_interest, 0)
    shares = _n("shares_outstanding", shares_outstanding, 0.0000001)
    discounted = [cf / (1 + rate) ** (i + 1) for i, cf in enumerate(flows)]
    terminal = flows[-1] * (1 + growth) / (rate - growth)
    pv_terminal = terminal / (1 + rate) ** len(flows)
    enterprise = sum(discounted) + pv_terminal
    equity = enterprise + cash_value - debt_value - minority
    per_share = equity / shares
    price = None if current_price is None else _n("current_price", current_price, 0.0000001)
    return {"discounted_cash_flows": discounted, "present_value_forecast_fcf": sum(discounted),
            "terminal_value": terminal, "present_value_terminal_value": pv_terminal,
            "enterprise_value": enterprise, "cash": cash_value, "debt": debt_value,
            "minority_interest": minority, "equity_value": equity, "shares_outstanding": shares,
            "intrinsic_value_per_share": per_share, "current_price": price,
            "margin_of_safety": None if price is None else per_share / price - 1,
            "wacc": rate, "terminal_growth": growth}


def dcf_sensitivity(*, free_cash_flows: Sequence[float], wacc_values: Iterable[float],
                    growth_values: Iterable[float], cash: float, debt: float,
                    shares_outstanding: float, minority_interest: float = 0) -> list[dict[str, float | None]]:
    """Invalid WACC/growth pairs are explicitly returned with a null valuation."""
    rows = []
    for rate in wacc_values:
        for growth in growth_values:
            try:
                value = calculate_dcf(free_cash_flows=free_cash_flows, wacc=rate, terminal_growth=growth,
                                      cash=cash, debt=debt, shares_outstanding=shares_outstanding,
                                      minority_interest=minority_interest)["intrinsic_value_per_share"]
            except (FinancialInputError, ArithmeticError):
                value = None
            rows.append({"wacc": float(rate), "terminal_growth": float(growth), "value_per_share": value})
    return rows


def comparable_multiples(*, market_cap: float | None, enterprise_value: float | None,
                         revenue: float | None, ebitda: float | None,
                         pat: float | None, book_equity: float | None) -> dict[str, float | None]:
    """Compute common multiples; nonpositive or missing denominators stay unavailable."""
    for name, value in (("market_cap", market_cap), ("enterprise_value", enterprise_value),
                        ("revenue", revenue), ("ebitda", ebitda), ("pat", pat), ("book_equity", book_equity)):
        if value is not None:
            _n(name, value)
    return {
        "pe": safe_divide(market_cap, pat) if pat is not None and pat > 0 else None,
        "pb": safe_divide(market_cap, book_equity) if book_equity is not None and book_equity > 0 else None,
        "ev_ebitda": safe_divide(enterprise_value, ebitda) if ebitda is not None and ebitda > 0 else None,
        "ev_sales": safe_divide(enterprise_value, revenue) if revenue is not None and revenue > 0 else None,
    }
