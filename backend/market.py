"""Market data access with explicit provenance and no synthetic fallbacks.

Yahoo Finance access through yfinance is unofficial. Its delay characteristics and
exchange-authorised redistribution status are not established here, so this module
never labels quotes as live and exposes delay_status="unknown".
"""
import logging
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional

import yfinance as yf

logger = logging.getLogger(__name__)
_CACHE: Dict[str, dict] = {}
_CACHE_TTL = 30
_UNAVAILABLE_CACHE_TTL = 10
_SOURCE = "Yahoo Finance via yfinance (unofficial)"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _cache_get(key: str):
    item = _CACHE.get(key)
    if item and time.time() - item["t"] < item["ttl"]:
        return item["v"]
    return None


def _cache_set(key: str, value, ttl: int = _CACHE_TTL):
    _CACHE[key] = {"t": time.time(), "ttl": ttl, "v": value}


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


def get_quote(symbol: str) -> dict:
    """Return a provider quote or an explicit unavailable result."""
    cached = _cache_get(f"q:{symbol}")
    if cached is not None:
        return cached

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
        quote = {
            "symbol": symbol,
            "price": round(price, 4),
            "change": change,
            "change_pct": change_pct,
            "prev_close": previous_close,
            "open": _number(info.get("open") or info.get("openPrice")),
            "high": _number(info.get("day_high") or info.get("dayHigh")),
            "low": _number(info.get("day_low") or info.get("dayLow")),
            "volume": int(info.get("last_volume") or info.get("lastVolume") or 0),
            "currency": "INR",
            "source": _SOURCE,
            "available": True,
            "market_timestamp": None,
            "retrieved_at": _now_iso(),
            "delay_status": "unknown",
            "error": None,
        }
        _cache_set(f"q:{symbol}", quote)
        return quote
    except Exception as exc:
        logger.warning("Quote unavailable for %s: %s", symbol, type(exc).__name__)
        quote = _unavailable_quote(
            symbol,
            "No verified quote was returned by the configured provider.",
        )
        _cache_set(f"q:{symbol}", quote, ttl=_UNAVAILABLE_CACHE_TTL)
        return quote


def get_quotes(symbols: List[str]) -> List[dict]:
    return [get_quote(symbol) for symbol in symbols]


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

    try:
        frame = yf.Ticker(symbol).history(period=period, interval=interval)
        if frame is None or frame.empty:
            _cache_set(key, [], ttl=_UNAVAILABLE_CACHE_TTL)
            return []

        rows = []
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
            rows.append({
                "date": index.isoformat(),
                **{key: round(value, 4) for key, value in values.items()},
                "volume": volume_value,
                "source": _SOURCE,
            })

        _cache_set(key, rows, ttl=_CACHE_TTL if rows else _UNAVAILABLE_CACHE_TTL)
        return rows
    except Exception as exc:
        logger.warning(
            "Historical data unavailable for %s (%s): %s",
            symbol,
            period,
            type(exc).__name__,
        )
        _cache_set(key, [], ttl=_UNAVAILABLE_CACHE_TTL)
        return []
