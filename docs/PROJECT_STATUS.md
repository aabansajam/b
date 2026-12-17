# Terminal99 Project Status

Last updated: 17 December 2026

## Delivered on the feature branch

- Removed generated quote and synthetic history fallbacks.
- Added quote availability, source, retrieval time and unknown-delay metadata.
- Removed 39 hardcoded P/E and market-cap fields from the tracked company list.
- Preserved unknown RSS publication timestamps.
- Added market-breadth and top-movers endpoint and dashboard panel for the tracked universe.
- Added RSI, SMA20/50, MACD, Bollinger Bands and volume-vs-20-day-average calculations.
- Replaced the prior smooth area chart with an OHLC candlestick chart.
- Added FMP Stable API adapters for annual/quarterly financial statements, company profile and ticker-filtered stock news.
- Added on-demand company profile, news and statements panels to the stock research page.
- Added a simplified linked three-statement forecast engine and interactive modelling page.
- Added an input-driven FCFF DCF engine and web workspace, including sensitivity analysis.
- Added an input-driven comparable-company valuation engine and web workspace.
- Connected three-statement forecast FCFF, ending cash and debt into the DCF workspace; WACC, terminal growth and share count remain explicit inputs.
- Added scrypt password hashes, HS256 bearer sessions, account-scoped MongoDB watchlists and paper portfolios.
- Added on-demand provider quote refresh for watchlists and user-triggered paper valuation snapshots/history.
- Added in-memory database integration tests for registration, login, ownership isolation, watchlist quotes and paper valuation.
- Disabled unsupported public-portfolio, mutual-fund and AI-allocation endpoints and replaced their pages with clear status messages.
- Added backend unit tests, API smoke tests and GitHub Actions frontend-build/backend-test jobs.
- Added architecture and setup documentation.

## Verification

The latest completed backend jobs pass through the watchlist/paper history work; the newest frontend build is being run after the DCF model handoff UI changes. The final current-HEAD CI result must be checked before merge.

## In progress / not production-ready

| Area | State | Blocker / work remaining |
|---|---|---|
| FMP financial/profile/news | Adapter and UI implemented; mocked tests | Needs authorised API key; Indian coverage and plan permissions need live verification |
| NSE/BSE official filings | Not integrated | Official corporate-data licensing/access; paid NSE EOD Corporate Announcement product is listed at ₹5 lakh/year domestic |
| AI equity research | Disabled | Needs source ingestion, filing links, retrieval, citation validation and an AI provider decision/key |
| Three-statement model | Initial simplified engine | Needs company-specific statement mapping and advanced schedules |
| DCF | Input-driven calculation complete | Needs linked source-verified financials and WACC inputs |
| Comparable valuation | Input-driven calculation complete | Needs peer universe selection and verified metrics/multiples |
| Authentication | Implemented at API level with salted scrypt passwords and HS256 bearer tokens | Needs configured DB/secret, rate limits, verified email/recovery and production cookie strategy |
| Watchlists / paper portfolios | MongoDB CRUD, watchlist quote refresh, position add/update/remove, paper valuation and user-triggered snapshots/history; frontend workspace added | Requires configured/reachable MongoDB and JWT secret for runtime use; snapshot chart is sparse and only records on manual refresh when all quotes are available |
| Mutual funds | Disabled | Needs verified NAV / performance source |
| Database | MongoDB collections used for accounts, watchlists and paper portfolios | Needs configured instance, indexes, backup/retention policy and production connectivity test |
| Replit app | Not found through connected Replit app search | No accessible app ID; cannot update or publish a verified Replit app |
| Deployment | Not performed | Needs target app/runtime, secrets, database and CORS origin |

## Credentials needed

- `FMP_API_KEY`: for profile, news and financial statements; configure server-side.
- `MONGO_URL` and `DB_NAME`: required for registration, watchlists and paper portfolios.
- `JWT_SECRET`: random server-side signing secret of at least 32 bytes for login sessions.
- AI provider key: only after a provider is selected and the source-citation pipeline is ready.
- Licensed market-data credentials: only if official exchange or real-time/redistribution data is needed.

No paid account, licensed feed or exchange subscription has been purchased or activated.
