# Current Architecture and Technical Decisions

## Existing application inspected

- Frontend: Create React App / CRACO, React, React Router, Tailwind CSS and Recharts.
- Backend: FastAPI.
- Market-data adapter: yfinance.
- News: RSS feeds through feedparser.
- Database library: Motor (MongoDB async driver).
- Legacy AI adapter: Emergent LLM integration.

The repository does not currently match the originally proposed Next.js + FastAPI + PostgreSQL architecture. The current React/FastAPI implementation is preserved to avoid a destructive framework migration before the current application is build-verified. The MongoDB client is optional in the backend hardening branch, but financial data persistence and migrations are not implemented.

## Trust boundaries

- The browser must never hold financial-data API secrets.
- External market data is untrusted until symbol identity, currency, exchange, units and timestamps are validated.
- AI output must not be treated as evidence. Important claims need source-document references.
- User-entered modelling assumptions must remain distinguishable from reported facts.
- Provider delay status is unknown unless the provider explicitly documents and returns it.

## Current market-data limitation

The existing adapter relies on Yahoo Finance through yfinance. This is an unofficial access path. The project does not yet establish exchange-authorised redistribution, deterministic service-level availability, or a documented delay status. The UI therefore must not call those values live or real-time.

No fallback prices or synthetic historical series are permitted. On provider failure the adapter returns unavailable fields or an empty historical series.

## DCF input contract

- Forecast FCFF: INR crore.
- Cash and debt: INR crore.
- Minority interest: INR crore.
- Shares outstanding: crore shares.
- WACC and terminal growth: decimal rates, not percentages.
- Market price: INR per share.
- Intrinsic value per share: INR per share.

The calculation endpoint is intentionally input-driven. It does not fetch historical statements or populate assumptions from fabricated figures.

## Remaining architecture work

- Design relational tables for entities, exchange instruments, filings, financial periods, statement facts, data-provider runs, source documents, model versions, assumptions, scenarios, watchlists and paper transactions.
- Add immutable source provenance and restatement/version handling.
- Add provider-neutral interfaces and provider-specific adapters.
- Add authenticated user ownership and audit logging.
- Select a relational database and hosting arrangement only after confirming account access and cost.


## Three-statement projection engine

The first version is implemented in `backend/modelling.py`. It accepts caller-supplied historical revenue and a complete opening balance sheet (INR crore), plus growth, margins, D&A, capex, working-capital ratios, tax, interest, debt issuance/repayment and dividend payout assumptions.

The model returns an annual income statement, cash flow statement and balance sheet for each forecast year. Opening balance sheet validation and per-year balance sheet/cash roll-forward checks are mandatory. A negative closing cash balance is flagged as a funding shortfall rather than being concealed by an automatically invented debt facility.

This is a transparent educational / planning engine. It is not yet a fully general three-statement model. Deferred tax, leases, fixed-asset roll-forward by asset class, detailed interest/debt tranches, minority interest and automatic cash sweep/funding are not included.


## FMP Stable API adapters

The provider layer now exposes company profile, ticker-filtered stock news and annual/quarterly financial statements through the FMP Stable API. Credentials are sent in an API request header and remain server-side. Every company record is checked against the requested ticker. News entries are filtered to that symbol and sorted by the provider publication timestamp. Profile, news and statement adapters distinguish missing credentials, no records, invalid responses, rate limits and subscription-denied responses.

The FMP docs label company profile and statement endpoints as worldwide, and provide a stock-news endpoint. This does not prove the user's key has access to a particular endpoint or that a given NSE/BSE ticker has complete history. Live account testing is still required. Financial statement value scales remain unnormalised.
