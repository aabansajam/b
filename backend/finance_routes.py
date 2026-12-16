"""API endpoints for transparent, provider-independent financial calculations."""
import os
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from finance_engine import (
    FinancialInputError,
    calculate_dcf,
    calculate_financial_ratios,
    calculate_wacc,
    comparable_multiples,
    dcf_sensitivity,
    project_three_statement_model,
)
from financial_data import get_company_financials, get_company_profile

router = APIRouter()


class RatiosRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    facts: dict[str, float | None]


class ThreeStatementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opening_balance_sheet: dict[str, float]
    revenue_base: float = Field(ge=0)
    assumptions: dict[str, Any]


class DCFRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    free_cash_flows: list[float] = Field(min_length=1, max_length=10)
    wacc: float
    terminal_growth: float
    cash: float = Field(ge=0)
    debt: float = Field(ge=0)
    shares_outstanding: float = Field(gt=0)
    minority_interest: float = Field(default=0, ge=0)
    current_price: float | None = Field(default=None, gt=0)


class WACCRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cost_of_equity: float
    cost_of_debt: float
    tax_rate: float
    market_value_equity: float = Field(ge=0)
    market_value_debt: float = Field(ge=0)


class MultiplesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    market_cap: float | None = None
    enterprise_value: float | None = None
    revenue: float | None = None
    ebitda: float | None = None
    pat: float | None = None
    book_equity: float | None = None


def _validated(callable_, *args, **kwargs):
    try:
        return callable_(*args, **kwargs)
    except FinancialInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/providers/status")
async def provider_status():
    return {
        "providers": [
            {
                "name": "Yahoo Finance via yfinance",
                "configured": True,
                "adapter_implemented": True,
                "status": "unofficial adapter; availability and delay vary",
                "api_key_required": False,
                "exchange_certified": False,
                "use": "Historical prices and best-effort company statements/profile",
            },
            {
                "name": "Financial Modeling Prep",
                "configured": bool(os.getenv("FMP_API_KEY")),
                "status": "credentials_present_adapter_not_implemented" if os.getenv("FMP_API_KEY") else "credentials_required",
                "adapter_implemented": False,
                "api_key_required": True,
                "use": "Potential structured statements; FMP states Indian-stock access requires its Ultimate plan",
            },
            {
                "name": "Alpha Vantage",
                "configured": bool(os.getenv("ALPHA_VANTAGE_API_KEY")),
                "status": "credentials_present_adapter_not_implemented" if os.getenv("ALPHA_VANTAGE_API_KEY") else "credentials_required",
                "adapter_implemented": False,
                "api_key_required": True,
                "use": "Potential market data; only documented BSE examples have been verified so far",
            },
            {
                "name": "NSE/BSE official disclosures",
                "configured": False,
                "status": "not_integrated",
                "api_key_required": False,
                "use": "Primary verification source to be implemented with allowed access and licensing",
            },
        ]
    }


@router.get("/stocks/{symbol}/profile")
async def company_profile(symbol: str):
    return get_company_profile(symbol.upper())


@router.get("/stocks/{symbol}/financials")
async def company_financials(symbol: str, frequency: str = Query(default="annual", pattern="^(annual|quarterly)$")):
    return get_company_financials(symbol.upper(), frequency)


@router.post("/finance/ratios")
async def financial_ratios(payload: RatiosRequest):
    return {"ratios": _validated(calculate_financial_ratios, payload.facts),
            "classification": "calculated from user-supplied facts; not independently sourced"}


@router.post("/models/three-statement")
async def three_statement(payload: ThreeStatementRequest):
    return _validated(project_three_statement_model, opening_balance_sheet=payload.opening_balance_sheet,
                      revenue_base=payload.revenue_base, assumptions=payload.assumptions)


@router.post("/valuation/wacc")
async def wacc(payload: WACCRequest):
    value = _validated(calculate_wacc, **payload.model_dump())
    return {"wacc": value, "unit": "decimal", "formula": "Ke × E/(E+D) + Kd × (1−tax) × D/(E+D)"}


@router.post("/valuation/dcf")
async def dcf(payload: DCFRequest):
    return _validated(calculate_dcf, **payload.model_dump())


@router.post("/valuation/dcf/sensitivity")
async def dcf_sensitivity_endpoint(payload: dict[str, Any]):
    try:
        return {"sensitivity": dcf_sensitivity(
            free_cash_flows=payload["free_cash_flows"],
            wacc_values=payload["wacc_values"],
            growth_values=payload["growth_values"],
            cash=payload["cash"], debt=payload["debt"],
            shares_outstanding=payload["shares_outstanding"],
            minority_interest=payload.get("minority_interest", 0),
        )}
    except (KeyError, TypeError, FinancialInputError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/valuation/multiples")
async def multiples(payload: MultiplesRequest):
    return _validated(comparable_multiples, **payload.model_dump())
