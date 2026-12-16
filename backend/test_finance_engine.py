import unittest

from finance_engine import (
    FinancialInputError, calculate_dcf, calculate_financial_ratios, calculate_wacc,
    comparable_multiples, dcf_sensitivity, project_three_statement_model, safe_divide,
)


class FinancialEngineTests(unittest.TestCase):
    def test_safe_divide(self):
        self.assertIsNone(safe_divide(10, 0))
        self.assertIsNone(safe_divide(None, 2))
        self.assertEqual(safe_divide(10, 2), 5)

    def test_ratios_leave_unavailable_values_none(self):
        r = calculate_financial_ratios({"revenue": 100, "ebitda": 20, "pat": 10,
                                        "total_equity": 0, "current_liabilities": 0})
        self.assertAlmostEqual(r["ebitda_margin"], 0.2)
        self.assertIsNone(r["roe"])
        self.assertIsNone(r["current_ratio"])

    def test_dcf_against_independent_formula(self):
        r = calculate_dcf(free_cash_flows=[100, 110], wacc=0.10, terminal_growth=0.03,
                          cash=20, debt=10, shares_outstanding=10, current_price=25)
        expected_ev = 100 / 1.1 + 110 / (1.1 ** 2) + (110 * 1.03 / (0.10 - 0.03)) / (1.1 ** 2)
        self.assertAlmostEqual(r["enterprise_value"], expected_ev, places=8)
        self.assertAlmostEqual(r["equity_value"], expected_ev + 10, places=8)
        self.assertAlmostEqual(r["intrinsic_value_per_share"], (expected_ev + 10) / 10, places=8)
        self.assertAlmostEqual(r["margin_of_safety"], r["intrinsic_value_per_share"] / 25 - 1, places=8)

    def test_dcf_rejects_wacc_not_above_growth(self):
        with self.assertRaises(FinancialInputError):
            calculate_dcf(free_cash_flows=[10], wacc=0.05, terminal_growth=0.05,
                          cash=0, debt=0, shares_outstanding=1)

    def test_wacc(self):
        result = calculate_wacc(cost_of_equity=0.12, cost_of_debt=0.08, tax_rate=0.25,
                                market_value_equity=75, market_value_debt=25)
        self.assertAlmostEqual(result, 0.12 * 0.75 + 0.08 * 0.75 * 0.25)

    def test_three_statement_model_balances_and_links(self):
        opening = {"cash": 20, "net_working_capital": 10, "net_ppe": 50, "other_assets": 5,
                   "debt": 30, "other_liabilities": 10, "share_capital": 20, "retained_earnings": 25}
        assumptions = {"revenue_growth": [0.1, 0.1], "cogs_margin": 0.4, "opex_margin": 0.25,
                       "tax_rate": 0.25, "capex_pct_revenue": 0.08, "depreciation_pct_revenue": 0.03,
                       "nwc_pct_revenue": 0.1, "interest_rate": 0.08, "debt_draws": [5, 0],
                       "debt_repayments": [0, 5], "dividends": [1, 1], "equity_issuance": [2, 3]}
        m = project_three_statement_model(opening_balance_sheet=opening, revenue_base=100, assumptions=assumptions)
        self.assertTrue(all(x["balances"] for x in m["balance_sheet"]))
        self.assertAlmostEqual(m["balance_sheet"][0]["balance_difference"], 0, places=7)
        self.assertAlmostEqual(m["balance_sheet"][1]["share_capital"], 25, places=7)
        self.assertAlmostEqual(m["cash_flow_statement"][0]["closing_cash"], m["balance_sheet"][0]["cash"], places=7)
        self.assertAlmostEqual(m["income_statement"][0]["pat"], m["cash_flow_statement"][0]["pat"], places=7)

    def test_three_statement_rejects_unbalanced_opening_balance_sheet(self):
        opening = {"cash": 1, "net_working_capital": 1, "net_ppe": 1, "other_assets": 1,
                   "debt": 1, "other_liabilities": 1, "share_capital": 1, "retained_earnings": 1}
        with self.assertRaises(FinancialInputError):
            project_three_statement_model(opening_balance_sheet=opening, revenue_base=10,
                                           assumptions={"revenue_growth": [0.1]})

    def test_sensitivity_invalid_pair_is_none(self):
        rows = dcf_sensitivity(free_cash_flows=[100], wacc_values=[0.08, 0.12],
                               growth_values=[0.03, 0.1], cash=0, debt=0, shares_outstanding=1)
        self.assertEqual(len(rows), 4)
        self.assertIsNone(next(x for x in rows if x["wacc"] == 0.08 and x["terminal_growth"] == 0.1)["value_per_share"])

    def test_multiples_do_not_create_pe_for_losses(self):
        r = comparable_multiples(market_cap=100, enterprise_value=110, revenue=50,
                                 ebitda=0, pat=-5, book_equity=25)
        self.assertIsNone(r["pe"])
        self.assertIsNone(r["ev_ebitda"])
        self.assertAlmostEqual(r["pb"], 4)
        self.assertAlmostEqual(r["ev_sales"], 2.2)


if __name__ == "__main__":
    unittest.main()
