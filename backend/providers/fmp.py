"""Optional Financial Modeling Prep (FMP) stable-API adapter.

FMP API credentials must remain server-side in FMP_API_KEY. The adapter checks that
symbol resolution returns an NSE/BSE listing before requesting financial statements.
No provider result is silently converted or merged with another provider.
"""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://financialmodelingprep.com/stable/"
DOC_URL = "https://site.financialmodelingprep.com/developer/docs/stable/income-statement"


class FMPProviderError(RuntimeError):
    pass


def _request(endpoint: str, params: dict[str, Any]) -> Any:
    api_key = os.getenv("FMP_API_KEY")
    if not api_key:
        raise FMPProviderError("FMP_API_KEY is not configured")
    query = urlencode({**params, "apikey": api_key})
    request = Request(
        BASE_URL + endpoint + "?" + query,
        headers={"User-Agent": "Terminal99-Research/0.1", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise FMPProviderError(f"FMP returned HTTP {exc.code}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise FMPProviderError(f"FMP request failed ({type(exc).__name__})") from exc
    if isinstance(payload, dict) and any(key in payload for key in ("Error Message", "error", "Error")):
        message = payload.get("Error Message") or payload.get("error") or payload.get("Error")
        raise FMPProviderError("FMP API error: " + str(message)[:250])
    return payload


def _exchange_name(item: dict[str, Any]) -> str:
    return str(item.get("exchangeShortName") or item.get("exchange") or "").upper().strip()



def search_indian_symbols(query: str, limit: int = 15) -> list[dict[str, Any]]:
    """Search FMP's symbol catalogue and retain NSE/BSE listings only."""
    payload = _request("search-symbol", {"query": query, "limit": min(max(limit * 5, 10), 100)})
    if not isinstance(payload, list):
        raise FMPProviderError("FMP symbol search returned an unexpected response")
    results = []
    seen = set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        exchange = _exchange_name(item)
        if exchange not in {"NSE", "BSE"}:
            continue
        raw_symbol = str(item.get("symbol") or "").upper()
        if not raw_symbol:
            continue
        suffix = ".NS" if exchange == "NSE" else ".BO"
        app_symbol = raw_symbol if raw_symbol.endswith((".NS", ".BO")) else raw_symbol + suffix
        key = (app_symbol, exchange)
        if key in seen:
            continue
        seen.add(key)
        results.append({
            "symbol": app_symbol,
            "provider_symbol": raw_symbol,
            "name": item.get("name") or item.get("companyName") or raw_symbol,
            "exchange": exchange,
            "currency": item.get("currency"),
            "sector_id": None,
        })
        if len(results) >= limit:
            break
    return results

def resolve_indian_symbol(yahoo_symbol: str) -> dict[str, Any]:
    cleaned = yahoo_symbol.upper().removesuffix(".NS").removesuffix(".BO")
    payload = _request("search-symbol", {"query": cleaned, "limit": 50})
    if not isinstance(payload, list):
        raise FMPProviderError("FMP symbol search returned an unexpected response")
    preferred = "NSE" if yahoo_symbol.upper().endswith(".NS") else (
        "BSE" if yahoo_symbol.upper().endswith(".BO") else None
    )
    candidates = [
        item for item in payload
        if isinstance(item, dict) and _exchange_name(item) in ({"NSE"} if preferred == "NSE" else {"BSE"} if preferred == "BSE" else {"NSE", "BSE"})
    ]
    exact = [
        item for item in candidates
        if str(item.get("symbol", "")).upper().removesuffix(".NS").removesuffix(".BO") == cleaned
    ]
    selected = (exact or candidates)
    if not selected:
        raise FMPProviderError("FMP did not return an NSE or BSE listing for this symbol")
    return selected[0]


def _statement_table(records: Any) -> dict[str, Any]:
    if not isinstance(records, list) or not records:
        return {"periods": [], "line_items": [], "period_metadata": []}
    metadata_keys = {
        "date", "symbol", "reportedCurrency", "currency", "cik", "filingDate",
        "acceptedDate", "fiscalYear", "period", "calendarYear", "link",
        "finalLink", "reported_date",
    }
    periods = [str(row.get("date") or row.get("fiscalYear") or "Period unavailable") for row in records]
    metadata = [{
        "date": row.get("date"),
        "fiscal_year": row.get("fiscalYear") or row.get("calendarYear"),
        "period": row.get("period"),
        "filing_date": row.get("filingDate"),
        "accepted_at": row.get("acceptedDate"),
        "reported_currency": row.get("reportedCurrency") or row.get("currency"),
        "filing_url": row.get("finalLink") or row.get("link"),
    } for row in records]
    keys: list[str] = []
    for row in records:
        for key, value in row.items():
            if key not in metadata_keys and isinstance(value, (int, float)) and not isinstance(value, bool):
                if key not in keys:
                    keys.append(key)
    line_items = [{
        "line_item": key,
        "values": [row.get(key) if isinstance(row.get(key), (int, float)) and not isinstance(row.get(key), bool) else None for row in records],
    } for key in keys]
    return {"periods": periods, "line_items": line_items, "period_metadata": metadata}


def get_fmp_financials(yahoo_symbol: str, frequency: str) -> dict[str, Any]:
    listing = resolve_indian_symbol(yahoo_symbol)
    fmp_symbol = str(listing["symbol"])
    period = "annual" if frequency == "annual" else "quarter"
    endpoints = {
        "income_statement": "income-statement",
        "balance_sheet": "balance-sheet-statement",
        "cash_flow_statement": "cash-flow-statement",
    }
    statements: dict[str, Any] = {}
    for name, endpoint in endpoints.items():
        try:
            records = _request(endpoint, {"symbol": fmp_symbol, "period": period, "limit": 5})
            statements[name] = _statement_table(records)
        except FMPProviderError as exc:
            statements[name] = {"periods": [], "line_items": [], "period_metadata": [], "error": str(exc)}
    populated = [table for table in statements.values() if table["periods"]]
    currencies = {
        metadata.get("reported_currency")
        for table in populated for metadata in table.get("period_metadata", [])
        if metadata.get("reported_currency")
    }
    currency = next(iter(currencies)) if len(currencies) == 1 else None
    status = "available" if len(populated) == 3 else ("partial" if populated else "unavailable")
    return {
        "symbol": yahoo_symbol,
        "provider_symbol": fmp_symbol,
        "exchange": listing.get("exchange") or listing.get("exchangeShortName"),
        "frequency": frequency,
        "status": status,
        "source": "Financial Modeling Prep stable API",
        "source_documentation": DOC_URL,
        "retrieved_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "currency": currency,
        "unit": "Provider-reported currency units; no conversion or scale adjustment performed.",
        "reporting_scope": "Provider reporting scope not independently confirmed; verify against issuer filing.",
        "statements": statements,
        "limitations": [
            "FMP account entitlements determine Indian-market access; verify that the account plan supports the requested NSE/BSE listing.",
            "Currency is taken from the provider's reportedCurrency field where available.",
            "Provider values are not silently scaled, converted or combined with another source.",
            "Confirm period, filing link and consolidated/standalone scope against the original issuer disclosure before modelling.",
        ],
    }


def get_fmp_profile(yahoo_symbol: str) -> dict[str, Any]:
    listing = resolve_indian_symbol(yahoo_symbol)
    fmp_symbol = str(listing["symbol"])
    payload = _request("profile", {"symbol": fmp_symbol})
    if not isinstance(payload, list) or not payload or not isinstance(payload[0], dict):
        raise FMPProviderError("FMP profile response was empty or unexpected")
    item = payload[0]
    mapping = {
        "companyName": "name",
        "description": "business_description",
        "sector": "sector",
        "industry": "industry",
        "country": "country",
        "website": "website",
        "currency": "currency",
        "exchangeShortName": "exchange",
        "exchange": "exchange_full_name",
        "ipoDate": "ipo_date",
    }
    profile = {target: item.get(source) for source, target in mapping.items() if item.get(source) is not None}
    return {
        "symbol": yahoo_symbol,
        "provider_symbol": fmp_symbol,
        "status": "available" if profile else "unavailable",
        "source": "Financial Modeling Prep stable API",
        "source_documentation": "https://site.financialmodelingprep.com/developer/docs/stable/profile",
        "retrieved_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "profile": profile,
        "limitations": ["Verify corporate description and exchange details against company and exchange disclosures."],
    }
