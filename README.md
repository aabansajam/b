# Terminal99 — Indian Equity Research & Modelling Terminal

Terminal99 is an educational NSE/BSE-oriented research workspace. The project is being built in phases on an existing React frontend and FastAPI backend. It is **not yet an institutional-grade or production-deployed terminal**.

## Current feature status

| Module | Current status |
|---|---|
| Market dashboard | NIFTY/SENSEX and tracked-universe breadth, top movers, sector summaries and RSS news; quote availability depends on the unofficial yfinance adapter |
| Company identity | Static tracked-company identity list; not a complete exchange security master |
| OHLC chart | Provider-sourced daily candles when history is available |
| Technical indicators | RSI, SMA20/50, MACD, Bollinger Bands, volume and observed 20-session high/low; descriptive only |
| Company profile | FMP adapter and on-demand UI; live Indian coverage not verified |
| Company news | FMP ticker-filtered news adapter and on-demand UI; plan entitlement and Indian coverage unverified |
| Financial statements | FMP annual/quarterly income, balance-sheet and cash-flow adapter; on-demand UI; live Indian-symbol coverage not verified |
| Three-statement model | Input-driven simplified annual projections, linked IS/BS/CF, balance and cash roll-forward checks; FCFF output can prefill DCF |
| DCF valuation | Input-driven FCFF/Gordon-growth DCF, WACC/growth sensitivity and a web UI |
| Comparable valuation | Input-driven P/E, P/B, EV/EBITDA and EV/Sales peer-median calculations and a web UI |
| AI equity research | Disabled until verified filings, document retrieval, and claim-level citations are implemented |
| Official NSE/BSE corporate disclosures | Not integrated; official exchange data access/licensing must be assessed |
| Authentication | Email/password registration and bearer-token login implemented; deployment hardening remains |
| User watchlists / paper portfolios | MongoDB-backed account-scoped watchlists, quote refresh, paper positions, on-demand valuation and user-triggered history snapshots; database is not configured here |
| Mutual-fund data | Not integrated; previous unsourced NAV/return values are disabled |
| Database persistence | MongoDB-backed users, watchlists and paper portfolios implemented; no database instance is configured or connected in this environment |
| Replit deployment | No accessible Replit App was returned by the connected Replit search; deployment not verified |
| Production deployment | Not deployed/verified |

## Data-integrity rules

1. No synthetic stock quotes or generated historical price series.
2. Missing provider results remain null/unavailable, never zero or fabricated.
3. Yahoo Finance through yfinance is unofficial. The application does not label it live, and delay status is explicitly unknown.
4. Market breadth is only calculated across the tracked identity list, not the full NSE/BSE universe.
5. Company financial statements retain the provider-reported currency and raw scale; no silent conversion to INR crore is performed.
6. Each FMP profile, news and statement response is checked against the requested ticker before display.
7. Hardcoded P/E and market-capitalisation values were removed from the tracked-company identity list.
8. RSS articles without publication timestamps retain an unknown date.
9. AI-generated equity research and investment recommendations remain disabled until verified source documents and a citation pipeline exist.
10. Valuation outputs are labelled as calculated from caller-supplied inputs. No missing company financials, market prices, WACC, growth rate or peer multiple is assumed.

## Repository structure

- `backend/` — FastAPI application, provider adapters and calculation modules.
- `backend/tests/` — backend unit, provider and API tests.
- `frontend/` — React application and terminal workspaces.
- `docs/` — architecture and implementation status.

## Local development

### Backend

Use Python 3.11 or newer.

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```

The backend prefers FMP quote/batch-quote and daily EOD history endpoints when an FMP key is configured, with unofficial yfinance as a real-data fallback. Market-data delay remains unknown. If MongoDB variables or a strong JWT secret are absent, the API starts in degraded mode and account workspaces are disabled.

### Frontend

```bash
cd frontend
yarn install
```

Set `REACT_APP_BACKEND_URL=http://localhost:8000` in the frontend environment, then run:

```bash
yarn start
```

For deployment, set `CORS_ORIGINS` to the exact frontend origin(s), comma-separated. Do not set credentialed CORS to a wildcard.

### Server-side environment variables

Copy `backend/.env.example` to `backend/.env` for local development, then configure:

- `MONGO_URL` — MongoDB connection URL.
- `DB_NAME` — database name.
- `JWT_SECRET` — random signing secret of at least 32 bytes. Keep it private.
- `FMP_API_KEY` — optional FMP key for quotes, EOD history, company profile, company news and financial statements.
- `FMP_BASE_URL` — optional FMP Stable API base URL.
- `CORS_ORIGINS` — comma-separated exact frontend origins. Never use `*` with credentialed CORS.

The personal workspace will not accept registration or login unless MongoDB passes a health check and `JWT_SECRET` is configured. No real broker connection or order execution is implemented. Browser access tokens are held only in session storage for the current tab; an Internet-facing production release should move to an HttpOnly secure cookie and add rate limiting, account recovery, email verification and security monitoring.

Watchlists can refresh provider quotes on demand. Paper positions can be added/updated and removed. A paper valuation snapshot is stored only when all positions have available quotes; history points are created by user refreshes, so the chart is a sparse user-triggered log rather than a continuous market-time performance series.

### Backend tests

```bash
cd backend
python -m pytest -q tests
```

GitHub Actions builds the frontend and runs the backend tests on pushes and pull requests.

## Financial data provider configuration

The FMP Stable API adapter supports:
- `GET /api/companies/{symbol}/profile`
- `GET /api/companies/{symbol}/news?limit=10`
- `GET /api/companies/{symbol}/financial-statements?period=annual&limit=5`

Configure `FMP_API_KEY` in the hosting provider's server-side secret manager. Never put it in frontend `REACT_APP_*` variables. Provider status is exposed at `GET /api/providers`.

FMP's current documentation lists worldwide company-profile and financial-statement endpoints and documents ticker-linked stock-news endpoints. The application includes mocked adapter tests, but actual NSE/BSE symbol coverage, account-plan entitlements, history depth and redistribution rights still require verification against your own key and contract. <https://site.financialmodelingprep.com/developer/docs>

The statement viewer shows the provider's reported currency and raw value scale. It does not convert values into INR crore. Confirm the exact issuer, period, standalone/consolidated basis and original filing before using any raw financial figure in a model.

The official NSE corporate-data subscription page currently lists its End-of-Day Corporate Announcement product at ₹5,00,000 per year for domestic subscribers. No paid NSE data has been purchased or enabled in this project. <https://betanseapi.nseindia.com/static/market-data/corporate-data-subscription>

## Three-statement model endpoint

The input-driven engine is exposed at `POST /api/models/three-statement`. All monetary amounts are INR crore. The request must contain a historical income statement with revenue, a complete opening balance sheet, forecast assumptions and a forecast horizon from 1 to 10 years.

The engine links revenue, gross profit, EBITDA, D&A, EBIT, interest, tax and net income; projects receivables, inventory, payables, accrued liabilities, PPE, debt and retained earnings; and rolls cash through operating, investing and financing cash flows. It rejects an unbalanced opening balance sheet and checks every projected balance sheet and cash roll-forward.

This is a simplified planning model, not a complete company-specific model. Deferred taxes, lease schedules, working-capital days, detailed fixed-asset classes, minority-interest changes, cash sweeps and automatic funding for cash deficits are not implemented. Outputs are calculated from caller-supplied inputs, not retrieved company data.

## Valuation endpoints

### DCF

`POST /api/valuation/dcf` and the `/valuation` workspace calculate FCFF present value, Gordon-growth terminal value, enterprise value, equity value, intrinsic value per share and WACC/terminal-growth sensitivity. Monetary inputs and outputs are INR crore; shares are crore shares; per-share values are INR.

### Comparable valuation

`POST /api/valuation/comparable` and the `/valuation` workspace calculate median peer multiples for P/E, P/B, EV/EBITDA and EV/Sales. Company metrics and peer multiples are provided by the caller; no peer group is automatically sourced or selected yet.

These calculation engines are educational research tools, not recommendations. Their outputs depend entirely on the quality and consistency of inputs.

## Security

- Never commit API keys, database credentials or access tokens.
- Configure secrets only in the hosting provider's server-side secret manager.
- Use explicit `CORS_ORIGINS` values for deployment.
- Authentication and user-level authorisation still need implementation before public multi-user deployment.
- Do not use unverified data to make research or valuation claims.

## Next milestones

1. Verify FMP access with an authorised key for representative NSE/BSE tickers.
2. Add original filing retrieval, source metadata and standalone/consolidated mapping.
3. Replace the unofficial market-data adapter with a licensed feed if the use case requires dependable real-time or redistributed data.
4. Implement database schema, authentication, watchlists and paper portfolios.
5. Complete the full company research report with claim-level source links.
6. Add advanced modelling schedules and link validated statements into forecast inputs.
7. Complete deployment configuration and live smoke testing in Replit or the selected host.
