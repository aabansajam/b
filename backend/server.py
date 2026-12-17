from fastapi import FastAPI, APIRouter, HTTPException, Query, Header, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import Optional, Literal
from datetime import datetime, timezone
import re
import uuid
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError
from auth import hash_password, verify_password, create_access_token, decode_access_token

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from data import SECTORS, STOCKS, STOCK_MAP, INDICES
from market import get_quote, get_quotes, get_history
from news import fetch_news, fetch_news_for_query
from analysis import technical_signal, ai_commentary
from valuation import calculate_dcf
from modelling import build_three_statement_model
from relative_valuation import calculate_relative_valuation
from providers.fmp import FinancialModelingPrepClient, FMPProviderError

mongo_url = os.environ.get("MONGO_URL")
db_name = os.environ.get("DB_NAME")
client = AsyncIOMotorClient(mongo_url) if mongo_url else None
db = client[db_name] if client and db_name else None
jwt_secret = os.environ.get("JWT_SECRET")

app = FastAPI(title="Terminal99 — Indian Markets")
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"app": "Terminal99", "status": "ok" if db is not None else "degraded", "database": "configured" if db is not None else "not_configured", "market_data_delay_status": "unknown"}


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



class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class WatchlistCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class WatchlistSymbolRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=30)
    action: Literal["add", "remove"] = "add"


class PaperPortfolioCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class PaperPositionRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=30)
    shares: float = Field(gt=0, le=1000000000, allow_inf_nan=False)
    average_cost: float = Field(gt=0, le=1000000000, allow_inf_nan=False)


async def _require_workspace():
    if db is None:
        raise HTTPException(
            503,
            "Workspace storage is not configured. Set MONGO_URL and DB_NAME on the server.",
        )
    if not jwt_secret or len(jwt_secret.encode("utf-8")) < 32:
        raise HTTPException(
            503,
            "Authentication is not configured. Set a strong JWT_SECRET on the server.",
        )
    try:
        await db.command("ping")
    except Exception:
        raise HTTPException(
            503,
            "Workspace database is unavailable. Check the MongoDB connection configured on the server.",
        )


def _normalise_email(email: str) -> str:
    value = email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise HTTPException(422, "Enter a valid email address.")
    return value


def _normalise_symbol(symbol: str) -> str:
    value = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.&_-]{0,29}", value):
        raise HTTPException(422, "Invalid stock symbol.")
    return value


def _user_public(user: dict) -> dict:
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "created_at": user.get("created_at"),
    }


async def _current_user(authorization: Optional[str] = Header(default=None)):
    await _require_workspace()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "A bearer access token is required.")
    token = authorization[7:].strip()
    try:
        claims = decode_access_token(token, jwt_secret)
    except ValueError:
        raise HTTPException(401, "Access token is invalid or expired.")
    user = await db.users.find_one({"_id": claims["sub"]})
    if not user:
        raise HTTPException(401, "Account not found.")
    return user


@api_router.post("/auth/register")
async def register_account(payload: RegisterRequest):
    await _require_workspace()
    email = _normalise_email(payload.email)
    try:
        password_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    await db.users.create_index("email", unique=True)
    user_id = uuid.uuid4().hex
    user = {
        "_id": user_id,
        "email": email,
        "password_hash": password_hash,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        await db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(409, "An account with this email already exists.")
    token = create_access_token(user_id, email, jwt_secret)
    return {"access_token": token, "token_type": "bearer", "user": _user_public(user)}


@api_router.post("/auth/login")
async def login_account(payload: LoginRequest):
    await _require_workspace()
    email = _normalise_email(payload.email)
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(401, "Email or password is incorrect.")
    token = create_access_token(str(user["_id"]), email, jwt_secret)
    return {"access_token": token, "token_type": "bearer", "user": _user_public(user)}


@api_router.get("/auth/me")
async def auth_me(user: dict = Depends(_current_user)):
    return {"user": _user_public(user)}


@api_router.get("/watchlists")
async def list_watchlists(user: dict = Depends(_current_user)):
    rows = await db.watchlists.find({"user_id": str(user["_id"])}).sort("created_at", -1).to_list(length=100)
    return {"watchlists": [
        {"id": row["_id"], "name": row["name"], "symbols": row.get("symbols", []),
         "created_at": row.get("created_at"), "updated_at": row.get("updated_at")}
        for row in rows
    ]}


@api_router.post("/watchlists")
async def create_watchlist(
    payload: WatchlistCreateRequest,
    user: dict = Depends(_current_user),
):
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "Watchlist name cannot be blank.")
    now = datetime.now(timezone.utc).isoformat()
    document = {
        "_id": uuid.uuid4().hex,
        "user_id": str(user["_id"]),
        "name": name,
        "symbols": [],
        "created_at": now,
        "updated_at": now,
    }
    await db.watchlists.insert_one(document)
    return {"id": document["_id"], "name": name, "symbols": []}


@api_router.get("/watchlists/{watchlist_id}/quotes")
async def watchlist_quotes(
    watchlist_id: str,
    user: dict = Depends(_current_user),
):
    watchlist = await db.watchlists.find_one({
        "_id": watchlist_id,
        "user_id": str(user["_id"]),
    })
    if not watchlist:
        raise HTTPException(404, "Watchlist not found.")
    symbols = list(watchlist.get("symbols", []))
    quotes = get_quotes(symbols)
    return {
        "watchlist_id": watchlist_id,
        "quotes": quotes,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "delay_status": "unknown",
    }


@api_router.put("/watchlists/{watchlist_id}/symbols")
async def update_watchlist_symbol(
    watchlist_id: str,
    payload: WatchlistSymbolRequest,
    user: dict = Depends(_current_user),
):
    symbol = _normalise_symbol(payload.symbol)
    watchlist = await db.watchlists.find_one({
        "_id": watchlist_id,
        "user_id": str(user["_id"]),
    })
    if not watchlist:
        raise HTTPException(404, "Watchlist not found.")
    symbols = list(watchlist.get("symbols", []))
    if payload.action == "add":
        if symbol not in symbols:
            symbols.append(symbol)
    else:
        symbols = [item for item in symbols if item != symbol]
    await db.watchlists.update_one(
        {"_id": watchlist_id, "user_id": str(user["_id"])},
        {"$set": {"symbols": symbols, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"id": watchlist_id, "symbols": symbols}


@api_router.delete("/watchlists/{watchlist_id}")
async def delete_watchlist(
    watchlist_id: str,
    user: dict = Depends(_current_user),
):
    result = await db.watchlists.delete_one({
        "_id": watchlist_id,
        "user_id": str(user["_id"]),
    })
    if result.deleted_count == 0:
        raise HTTPException(404, "Watchlist not found.")
    return {"deleted": True, "id": watchlist_id}


@api_router.get("/paper-portfolios")
async def list_paper_portfolios(user: dict = Depends(_current_user)):
    rows = await db.paper_portfolios.find({"user_id": str(user["_id"])}).sort("created_at", -1).to_list(length=100)
    return {"portfolios": [
        {"id": row["_id"], "name": row["name"], "positions": row.get("positions", []),
         "created_at": row.get("created_at"), "updated_at": row.get("updated_at")}
        for row in rows
    ]}


@api_router.post("/paper-portfolios")
async def create_paper_portfolio(
    payload: PaperPortfolioCreateRequest,
    user: dict = Depends(_current_user),
):
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "Portfolio name cannot be blank.")
    now = datetime.now(timezone.utc).isoformat()
    document = {
        "_id": uuid.uuid4().hex,
        "user_id": str(user["_id"]),
        "name": name,
        "positions": [],
        "created_at": now,
        "updated_at": now,
    }
    await db.paper_portfolios.insert_one(document)
    return {"id": document["_id"], "name": name, "positions": []}


@api_router.put("/paper-portfolios/{portfolio_id}/positions")
async def upsert_paper_position(
    portfolio_id: str,
    payload: PaperPositionRequest,
    user: dict = Depends(_current_user),
):
    symbol = _normalise_symbol(payload.symbol)
    portfolio = await db.paper_portfolios.find_one({
        "_id": portfolio_id,
        "user_id": str(user["_id"]),
    })
    if not portfolio:
        raise HTTPException(404, "Paper portfolio not found.")
    positions = list(portfolio.get("positions", []))
    new_position = {
        "symbol": symbol,
        "shares": float(payload.shares),
        "average_cost": float(payload.average_cost),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    found = False
    for index, existing in enumerate(positions):
        if existing.get("symbol") == symbol:
            positions[index] = new_position
            found = True
            break
    if not found:
        positions.append(new_position)
    await db.paper_portfolios.update_one(
        {"_id": portfolio_id, "user_id": str(user["_id"])},
        {"$set": {"positions": positions, "updated_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"id": portfolio_id, "positions": positions}


@api_router.delete("/paper-portfolios/{portfolio_id}/positions/{symbol}")
async def delete_paper_position(
    portfolio_id: str,
    symbol: str,
    user: dict = Depends(_current_user),
):
    normalised_symbol = _normalise_symbol(symbol)
    result = await db.paper_portfolios.update_one(
        {"_id": portfolio_id, "user_id": str(user["_id"])},
        {
            "$pull": {"positions": {"symbol": normalised_symbol}},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()},
        },
    )
    if result.matched_count == 0:
        raise HTTPException(404, "Paper portfolio not found.")
    return {"id": portfolio_id, "symbol": normalised_symbol, "deleted": True}


@api_router.get("/paper-portfolios/{portfolio_id}/history")
async def paper_portfolio_history(
    portfolio_id: str,
    limit: int = 30,
    user: dict = Depends(_current_user),
):
    if not 1 <= limit <= 100:
        raise HTTPException(422, "limit must be between 1 and 100.")
    portfolio = await db.paper_portfolios.find_one({
        "_id": portfolio_id,
        "user_id": str(user["_id"]),
    })
    if not portfolio:
        raise HTTPException(404, "Paper portfolio not found.")
    snapshots = await db.paper_portfolio_snapshots.find({
        "portfolio_id": portfolio_id,
        "user_id": str(user["_id"]),
    }).sort("recorded_at", -1).to_list(length=limit)
    snapshots.reverse()
    return {
        "id": portfolio_id,
        "history": [
            {
                "recorded_at": row["recorded_at"],
                "total_cost": row["total_cost"],
                "total_market_value": row["total_market_value"],
                "unrealised_pnl": row["unrealised_pnl"],
                "currency": row.get("currency", "INR"),
                "sources": row.get("sources", []),
            }
            for row in snapshots
        ],
        "note": "Snapshots are stored only when a user refreshes valuation and all position quotes are available.",
    }


@api_router.get("/paper-portfolios/{portfolio_id}/valuation")
async def value_paper_portfolio(
    portfolio_id: str,
    user: dict = Depends(_current_user),
):
    portfolio = await db.paper_portfolios.find_one({
        "_id": portfolio_id,
        "user_id": str(user["_id"]),
    })
    if not portfolio:
        raise HTTPException(404, "Paper portfolio not found.")
    positions = portfolio.get("positions", [])
    quotes = get_quotes([position["symbol"] for position in positions])
    quote_map = {quote["symbol"]: quote for quote in quotes}
    valued = []
    total_cost = 0.0
    total_market_value = 0.0
    unavailable = 0
    for position in positions:
        quote = quote_map.get(position["symbol"], {})
        cost = position["shares"] * position["average_cost"]
        total_cost += cost
        market_value = None
        pnl = None
        pnl_pct = None
        if quote.get("available") and quote.get("price") is not None:
            market_value = position["shares"] * quote["price"]
            pnl = market_value - cost
            pnl_pct = (pnl / cost) * 100 if cost else None
            total_market_value += market_value
        else:
            unavailable += 1
        valued.append({
            **position,
            "market_price": quote.get("price") if quote.get("available") else None,
            "market_value": market_value,
            "unrealised_pnl": pnl,
            "unrealised_pnl_pct": pnl_pct,
            "quote_source": quote.get("source"),
            "quote_retrieved_at": quote.get("retrieved_at"),
            "quote_delay_status": quote.get("delay_status", "unknown"),
        })
    all_available = unavailable == 0
    if all_available and positions:
        await db.paper_portfolio_snapshots.insert_one({
            "_id": uuid.uuid4().hex,
            "portfolio_id": portfolio_id,
            "user_id": str(user["_id"]),
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "total_cost": total_cost,
            "total_market_value": total_market_value,
            "unrealised_pnl": total_market_value - total_cost,
            "currency": "INR",
            "sources": sorted({
                position["quote_source"]
                for position in valued
                if position.get("quote_source")
            }),
        })
    return {
        "id": portfolio_id,
        "name": portfolio["name"],
        "positions": valued,
        "total_cost": total_cost,
        "total_market_value": total_market_value if all_available else None,
        "unrealised_pnl": total_market_value - total_cost if all_available else None,
        "unavailable_positions": unavailable,
        "status": "available" if all_available else "partial",
        "note": "Paper tracking only. No broker connection or real order execution exists.",
    }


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
        "workspace_auth_configured": bool(database_status == "connected" and jwt_secret and len(jwt_secret.encode("utf-8")) >= 32),
    }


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

cors_origins = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=cors_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    if client is not None:
        client.close()
