import os
import pytest

# Keep this test deterministic and prevent accidental use of deployment credentials.
os.environ.pop("MONGO_URL", None)
os.environ.pop("DB_NAME", None)
os.environ.pop("FMP_API_KEY", None)

from fastapi.testclient import TestClient

from server import app

client = TestClient(app)


def test_health_reports_degraded_without_database_instead_of_claiming_ready():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "not_configured"
    assert body["market_data_delay_status"] == "unknown"


def test_provider_status_does_not_claim_fmp_is_connected():
    response = client.get("/api/providers")
    assert response.status_code == 200
    body = response.json()
    fmp = next(provider for provider in body["providers"] if provider["id"] == "fmp")
    assert fmp["configured"] is False
    assert fmp["indian_symbol_coverage"] == "not_verified"


def test_portfolios_route_does_not_serve_unverified_public_holdings():
    response = client.get("/api/portfolios")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_integrated"
    assert body["portfolios"] == []


def test_mutual_fund_route_does_not_serve_static_performance_data():
    response = client.get("/api/mutual-funds")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_integrated"
    assert body["items"] == []


def test_recommendation_route_is_disabled_until_risk_controls_exist():
    response = client.post("/api/recommend", json={"amount": 100000, "risk": "high"})
    assert response.status_code == 501


def test_dcf_endpoint_validates_and_returns_explicit_input_based_result():
    response = client.post(
        "/api/valuation/dcf",
        json={
            "free_cash_flows": [100, 110],
            "wacc": 0.10,
            "terminal_growth_rate": 0.02,
            "cash_and_equivalents": 50,
            "total_debt": 20,
            "minority_interest": 0,
            "shares_outstanding": 10,
            "market_price": 120,
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "calculated_from_user_inputs"
    assert response.json()["currency"] == "INR"


def test_dcf_endpoint_rejects_invalid_growth_assumption():
    response = client.post(
        "/api/valuation/dcf",
        json={
            "free_cash_flows": [100],
            "wacc": 0.08,
            "terminal_growth_rate": 0.08,
            "cash_and_equivalents": 0,
            "total_debt": 0,
            "minority_interest": 0,
            "shares_outstanding": 10,
        },
    )
    assert response.status_code == 422


def test_three_statement_endpoint_returns_balanced_projection():
    response = client.post(
        "/api/models/three-statement",
        json={
            "years": 1,
            "historical": {
                "income_statement": {"revenue": 500},
                "balance_sheet": {
                    "cash": 100,
                    "accounts_receivable": 100,
                    "inventory": 50,
                    "other_current_assets": 10,
                    "ppe_net": 200,
                    "other_non_current_assets": 40,
                    "accounts_payable": 70,
                    "accrued_liabilities": 20,
                    "short_term_debt": 30,
                    "long_term_debt": 80,
                    "other_liabilities": 20,
                    "share_capital": 100,
                    "retained_earnings": 150,
                    "other_equity": 30,
                },
            },
            "assumptions": {
                "revenue_growth": 0.10,
                "gross_margin": 0.40,
                "ebitda_margin": 0.18,
                "da_pct_revenue": 0.04,
                "capex_pct_revenue": 0.05,
                "ar_pct_revenue": 0.20,
                "inventory_pct_cogs": 0.20,
                "other_current_assets_pct_revenue": 0.02,
                "ap_pct_cogs": 0.25,
                "accrued_liabilities_pct_revenue": 0.04,
                "tax_rate": 0.25,
                "interest_rate": 0.08,
                "debt_issuance": 0,
                "debt_repayment": 5,
                "dividend_payout_ratio": 0.20,
            },
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "calculated_from_user_inputs"
    projection = body["projections"][0]
    assert projection["checks"]["balance_sheet_balances"] is True
    assert projection["checks"]["cash_roll_forward_balances"] is True



def test_comparable_valuation_endpoint_returns_peer_median_calculation():
    response = client.post(
        "/api/valuation/comparable",
        json={
            "company_metrics": {
                "eps": 20,
                "book_value_per_share": 100,
                "ebitda_crore": 500,
                "revenue_crore": 2000,
                "net_debt_crore": 300,
                "shares_outstanding_crore": 100,
            },
            "peer_multiples": {
                "pe": [10, 12, 14],
                "pb": [2, 3, 4],
                "ev_ebitda": [8, 10, 12],
                "ev_sales": [1, 2, 3],
            },
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "calculated_from_user_inputs"
    assert body["results"]["pe"]["peer_median_multiple"] == 12
    assert body["results"]["pe"]["implied_value_per_share_inr"] == 240



def test_market_overview_computes_breadth_only_from_available_provider_quotes(monkeypatch):
    import server

    def fake_quotes(symbols):
        values = []
        for index, symbol in enumerate(symbols):
            change = 2.0 if index == 0 else (-1.0 if index == 1 else 0.0)
            values.append({
                "symbol": symbol,
                "available": index < 3,
                "price": 100.0 if index < 3 else None,
                "change_pct": change if index < 3 else None,
                "retrieved_at": "2026-12-17T07:00:00+00:00",
                "source": "test provider" if index < 3 else None,
            })
        return values

    monkeypatch.setattr(server, "get_quotes", fake_quotes)
    response = client.get("/api/market/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["available_quotes"] == 3
    assert body["advancers"] == 1
    assert body["decliners"] == 1
    assert body["unchanged"] == 1
    assert body["breadth"] == 0.5
    assert body["unavailable_quotes"] == body["universe_size"] - 3
    assert body["delay_status"] == "unknown"



def test_user_workspace_routes_report_unconfigured_database():
    assert client.get("/api/watchlists").status_code == 503
    assert client.get("/api/paper-portfolios").status_code == 503
    assert client.post("/api/auth/register", json={
        "email": "student@example.com",
        "password": "a-long-safe-password-123",
    }).status_code == 503


def test_workspace_position_schema_rejects_non_positive_shares():
    from server import PaperPositionRequest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        PaperPositionRequest(symbol="TCS.NS", shares=0, average_cost=100)
