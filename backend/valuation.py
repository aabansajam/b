"""Transparent discounted-cash-flow calculations.

All monetary inputs and outputs are in INR crore. Shares outstanding are in crore
shares, so intrinsic value per share is expressed in INR/share. Inputs are supplied
by the caller; this module does not fetch or invent financial data.
"""
import math
from typing import Iterable, Optional


def _finite_number(name: str, value: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a finite number")
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")
    return number


def _dcf_core(
    free_cash_flows: list,
    wacc: float,
    terminal_growth_rate: float,
    cash_and_equivalents: float,
    total_debt: float,
    minority_interest: float,
    shares_outstanding: float,
):
    present_values = [
        cash_flow / ((1 + wacc) ** year)
        for year, cash_flow in enumerate(free_cash_flows, start=1)
    ]
    terminal_fcf = free_cash_flows[-1] * (1 + terminal_growth_rate)
    terminal_value = terminal_fcf / (wacc - terminal_growth_rate)
    terminal_value_pv = terminal_value / ((1 + wacc) ** len(free_cash_flows))
    enterprise_value = sum(present_values) + terminal_value_pv
    equity_value = (
        enterprise_value
        + cash_and_equivalents
        - total_debt
        - minority_interest
    )
    intrinsic_value_per_share = equity_value / shares_outstanding
    return {
        "present_value_forecast_cash_flows": present_values,
        "terminal_fcf": terminal_fcf,
        "terminal_value": terminal_value,
        "present_value_terminal_value": terminal_value_pv,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "intrinsic_value_per_share": intrinsic_value_per_share,
    }


def calculate_dcf(
    free_cash_flows: Iterable[float],
    wacc: float,
    terminal_growth_rate: float,
    cash_and_equivalents: float,
    total_debt: float,
    minority_interest: float,
    shares_outstanding: float,
    market_price: Optional[float] = None,
):
    """Calculate a Gordon-growth DCF with input validation and sensitivity cases."""
    try:
        cash_flows = [_finite_number("free_cash_flows item", item) for item in free_cash_flows]
    except TypeError:
        raise ValueError("free_cash_flows must be a non-empty sequence")

    if not cash_flows:
        raise ValueError("At least one forecast free cash flow is required")

    wacc = _finite_number("wacc", wacc)
    growth = _finite_number("terminal_growth_rate", terminal_growth_rate)
    cash = _finite_number("cash_and_equivalents", cash_and_equivalents)
    debt = _finite_number("total_debt", total_debt)
    minority = _finite_number("minority_interest", minority_interest)
    shares = _finite_number("shares_outstanding", shares_outstanding)

    if not 0 < wacc < 1:
        raise ValueError("wacc must be expressed as a decimal between 0 and 1")
    if not -0.5 < growth < wacc:
        raise ValueError("terminal_growth_rate must be greater than -0.5 and below wacc")
    if cash < 0 or debt < 0 or minority < 0:
        raise ValueError("cash, debt and minority_interest cannot be negative")
    if shares <= 0:
        raise ValueError("shares_outstanding must be greater than zero")

    market = None
    if market_price is not None:
        market = _finite_number("market_price", market_price)
        if market <= 0:
            raise ValueError("market_price must be greater than zero")

    core = _dcf_core(cash_flows, wacc, growth, cash, debt, minority, shares)
    intrinsic = core["intrinsic_value_per_share"]
    margin_of_safety = (
        (intrinsic - market) / intrinsic
        if market is not None and intrinsic > 0
        else None
    )

    sensitivity = []
    wacc_cases = sorted(set(max(0.001, min(0.99, wacc + delta)) for delta in (-0.02, -0.01, 0, 0.01, 0.02)))
    growth_cases = sorted(set(growth + delta for delta in (-0.01, 0, 0.01)))
    for case_wacc in wacc_cases:
        row = {"wacc": case_wacc, "values_per_share": []}
        for case_growth in growth_cases:
            if case_growth >= case_wacc or case_growth <= -0.5:
                row["values_per_share"].append(None)
                continue
            case = _dcf_core(
                cash_flows, case_wacc, case_growth, cash, debt, minority, shares
            )
            row["values_per_share"].append(case["intrinsic_value_per_share"])
        sensitivity.append(row)

    return {
        "status": "calculated_from_user_inputs",
        "currency": "INR",
        "financial_unit": "INR_CRORE",
        "share_unit": "CRORE_SHARES",
        "formula": "PV(explicit FCFF) + PV(terminal value); terminal value = final FCFF × (1 + g) / (WACC - g)",
        "assumptions": {
            "free_cash_flows": cash_flows,
            "wacc": wacc,
            "terminal_growth_rate": growth,
            "cash_and_equivalents": cash,
            "total_debt": debt,
            "minority_interest": minority,
            "shares_outstanding": shares,
            "market_price": market,
        },
        **core,
        "margin_of_safety": margin_of_safety,
        "sensitivity": {
            "wacc_values": wacc_cases,
            "terminal_growth_values": growth_cases,
            "rows": sensitivity,
        },
    }
