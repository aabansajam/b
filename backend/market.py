"""yfinance market data helpers with caching."""
import time
import random
from typing import Dict, List, Optional
import yfinance as yf

_CACHE: Dict[str, dict] = {}
_CACHE_TTL = 30  # seconds


def _cache_get(key: str):
    item = _CACHE.get(key)
    if item and time.time() - item["t"] < _CACHE_TTL:
        return item["v"]
    return None


def _cache_set(key: str, v):
    _CACHE[key] = {"t": time.time(), "v": v}


def _fallback_quote(symbol: str) -> dict:
    """Deterministic-ish fallback when yfinance fails."""
    random.seed(hash(symbol) % (2**32))
    base = 500 + random.random() * 3500
    change_pct = (random.random() - 0.5) * 5
    price = base * (1 + change_pct / 100)
    return {
        "symbol": symbol,
        "price": round(price, 2),
        "change": round(price - base, 2),
        "change_pct": round(change_pct, 2),
        "prev_close": round(base, 2),
        "open": round(base * 0.998, 2),
        "high": round(price * 1.01, 2),
        "low": round(price * 0.99, 2),
        "volume": random.randint(100000, 5000000),
        "currency": "INR",
        "source": "fallback",
    }


def get_quote(symbol: str) -> dict:
    cached = _cache_get(f"q:{symbol}")
    if cached:
        return cached
    try:
        t = yf.Ticker(symbol)
        info = t.fast_info
        price = info.get("last_price") or info.get("lastPrice")
        prev = info.get("previous_close") or info.get("previousClose")
        if price and prev:
            change = price - prev
            pct = (change / prev) * 100 if prev else 0
            quote = {
                "symbol": symbol,
                "price": round(float(price), 2),
                "change": round(float(change), 2),
                "change_pct": round(float(pct), 2),
                "prev_close": round(float(prev), 2),
                "open": round(float(info.get("open") or info.get("openPrice") or prev), 2),
                "high": round(float(info.get("day_high") or info.get("dayHigh") or price), 2),
                "low": round(float(info.get("day_low") or info.get("dayLow") or price), 2),
                "volume": int(info.get("last_volume") or info.get("lastVolume") or 0),
                "currency": "INR",
                "source": "yfinance",
            }
            _cache_set(f"q:{symbol}", quote)
            return quote
    except Exception:
        pass
    q = _fallback_quote(symbol)
    _cache_set(f"q:{symbol}", q)
    return q


def get_quotes(symbols: List[str]) -> List[dict]:
    return [get_quote(s) for s in symbols]


def get_history(symbol: str, period: str = "1mo", interval: str = "1d") -> List[dict]:
    key = f"h:{symbol}:{period}:{interval}"
    cached = _cache_get(key)
    if cached:
        return cached
    try:
        t = yf.Ticker(symbol)
        df = t.history(period=period, interval=interval)
        if df is not None and not df.empty:
            data = []
            for idx, row in df.iterrows():
                data.append({
                    "date": idx.isoformat(),
                    "open": round(float(row["Open"]), 2),
                    "high": round(float(row["High"]), 2),
                    "low": round(float(row["Low"]), 2),
                    "close": round(float(row["Close"]), 2),
                    "volume": int(row["Volume"]),
                })
            _cache_set(key, data)
            return data
    except Exception:
        pass
    # Fallback synthetic series
    random.seed(hash(symbol + period) % (2**32))
    base = 1000 + random.random() * 2500
    data = []
    from datetime import datetime, timedelta, timezone
    points = {"1d": 24, "5d": 30, "1mo": 30, "3mo": 60, "1y": 250}.get(period, 30)
    for i in range(points):
        ch = (random.random() - 0.48) * base * 0.02
        base = max(50, base + ch)
        data.append({
            "date": (datetime.now(timezone.utc) - timedelta(days=points - i)).isoformat(),
            "open": round(base * 0.998, 2),
            "high": round(base * 1.01, 2),
            "low": round(base * 0.99, 2),
            "close": round(base, 2),
            "volume": random.randint(100000, 5000000),
        })
    _cache_set(key, data)
    return data
