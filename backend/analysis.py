"""Descriptive technical indicators only; no buy/sell recommendation."""
from typing import List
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


def _sma(closes: List[float], period: int) -> float | None:
    if len(closes) < period:
        return None
    return sum(closes[-period:]) / period


def technical_signal(symbol: str) -> dict:
    history = get_history(symbol, period="1y", interval="1d")
    closes = [float(row["close"]) for row in history if row.get("close") is not None]
    if not closes:
        return {
            "status": "unavailable", "symbol": symbol, "rsi": None, "sma20": None,
            "sma50": None, "trend_observation": None, "observations": [],
            "source": "Yahoo Finance via yfinance (unofficial third-party interface)",
        }
    rsi, sma20, sma50 = _rsi(closes), _sma(closes, 20), _sma(closes, 50)
    observations = []
    if sma20 is not None and sma50 is not None:
        observations.append("20-day average is above 50-day average" if sma20 > sma50
                            else "20-day average is below or equal to 50-day average")
    if sma20 is not None:
        observations.append("Latest close is above 20-day average" if closes[-1] > sma20
                            else "Latest close is below or equal to 20-day average")
    return {
        "status": "available", "symbol": symbol,
        "rsi": None if rsi is None else round(rsi, 2),
        "sma20": None if sma20 is None else round(sma20, 2),
        "sma50": None if sma50 is None else round(sma50, 2),
        "latest_close": round(closes[-1], 2),
        "trend_observation": "; ".join(observations) if observations else "Insufficient history for trend comparison",
        "observations": observations,
        "source": "Yahoo Finance via yfinance (unofficial third-party interface)",
        "history_points": len(closes),
    }


async def ai_commentary(symbol: str, technical: dict, news_titles: List[str]) -> str:
    """AI commentary is withheld until source documents and citations are available."""
    if technical.get("status") != "available":
        return "Research commentary unavailable: no verified market observations were retrieved."
    return (
        "AI research commentary is not enabled yet. The current technical observations are "
        "not a substitute for cited company filings, financial statements or management disclosures."
    )


async def ai_allocation(*args, **kwargs):
    raise NotImplementedError("Personalized investment allocations are not provided by this research tool.")
