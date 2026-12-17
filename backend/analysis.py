"""Technical indicators and evidence-gated AI research helpers."""
import math
from typing import List

from market import get_history


def _rsi(closes: List[float], period: int = 14):
    """Wilder RSI. Returns None when the input history is insufficient."""
    if len(closes) < period + 1:
        return None

    changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for index in range(period, len(gains)):
        avg_gain = ((avg_gain * (period - 1)) + gains[index]) / period
        avg_loss = ((avg_loss * (period - 1)) + losses[index]) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    relative_strength = avg_gain / avg_loss
    return 100 - (100 / (1 + relative_strength))


def _sma(closes: List[float], period: int):
    if len(closes) < period:
        return None
    return sum(closes[-period:]) / period


def _ema_series(values: List[float], period: int):
    """EMA seeded with the first period's simple average."""
    if len(values) < period:
        return []
    alpha = 2 / (period + 1)
    current = sum(values[:period]) / period
    result = [None] * (period - 1) + [current]
    for value in values[period:]:
        current = value * alpha + current * (1 - alpha)
        result.append(current)
    return result


def _macd(closes: List[float]):
    fast = _ema_series(closes, 12)
    slow = _ema_series(closes, 26)
    if not fast or not slow:
        return {"line": None, "signal": None, "histogram": None}

    macd_values = []
    for index in range(len(closes)):
        if fast[index] is None or slow[index] is None:
            macd_values.append(None)
        else:
            macd_values.append(fast[index] - slow[index])

    valid_values = [value for value in macd_values if value is not None]
    signal_values = _ema_series(valid_values, 9)
    if not signal_values:
        return {"line": macd_values[-1], "signal": None, "histogram": None}

    line = macd_values[-1]
    signal = signal_values[-1]
    return {
        "line": line,
        "signal": signal,
        "histogram": line - signal if signal is not None else None,
    }


def _bollinger(closes: List[float], period: int = 20, deviations: float = 2.0):
    if len(closes) < period:
        return {"middle": None, "upper": None, "lower": None}
    values = closes[-period:]
    middle = sum(values) / period
    variance = sum((value - middle) ** 2 for value in values) / period
    standard_deviation = math.sqrt(variance)
    return {
        "middle": middle,
        "upper": middle + deviations * standard_deviation,
        "lower": middle - deviations * standard_deviation,
    }


def technical_signal(symbol: str) -> dict:
    """Describe technical trend conditions without inventing a verdict."""
    history = get_history(symbol, period="1y", interval="1d")
    closes = [row["close"] for row in history if row.get("close") is not None]
    volumes = [
        row.get("volume") for row in history
        if row.get("close") is not None and row.get("volume") is not None
    ]

    rsi = _rsi(closes)
    sma20 = _sma(closes, 20)
    sma50 = _sma(closes, 50)
    macd = _macd(closes)
    bollinger = _bollinger(closes, 20)
    volume_average_20 = _sma(volumes, 20) if len(volumes) >= 20 else None
    current_volume = volumes[-1] if volumes else None
    recent_rows = history[-20:]
    recent_lows = [row["low"] for row in recent_rows if row.get("low") is not None]
    recent_highs = [row["high"] for row in recent_rows if row.get("high") is not None]
    recent_20d_low = min(recent_lows) if len(recent_lows) == 20 else None
    recent_20d_high = max(recent_highs) if len(recent_highs) == 20 else None
    volume_vs_average_pct = (
        ((current_volume / volume_average_20) - 1) * 100
        if current_volume is not None and volume_average_20 not in (None, 0)
        else None
    )

    if len(closes) < 50:
        return {
            "status": "insufficient_data",
            "verdict": "INSUFFICIENT DATA",
            "score": None,
            "rsi": rsi,
            "sma20": sma20,
            "sma50": sma50,
            "macd": macd,
            "bollinger_bands": bollinger,
            "volume_average_20": volume_average_20,
            "volume_vs_average_pct": volume_vs_average_pct,
            "recent_20d_low": recent_20d_low,
            "recent_20d_high": recent_20d_high,
            "price": closes[-1] if closes else None,
            "reasons": [
                "At least 50 verified daily closing prices are required.",
                "No bullish or bearish classification has been generated.",
            ],
            "source": history[-1].get("source") if history else None,
        }

    price = closes[-1]
    score = 50
    reasons = []

    if rsi is not None:
        if rsi < 30:
            score += 15
            reasons.append(f"RSI {rsi:.1f}: oversold range.")
        elif rsi > 70:
            score -= 15
            reasons.append(f"RSI {rsi:.1f}: overbought range.")
        else:
            reasons.append(f"RSI {rsi:.1f}: neither oversold nor overbought.")

    if sma20 > sma50:
        score += 20
        reasons.append("20-day SMA is above the 50-day SMA.")
    else:
        score -= 20
        reasons.append("20-day SMA is below the 50-day SMA.")

    if price > sma20:
        score += 10
        reasons.append("Latest close is above the 20-day SMA.")
    else:
        score -= 10
        reasons.append("Latest close is below the 20-day SMA.")

    if macd["line"] is not None and macd["signal"] is not None:
        reasons.append(
            "MACD line is above signal line."
            if macd["line"] > macd["signal"]
            else "MACD line is below signal line."
        )

    score = max(0, min(100, score))
    if score >= 65:
        verdict = "BULLISH TREND"
    elif score <= 35:
        verdict = "BEARISH TREND"
    else:
        verdict = "NEUTRAL"

    return {
        "status": "available",
        "verdict": verdict,
        "score": score,
        "rsi": round(rsi, 2) if rsi is not None else None,
        "sma20": round(sma20, 4),
        "sma50": round(sma50, 4),
        "macd": {
            key: round(value, 6) if value is not None else None
            for key, value in macd.items()
        },
        "bollinger_bands": {
            key: round(value, 4) if value is not None else None
            for key, value in bollinger.items()
        },
        "volume_average_20": round(volume_average_20, 2) if volume_average_20 is not None else None,
        "volume_vs_average_pct": round(volume_vs_average_pct, 2) if volume_vs_average_pct is not None else None,
        "recent_20d_low": round(recent_20d_low, 4) if recent_20d_low is not None else None,
        "recent_20d_high": round(recent_20d_high, 4) if recent_20d_high is not None else None,
        "price": round(price, 4),
        "reasons": reasons,
        "source": history[-1].get("source"),
    }


async def ai_commentary(symbol: str, technical: dict, news_titles: List[str]) -> str:
    """Do not generate an equity research report without cited source documents."""
    return (
        "Evidence-backed AI research is not enabled yet. The current inputs do not "
        "include verified financial statements, official filings, management sources, "
        "or retrievable citations. Technical indicators alone are insufficient for "
        "a company research conclusion."
    )


async def ai_allocation(amount: float, risk: str, horizon: str) -> dict:
    """Keep the legacy endpoint explicit until sourced portfolio logic is implemented."""
    return {
        "status": "not_implemented",
        "amount": amount,
        "risk": risk,
        "horizon": horizon,
        "allocation": [],
        "commentary": (
            "Portfolio construction is disabled until security-level data, suitability "
            "controls, and documented assumptions are implemented."
        ),
    }
