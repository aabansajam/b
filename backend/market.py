"""Market data access with provenance and no synthetic fallbacks.

When FMP_API_KEY is configured, the adapter first tries FMP Stable API quotes and
end-of-day history. yfinance remains an unofficial fallback. Neither provider is
labelled live by this application; delay status remains unknown unless independently
verified for the user's plan and market.
"""
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

import httpx
import yfinance as yf

logger = logging.getLogger(__name__)
_CACHE: Dict[str, dict] = {}
_CACHE_TTL = 30
_UNAVAILABLE_CACHE_TTL = 10
_YF_SOURCE = "Yahoo Finance via yfinance (unofficial)"
_FMP_SOURCE = "Financial Modeling Prep Stable API"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _cache_get(key: str):
    item = _CACHE.get(key)
    if item and time.time() - item["t"] < item["ttl"]:
        return item["v"]
    return None


def _cache_set(key: str, value, ttl: int = _CACHE_TTL):
    _CACHE[key] = {"t": time.time(), "ttl": ttl, "v": value}


def _number(value) -> Optional[float]:
    try:
        if value is None:
            return None
        result = float(value)
        if result != result or result in (float("inf"), float("-inf")):
            return None
        return result
    except (TypeError, ValueError, OverflowError):
        return None


def _unavailable_quote(symbol: str, reason: str) -> dict:
    return {
        "symbol": symbol,
        "price": None,
        "change": None,
        "change_pct": None,
        "prev_close": None,
        "open": None,
        "high": None,
        "low": None,
        "volume": None,
        "currency": "INR",
        "source": None,
        "available": False,
        "market_timestamp": None,
        "retrieved_at": _now_iso(),
        "delay_status": "unknown",
        "error": reason,
    }


def _fmp_get(endpoint: str, params: dict):
    """Fetch an FMP Stable response using server-side credentials."""
    api_key = os.getenv("FMP_API_KEY")
    if not api_key:
        return None
    base_url = os.getenv(
        "FMP_BASE_URL",
        "https://financialmodelingprep.com/stable",
    ).rstrip("/")
    response = httpx.get(
        f"{base_url}/{endpoint}",
        params=params,
        headers={"apikey": api_key},
        timeout=15.0,
    )
    if response.status_code == 401:
        raise RuntimeError("FMP rejected the configured API key")
    if response.status_code == 403:
        raise RuntimeError("FMP subscription does not include this endpoint")
    if response.status_code == 429:
        raise RuntimeError("FMP rate limit reached")
    if response.status_code >= 400:
        raise RuntimeError(f"FMP returned HTTP {response.status_code}")
    return response.json()


def _market_timestamp(value) -> Optional[str]:
    if value is None:
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(float(value), tz=timezone.utc).isoformat()
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def _fmp_quote(symbol: str, record: dict) -> Optional[dict]:
    returned_symbol = str(record.get("symbol", "")).strip().upper()
    if returned_symbol != symbol.upper():
        logger.warning("FMP quote symbol mismatch: requested %s, received %s", symbol, returned_symbol)
        return None

    price = _number(record.get("price"))
    if price is None or price <= 0:
        return None

    previous_close = _number(record.get("previousClose"))
    change = _number(record.get("change"))
    if change is None and previous_close is not None:
        change = price - previous_close
    change_pct = _number(record.get("changePercentage"))
    if change_pct is None and change is not None and previous_close not in (None, 0):
        change_pct = (change / previous_close) * 100

    volume = _number(record.get("volume"))
    return {
        "symbol": symbol,
        "price": round(price, 4),
        "change": round(change, 4) if change is not None else None,
        "change_pct": round(change_pct, 4) if change_pct is not None else None,
        "prev_close": previous_close,
        "open": _number(record.get("open")),
        "high": _number(record.get("dayHigh") or record.get("high")),
        "low": _number(record.get("dayLow") or record.get("low")),
        "volume": int(volume) if volume is not None else None,
        "currency": record.get("currency") or "INR",
        "source": _FMP_SOURCE,
        "available": True,
        "market_timestamp": _market_timestamp(record.get("timestamp") or record.get("lastTradeTime")),
        "retrieved_at": _now_iso(),
        "delay_status": "unknown",
        "error": None,
    }


def _yfinance_quote(symbol: str) -> dict:
    try:
        info = yf.Ticker(symbol).fast_info
        price = _number(info.get("last_price") or info.get("lastPrice"))
        previous_close = _number(
            info.get("previous_close") or info.get("previousClose")
        )
        if price is None or price <= 0:
            raise ValueError("Provider returned no usable last price")

        change = (
            round(price - previous_close, 4)
            if previous_close is not None
            else None
        )
        change_pct = (
            round((change / previous_close) * 100, 4)
            if change is not None and previous_close not in (None, 0)
            else None
        )
        return {
            "symbol": symbol,
            "price": round(price, 4),
            "change": change,
            "change_pct": round(change_pct, 4) if change_pct is not None else None,
            "prev_close": previous_close,
            "open": _number(info.get("open") or info.get("openPrice")),
            "high": _number(info.get("day_high") or info.get("dayHigh")),
            "low": _number(info.get("day_low") or info.get("dayLow")),
            "volume": (
            int(_number(info.get("last_volume") or info.get("lastVolume")))
            if _number(info.get("last_volume") or info.get("lastVolume")) is not None
            else None
        ),
            "currency": "INR",
            "source": _YF_SOURCE,
            "available": True,
            "market_timestamp": None,
            "retrieved_at": _now_iso(),
            "delay_status": "unknown",
            "error": None,
        }
    except Exception as exc:
        logger.warning("Quote unavailable for %s: %s", symbol, type(exc).__name__)
        return _unavailable_quote(
            symbol,
            "No verified quote was returned by the configured providers.",
        )


def get_quote(symbol: str) -> dict:
    """Return an FMP quote, then unofficial yfinance quote, or an unavailable result."""
    cached = _cache_get(f"q:{symbol}")
    if cached is not None:
        return cached

    if os.getenv("FMP_API_KEY"):
        try:
            payload = _fmp_get("quote", {"symbol": symbol})
            if isinstance(payload, list):
                for record in payload:
                    if isinstance(record, dict):
                        quote = _fmp_quote(symbol, record)
                        if quote:
                            _cache_set(f"q:{symbol}", quote)
                            return quote
        except Exception as exc:
            logger.warning("FMP quote unavailable for %s: %s", symbol, type(exc).__name__)

    quote = _yfinance_quote(symbol)
    _cache_set(
        f"q:{symbol}",
        quote,
        ttl=_CACHE_TTL if quote["available"] else _UNAVAILABLE_CACHE_TTL,
    )
    return quote


def get_quotes(symbols: List[str]) -> List[dict]:
    """Batch quotes through FMP when configured; fallback per-symbol to yfinance."""
    if not symbols:
        return []
    results = {}
    if os.getenv("FMP_API_KEY"):
        try:
            payload = _fmp_get("batch-quote", {"symbols": ",".join(symbols)})
            if isinstance(payload, list):
                requested = {symbol.upper() for symbol in symbols}
                for record in payload:
                    if not isinstance(record, dict):
                        continue
                    ticker = str(record.get("symbol", "")).strip().upper()
                    if ticker not in requested:
                        continue
                    quote = _fmp_quote(ticker, record)
                    if quote:
                        results[ticker] = quote
                        _cache_set(f"q:{ticker}", quote)
        except Exception as exc:
            logger.warning("FMP batch quotes unavailable: %s", type(exc).__name__)

    for symbol in symbols:
        ticker = symbol.upper()
        if ticker not in results:
            # A missing record in the batch response is treated as no FMP quote.
            # Avoid retrying the same unavailable endpoint once per symbol.
            quote = _yfinance_quote(symbol)
            results[ticker] = quote
            _cache_set(
                f"q:{ticker}",
                quote,
                ttl=_CACHE_TTL if quote["available"] else _UNAVAILABLE_CACHE_TTL,
            )
    return [results[symbol.upper()] for symbol in symbols]


def _period_days(period: str) -> int:
    values = {
        "1d": 2,
        "5d": 7,
        "1mo": 31,
        "3mo": 93,
        "6mo": 183,
        "1y": 366,
        "2y": 730,
        "5y": 1825,
        "10y": 3650,
    }
    return values.get(period, 93)


def _fmp_history(symbol: str, period: str) -> List[dict]:
    to_date = datetime.now(timezone.utc).date()
    from_date = to_date - timedelta(days=_period_days(period))
    payload = _fmp_get(
        "historical-price-eod/full",
        {"symbol": symbol, "from": from_date.isoformat(), "to": to_date.isoformat()},
    )
    if isinstance(payload, dict):
        returned_symbol = payload.get("symbol")
        if returned_symbol and str(returned_symbol).strip().upper() != symbol.upper():
            logger.warning("FMP history symbol mismatch for %s", symbol)
            return []
        payload = payload.get("historical")
    if not isinstance(payload, list):
        return []

    rows = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        values = {
            "open": _number(row.get("open")),
            "high": _number(row.get("high")),
            "low": _number(row.get("low")),
            "close": _number(row.get("close")),
        }
        if any(value is None for value in values.values()):
            continue
        volume = _number(row.get("volume"))
        rows.append({
            "date": str(row.get("date") or ""),
            **{key: round(value, 4) for key, value in values.items()},
            "volume": int(volume) if volume is not None else None,
            "source": _FMP_SOURCE,
        })
    rows.sort(key=lambda row: row["date"])
    return rows


def get_history(
    symbol: str,
    period: str = "1mo",
    interval: str = "1d",
) -> List[dict]:
    """Return provider-sourced OHLCV rows, or [] when none are available."""
    key = f"h:{symbol}:{period}:{interval}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    if os.getenv("FMP_API_KEY") and interval == "1d":
        try:
            rows = _fmp_history(symbol, period)
            if rows:
                _cache_set(key, rows)
                return rows
        except Exception as exc:
            logger.warning("FMP history unavailable for %s: %s", symbol, type(exc).__name__)

    try:
        frame = yf.Ticker(symbol).history(period=period, interval=interval)
        if frame is not None and not frame.empty:
            data = []
            for index, row in frame.iterrows():
                values = {
                    "open": _number(row.get("Open")),
                    "high": _number(row.get("High")),
                    "low": _number(row.get("Low")),
                    "close": _number(row.get("Close")),
                }
                if any(value is None for value in values.values()):
                    continue
                volume = row.get("Volume")
                try:
                    volume_value = int(volume) if volume is not None else None
                except (TypeError, ValueError, OverflowError):
                    volume_value = None
                data.append({
                    "date": index.isoformat(),
                    **{key: round(value, 4) for key, value in values.items()},
                    "volume": volume_value,
                    "source": _YF_SOURCE,
                })
            _cache_set(key, data, ttl=_CACHE_TTL if data else _UNAVAILABLE_CACHE_TTL)
            return data
    except Exception as exc:
        logger.warning(
            "Historical data unavailable for %s (%s): %s",
            symbol,
            period,
            type(exc).__name__,
        )

    _cache_set(key, [], ttl=_UNAVAILABLE_CACHE_TTL)
    return []
