"""Financial Modeling Prep adapter.

The adapter preserves provider fields and filing metadata as returned. It does not
normalise scale or currency without an explicit, validated unit contract.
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
                "status": "not_configured",
                "provider": "Financial Modeling Prep",
                "requested_symbol": ticker,
                "period_type": period,
                "records": {},
                "message": "FMP_API_KEY is not configured on the server.",
            }

        retrieved_at = datetime.now(timezone.utc).isoformat()
        statements = {}
        async with httpx.AsyncClient(
            timeout=20.0,
            transport=self.transport,
        ) as client:
            for statement_name, endpoint in self.STATEMENT_ENDPOINTS.items():
                try:
                    response = await client.get(
                        f"{self.base_url}/{endpoint}",
                        params={
                            "symbol": ticker,
                            "period": period,
                            "limit": limit,
                            "apikey": self.api_key,
                        },
                    )
                except httpx.RequestError as exc:
                    raise FMPProviderError(
                        f"FMP {statement_name} request failed: {type(exc).__name__}"
                    )

                if response.status_code == 401:
                    raise FMPProviderError(
                        "FMP rejected the configured API key.", status_code=502
                    )
                if response.status_code == 429:
                    raise FMPProviderError(
                        "FMP rate limit reached. Retry later.", status_code=429
                    )
                if response.status_code >= 400:
                    raise FMPProviderError(
                        f"FMP {statement_name} endpoint returned HTTP {response.status_code}."
                    )

                try:
                    payload = response.json()
                except ValueError:
                    raise FMPProviderError(
                        f"FMP {statement_name} endpoint returned invalid JSON."
                    )

                if not isinstance(payload, list):
                    raise FMPProviderError(
                        f"FMP {statement_name} endpoint returned an unexpected response."
                    )

                # Do not accidentally attach another company's data to this ticker.
                for record in payload:
                    if not isinstance(record, dict):
                        raise FMPProviderError(
                            f"FMP {statement_name} endpoint returned an invalid record."
                        )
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
