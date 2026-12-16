"""Descriptive technical indicators only; no buy/sell recommendation."""
from math import sqrt
from typing import Any, List

from market import get_history


def _rsi(closes: List[float], period: int = 14) -> float | None:
    if len(closes) < period + 1:
        return None
    changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(change, 0) for change in changes[-period:]]
    losses = [max(-change, 0) for change in changes[-period:]]
    avg_gain, avg_loss = sum(gains) / period, sum(losses) / period
    if avg_gain == 0 and avg_loss == 0:
        return 50.0
    if avg_loss == 0:
        return 100.0
    return 100 - (100 / (1 + avg_gain / avg_loss))


def _sma(values: List[float], period: int) -> float | None:
    return None if len(values) < period else sum(values[-period:]) / period


def _ema_series(values: List[float], period: int) -> List[float]:
    if len(values) < period:
        return []
    alpha = 2 / (period + 1)
    current = sum(values[:period]) / period
    result = [current]
    for value in values[period:]:
        current = alpha * value + (1 - alpha) * current
        result.append(current)
    return result


def _macd(closes: List[float]) -> dict[str, float | None]:
    if len(closes) < 35:
        return {"macd": None, "signal": None, "histogram": None}
    fast, slow = _ema_series(closes, 12), _ema_series(closes, 26)
    offset = len(closes) - len(slow)
    macd_values = [fast[i + (len(fast) - len(slow))] - slow[i] for i in range(len(slow))]
    signal_values = _ema_series(macd_values, 9)
    if not signal_values:
        return {"macd": None, "signal": None, "histogram": None}
    current_macd = macd_values[-1]
    current_signal = signal_values[-1]
    return {
        "macd": round(current_macd, 4),
        "signal": round(current_signal, 4),
        "histogram": round(current_macd - current_signal, 4),
    }


def _bollinger(closes: List[float], period: int = 20) -> dict[str, float | None]:
    if len(closes) < period:
        return {"middle": None, "upper": None, "lower": None}
    window = closes[-period:]
    mean = sum(window) / period
    std = sqrt(sum((x - mean) ** 2 for x in window) / period)
    return {
        "middle": round(mean, 4),
        "upper": round(mean + 2 * std, 4),
        "lower": round(mean - 2 * std, 4),
    }


def calculate_technical_indicators(history: List[dict]) -> dict[str, Any]:
    """Calculate reproducible indicators from actual OHLCV observations supplied."""
    rows = [row for row in history if row.get("close") is not None]
    closes = [float(row["close"]) for row in rows]
    volumes = [float(row["volume"]) for row in rows if row.get("volume") is not None]
    if not closes:
        return {
            "status": "unavailable", "rsi": None, "sma20": None, "sma50": None,
            "macd": {"macd": None, "signal": None, "histogram": None},
            "bollinger": {"middle": None, "upper": None, "lower": None},
            "volume": {"latest": None, "average20": None},
            "support_resistance_60d": {"support_observation": None, "resistance_observation": None},
            "trend_observation": None, "observations": [], "history_points": 0,
        }

    rsi, sma20, sma50 = _rsi(closes), _sma(closes, 20), _sma(closes, 50)
    macd = _macd(closes)
    bollinger = _bollinger(closes)
    volume_avg20 = _sma(volumes, 20)
    latest_volume = volumes[-1] if volumes else None
    recent_closes = closes[-60:]
    support, resistance = min(recent_closes), max(recent_closes)

    observations = []
    if sma20 is not None and sma50 is not None:
        observations.append(
            "20-day average is above 50-day average" if sma20 > sma50
            else "20-day average is below or equal to 50-day average"
        )
    if sma20 is not None:
        observations.append(
            "Latest close is above 20-day average" if closes[-1] > sma20
            else "Latest close is below or equal to 20-day average"
        )

    last_date = rows[-1].get("date")
    return {
        "status": "available",
        "latest_close": round(closes[-1], 4),
        "last_observation_date": last_date,
        "rsi": None if rsi is None else round(rsi, 4),
        "sma20": None if sma20 is None else round(sma20, 4),
        "sma50": None if sma50 is None else round(sma50, 4),
        "macd": macd,
        "bollinger": bollinger,
        "volume": {
            "latest": latest_volume,
            "average20": None if volume_avg20 is None else round(volume_avg20, 2),
        },
        "support_resistance_60d": {
            "support_observation": round(support, 4),
            "resistance_observation": round(resistance, 4),
            "definition": "lowest and highest closing observations in the latest 60 available sessions; not a forecast",
        },
        "trend_observation": "; ".join(observations) if observations else "Insufficient history for trend comparison",
        "observations": observations,
        "history_points": len(closes),
    }


def technical_signal(symbol: str) -> dict:
    """Fetch one year of unofficial history and report descriptive indicators."""
    history = get_history(symbol, period="1y", interval="1d")
    result = calculate_technical_indicators(history)
    return {
        **result,
        "symbol": symbol,
        "source": "Yahoo Finance via yfinance (unofficial third-party interface)",
        "latency_status": "unknown; not exchange-certified real-time",
    }


async def ai_commentary(symbol: str, technical: dict, news_titles: List[str]) -> str:
    """AI commentary is withheld until filing evidence and citations are available."""
    if technical.get("status") != "available":
        return "Research commentary unavailable: no market observations were retrieved."
    return (
        "AI research commentary is not enabled yet. These technical observations are "
        "not a substitute for cited company filings, financial statements or management disclosures."
    )


async def ai_allocation(*args, **kwargs):
    raise NotImplementedError("Personalized investment allocations are not provided by this research tool.")
