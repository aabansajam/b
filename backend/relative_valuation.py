"""Comparable-company valuation using caller-supplied peer multiples.

Currency/unit convention:
- EPS and book value per share: INR/share
- EBITDA, revenue and net debt: INR crore
- Shares outstanding: crore shares
- Peer multiples: dimensionless multiples
No peer data, financial metrics or share counts are sourced or invented here.
"""
import math
from statistics import median
from typing import Any


def _finite(name: str, value: Any):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a finite number")
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")
    return number


def _peer_median(name: str, values):
    if values is None:
        values = []
    if not isinstance(values, (list, tuple)):
        raise ValueError(f"peer_multiples.{name} must be a list")
    valid = []
    for index, item in enumerate(values):
        multiple = _finite(f"peer_multiples.{name}[{index}]", item)
        if multiple <= 0:
            raise ValueError(f"peer_multiples.{name}[{index}] must be positive")
        valid.append(multiple)
    return median(valid) if valid else None, len(valid)


def calculate_relative_valuation(company_metrics: dict, peer_multiples: dict):
    if not isinstance(company_metrics, dict) or not isinstance(peer_multiples, dict):
        raise ValueError("company_metrics and peer_multiples must be objects")

    shares = _finite(
        "company_metrics.shares_outstanding_crore",
        company_metrics.get("shares_outstanding_crore"),
    )
    if shares <= 0:
        raise ValueError("shares_outstanding_crore must be greater than zero")

    def optional_metric(field):
        value = company_metrics.get(field)
        return None if value is None else _finite(f"company_metrics.{field}", value)

    eps = optional_metric("eps")
    book_value = optional_metric("book_value_per_share")
    ebitda = optional_metric("ebitda_crore")
    revenue = optional_metric("revenue_crore")
    net_debt = optional_metric("net_debt_crore")

    for name, value in (("ebitda_crore", ebitda), ("revenue_crore", revenue)):
        if value is not None and value < 0:
            raise ValueError(f"{name} cannot be negative")

    definitions = {
        "pe": "price_to_earnings",
        "pb": "price_to_book",
        "ev_ebitda": "enterprise_value_to_ebitda",
        "ev_sales": "enterprise_value_to_sales",
    }
    inputs = {
        "pe": eps,
        "pb": book_value,
        "ev_ebitda": ebitda,
        "ev_sales": revenue,
    }
    results = {}

    for key, label in definitions.items():
        peer_multiple, peer_count = _peer_median(key, peer_multiples.get(key))
        metric = inputs[key]
        implied_price = None
        enterprise_value = None
        equity_value = None
        reason = None

        if peer_multiple is None:
            reason = "No peer multiples supplied."
        elif metric is None:
            reason = "Required company metric was not supplied."
        elif key in {"pe", "pb"}:
            if metric <= 0:
                reason = "The per-share metric is not positive; this multiple is not meaningful."
            else:
                implied_price = peer_multiple * metric
        elif net_debt is None:
            reason = "Net debt is required to convert enterprise value into equity value."
        elif metric <= 0:
            reason = "The company metric is not positive; this multiple is not meaningful."
        else:
            enterprise_value = peer_multiple * metric
            equity_value = enterprise_value - net_debt
            implied_price = equity_value / shares

        results[key] = {
            "label": label,
            "peer_median_multiple": peer_multiple,
            "peer_count": peer_count,
            "implied_enterprise_value_crore": enterprise_value,
            "implied_equity_value_crore": equity_value,
            "implied_value_per_share_inr": implied_price,
            "status": "available" if implied_price is not None else "unavailable",
            "reason": reason,
        }

    return {
        "status": "calculated_from_user_inputs",
        "currency": "INR",
        "financial_unit": "INR_CRORE",
        "share_unit": "CRORE_SHARES",
        "company_metrics": company_metrics,
        "peer_data_status": "caller_supplied_peer_multiples",
        "results": results,
        "methodology_notes": [
            "Peer medians are calculated only from supplied positive multiples.",
            "P/E and P/B values are per-share values based on supplied EPS and book value per share.",
            "EV/EBITDA and EV/Sales convert enterprise value to equity value by subtracting supplied net debt.",
            "No peer selection, financial metric, market price or valuation multiple is fetched or assumed.",
        ],
    }
