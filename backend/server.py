from fastapi import FastAPI, APIRouter, HTTPException, Query
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from data import SECTORS, STOCKS, STOCK_MAP, INDICES, PORTFOLIOS, MUTUAL_FUNDS
from market import get_quote, get_quotes, get_history
from news import fetch_news, fetch_news_for_query
from analysis import technical_signal, ai_commentary, ai_allocation
from valuation import calculate_dcf
from modelling import build_three_statement_model
from relative_valuation import calculate_relative_valuation
from providers.fmp import FinancialModelingPrepClient, FMPProviderError

mongo_url = os.environ.get("MONGO_URL")
db_name = os.environ.get("DB_NAME")
client = AsyncIOMotorClient(mongo_url) if mongo_url else None
db = client[db_name] if client and db_name else None

app = FastAPI(title="Terminal99 — Indian Markets")
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"app": "Terminal99", "status": "operational", "database": "configured" if db is not None else "not_configured", "market_data_delay_status": "unknown"}


# ---------- INDICES ----------
@api_router.get("/indices")
async def indices():
    out = []
    for sym, name in INDICES:
        q = get_quote(sym)
        out.append({**q, "name": name})
    return {"indices": out}


# ---------- TICKER ----------
@api_router.get("/ticker")
async def ticker():
    syms = [s[0] for s in STOCKS[:24]]
    return {"items": get_quotes(syms)}

@api_router.get("/market/overview")
async def market_overview():
    quote_rows = get_quotes([stock[0] for stock in STOCKS])
    quote_map = {quote["symbol"]: quote for quote in quote_rows}
    available = [
        {**quote_map.get(stock[0], {}), "name": stock[1], "sector_id": stock[2]}
        for stock in STOCKS
        if quote_map.get(stock[0], {}).get("available")
        and quote_map.get(stock[0], {}).get("change_pct") is not None
    ]
    advancers = sum(1 for quote in available if quote["change_pct"] > 0)
    decliners = sum(1 for quote in available if quote["change_pct"] < 0)
    unchanged = sum(1 for quote in available if quote["change_pct"] == 0)
    retrieved = [quote.get("retrieved_at") for quote in quote_rows if quote.get("retrieved_at")]
    sources = sorted({quote.get("source") for quote in available if quote.get("source")})
    sector_rows = []
    for sector in SECTORS:
        members = [quote for quote in available if quote["sector_id"] == sector["id"]]
        changes = [quote["change_pct"] for quote in members]
        sector_rows.append({
            "id": sector["id"],
            "name": sector["name"],
            "average_change_pct": round(sum(changes) / len(changes), 2) if changes else None,
            "available_stocks": len(members),
            "universe_stocks": sum(1 for stock in STOCKS if stock[2] == sector["id"]),
        })
    return {
        "status": "available" if available else "unavailable",
        "universe_size": len(STOCKS),
        "available_quotes": len(available),
        "unavailable_quotes": len(STOCKS) - len(available),
        "advancers": advancers,
        "decliners": decliners,
        "unchanged": unchanged,
        "breadth": round(advancers / (advancers + decliners), 4) if advancers + decliners else None,
        "top_gainers": sorted(available, key=lambda quote: quote["change_pct"], reverse=True)[:5],
        "top_losers": sorted(available, key=lambda quote: quote["change_pct"])[:5],
        "sectors": sector_rows,
        "sources": sources,
        "latest_retrieved_at": max(retrieved) if retrieved else None,
        "market_timestamp": None,
        "delay_status": "unknown",
    }


# ---------- SECTORS ----------
@api_router.get("/sectors")
async def sectors():
    out = []
    for sec in SECTORS:
        sec_stocks = [s for s in STOCKS if s[2] == sec["id"]]
        quotes = get_quotes([s[0] for s in sec_stocks[:5]])
        changes = [q["change_pct"] for q in quotes if q.get("available") and q.get("change_pct") is not None]
        avg_change = round(sum(changes) / len(changes), 2) if changes else None
        total_mcap = None
        out.append({
            **sec,
            "stock_count": len(sec_stocks),
            "avg_change_pct": round(avg_change, 2),
            "market_cap_cr": total_mcap,
            "top_stocks": [{"symbol": s[0], "name": s[1]} for s in sec_stocks[:3]],
        })
    return {"sectors": out}


@api_router.get("/sectors/{sector_id}")
async def sector_detail(sector_id: str):
    sec = next((s for s in SECTORS if s["id"] == sector_id), None)
    if not sec:
        raise HTTPException(404, "Sector not found")
    sec_stocks = [s for s in STOCKS if s[2] == sector_id]
    quotes = get_quotes([s[0] for s in sec_stocks])
    qmap = {q["symbol"]: q for q in quotes}
    stocks_out = []
    for s in sec_stocks:
        q = qmap.get(s[0], {})
        stocks_out.append({
            "symbol": s[0], "name": s[1], "market_cap_cr": s[3], "pe": s[4],
            "price": q.get("price"), "change": q.get("change"), "change_pct": q.get("change_pct"),
            "volume": q.get("volume"),
        })
    changes = [s["change_pct"] for s in stocks_out if s["change_pct"] is not None]
    avg_change = round(sum(changes) / len(changes), 2) if changes else None
    return {"sector": sec, "stocks": stocks_out, "avg_change_pct": avg_change}


# ---------- STOCKS ----------
@api_router.get("/stocks/{symbol}")
async def stock_detail(symbol: str):
    meta = STOCK_MAP.get(symbol)
    quote = get_quote(symbol)
    history = get_history(symbol, period="3mo", interval="1d")
    name = meta["name"] if meta else symbol
    sec_id = meta["sector_id"] if meta else None
    sec = next((s for s in SECTORS if s["id"] == sec_id), None) if sec_id else None
    return {
        "symbol": symbol,
        "name": name,
        "sector": sec,
        "meta": meta or {"symbol": symbol, "name": symbol},
        "quote": quote,
        "history": history,
    }


@api_router.get("/stocks/{symbol}/analysis")
async def stock_analysis(symbol: str):
    tech = technical_signal(symbol)
    meta = STOCK_MAP.get(symbol, {})
    name = meta.get("name", symbol)
    related_news = fetch_news_for_query(name.split()[0], limit=6)
    titles = [n["title"] for n in related_news]
    commentary = await ai_commentary(symbol, tech, titles)
    return {"symbol": symbol, "technical": tech, "ai_commentary": commentary, "news": related_news}


@api_router.get("/stocks/{symbol}/history")
async def stock_history(symbol: str, period: str = "3mo", interval: str = "1d"):
    return {"symbol": symbol, "history": get_history(symbol, period, interval)}


# ---------- SEARCH ----------
@api_router.get("/search")
async def search(q: str = Query(..., min_length=1)):
    ql = q.lower()
    matches = []
    for s in STOCKS:
        if ql in s[0].lower() or ql in s[1].lower():
            matches.append({"symbol": s[0], "name": s[1], "sector_id": s[2]})
    return {"query": q, "matches": matches[:15]}


# ---------- NEWS ----------
@api_router.get("/news")
async def news(region: Optional[str] = None, limit: int = 60):
    items = fetch_news(limit=limit, region=region)
    return {"items": items, "count": len(items)}


# ---------- UNSOURCED MODULES (DISABLED) ----------
@api_router.get("/portfolios")
async def portfolios():
    return {
        "status": "not_integrated",
        "portfolios": [],
        "message": "Verified user-owned paper portfolios are not implemented yet. Previously bundled public-holdings examples are disabled because their data provenance was not verified.",
    }


@api_router.get("/portfolios/{pid}")
async def portfolio_detail(pid: str):
    raise HTTPException(404, "No verified portfolio exists for this identifier.")


@api_router.get("/mutual-funds")
async def mutual_funds(category: Optional[str] = None):
    return {
        "status": "not_integrated",
        "items": [],
        "categories": [],
        "message": "Mutual-fund NAV, AUM and performance data are not connected to a verified provider.",
    }


@api_router.get("/mutual-funds/{fid}")
async def mutual_fund_detail(fid: str):
    raise HTTPException(404, "No verified mutual-fund record exists for this identifier.")


@api_router.post("/recommend")
async def recommend(payload: dict):
    raise HTTPException(501, "Portfolio allocation is disabled until verified data and documented risk controls are implemented.")


@api_router.post("/models/three-statement")
async def three_statement_model(payload: dict):
    try:
        historical = payload.get("historical")
        assumptions = payload.get("assumptions")
        years = payload.get("years", 5)
        return build_three_statement_model(historical, assumptions, years=years)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc))


fmp_client = FinancialModelingPrepClient()


@api_router.get("/providers")
async def provider_status():
    return {
        "providers": [
            {
                "id": "fmp",
                "name": "Financial Modeling Prep",
                "configured": bool(fmp_client.api_key),
                "status": "configured" if fmp_client.api_key else "not_configured",
                "indian_symbol_coverage": "not_verified",
            },
            {
                "id": "yfinance",
                "name": "Yahoo Finance via yfinance",
                "configured": True,
                "status": "unofficial",
                "delay_status": "unknown",
            },
        ]
    }


@api_router.get("/companies/{symbol}/financial-statements")
async def company_financial_statements(
    symbol: str,
    period: str = "annual",
    limit: int = 5,
):
    try:
        return await fmp_client.get_financial_statements(symbol, period, limit)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except FMPProviderError as exc:
        raise HTTPException(exc.status_code, str(exc))

@api_router.get("/companies/{symbol}/profile")
async def company_profile(symbol: str):
    try:
        return await fmp_client.get_company_profile(symbol)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except FMPProviderError as exc:
        raise HTTPException(exc.status_code, str(exc))


@api_router.get("/companies/{symbol}/news")
async def company_news(symbol: str, limit: int = 10):
    try:
        return await fmp_client.get_stock_news(symbol, limit)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except FMPProviderError as exc:
        raise HTTPException(exc.status_code, str(exc))



@api_router.get("/health")
async def health():
    database_status = "not_configured" if db is None else "connected"
    if db is not None:
        try:
            await db.command("ping")
        except Exception:
            database_status = "unavailable"
    return {
        "app": "Terminal99",
        "status": "ok" if database_status == "connected" else "degraded",
        "database": database_status,
        "market_data_provider": "Yahoo Finance via yfinance (unofficial)",
        "market_data_delay_status": "unknown",
    }


@api_router.post("/models/three-statement")
async def three_statement_model(payload: dict):
    try:
        historical = payload.get("historical")
        assumptions = payload.get("assumptions")
        years = payload.get("years", 5)
        return build_three_statement_model(historical, assumptions, years=years)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc))


@api_router.post("/valuation/comparable")
async def comparable_valuation(payload: dict):
    try:
        return calculate_relative_valuation(
            payload.get("company_metrics"),
            payload.get("peer_multiples"),
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@api_router.post("/valuation/dcf")
async def dcf_valuation(payload: dict):
    try:
        return calculate_dcf(**payload)
    except TypeError as exc:
        raise HTTPException(422, f"Invalid DCF input fields: {exc}")
    except ValueError as exc:
        raise HTTPException(422, str(exc))


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    if client is not None:
        client.close()
