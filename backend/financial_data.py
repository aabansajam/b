"""Company financial statement retrieval using Yahoo Finance's unofficial interface.

Values are returned in provider-native units and with original period labels. This adapter does
not claim that the figures are audited or exchange-certified; verify against issuer filings.
"""
from datetime import datetime, timezone
import math
import os
from typing import Any

import yfinance as yf

from providers.fmp import FMPProviderError, get_fmp_financials, get_fmp_profile


def _period_label(value: Any) -> str:
    try:
        return value.to_pydatetime().date().isoformat()
    except AttributeError:
        try:
            return value.date().isoformat()
        except AttributeError:
            return str(value)


def _frame_to_payload(frame: Any) -> dict:
    if frame is None or getattr(frame, "empty", True):
        return {"periods": [], "line_items": []}
    periods = [_period_label(col) for col in frame.columns]
    rows = []
    for line_item, series in frame.iterrows():
        values = []
        for period in frame.columns:
            value = series.get(period)
            try:
                number = float(value)
                values.append(number if math.isfinite(number) else None)
            except (TypeError, ValueError):
                values.append(None)
        rows.append({"line_item": str(line_item), "values": values})
    return {"periods": periods, "line_items": rows}


def get_company_financials(symbol: str, frequency: str = "annual") -> dict:
    """Return raw reported provider line-items; missing statements are empty, not zero."""
    if frequency not in ("annual", "quarterly"):
        raise ValueError("frequency must be annual or quarterly")
    if os.getenv("FMP_API_KEY"):
        try:
            return get_fmp_financials(symbol, frequency)
        except FMPProviderError as exc:
            return {
                "symbol": symbol, "frequency": frequency, "status": "unavailable",
                "source": "Financial Modeling Prep stable API",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "currency": None, "unit": None, "reporting_scope": None,
                "statements": {
                    "income_statement": {"periods": [], "line_items": []},
                    "balance_sheet": {"periods": [], "line_items": []},
                    "cash_flow_statement": {"periods": [], "line_items": []},
                },
                "message": str(exc),
                "limitations": ["Provider access failed; no fallback provider was silently substituted."],
            }
    ticker = yf.Ticker(symbol)
    if frequency == "annual":
        statement_names = {
            "income_statement": "income_stmt",
            "balance_sheet": "balance_sheet",
            "cash_flow_statement": "cashflow",
        }
    else:
        statement_names = {
            "income_statement": "quarterly_income_stmt",
            "balance_sheet": "quarterly_balance_sheet",
            "cash_flow_statement": "quarterly_cashflow",
        }

    output = {}
    for name, attribute in statement_names.items():
        try:
            frame = getattr(ticker, attribute)
            output[name] = _frame_to_payload(frame)
        except Exception:
            output[name] = {"periods": [], "line_items": []}

    populated = any(statement["periods"] for statement in output.values())
    return {
        "symbol": symbol,
        "frequency": frequency,
        "status": "available" if populated else "unavailable",
        "source": "Yahoo Finance via yfinance (unofficial third-party interface)",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "currency": None,
        "unit": "provider-native; confirm currency and scale before calculations",
        "reporting_scope": "provider scope not independently confirmed",
        "statements": output,
        "limitations": [
            "Not exchange-certified or guaranteed real-time.",
            "Provider may omit periods or line items and may revise historical records.",
            "Currency, units and consolidated/standalone scope require verification against issuer filings.",
            "Do not use these values in a valuation until units and reporting scope have been confirmed.",
        ],
    }


def get_company_profile(symbol: str) -> dict:
    """Fetch a best-effort company profile; never synthesize missing fields."""
    if os.getenv("FMP_API_KEY"):
        try:
            return get_fmp_profile(symbol)
        except FMPProviderError as exc:
            return {
                "symbol": symbol, "status": "unavailable",
                "source": "Financial Modeling Prep stable API",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "profile": {}, "message": str(exc),
                "limitations": ["Provider access failed; no fallback provider was silently substituted."],
            }
    try:
        info = yf.Ticker(symbol).get_info()
        fields = {
            "longName": "name",
            "longBusinessSummary": "business_description",
            "sector": "sector",
            "industry": "industry",
            "country": "country",
            "website": "website",
            "currency": "currency",
            "exchange": "exchange",
            "quoteType": "security_type",
        }
        profile = {target: info.get(source) for source, target in fields.items() if info.get(source) is not None}
        status = "available" if profile else "unavailable"
        return {
            "symbol": symbol,
            "status": status,
            "source": "Yahoo Finance via yfinance (unofficial third-party interface)",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "profile": profile,
            "limitations": ["Issuer investor-relations disclosures should be used to verify business descriptions and listing details."],
        }
    except Exception as exc:
        return {
            "symbol": symbol,
            "status": "unavailable",
            "source": "Yahoo Finance via yfinance (unofficial third-party interface)",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "profile": {},
            "message": f"Provider unavailable ({type(exc).__name__})",
        }
