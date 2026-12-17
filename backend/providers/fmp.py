"""Financial Modeling Prep Stable API adapter.

The adapter preserves provider fields and filing metadata as returned. It does not
normalise scale or currency without an explicit, validated unit contract. The API
key is sent in the request header rather than exposed in URLs.
"""
import os
import re
from datetime import datetime, timezone
from typing import Optional

import httpx


class FMPProviderError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class FinancialModelingPrepClient:
    STATEMENT_ENDPOINTS = {
        "income": "income-statement",
        "balance": "balance-sheet-statement",
        "cash_flow": "cash-flow-statement",
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        transport=None,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("FMP_API_KEY")
        self.base_url = (
            base_url or os.getenv(
                "FMP_BASE_URL",
                "https://financialmodelingprep.com/stable"
            )
        ).rstrip("/")
        self.transport = transport

    @staticmethod
    def _validate_symbol(symbol: str) -> str:
        value = (symbol or "").strip().upper()
        if not value or not re.fullmatch(r"[A-Z0-9][A-Z0-9.&_-]{0,29}", value):
            raise ValueError("Invalid ticker symbol")
        return value

    def _not_configured(self, ticker: str, feature: str) -> dict:
        return {
            "status": "not_configured",
            "provider": "Financial Modeling Prep",
            "requested_symbol": ticker,
            "message": f"FMP_API_KEY is not configured on the server; {feature} is unavailable.",
        }

    async def _get_list(self, endpoint: str, params: dict, label: str) -> list:
        if not self.api_key:
            raise FMPProviderError("FMP_API_KEY is not configured.", status_code=503)
        try:
            async with httpx.AsyncClient(
                timeout=20.0,
                transport=self.transport,
            ) as client:
                response = await client.get(
                    f"{self.base_url}/{endpoint}",
                    params=params,
                    headers={"apikey": self.api_key},
                )
        except httpx.RequestError as exc:
            raise FMPProviderError(
                f"FMP {label} request failed: {type(exc).__name__}"
            )

        if response.status_code == 401:
            raise FMPProviderError("FMP rejected the configured API key.")
        if response.status_code == 403:
            raise FMPProviderError(
                f"FMP denied access to the {label} endpoint. Check subscription entitlement.",
                status_code=403,
            )
        if response.status_code == 429:
            raise FMPProviderError("FMP rate limit reached. Retry later.", status_code=429)
        if response.status_code >= 400:
            raise FMPProviderError(
                f"FMP {label} endpoint returned HTTP {response.status_code}."
            )

        try:
            payload = response.json()
        except ValueError:
            raise FMPProviderError(f"FMP {label} endpoint returned invalid JSON.")

        if not isinstance(payload, list):
            raise FMPProviderError(f"FMP {label} endpoint returned an unexpected response.")
        if any(not isinstance(record, dict) for record in payload):
            raise FMPProviderError(f"FMP {label} endpoint returned an invalid record.")
        return payload

    async def get_financial_statements(
        self,
        symbol: str,
        period: str = "annual",
        limit: int = 5,
    ) -> dict:
        ticker = self._validate_symbol(symbol)
        if period not in {"annual", "quarter"}:
            raise ValueError("period must be annual or quarter")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
            raise ValueError("limit must be an integer between 1 and 50")

        if not self.api_key:
            return {
                **self._not_configured(ticker, "Financial statements"),
                "period_type": period,
                "statements": {},
            }

        retrieved_at = datetime.now(timezone.utc).isoformat()
        statements = {}
        for statement_name, endpoint in self.STATEMENT_ENDPOINTS.items():
            payload = await self._get_list(
                endpoint,
                {"symbol": ticker, "period": period, "limit": limit},
                statement_name,
            )
            for record in payload:
                returned_symbol = str(record.get("symbol", "")).strip().upper()
                if returned_symbol != ticker:
                    raise FMPProviderError(
                        f"FMP symbol mismatch for {statement_name}: "
                        "response did not match the requested ticker."
                    )
            statements[statement_name] = {
                "status": "available" if payload else "no_records",
                "endpoint": endpoint,
                "records": payload,
            }

        return {
            "status": "available" if any(
                item["status"] == "available" for item in statements.values()
            ) else "no_records",
            "provider": "Financial Modeling Prep",
            "requested_symbol": ticker,
            "period_type": period,
            "retrieved_at": retrieved_at,
            "currency_policy": "reported_currency_as_returned_by_provider",
            "scale_policy": "unverified; values are not converted to INR crore",
            "statements": statements,
        }

    async def get_company_profile(self, symbol: str) -> dict:
        ticker = self._validate_symbol(symbol)
        if not self.api_key:
            return self._not_configured(ticker, "Company profile")

        records = await self._get_list(
            "profile",
            {"symbol": ticker},
            "company profile",
        )
        matching = [
            row for row in records
            if str(row.get("symbol", "")).strip().upper() == ticker
        ]
        if len(matching) > 1:
            raise FMPProviderError("FMP returned duplicate company profile records.")
        if not matching:
            return {
                "status": "no_records",
                "provider": "Financial Modeling Prep",
                "requested_symbol": ticker,
                "profile": None,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            }
        return {
            "status": "available",
            "provider": "Financial Modeling Prep",
            "requested_symbol": ticker,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "profile": matching[0],
        }

    async def get_stock_news(self, symbol: str, limit: int = 10) -> dict:
        ticker = self._validate_symbol(symbol)
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
            raise ValueError("limit must be an integer between 1 and 50")
        if not self.api_key:
            return {
                **self._not_configured(ticker, "Company news"),
                "items": [],
            }

        records = await self._get_list(
            "news/stock",
            {"symbols": ticker, "page": 0, "limit": limit},
            "company news",
        )
        # Never display a different symbol's result as company-specific news.
        matching = [
            row for row in records
            if str(row.get("symbol", "")).strip().upper() == ticker
            and row.get("title")
            and row.get("url")
        ]
        matching.sort(
            key=lambda row: str(row.get("publishedDate") or ""),
            reverse=True,
        )
        return {
            "status": "available" if matching else "no_records",
            "provider": "Financial Modeling Prep",
            "requested_symbol": ticker,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "items": matching[:limit],
        }
