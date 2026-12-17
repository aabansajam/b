import React, { useEffect, useMemo, useState } from "react";
import { api, fmtNum } from "@/lib/api";
import { FileText, RefreshCw } from "lucide-react";

const statementDefinitions = {
  income: {
    label: "Income statement",
    rows: [
      ["revenue", "Revenue"],
      ["costOfRevenue", "Cost of revenue"],
      ["grossProfit", "Gross profit"],
      ["researchAndDevelopmentExpenses", "Research and development"],
      ["sellingGeneralAndAdministrativeExpenses", "Selling, general and administration"],
      ["operatingExpenses", "Operating expenses"],
      ["operatingIncome", "Operating income / EBIT"],
      ["interestExpense", "Interest expense"],
      ["incomeBeforeTax", "Income before tax"],
      ["incomeTaxExpense", "Income tax expense"],
      ["netIncome", "Net income"],
      ["eps", "EPS"],
      ["epsDiluted", "Diluted EPS"],
    ],
  },
  balance: {
    label: "Balance sheet",
    rows: [
      ["cashAndCashEquivalents", "Cash and cash equivalents"],
      ["shortTermInvestments", "Short-term investments"],
      ["netReceivables", "Net receivables"],
      ["inventory", "Inventory"],
      ["totalCurrentAssets", "Total current assets"],
      ["propertyPlantEquipmentNet", "Net property, plant and equipment"],
      ["goodwill", "Goodwill"],
      ["totalAssets", "Total assets"],
      ["accountPayables", "Accounts payable"],
      ["shortTermDebt", "Short-term debt"],
      ["longTermDebt", "Long-term debt"],
      ["totalCurrentLiabilities", "Total current liabilities"],
      ["totalLiabilities", "Total liabilities"],
      ["totalStockholdersEquity", "Shareholders' equity"],
      ["totalLiabilitiesAndStockholdersEquity", "Total liabilities and equity"],
    ],
  },
  cash_flow: {
    label: "Cash flow statement",
    rows: [
      ["netIncome", "Net income"],
      ["depreciationAndAmortization", "Depreciation and amortisation"],
      ["stockBasedCompensation", "Share-based compensation"],
      ["changeInWorkingCapital", "Change in working capital"],
      ["netCashProvidedByOperatingActivities", "Cash from operating activities"],
      ["capitalExpenditure", "Capital expenditure"],
      ["netCashUsedForInvestingActivites", "Cash used in investing activities"],
      ["debtRepayment", "Debt repayment"],
      ["commonStockIssued", "Common stock issued"],
      ["dividendsPaid", "Dividends paid"],
      ["netCashUsedProvidedByFinancingActivities", "Cash from financing activities"],
      ["freeCashFlow", "Free cash flow"],
    ],
  },
};

function rawValue(value, currency) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number" && Number.isFinite(value)) {
    return `${currency ? currency + " " : ""}${fmtNum(value, 2)}`;
  }
  return String(value);
}

export default function FinancialStatements({ symbol }) {
  const [period, setPeriod] = useState("annual");
  const [activeStatement, setActiveStatement] = useState("income");
  const [limit, setLimit] = useState("5");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setResult(null);
    setError("");
  }, [symbol]);

  const loadStatements = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const response = await api.get(
        `/companies/${encodeURIComponent(symbol)}/financial-statements`,
        { params: { period, limit: Number(limit) } }
      );
      setResult(response.data);
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
        requestError?.message ||
        "Financial statements could not be retrieved."
      );
    } finally {
      setLoading(false);
    }
  };

  const records = result?.statements?.[activeStatement]?.records || [];
  const fields = statementDefinitions[activeStatement].rows;
  const availableRows = useMemo(
    () => fields.filter(([key]) => records.some((record) => record[key] !== null && record[key] !== undefined)),
    [fields, records]
  );

  return (
    <section className="border-b border-border" data-testid="financial-statements-panel">
      <div className="section-header">
        <span className="flex items-center gap-2"><FileText className="w-3 h-3" /> // REPORTED FINANCIAL STATEMENTS</span>
        <span className="mono text-[10px] text-zinc-600">FMP PROVIDER ADAPTER</span>
      </div>
      <div className="p-6">
        <div className="flex flex-wrap gap-3 items-end">
          <label className="block">
            <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">Reporting period</span>
            <select value={period} onChange={(event) => setPeriod(event.target.value)} className="block mt-1 bg-[#09090B] border border-border px-3 py-2 mono text-xs text-zinc-100">
              <option value="annual">Annual</option>
              <option value="quarter">Quarterly</option>
            </select>
          </label>
          <label className="block">
            <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">Periods</span>
            <select value={limit} onChange={(event) => setLimit(event.target.value)} className="block mt-1 bg-[#09090B] border border-border px-3 py-2 mono text-xs text-zinc-100">
              {[4, 5, 8, 12, 20].map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          </label>
          <button type="button" onClick={loadStatements} disabled={loading} className="flex items-center gap-2 px-4 py-2 bg-amber text-black mono text-xs tracking-widest disabled:opacity-50" style={{ background: "#FF9800" }} data-testid="load-financial-statements">
            <RefreshCw className={`w-3 h-3 ${loading ? "animate-spin" : ""}`} />
            {loading ? "RETRIEVING…" : "LOAD STATEMENTS"}
          </button>
        </div>

        <p className="text-[11px] text-zinc-500 mt-4 max-w-4xl">
          Financial Modeling Prep is an external data source. Statements are shown in the provider-reported currency and raw scale; this application does not yet verify or convert source values into INR crore. Confirm the issuer, reporting basis and original filing before using figures in a model.
        </p>

        {error && <div className="mt-4 p-3 border border-red-900/70 bg-red-950/20 text-sm text-red-300" role="alert">{error}</div>}

        {result?.status === "not_configured" && (
          <div className="mt-4 border border-border p-4">
            <div className="mono text-xs text-amber">PROVIDER NOT CONFIGURED</div>
            <p className="text-sm text-zinc-300 mt-2">{result.message}</p>
            <p className="text-xs text-zinc-500 mt-2">An administrator must configure the FMP_API_KEY server-side. Do not put it in frontend environment variables.</p>
          </div>
        )}

        {result && result.status !== "not_configured" && (
          <div className="mt-5">
            <div className="flex flex-wrap justify-between gap-2 mono text-[10px] text-zinc-500">
              <span>REQUESTED SYMBOL: {result.requested_symbol} · PERIOD: {result.period_type}</span>
              <span>RETRIEVED: {result.retrieved_at || "UNKNOWN"}</span>
            </div>
            <div className="flex flex-wrap gap-2 mt-4">
              {Object.entries(statementDefinitions).map(([key, definition]) => {
                const status = result.statements?.[key]?.status;
                return (
                  <button key={key} onClick={() => setActiveStatement(key)} className={`px-3 py-2 mono text-[10px] tracking-widest border ${activeStatement === key ? "border-amber text-amber bg-amber-faint" : "border-border text-zinc-500"}`}>
                    {definition.label.toUpperCase()} {status === "available" ? "·" : ""}
                  </button>
                );
              })}
            </div>

            {records.length > 0 ? (
              <div className="overflow-x-auto mt-4 border border-border">
                <table className="w-full min-w-[650px] mono text-xs">
                  <thead>
                    <tr className="border-b border-border text-[10px] uppercase text-zinc-500">
                      <th className="text-left p-3">Metric · Provider raw field</th>
                      {records.map((record, index) => <th key={record.date || index} className="text-right p-3">{record.date || record.calendarYear || `Period ${index+1}`}
                        <div className="text-zinc-600">{record.period || record.calendarYear || ""}</div>
                        {record.filingDate && <div className="text-zinc-600">Filed {record.filingDate}</div>}
                        {(record.link || record.finalLink) && <a href={record.link || record.finalLink} target="_blank" rel="noreferrer" className="text-amber underline block mt-1">Source filing</a>}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-b border-border bg-[#0A0A0A]">
                      <td className="p-3 text-zinc-500">Currency / issuer</td>
                      {records.map((record, index) => <td key={record.date || index} className="text-right p-3 text-zinc-400">{record.reportedCurrency || "—"} · {record.symbol || "—"}</td>)}
                    </tr>
                    {availableRows.map(([key, label]) => (
                      <tr key={key} className="border-b border-border">
                        <td className="p-3 text-zinc-300">{label}<div className="text-[9px] text-zinc-600">{key}</div></td>
                        {records.map((record, index) => <td key={record.date || index} className="text-right p-3 text-zinc-100">{rawValue(record[key], record.reportedCurrency)}</td>)}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="mt-4 p-4 border border-border mono text-xs text-zinc-500">
                {result.status === "no_records" || result.statements?.[activeStatement]?.status === "no_records"
                  ? "No records were returned for this symbol and period."
                  : "This statement is unavailable from the configured provider."}
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
