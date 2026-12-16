"""Technical indicators and evidence-gated AI research helpers."""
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


def technical_signal(symbol: str) -> dict:
    """Describe technical trend conditions without inventing a verdict."""
    history = get_history(symbol, period="1y", interval="1d")
    closes = [row["close"] for row in history if row.get("close") is not None]

    if len(closes) < 50:
        return {
            "status": "insufficient_data",
            "verdict": "INSUFFICIENT DATA",
            "score": None,
            "rsi": _rsi(closes),
            "sma20": _sma(closes, 20),
            "sma50": _sma(closes, 50),
            "price": closes[-1] if closes else None,
            "reasons": [
                "At least 50 verified daily closing prices are required.",
                "No bullish or bearish classification has been generated.",
            ],
            "source": history[-1].get("source") if history else None,
        }

    rsi = _rsi(closes)
    sma20 = _sma(closes, 20)
    sma50 = _sma(closes, 50)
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
