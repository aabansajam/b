import React, { useState } from "react";
import { useLocation } from "react-router-dom";
import { api, fmtNum } from "@/lib/api";
import { Calculator, Activity, AlertTriangle } from "lucide-react";

const blankDcf = {
  freeCashFlows: "",
  wacc: "",
  terminalGrowth: "",
  cash: "",
  debt: "",
  minority: "",
  shares: "",
  marketPrice: "",
};

const blankComparable = {
  eps: "",
  bookValuePerShare: "",
  ebitda: "",
  revenue: "",
  netDebt: "",
  shares: "",
  pe: "",
  pb: "",
  evEbitda: "",
  evSales: "",
};

function Field({ label, value, onChange, suffix, required = false, placeholder }) {
  return (
    <label className="block min-w-0">
      <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</span>
      <div className="flex items-center mt-1 border border-border bg-[#09090B] focus-within:border-amber">
        <input
          type="text"
          inputMode="decimal"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          required={required}
          placeholder={placeholder || ""}
          className="w-full min-w-0 bg-transparent px-3 py-2 mono text-sm text-zinc-100 outline-none placeholder:text-zinc-700"
        />
        {suffix && <span className="pr-3 mono text-[10px] text-zinc-600 whitespace-nowrap">{suffix}</span>}
      </div>
    </label>
  );
}

function parseNumber(value, label, options = {}) {
  if (value === "" || value === null || value === undefined) {
    if (options.optional) return undefined;
    throw new Error(`Enter ${label}.`);
  }
  const number = Number(value);
  if (!Number.isFinite(number)) throw new Error(`Enter a valid number for ${label}.`);
  return number;
}

function parseMultiples(value, label) {
  if (!value.trim()) return [];
  const values = value.split(",").map((item) => item.trim()).filter(Boolean).map(Number);
  if (values.some((item) => !Number.isFinite(item) || item <= 0)) {
    throw new Error(`${label} must be positive comma-separated multiples.`);
  }
  return values;
}

function Metric({ label, value, suffix = "" }) {
  return (
    <div className="border border-border p-4 min-w-0">
      <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</div>
      <div className="mono text-xl text-zinc-100 mt-2 break-words">{value === null || value === undefined ? "—" : value}{suffix}</div>
    </div>
  );
}

function money(value, digits = 2) {
  return value === null || value === undefined ? "—" : `₹${fmtNum(value, digits)}`;
}

export default function Valuation() {
  const location = useLocation();
  const importedModel = location.state?.freeCashFlows;
  const [mode, setMode] = useState("dcf");
  const [dcf, setDcf] = useState(() => ({
    ...blankDcf,
    freeCashFlows: Array.isArray(importedModel) ? importedModel.join(", ") : "",
    cash: location.state?.cashAndEquivalents === undefined ? "" : String(location.state.cashAndEquivalents),
    debt: location.state?.totalDebt === undefined ? "" : String(location.state.totalDebt),
  }));
  const [comparable, setComparable] = useState(blankComparable);
  const [dcfResult, setDcfResult] = useState(null);
  const [comparableResult, setComparableResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const setDcfField = (key, value) => setDcf((current) => ({ ...current, [key]: value }));
  const setComparableField = (key, value) => setComparable((current) => ({ ...current, [key]: value }));

  const runDcf = async (event) => {
    event.preventDefault();
    setError("");
    setDcfResult(null);
    setLoading(true);
    try {
      const freeCashFlows = dcf.freeCashFlows.split(",").map((value) => value.trim()).filter(Boolean).map(Number);
      if (!freeCashFlows.length || freeCashFlows.some((value) => !Number.isFinite(value))) {
        throw new Error("Enter one or more valid forecast free cash flows, separated by commas.");
      }
      const payload = {
        free_cash_flows: freeCashFlows,
        wacc: parseNumber(dcf.wacc, "WACC") / 100,
        terminal_growth_rate: parseNumber(dcf.terminalGrowth, "terminal growth rate") / 100,
        cash_and_equivalents: parseNumber(dcf.cash, "cash and equivalents"),
        total_debt: parseNumber(dcf.debt, "total debt"),
        minority_interest: parseNumber(dcf.minority, "minority interest"),
        shares_outstanding: parseNumber(dcf.shares, "shares outstanding"),
      };
      const marketPrice = parseNumber(dcf.marketPrice, "market price", { optional: true });
      if (marketPrice !== undefined) payload.market_price = marketPrice;

      const response = await api.post("/valuation/dcf", payload);
      setDcfResult(response.data);
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || requestError?.message || "DCF could not be calculated.");
    } finally {
      setLoading(false);
    }
  };

  const runComparable = async (event) => {
    event.preventDefault();
    setError("");
    setComparableResult(null);
    setLoading(true);
    try {
      const companyMetrics = {
        shares_outstanding_crore: parseNumber(comparable.shares, "shares outstanding"),
      };
      const metricMap = [
        ["eps", "eps"],
        ["bookValuePerShare", "book_value_per_share"],
        ["ebitda", "ebitda_crore"],
        ["revenue", "revenue_crore"],
        ["netDebt", "net_debt_crore"],
      ];
      metricMap.forEach(([source, target]) => {
        const value = parseNumber(comparable[source], target.replaceAll("_", " "), { optional: true });
        if (value !== undefined) companyMetrics[target] = value;
      });

      const peerMultiples = {
        pe: parseMultiples(comparable.pe, "P/E peers"),
        pb: parseMultiples(comparable.pb, "P/B peers"),
        ev_ebitda: parseMultiples(comparable.evEbitda, "EV/EBITDA peers"),
        ev_sales: parseMultiples(comparable.evSales, "EV/Sales peers"),
      };
      const response = await api.post("/valuation/comparable", {
        company_metrics: companyMetrics,
        peer_multiples: peerMultiples,
      });
      setComparableResult(response.data);
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || requestError?.message || "Comparable valuation could not be calculated.");
    } finally {
      setLoading(false);
    }
  };

  const sensitivity = dcfResult?.sensitivity;

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="valuation-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber flex items-center gap-2">
          <Calculator className="w-3 h-3" /> VALUATION WORKSPACE
        </div>
        <div className="text-3xl mt-2 text-zinc-100">Valuation Engine</div>
        <p className="text-sm text-zinc-500 mt-2 max-w-3xl">
          Calculate DCF and comparable-company values from inputs you provide. No market price,
          financial metric, forecast or peer multiple is automatically assumed.
        </p>
      </div>

      <div className="section-header">
        <div className="flex gap-2">
          <button onClick={() => { setMode("dcf"); setError(""); }} className={`mono text-[10px] tracking-widest px-3 py-2 border ${mode === "dcf" ? "border-amber text-amber bg-amber-faint" : "border-border text-zinc-500"}`} data-testid="valuation-tab-dcf">DCF</button>
          <button onClick={() => { setMode("comparable"); setError(""); }} className={`mono text-[10px] tracking-widest px-3 py-2 border ${mode === "comparable" ? "border-amber text-amber bg-amber-faint" : "border-border text-zinc-500"}`} data-testid="valuation-tab-comparable">COMPARABLES</button>
        </div>
        <span className="mono text-[10px] text-zinc-600">INPUT-DRIVEN · INR</span>
      </div>

      {mode === "dcf" && (
        <form onSubmit={runDcf}>
          <div className="p-6 border-b border-border">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">01 / Forecast cash flows</div>
            <div className="mt-4 max-w-3xl">
              <Field label="Forecast free cash flows · comma-separated" value={dcf.freeCashFlows} onChange={(v) => setDcfField("freeCashFlows", v)} suffix="₹ Cr" required placeholder="e.g. 1200, 1350, 1490" />
              <p className="text-[11px] text-zinc-600 mt-2">Enter one annual FCFF per forecast year, in chronological order. Negative values are accepted if justified by your model.</p>
            </div>
          </div>

          <div className="p-6 border-b border-border">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">02 / Discount rate and terminal assumptions</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 mt-4">
              <Field label="WACC" value={dcf.wacc} onChange={(v) => setDcfField("wacc", v)} suffix="%" required />
              <Field label="Terminal growth rate" value={dcf.terminalGrowth} onChange={(v) => setDcfField("terminalGrowth", v)} suffix="%" required />
              <Field label="Cash and equivalents" value={dcf.cash} onChange={(v) => setDcfField("cash", v)} suffix="₹ Cr" required />
              <Field label="Total debt" value={dcf.debt} onChange={(v) => setDcfField("debt", v)} suffix="₹ Cr" required />
              <Field label="Minority interest" value={dcf.minority} onChange={(v) => setDcfField("minority", v)} suffix="₹ Cr" required />
              <Field label="Shares outstanding" value={dcf.shares} onChange={(v) => setDcfField("shares", v)} suffix="Crore shares" required />
              <Field label="Market price · optional" value={dcf.marketPrice} onChange={(v) => setDcfField("marketPrice", v)} suffix="₹ / share" />
            </div>
          </div>

          <div className="p-6 flex items-center justify-between flex-wrap gap-4">
            <p className="text-xs text-zinc-500 max-w-2xl">All monetary inputs must be INR crore. Shares must be crore shares. This DCF uses FCFF and a Gordon-growth terminal value.</p>
            <button type="submit" disabled={loading} className="bg-amber text-black px-5 py-3 mono text-xs tracking-widest disabled:opacity-50" style={{ background: "#FF9800" }} data-testid="run-dcf">
              {loading ? "CALCULATING…" : "CALCULATE DCF"}
            </button>
          </div>
        </form>
      )}

      {mode === "comparable" && (
        <form onSubmit={runComparable}>
          <div className="p-6 border-b border-border">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">01 / Company financial metrics</div>
            <p className="text-xs text-zinc-500 mt-2">Supply reported or independently verified company inputs. Missing metrics stay unavailable.</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 mt-4">
              <Field label="Shares outstanding" value={comparable.shares} onChange={(v) => setComparableField("shares", v)} suffix="Crore shares" required />
              <Field label="EPS" value={comparable.eps} onChange={(v) => setComparableField("eps", v)} suffix="₹ / share" />
              <Field label="Book value per share" value={comparable.bookValuePerShare} onChange={(v) => setComparableField("bookValuePerShare", v)} suffix="₹ / share" />
              <Field label="EBITDA" value={comparable.ebitda} onChange={(v) => setComparableField("ebitda", v)} suffix="₹ Cr" />
              <Field label="Revenue" value={comparable.revenue} onChange={(v) => setComparableField("revenue", v)} suffix="₹ Cr" />
              <Field label="Net debt" value={comparable.netDebt} onChange={(v) => setComparableField("netDebt", v)} suffix="₹ Cr" />
            </div>
          </div>
          <div className="p-6 border-b border-border">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">02 / Peer trading multiples</div>
            <p className="text-xs text-zinc-500 mt-2">Enter one or more comparable-company multiples separated by commas. The engine uses the median of the values provided.</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
              <Field label="Peer P/E multiples" value={comparable.pe} onChange={(v) => setComparableField("pe", v)} placeholder="e.g. 18, 20, 22" />
              <Field label="Peer P/B multiples" value={comparable.pb} onChange={(v) => setComparableField("pb", v)} placeholder="e.g. 2.1, 2.4, 2.8" />
              <Field label="Peer EV/EBITDA multiples" value={comparable.evEbitda} onChange={(v) => setComparableField("evEbitda", v)} placeholder="e.g. 8, 9, 10" />
              <Field label="Peer EV/Sales multiples" value={comparable.evSales} onChange={(v) => setComparableField("evSales", v)} placeholder="e.g. 1.2, 1.4, 1.6" />
            </div>
          </div>
          <div className="p-6 flex items-center justify-between flex-wrap gap-4">
            <p className="text-xs text-zinc-500 max-w-2xl">Peer multiples must be positive. EV methods require company net debt to convert enterprise value into equity value.</p>
            <button type="submit" disabled={loading} className="bg-amber text-black px-5 py-3 mono text-xs tracking-widest disabled:opacity-50" style={{ background: "#FF9800" }} data-testid="run-comparable">
              {loading ? "CALCULATING…" : "CALCULATE COMPS"}
            </button>
          </div>
        </form>
      )}

      {error && <div className="mx-6 mb-6 border border-red-900/70 bg-red-950/20 p-4 text-sm text-red-300" role="alert">{error}</div>}

      {mode === "dcf" && dcfResult && (
        <div className="border-t border-border" data-testid="dcf-results">
          <div className="p-6">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">03 / DCF results</div>
            <div className="text-xl text-zinc-100 mt-1">Calculated valuation</div>
            <p className="text-xs text-zinc-500 mt-2">Calculated from user inputs · INR crore except per-share values</p>
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 p-6 pt-0">
            <Metric label="Enterprise value" value={money(dcfResult.enterprise_value)} />
            <Metric label="Equity value" value={money(dcfResult.equity_value)} />
            <Metric label="Intrinsic value" value={money(dcfResult.intrinsic_value_per_share)} suffix=" / share" />
            <Metric label="Margin of safety" value={dcfResult.margin_of_safety === null ? "—" : fmtNum(dcfResult.margin_of_safety * 100, 2)} suffix={dcfResult.margin_of_safety === null ? "" : "%"} />
          </div>
          <div className="px-6 pb-6 grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div className="border border-border p-4">
              <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">Discounted cash flow</div>
              <div className="mt-3 flex justify-between"><span className="text-zinc-500">PV of explicit forecast</span><span className="text-zinc-100">{money(dcfResult.present_value_forecast_cash_flows.reduce((a,b)=>a+b,0))}</span></div>
              <div className="mt-2 flex justify-between"><span className="text-zinc-500">Terminal value</span><span className="text-zinc-100">{money(dcfResult.terminal_value)}</span></div>
              <div className="mt-2 flex justify-between"><span className="text-zinc-500">PV of terminal value</span><span className="text-zinc-100">{money(dcfResult.present_value_terminal_value)}</span></div>
            </div>
            <div className="border border-border p-4">
              <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">Input assumptions</div>
              <div className="mt-3 flex justify-between"><span className="text-zinc-500">WACC</span><span className="text-zinc-100">{fmtNum(dcfResult.assumptions.wacc * 100)}%</span></div>
              <div className="mt-2 flex justify-between"><span className="text-zinc-500">Terminal growth</span><span className="text-zinc-100">{fmtNum(dcfResult.assumptions.terminal_growth_rate * 100)}%</span></div>
              <div className="mt-2 flex justify-between"><span className="text-zinc-500">Market price</span><span className="text-zinc-100">{money(dcfResult.assumptions.market_price)}</span></div>
              <div className="mt-2 flex justify-between"><span className="text-zinc-500">Share count</span><span className="text-zinc-100">{fmtNum(dcfResult.assumptions.shares_outstanding)} Cr</span></div>
            </div>
          </div>
          {sensitivity && (
            <div className="p-6 border-t border-border overflow-x-auto">
              <div className="mono text-[10px] uppercase tracking-widest text-amber mb-3">WACC / terminal growth sensitivity · ₹ per share</div>
              <table className="mono text-xs w-full min-w-[520px]" data-testid="dcf-sensitivity">
                <thead><tr className="border-b border-border text-zinc-500"><th className="p-3 text-left">WACC \ Growth</th>{sensitivity.terminal_growth_values.map((value) => <th key={value} className="p-3 text-right">{fmtNum(value*100,1)}%</th>)}</tr></thead>
                <tbody>
                  {sensitivity.rows.map((row) => <tr key={row.wacc} className="border-b border-border"><td className="p-3 text-amber">{fmtNum(row.wacc*100,1)}%</td>{row.values_per_share.map((value,index) => <td key={index} className="p-3 text-right text-zinc-200">{value === null ? "—" : money(value)}</td>)}</tr>)}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {mode === "comparable" && comparableResult && (
        <div className="border-t border-border" data-testid="comparable-results">
          <div className="p-6">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">03 / Comparable valuation results</div>
            <div className="text-xl text-zinc-100 mt-1">Peer-multiple analysis</div>
            <p className="text-xs text-zinc-500 mt-2">Calculated from caller-supplied company metrics and peer multiples. Not a sourced peer universe.</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full mono text-xs min-w-[720px]">
              <thead><tr className="border-y border-border text-zinc-500 text-[10px] uppercase"><th className="p-3 text-left">Method</th><th className="p-3 text-right">Peer median</th><th className="p-3 text-right">Peer count</th><th className="p-3 text-right">Implied EV · ₹ Cr</th><th className="p-3 text-right">Implied equity · ₹ Cr</th><th className="p-3 text-right">Value / share</th><th className="p-3 text-left">Status</th></tr></thead>
              <tbody>
                {Object.entries(comparableResult.results).map(([key, row]) => (
                  <tr key={key} className="border-b border-border">
                    <td className="p-3 text-zinc-100">{row.label}</td>
                    <td className="p-3 text-right">{fmtNum(row.peer_median_multiple, 2)}</td>
                    <td className="p-3 text-right">{row.peer_count}</td>
                    <td className="p-3 text-right">{fmtNum(row.implied_enterprise_value_crore, 2)}</td>
                    <td className="p-3 text-right">{fmtNum(row.implied_equity_value_crore, 2)}</td>
                    <td className="p-3 text-right text-amber">{money(row.implied_value_per_share_inr)}</td>
                    <td className="p-3 text-left">
                      <span className={row.status === "available" ? "text-pos" : "text-zinc-500"}>{row.status === "available" ? "AVAILABLE" : row.reason}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="p-6 text-xs text-zinc-500">The result is only as reliable as the inputs. Peer selection, peer-quality adjustments and automatic market-data sourcing are not connected.</div>
        </div>
      )}
      <div className="border-t border-border p-6 text-[11px] text-zinc-600 flex gap-2">
        <AlertTriangle className="w-3 h-3 flex-shrink-0 mt-0.5" />
        Educational research calculations only. Valuation depends on assumptions and is not an investment recommendation.
      </div>
    </div>
  );
}
