import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, fmtNum } from "@/lib/api";
import { Calculator, Play, AlertTriangle } from "lucide-react";

const balanceFields = [
  ["cash", "Cash and equivalents"],
  ["accounts_receivable", "Accounts receivable"],
  ["inventory", "Inventory"],
  ["other_current_assets", "Other current assets"],
  ["ppe_net", "Net property, plant and equipment"],
  ["other_non_current_assets", "Other non-current assets"],
  ["accounts_payable", "Accounts payable"],
  ["accrued_liabilities", "Accrued liabilities"],
  ["short_term_debt", "Short-term debt"],
  ["long_term_debt", "Long-term debt"],
  ["other_liabilities", "Other liabilities"],
  ["share_capital", "Share capital"],
  ["retained_earnings", "Retained earnings"],
  ["other_equity", "Other equity"],
];

const percentageFields = [
  ["revenue_growth", "Revenue growth", "Growth"],
  ["gross_margin", "Gross margin", "Income statement"],
  ["ebitda_margin", "EBITDA margin", "Income statement"],
  ["da_pct_revenue", "D&A as % of revenue", "Income statement"],
  ["capex_pct_revenue", "Capital expenditure as % of revenue", "Cash flow"],
  ["ar_pct_revenue", "Receivables as % of revenue", "Working capital"],
  ["inventory_pct_cogs", "Inventory as % of COGS", "Working capital"],
  ["other_current_assets_pct_revenue", "Other current assets as % of revenue", "Working capital"],
  ["ap_pct_cogs", "Payables as % of COGS", "Working capital"],
  ["accrued_liabilities_pct_revenue", "Accrued liabilities as % of revenue", "Working capital"],
  ["tax_rate", "Tax rate", "Rates"],
  ["interest_rate", "Interest rate on average debt", "Rates"],
  ["dividend_payout_ratio", "Dividend payout ratio", "Rates"],
];

const moneyAssumptions = [
  ["debt_issuance", "New long-term debt per year"],
  ["debt_repayment", "Long-term debt repayment per year"],
];

const initialValues = {
  revenue: "",
  years: "5",
  ...Object.fromEntries(balanceFields.map(([key]) => [key, ""])),
  ...Object.fromEntries(percentageFields.map(([key]) => [key, ""])),
  ...Object.fromEntries(moneyAssumptions.map(([key]) => [key, ""])),
};

function NumberField({ label, value, onChange, suffix, required = true }) {
  return (
    <label className="block min-w-0">
      <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</span>
      <div className="flex items-center mt-1 border border-border bg-[#09090B] focus-within:border-amber">
        <input
          type="number"
          step="any"
          value={value}
          required={required}
          onChange={(event) => onChange(event.target.value)}
          className="w-full min-w-0 bg-transparent px-3 py-2 mono text-sm text-zinc-100 outline-none"
        />
        {suffix && <span className="pr-3 mono text-[10px] text-zinc-600">{suffix}</span>}
      </div>
    </label>
  );
}

export default function ModelBuilder() {
  const navigate = useNavigate();
  const [values, setValues] = useState(initialValues);
  const [years, setYears] = useState("5");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const setField = (key, value) => {
    setValues((current) => ({ ...current, [key]: value }));
  };

  const numeric = (key) => {
    const value = values[key];
    if (value === "" || value === null || value === undefined) {
      throw new Error(`Enter a value for ${key.replaceAll("_", " ")}.`);
    }
    const parsed = Number(value);
    if (!Number.isFinite(parsed)) {
      throw new Error(`Enter a valid number for ${key.replaceAll("_", " ")}.`);
    }
    return parsed;
  };

  const percentage = (key) => numeric(key) / 100;

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const yearCount = Number(years);
      if (!Number.isInteger(yearCount) || yearCount < 1 || yearCount > 10) {
        throw new Error("Forecast horizon must be between 1 and 10 years.");
      }
      const balanceSheet = Object.fromEntries(
        balanceFields.map(([key]) => [key, numeric(key)])
      );
      const assumptions = {
        revenue_growth: percentage("revenue_growth"),
        gross_margin: percentage("gross_margin"),
        ebitda_margin: percentage("ebitda_margin"),
        da_pct_revenue: percentage("da_pct_revenue"),
        capex_pct_revenue: percentage("capex_pct_revenue"),
        ar_pct_revenue: percentage("ar_pct_revenue"),
        inventory_pct_cogs: percentage("inventory_pct_cogs"),
        other_current_assets_pct_revenue: percentage("other_current_assets_pct_revenue"),
        ap_pct_cogs: percentage("ap_pct_cogs"),
        accrued_liabilities_pct_revenue: percentage("accrued_liabilities_pct_revenue"),
        tax_rate: percentage("tax_rate"),
        interest_rate: percentage("interest_rate"),
        debt_issuance: numeric("debt_issuance"),
        debt_repayment: numeric("debt_repayment"),
        dividend_payout_ratio: percentage("dividend_payout_ratio"),
      };
      const response = await api.post("/models/three-statement", {
        years: yearCount,
        historical: {
          income_statement: { revenue: numeric("revenue") },
          balance_sheet: balanceSheet,
        },
        assumptions,
      });
      setResult(response.data);
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
        requestError?.message ||
        "The model could not be calculated."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="model-builder-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber flex items-center gap-2">
          <Calculator className="w-3 h-3" /> FINANCIAL MODELLING
        </div>
        <div className="text-3xl mt-2 text-zinc-100">Three-Statement Model</div>
        <p className="text-sm text-zinc-500 mt-2 max-w-3xl">
          Build an annual forecast from a historical opening balance sheet and your own operating assumptions.
          All monetary fields are INR crore. Percentage fields are entered as percentages, not decimals.
        </p>
        <div className="mt-3 mono text-[10px] text-zinc-600">
          MANUAL INPUTS · NO COMPANY FIGURES ARE AUTO-FILLED · FORECAST HORIZON: 1–10 YEARS
        </div>
      </div>

      <form onSubmit={submit}>
        <div className="p-6 border-b border-border">
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <div>
              <div className="mono text-[10px] uppercase tracking-widest text-amber">01 / Historical starting point</div>
              <div className="text-lg text-zinc-100 mt-1">Reported base-year inputs</div>
            </div>
            <label className="mono text-[10px] uppercase tracking-widest text-zinc-500">
              Forecast years
              <select value={years} onChange={(event) => setYears(event.target.value)} className="ml-3 bg-[#09090B] border border-border px-3 py-2 text-zinc-100">
                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((year) => <option key={year} value={year}>{year}</option>)}
              </select>
            </label>
          </div>
          <div className="mt-5 max-w-xs">
            <NumberField label="Historical revenue · INR crore" value={values.revenue} onChange={(v) => setField("revenue", v)} suffix="₹ Cr" />
          </div>

          <div className="mono text-[10px] uppercase tracking-widest text-zinc-500 mt-7 mb-3">Opening balance sheet · INR crore</div>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
            {balanceFields.map(([key, label]) => (
              <NumberField key={key} label={label} value={values[key]} onChange={(v) => setField(key, v)} suffix="₹ Cr" />
            ))}
          </div>
        </div>

        <div className="p-6 border-b border-border">
          <div className="mono text-[10px] uppercase tracking-widest text-amber">02 / Forecast assumptions</div>
          <div className="text-lg text-zinc-100 mt-1">Operating and financing assumptions</div>
          <p className="text-xs text-zinc-500 mt-1">A single assumption is applied to each forecast year. Enter 12 for 12%, not 0.12.</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3 mt-5">
            {percentageFields.map(([key, label]) => (
              <NumberField key={key} label={label} value={values[key]} onChange={(v) => setField(key, v)} suffix="%" />
            ))}
            {moneyAssumptions.map(([key, label]) => (
              <NumberField key={key} label={label} value={values[key]} onChange={(v) => setField(key, v)} suffix="₹ Cr / year" />
            ))}
          </div>
        </div>

        <div className="p-6 flex items-center justify-between gap-4 flex-wrap">
          <p className="text-xs text-zinc-500 max-w-2xl">
            The opening balance sheet must balance. Tax-loss carryforwards, lease schedules and automatic funding for negative cash are not included in this simplified model.
          </p>
          <button
            type="submit"
            disabled={loading}
            className="flex items-center gap-2 bg-amber text-black px-5 py-3 mono text-xs tracking-widest disabled:opacity-50"
            style={{ background: "#FF9800" }}
            data-testid="run-three-statement"
          >
            <Play className="w-3 h-3" /> {loading ? "CALCULATING…" : "CALCULATE MODEL"}
          </button>
        </div>
      </form>

      {error && (
        <div className="mx-6 mb-6 border border-red-900/70 bg-red-950/20 p-4 text-sm text-red-300" role="alert">
          {error}
        </div>
      )}

      {result && (
        <div className="border-t border-border" data-testid="model-results">
          <div className="p-6">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">03 / Model output</div>
            <div className="text-xl text-zinc-100 mt-1">Forecast statements</div>
            <p className="text-xs text-zinc-500 mt-2">
              Calculated from your inputs · INR crore · Not linked to company filings
            </p>
          </div>
          <div className="px-6 pb-5">
            <button
              type="button"
              onClick={() => {
                const last = result.projections[result.projections.length - 1];
                const taxRate = result.assumptions.tax_rate;
                const freeCashFlows = result.projections.map((row) => {
                  // The simplified model gives no tax shield in a loss-making forecast year.
                  const marginalTaxRate = row.income_statement.profit_before_tax > 0 ? taxRate : 0;
                  return row.cash_flow_statement.cash_from_operations
                    - row.cash_flow_statement.capital_expenditure
                    + row.income_statement.interest_expense * (1 - marginalTaxRate);
                });
                const totalDebt = last.balance_sheet.short_term_debt + last.balance_sheet.long_term_debt;
                navigate("/valuation", {
                  state: {
                    freeCashFlows,
                    cashAndEquivalents: last.balance_sheet.cash,
                    totalDebt,
                    source: "Three-statement model output",
                  },
                });
              }}
              className="flex items-center gap-2 bg-amber text-black px-5 py-3 mono text-xs tracking-widest"
              style={{ background: "#FF9800" }}
              data-testid="send-model-to-dcf"
            >
              OPEN DCF WITH MODEL FCFF →
            </button>
            <p className="text-[10px] text-zinc-600 mt-2">
              FCFF is derived from projected cash from operations minus capex plus after-tax interest. Review the imported cash and debt values, then enter WACC, terminal growth and shares outstanding on the valuation page.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full mono text-xs min-w-[900px]">
              <thead>
                <tr className="border-y border-border text-zinc-500 text-[10px] uppercase">
                  <th className="p-3 text-left">Forecast year</th>
                  <th className="p-3 text-right">Revenue</th>
                  <th className="p-3 text-right">EBITDA</th>
                  <th className="p-3 text-right">Net income</th>
                  <th className="p-3 text-right">CFO</th>
                  <th className="p-3 text-right">Capex</th>
                  <th className="p-3 text-right">Closing cash</th>
                  <th className="p-3 text-right">Total assets</th>
                  <th className="p-3 text-right">Liabilities + equity</th>
                  <th className="p-3 text-right">BS check</th>
                </tr>
              </thead>
              <tbody>
                {result.projections.map((row) => (
                  <tr key={row.forecast_year} className="border-b border-border">
                    <td className="p-3 text-amber">{row.forecast_year}</td>
                    <td className="p-3 text-right">{fmtNum(row.income_statement.revenue, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.income_statement.ebitda, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.income_statement.net_income, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.cash_flow_statement.cash_from_operations, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.cash_flow_statement.capital_expenditure, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.cash_flow_statement.closing_cash, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.balance_sheet.total_assets, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.balance_sheet.total_liabilities_and_equity, 2)}</td>
                    <td className={`p-3 text-right ${row.checks.balance_sheet_balances ? "text-pos" : "text-neg"}`}>{fmtNum(row.checks.balance_sheet_difference, 6)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-3">
            {result.projections.map((row) => (
              <div key={row.forecast_year} className="border border-border p-4">
                <div className="mono text-[10px] uppercase text-amber">{row.forecast_year} · Validation</div>
                <div className="mt-3 flex justify-between text-xs">
                  <span className="text-zinc-500">Balance sheet</span>
                  <span className={row.checks.balance_sheet_balances ? "text-pos" : "text-neg"}>{row.checks.balance_sheet_balances ? "BALANCED" : "CHECK FAILED"}</span>
                </div>
                <div className="mt-2 flex justify-between text-xs">
                  <span className="text-zinc-500">Cash flow roll-forward</span>
                  <span className={row.checks.cash_roll_forward_balances ? "text-pos" : "text-neg"}>{row.checks.cash_roll_forward_balances ? "MATCHED" : "CHECK FAILED"}</span>
                </div>
                {row.checks.funding_shortfall && (
                  <div className="mt-3 flex gap-2 text-xs text-amber"><AlertTriangle className="w-3 h-3" /> Closing cash is negative; additional funding has not been assumed.</div>
                )}
              </div>
            ))}
          </div>
          <details className="border-t border-border p-6">
            <summary className="cursor-pointer mono text-[10px] uppercase tracking-widest text-zinc-400">View calculation methodology and limitations</summary>
            <ul className="mt-4 space-y-2 text-xs text-zinc-500 list-disc pl-5">
              {result.methodology_notes.map((note) => <li key={note}>{note}</li>)}
            </ul>
          </details>
        </div>
      )}
    </div>
  );
}
