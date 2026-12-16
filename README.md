# Terminal99 — Indian Equity Research Terminal

Terminal99 is being developed into an Indian equity research and financial modelling workspace for NSE/BSE-listed companies.

## Current implementation status

This repository contains an existing React frontend and FastAPI backend. The current codebase is under a reliability-hardening and modelling-foundation phase; it is **not yet a complete institutional research terminal**.

| Area | Current status |
|---|---|
| React frontend | Existing application; not yet fully reviewed |
| FastAPI backend | Existing API; partially hardened |
| Company universe | Static identity list; not a complete exchange master |
| Market data | Yahoo Finance through yfinance; unofficial; delay status unknown |
| Financial statements | Not integrated |
| Official NSE/BSE disclosures | Not integrated |
| AI equity research | Disabled until source retrieval and citations are implemented |
| Technical indicators | Initial RSI/SMA trend analysis; requires verified history |
| Three-statement model | Initial input-driven annual projection engine; not linked to sourced company statements |
| DCF | Initial input-driven calculation endpoint and tests added |
| Comparable valuation | Not implemented |
| User authentication | Not implemented |
| Watchlists / paper portfolio persistence | Not implemented |
| Database | Existing MongoDB client is optional; current routes do not persist financial data |
| Replit deployment | Not verified; no accessible Replit App was found during the latest inspection |

## Data integrity rules

1. No synthetic stock quotes or generated historical price series.
2. Missing provider results remain null/unavailable, never zero or a made-up value.
3. Yahoo Finance through yfinance is an unofficial source. The application does not label it live, and its delay status is explicitly unknown.
4. Hardcoded P/E and market-capitalisation values are removed from the company identity list.
5. RSS articles without publication timestamps retain an unknown date.
6. The AI research analyst remains disabled until verified financial statements, original filings and retrievable citations are available.
7. DCF outputs are labelled as calculated from caller-supplied inputs. They are not represented as company-reported data.

## Repository structure

- `backend/` — FastAPI application, provider adapters and financial calculation modules.
- `backend/tests/` — backend unit tests.
- `frontend/` — existing React application.
- `docs/` — architecture and implementation notes.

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

The market-data routes use yfinance and therefore require outbound network access. If MongoDB variables are absent, the API can start in a degraded mode, but database-backed persistence is unavailable.

### Frontend

```bash
cd frontend
yarn install
```

Set `REACT_APP_BACKEND_URL=http://localhost:8000` in the frontend environment, then run:

```bash
yarn start
```

### Backend tests

```bash
cd backend
python -m pytest -q tests
```

## Financial data provider configuration

FMP support is implemented as a server-side adapter for annual and quarterly income statements, balance sheets and cash flow statements. Configure `FMP_API_KEY` in the hosting provider's server-side secret manager; never place it in a frontend `REACT_APP_*` variable. The API status is visible at `GET /api/providers`, and statements are requested through `GET /api/companies/{symbol}/financial-statements?period=annual&limit=5`.

FMP's published documentation describes statement endpoints as worldwide, but the actual availability of each NSE/BSE symbol, history depth, endpoint permissions and redistribution rights have not been verified for this account. The application preserves each reported currency and raw provider value and does not convert to INR crore until scale and coverage are validated.

## Three-statement model endpoint

The input-driven engine is exposed at `POST /api/models/three-statement`. All monetary amounts are INR crore. The request must contain a historical income statement with revenue, a complete balance-sheet opening snapshot, forecast assumptions and a forecast horizon from 1 to 10 years. Growth and margin assumptions may be a single number repeated across the horizon or a list with one value per forecast year.

The engine links revenue, gross profit, EBITDA, D&A, EBIT, interest, tax and net income; projects receivables, inventory, payables, accrued liabilities, PPE, debt and retained earnings; and rolls cash through operating, investing and financing cash flows. It rejects an unbalanced opening balance sheet and checks every projected balance sheet and cash roll-forward.

This is a simplified planning model, not a complete company-specific model. It does not yet calculate deferred taxes, detailed fixed-asset classes, lease schedules, working-capital days, minority-interest changes, cash sweeps or automatic funding for cash deficits. Its outputs are calculated from caller-supplied inputs, not retrieved company data.

## Comparable valuation endpoint

The caller-supplied comparable valuation engine is available at `POST /api/valuation/comparable`. The request contains company metrics (EPS, book value per share, EBITDA, revenue, net debt and shares outstanding) plus peer multiples for P/E, P/B, EV/EBITDA and EV/Sales. The API calculates peer medians and implied values per share using the unit conventions documented in the response.

No peer group is selected or sourced yet. This calculation is only as reliable as the company metrics and peer multiples supplied to it. Missing metrics or peer inputs remain unavailable rather than being inferred.

## DCF endpoint

The input amounts and cash flows must all be in INR crore. Shares outstanding must be in crore shares. The result is INR per share.

`POST /api/valuation/dcf`

Example request:

```json
{
  "free_cash_flows": [100, 110, 120, 130, 140],
  "wacc": 0.10,
  "terminal_growth_rate": 0.03,
  "cash_and_equivalents": 250,
  "total_debt": 500,
  "minority_interest": 0,
  "shares_outstanding": 100,
  "market_price": 150
}
```

The endpoint validates WACC, terminal growth, financial inputs and share count, and returns explicit assumptions and a sensitivity grid. It does not retrieve company data or make missing assumptions on the user's behalf.

## Security

- Never commit API keys, database credentials or access tokens.
- Configure secrets only in the hosting provider's server-side secret manager.
- Do not expose provider credentials through `REACT_APP_*` variables.
- Do not use unverified data to make valuation or research claims.

## Next engineering milestones

1. Run the backend and frontend builds in the target Replit environment.
2. Establish a supported relational data model and migration strategy.
3. Integrate a licensed and tested Indian-market data provider.
4. Ingest exchange company identifiers and official filings.
5. Build normalized reported financial statements with period, unit, currency, basis and source metadata.
6. Implement three-statement modelling and link the DCF engine to validated company data.
7. Add authentication, watchlists, paper portfolios and audit history.
8. Enable AI research only after document retrieval and citation checks exist.
9. Complete integration, security, calculation and deployment tests.
