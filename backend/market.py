"""Market data adapter.

Yahoo Finance through yfinance is an unofficial third-party source. It may be delayed,
incomplete, or unavailable. Never label these observations as exchange real-time data.
"""
from datetime import datetime, timezone
import math
import time
from typing import Dict, List
import yfinance as yf

_CACHE: Dict[str, dict] = {}
_CACHE_TTL = 30


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _cache_get(key: str):
    item = _CACHE.get(key)
    if item and time.time() - item["t"] < _CACHE_TTL:
        return item["v"]
    return None


def _cache_set(key: str, value):
    _CACHE[key] = {"t": time.time(), "v": value}


def _unavailable_quote(symbol: str, reason: str = "Provider returned no usable quote") -> dict:
    return {
        "symbol": symbol, "price": None, "change": None, "change_pct": None,
        "prev_close": None, "open": None, "high": None, "low": None, "volume": None,
        "currency": None, "source": "Yahoo Finance via yfinance (unofficial)",
        "status": "unavailable", "latency_status": "unknown; not exchange-certified real-time",
        "fetched_at": _now(), "message": reason,
    }


def get_quote(symbol: str) -> dict:
    cached = _cache_get(f"q:{symbol}")
    if cached is not None:
        return cached
    try:
        info = yf.Ticker(symbol).fast_info
        price = info.get("last_price") or info.get("lastPrice")
        prev = info.get("previous_close") or info.get("previousClose")
        if price is None or prev is None or float(prev) == 0:
            quote = _unavailable_quote(symbol)
        else:
            price, prev = float(price), float(prev)
            if not math.isfinite(price) or not math.isfinite(prev) or price <= 0 or prev <= 0:
                quote = _unavailable_quote(symbol, "Provider returned invalid price fields")
            else:
                def opt_num(*keys):
                    for key in keys:
                        value = info.get(key)
                        if value is not None:
                            try:
                                value = float(value)
                                return round(value, 2) if math.isfinite(value) else None
                            except (TypeError, ValueError):
                                continue
                    return None

                quote = {
                    "symbol": symbol, "price": round(price, 2),
                    "change": round(price - prev, 2),
                    "change_pct": round((price - prev) / prev * 100, 2),
                    "prev_close": round(prev, 2),
                    "open": opt_num("open", "openPrice"),
                    "high": opt_num("day_high", "dayHigh"),
                    "low": opt_num("day_low", "dayLow"),
                    "volume": opt_num("last_volume", "lastVolume"),
                    "currency": info.get("currency") or None,
                    "source": "Yahoo Finance via yfinance (unofficial)",
                    "status": "available",
                    "latency_status": "unknown; not exchange-certified real-time",
                    "fetched_at": _now(),
                    "message": None,
                }
    except Exception as exc:
        quote = _unavailable_quote(symbol, f"Market data provider unavailable ({type(exc).__name__})")
    _cache_set(f"q:{symbol}", quote)
    return quote


def get_quotes(symbols: List[str]) -> List[dict]:
    return [get_quote(symbol) for symbol in symbols]


def get_history(symbol: str, period: str = "1mo", interval: str = "1d") -> List[dict]:
    key = f"h:{symbol}:{period}:{interval}"
    cached = _cache_get(key)
    if cached is not None:
        return cached
    try:
        frame = yf.Ticker(symbol).history(period=period, interval=interval)
        if frame is None or frame.empty:
            result = []
        else:
            result = []
            for index, row in frame.iterrows():
                values = [row.get(k) for k in ("Open", "High", "Low", "Close")]
                if any(value is None or not math.isfinite(float(value)) for value in values):
                    continue
                result.append({
                    "date": index.isoformat(),
                    "open": round(float(row["Open"]), 2),
                    "high": round(float(row["High"]), 2),
                    "low": round(float(row["Low"]), 2),
                    "close": round(float(row["Close"]), 2),
                    "volume": int(row.get("Volume", 0) or 0),
                    "source": "Yahoo Finance via yfinance (unofficial)",
                })
    except Exception:
        result = []
    _cache_set(key, result)
    return result
