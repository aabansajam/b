import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from finance_routes import router
from providers import fmp


app = FastAPI()
app.include_router(router)
client = TestClient(app)


class FinancialApiTests(unittest.TestCase):
    def test_dcf_endpoint_matches_expected_formula(self):
        response = client.post("/valuation/dcf", json={
            "free_cash_flows": [100, 110],
            "wacc": 0.10,
            "terminal_growth": 0.03,
            "cash": 20,
            "debt": 10,
            "shares_outstanding": 10,
            "current_price": 25,
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        expected_ev = 100 / 1.1 + 110 / (1.1 ** 2) + (110 * 1.03 / (0.10 - 0.03)) / (1.1 ** 2)
        self.assertAlmostEqual(data["enterprise_value"], expected_ev, places=7)
        self.assertAlmostEqual(data["equity_value"], expected_ev + 10, places=7)

    def test_dcf_endpoint_rejects_invalid_terminal_relationship(self):
        response = client.post("/valuation/dcf", json={
            "free_cash_flows": [100],
            "wacc": 0.04,
            "terminal_growth": 0.04,
            "cash": 0,
            "debt": 0,
            "shares_outstanding": 10,
        })
        self.assertEqual(response.status_code, 422)

    def test_three_statement_endpoint_rejects_missing_opening_fields(self):
        response = client.post("/models/three-statement", json={
            "opening_balance_sheet": {"cash": 10},
            "revenue_base": 100,
            "assumptions": {"revenue_growth": [0.1]},
        })
        self.assertEqual(response.status_code, 422)

    def test_ratios_endpoint_preserves_undefined_ratios(self):
        response = client.post("/finance/ratios", json={
            "facts": {"revenue": 100, "ebitda": 25, "pat": 0, "total_equity": 0}
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()["ratios"]
        self.assertAlmostEqual(data["ebitda_margin"], 0.25)
        self.assertIsNone(data["roe"])
        self.assertIsNone(data["pe"])

    def test_fmp_symbol_resolution_keeps_requested_exchange(self):
        with patch.object(fmp, "_request", return_value=[
            {"symbol": "RELIANCE.NS", "exchange": "NSE"},
            {"symbol": "RELIANCE.BO", "exchange": "BSE"},
        ]):
            listing = fmp.resolve_indian_symbol("RELIANCE.NS")
        self.assertEqual(listing["exchange"], "NSE")
        self.assertEqual(listing["symbol"], "RELIANCE.NS")


    def test_fmp_company_search_filters_to_indian_exchanges(self):
        with patch.object(fmp, "_request", return_value=[
            {"symbol": "RELIANCE", "name": "Reliance Industries", "exchange": "National Stock Exchange", "exchangeShortName": "NSE", "currency": "INR"},
            {"symbol": "RELIANCE", "name": "Reliance Industries US ADR", "exchangeShortName": "NYSE", "currency": "USD"},
            {"symbol": "500325", "name": "Reliance Industries", "exchangeShortName": "BSE", "currency": "INR"},
        ]):
            matches = fmp.search_indian_symbols("Reliance", limit=10)
        self.assertEqual([row["exchange"] for row in matches], ["NSE", "BSE"])
        self.assertEqual(matches[0]["symbol"], "RELIANCE.NS")
        self.assertEqual(matches[1]["symbol"], "500325.BO")

    def test_fmp_statement_parser_preserves_periods_and_null_facts(self):
        table = fmp._statement_table([
            {"symbol": "RELIANCE.NS", "date": "2025-03-31", "reportedCurrency": "INR",
             "period": "FY", "revenue": 1000, "netIncome": 100},
            {"symbol": "RELIANCE.NS", "date": "2024-03-31", "reportedCurrency": "INR",
             "period": "FY", "revenue": 900, "netIncome": None},
        ])
        self.assertEqual(table["periods"], ["2025-03-31", "2024-03-31"])
        revenue = next(row for row in table["line_items"] if row["line_item"] == "revenue")
        self.assertEqual(revenue["values"], [1000, 900])
        self.assertEqual(table["period_metadata"][0]["reported_currency"], "INR")


if __name__ == "__main__":
    unittest.main()
