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

from data import SECTORS, STOCKS, STOCK_MAP, INDICES
from market import get_quote, get_quotes, get_history
from news import fetch_news, fetch_news_for_query
from analysis import technical_signal, ai_commentary
from finance_routes import router as finance_router
from providers.fmp import FMPProviderError, search_indian_symbols

mongo_url = os.environ.get("MONGO_URL")
client = AsyncIOMotorClient(mongo_url) if mongo_url else None
db = client[os.environ.get("DB_NAME", "terminal99")] if client else None

app = FastAPI(title="Terminal99 — Indian Markets")
api_router = APIRouter(prefix="/api")


@api_router.get("/health")
async def health():
    database_status = "not_configured"
    if db is not None:
        try:
            await db.command("ping")
            database_status = "connected"
        except Exception:
            database_status = "unavailable"
    return {
        "application": "ok",
        "database": database_status,
        "market_data": "provider_dependent",
    }


@api_router.get("/")
async def root():
    return {"app": "Terminal99", "status": "ok", "market_data": "provider-dependent"}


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


# ---------- SECTORS ----------
@api_router.get("/sectors")
async def sectors():
    out = []
    for sec in SECTORS:
        sec_stocks = [s for s in STOCKS if s[2] == sec["id"]]
        quotes = get_quotes([s[0] for s in sec_stocks[:5]])
        observed_changes = [q["change_pct"] for q in quotes if q.get("change_pct") is not None]
        avg_change = round(sum(observed_changes) / len(observed_changes), 2) if observed_changes else None
        total_mcap = None
        out.append({
            **sec,
            "stock_count": len(sec_stocks),
            "avg_change_pct": avg_change,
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
            "symbol": s[0], "name": s[1], "market_cap_cr": None, "pe": None,
            "price": q.get("price"), "change": q.get("change"), "change_pct": q.get("change_pct"),
            "volume": q.get("volume"),
        })
    observed_changes = [s["change_pct"] for s in stocks_out if s["change_pct"] is not None]
    avg_change = round(sum(observed_changes) / len(observed_changes), 2) if observed_changes else None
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
async def search(q: str = Query(..., min_length=1, max_length=80)):
    if os.getenv("FMP_API_KEY"):
        try:
            matches = search_indian_symbols(q, limit=15)
            return {
                "query": q, "matches": matches, "coverage": "provider_search",
                "source": "Financial Modeling Prep stable API",
            }
        except FMPProviderError as exc:
            return {
                "query": q, "matches": [], "coverage": "unavailable",
                "source": "Financial Modeling Prep stable API", "message": str(exc),
            }
    ql = q.lower()
    matches = [
        {"symbol": item[0], "name": item[1], "sector_id": item[2]}
        for item in STOCKS if ql in item[0].lower() or ql in item[1].lower()
    ]
    return {
        "query": q, "matches": matches[:15], "coverage": "limited_reference_universe",
        "source": "Bundled static company-name lookup; no market or financial data is implied",
    }


# ---------- NEWS ----------
@api_router.get("/news")
async def news(region: Optional[str] = None, limit: int = 60):
    items = fetch_news(limit=limit, region=region)
    return {"items": items, "count": len(items)}


# ---------- USER PAPER PORTFOLIOS (DATABASE NOT CONFIGURED) ----------
@api_router.get("/portfolios")
async def portfolios():
    return {"portfolios": [], "status": "not_configured",
            "message": "User paper portfolios require database-backed authentication and storage."}


@api_router.get("/portfolios/{pid}")
async def portfolio_detail(pid: str):
    raise HTTPException(503, "Paper portfolio storage is not configured yet")


# ---------- MUTUAL FUND DATA (NOT INTEGRATED) ----------
@api_router.get("/mutual-funds")
async def mutual_funds(category: Optional[str] = None):
    return {"items": [], "categories": [], "status": "not_integrated",
            "message": "No verified mutual-fund data provider is configured."}


@api_router.get("/mutual-funds/{fid}")
async def mutual_fund_detail(fid: str):
    raise HTTPException(503, "Mutual-fund data is not integrated")


# ---------- PERSONALIZED ALLOCATION DISABLED ----------
@api_router.post("/recommend")
async def recommend(payload: dict):
    raise HTTPException(410, "Personalized investment allocations are not provided. Use the modelling and research tools to inspect assumptions and evidence.")


app.include_router(api_router)
app.include_router(finance_router, prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=False,
    allow_origins=[origin.strip() for origin in os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    if client is not None:
        client.close()
