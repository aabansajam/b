"""Technical + AI analysis for buy/sell signals."""
import os
import asyncio
from typing import Dict, List
from market import get_history, get_quote
from data import STOCK_MAP


def _rsi(closes: List[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _sma(closes: List[float], period: int) -> float:
    if len(closes) < period:
        return closes[-1] if closes else 0
    return sum(closes[-period:]) / period


def technical_signal(symbol: str) -> dict:
    """Rule-based signal using RSI, SMA20, SMA50, and PE heuristic."""
    history = get_history(symbol, period="3mo", interval="1d")
    closes = [h["close"] for h in history]
    if not closes:
        return {"verdict": "HOLD", "score": 50, "rsi": 50, "sma20": 0, "sma50": 0, "reasons": ["No data"]}
    rsi = _rsi(closes)
    sma20 = _sma(closes, 20)
    sma50 = _sma(closes, 50)
    price = closes[-1]
    meta = STOCK_MAP.get(symbol, {})
    pe = meta.get("pe", 25)

    score = 50
    reasons = []
    if rsi < 30:
        score += 20; reasons.append(f"RSI {rsi:.1f} — oversold, potential bounce")
    elif rsi < 45:
        score += 8; reasons.append(f"RSI {rsi:.1f} — undervalued momentum")
    elif rsi > 70:
        score -= 20; reasons.append(f"RSI {rsi:.1f} — overbought, caution")
    elif rsi > 55:
        score -= 5; reasons.append(f"RSI {rsi:.1f} — strong but extended")

    if sma20 > sma50:
        score += 10; reasons.append("SMA20 > SMA50 — bullish crossover")
    else:
        score -= 8; reasons.append("SMA20 < SMA50 — bearish crossover")

    if price > sma20:
        score += 5; reasons.append("Price above 20-day MA — short-term strength")
    else:
        score -= 5; reasons.append("Price below 20-day MA — short-term weakness")

    if pe < 15:
        score += 10; reasons.append(f"P/E {pe} — valuation attractive")
    elif pe > 40:
        score -= 8; reasons.append(f"P/E {pe} — premium valuation")

    score = max(0, min(100, score))
    if score >= 70:
        verdict = "STRONG BUY"
    elif score >= 58:
        verdict = "BUY"
    elif score >= 45:
        verdict = "HOLD"
    elif score >= 32:
        verdict = "REDUCE"
    else:
        verdict = "SELL"

    return {
        "verdict": verdict,
        "score": int(score),
        "rsi": round(rsi, 1),
        "sma20": round(sma20, 2),
        "sma50": round(sma50, 2),
        "pe": pe,
        "price": round(price, 2),
        "reasons": reasons,
    }


async def ai_commentary(symbol: str, technical: dict, news_titles: List[str]) -> str:
    """Use Emergent LLM to generate a concise analyst note."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return "AI analysis unavailable — key not configured."
    meta = STOCK_MAP.get(symbol, {})
    name = meta.get("name", symbol)
    headlines = "\n".join(f"- {t}" for t in news_titles[:5]) or "- (no recent headlines)"
    prompt = f"""You are a sharp Indian equities analyst. Give a 3-sentence punchy buy/sell rationale for {name} ({symbol}).
Technical: verdict={technical['verdict']}, score={technical['score']}/100, RSI={technical['rsi']}, P/E={technical.get('pe')}.
Recent headlines:
{headlines}

Write like a Bloomberg terminal note — no fluff, no disclaimers, no "as an AI", under 80 words."""

    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        chat = LlmChat(
            api_key=api_key,
            session_id=f"stock-{symbol}",
            system_message="You are a concise, sharp Indian equities analyst.",
        ).with_model("anthropic", "claude-sonnet-4-6")
        response = await chat.send_message(UserMessage(text=prompt))
        return str(response).strip()
    except Exception as e:
        return f"AI commentary unavailable ({type(e).__name__})."


async def ai_allocation(amount: float, risk: str, horizon: str) -> dict:
    """Generate AI-driven portfolio allocation."""
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    # Rule-based baseline
    risk_map = {
        "low": {"large_cap": 0.55, "mid_cap": 0.15, "small_cap": 0.05, "debt": 0.20, "gold": 0.05},
        "medium": {"large_cap": 0.45, "mid_cap": 0.25, "small_cap": 0.15, "debt": 0.10, "gold": 0.05},
        "high": {"large_cap": 0.30, "mid_cap": 0.30, "small_cap": 0.30, "debt": 0.05, "gold": 0.05},
    }
    mix = risk_map.get(risk, risk_map["medium"])
    picks = {
        "large_cap": ["RELIANCE.NS", "HDFCBANK.NS", "TCS.NS", "INFY.NS", "ICICIBANK.NS"],
        "mid_cap": ["TATAMOTORS.NS", "BAJFINANCE.NS", "LT.NS"],
        "small_cap": ["DLF.NS", "HINDALCO.NS"],
        "debt": ["Govt Bonds / Liquid Funds"],
        "gold": ["Gold ETF (SGB)"],
    }
    allocation = []
    for bucket, weight in mix.items():
        amt = amount * weight
        if bucket in ("debt", "gold"):
            allocation.append({"bucket": bucket, "instrument": picks[bucket][0], "amount": round(amt, 2), "weight_pct": round(weight * 100, 1)})
        else:
            symbols = picks[bucket]
            per = amt / len(symbols)
            for sym in symbols:
                meta = STOCK_MAP.get(sym, {})
                q = get_quote(sym)
                shares = int(per / q["price"]) if q["price"] else 0
                allocation.append({
                    "bucket": bucket,
                    "symbol": sym,
                    "name": meta.get("name", sym),
                    "amount": round(per, 2),
                    "weight_pct": round((weight / len(symbols)) * 100, 1),
                    "price": q["price"],
                    "shares": shares,
                })

    commentary = ""
    if api_key:
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            chat = LlmChat(
                api_key=api_key,
                session_id=f"alloc-{int(amount)}-{risk}",
                system_message="You are a sharp Indian portfolio advisor.",
            ).with_model("anthropic", "claude-sonnet-4-6")
            response = await chat.send_message(UserMessage(text=(
                f"Give a 4-sentence rationale for a ₹{amount:,.0f} {risk}-risk {horizon} portfolio "
                f"in Indian markets. Mention NIFTY context, sector tilts, and risk factors. "
                f"Bloomberg-terminal tone, no disclaimers, under 100 words."
            )))
            commentary = str(response).strip()
        except Exception:
            commentary = "AI commentary unavailable; allocation based on rule-based risk model."
    else:
        commentary = "Allocation based on rule-based risk model."
    return {"amount": amount, "risk": risk, "horizon": horizon, "allocation": allocation, "commentary": commentary}
