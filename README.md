# Terminal99 — Indian Equity Research & Financial Modelling

Terminal99 is an in-progress research application for Indian listed companies. It is built from the existing React + FastAPI repository and is being hardened to distinguish actual provider observations from unavailable information.

**Current state:** a working development branch exists at `equity-terminal/initial-functional-build`. Do not assume the app is production-ready. Replit app creation is currently blocked by account authorization, and no production deployment URL exists.

## What is implemented in this branch

- Provider-independent financial calculation engine: financial ratios, WACC, Gordon-growth DCF, sensitivity grid, trading multiples, and a simplified linked three-statement projection.
- Unit and API tests for the calculations and validation rules.
- FastAPI routes under `/api` for calculation endpoints, provider status, company profiles and annual/quarterly financial statements.
- Best-effort Yahoo Finance/yfinance market quote and history adapter with no synthetic quote or chart fallback. It is unofficial; freshness and delay are not exchange-certified.
- Optional server-side FMP stable API adapter. The API key is not sent to the browser. It filters NSE/BSE listings and preserves period, currency and filing metadata. Real Indian-market access has not been tested because no key or eligible plan is configured.
- React workspace for manual-input DCF and five-year simplified three-statement modelling.
- Company page for source-labelled history, profile and financial statement tables; descriptive technical indicators; RSS news display.
- GitHub Actions checks for Python compile/tests and frontend production build.
- Removal of the inherited static market-cap/P-E, public-holdings and fund fixtures, synthetic prices and unsupported personal allocation endpoint.

## What is not implemented or not verified

- No verified NSE/BSE exchange-certified real-time feed or official announcement ingestion.
- No complete NSE/BSE-wide company master in the no-key fallback: the built-in reference search universe is limited.
- No evidence-backed AI company report generation yet. The UI explicitly says it is unavailable until filing retrieval, citations and a configured LLM service exist.
- Watchlists and paper holdings are implemented as browser-local storage only; they do not sync, have no login and are not stored in the backend database.
- No user authentication, server-persistent watchlists/portfolios, alerts or database migrations.
- No complete industrial-strength three-statement model: current model simplifies working capital, fixed assets, tax, leases, acquisitions and other schedules.
- Current technical page displays RSI, SMA 20/50, MACD histogram, Bollinger bands, volume averages and the observed 60-session close range. A full candlestick/volume chart workspace and additional indicators are still incomplete.
- No verified peer comps/history of valuation multiples.
- No deployment URL.

Features must not be marked complete because a page exists. Provider coverage and financial statement values must be verified against issuer filings before being used in a real-world valuation.

## Local development

### 1. Backend

Python 3.11 or 3.12 is recommended.

```bash
cd backend
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements-runtime.txt
copy env.example .env
uvicorn server:app --reload --port 8000
```

On macOS/Linux replace `copy env.example .env` with `cp env.example .env`.

Backend readiness: `http://localhost:8000/api/health`
Provider state: `http://localhost:8000/api/providers/status`
Interactive API docs: `http://localhost:8000/docs`

The server can start without MongoDB, but the health endpoint will show `not_configured`. Database-backed features remain disabled.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install --legacy-peer-deps
copy env.example .env
npm start
```

On macOS/Linux use `cp env.example .env`. Frontend defaults to `http://localhost:8000` for the backend.

### 3. Tests

```bash
cd backend
python -m unittest discover -s . -p "test_*.py" -v
python -m compileall -q .
```

Frontend build:

```bash
cd frontend
npm run build
```

## Provider setup

### Yahoo Finance via yfinance

No API key is required by the current adapter. It is an unofficial interface and may return incomplete, delayed or unavailable data. The app labels the source and never fills failed requests with fabricated numbers.

### Financial Modeling Prep

Set `FMP_API_KEY` only in the backend environment (Replit Secrets or your server's environment variables). Do not add it to frontend variables, source code or GitHub. FMP access to Indian stocks requires the relevant plan entitlement; verify the provider's current plan terms before purchasing. The adapter must be verified against the actual account's NSE/BSE coverage after adding a key.

### Alpha Vantage

The project currently reports Alpha Vantage as not integrated. Do not add the key expecting it to activate an adapter until the adapter is implemented and tested.

## Units and modelling conventions

- Keep currency and magnitude consistent through every calculation. For example, if equity value is in INR crore, shares outstanding must be in crore shares to produce INR per share.
- Percent assumptions are entered as percentages in the UI and sent as decimals to the API.
- Missing values remain null/unavailable.
- DCF uses unlevered FCF and Gordon growth; WACC must exceed terminal growth.
- DCF equity value = enterprise value + cash − debt − minority interest. Per-share value = equity value / shares outstanding.
- Three-statement projections require an opening balance sheet that balances. Current schedules are simplified and should not be treated as a complete analyst-grade operating model.

## Git workflow

Development is isolated in `equity-terminal/initial-functional-build`. The original `main` branch has not been merged or overwritten. Open a pull request after reviewing the branch and its CI checks.

## Security notes

- Store API credentials in server-only environment variables.
- Never commit `.env` files or API keys.
- Do not deploy the current application publicly until authentication, rate limiting, input limits, database persistence, security review, provider licensing and privacy controls are implemented.
