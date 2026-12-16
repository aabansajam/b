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
