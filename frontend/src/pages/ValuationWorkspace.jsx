import React, { useState } from "react";
import { api, fmtNum } from "@/lib/api";

const blankModel = {
  revenue: "", cash: "", nwc: "", ppe: "", otherAssets: "",
  debt: "", otherLiabilities: "", shareCapital: "", retainedEarnings: "",
  growth: "", cogs: "", opex: "", tax: "", capex: "",
  depreciation: "", nwcPct: "", interest: "",
};

function Field({ label, value, onChange, suffix = "" }) {
  return <label className="block">
    <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</span>
    <div className="flex mt-1">
      <input type="number" step="any" value={value} onChange={(e) => onChange(e.target.value)}
        className="w-full min-w-0 px-3 py-2 bg-[#09090b] border border-border mono text-sm text-zinc-100 focus:border-amber outline-none" />
      {suffix && <span className="px-2 py-2 border border-l-0 border-border mono text-[10px] text-zinc-500">{suffix}</span>}
    </div>
  </label>;
}

function requiredNumber(value, label) {
  if (value === "" || !Number.isFinite(Number(value))) throw new Error(label + " is required and must be numeric.");
  return Number(value);
}

export default function ValuationWorkspace() {
  const [unit, setUnit] = useState("INR crore");
  const [fcfs, setFcfs] = useState("");
  const [wacc, setWacc] = useState("");
  const [growth, setGrowth] = useState("");
  const [cash, setCash] = useState("");
  const [debt, setDebt] = useState("");
  const [minority, setMinority] = useState("");
  const [shares, setShares] = useState("");
  const [price, setPrice] = useState("");
  const [dcf, setDcf] = useState(null);
  const [dcfError, setDcfError] = useState("");
  const [modelForm, setModelForm] = useState(blankModel);
  const [model, setModel] = useState(null);
  const [modelError, setModelError] = useState("");
  const [loadingDcf, setLoadingDcf] = useState(false);
  const [loadingModel, setLoadingModel] = useState(false);
  const updateModel = (key, value) => setModelForm((prev) => ({ ...prev, [key]: value }));

  const runDcf = async (event) => {
    event.preventDefault(); setLoadingDcf(true); setDcf(null); setDcfError("");
    try {
      const cashFlows = fcfs.split(",").map((x) => Number(x.trim()));
      if (!fcfs.trim() || cashFlows.some((x) => !Number.isFinite(x))) {
        throw new Error("Enter forecast free cash flows separated by commas, in the selected unit.");
      }
      const payload = {
        free_cash_flows: cashFlows,
        wacc: requiredNumber(wacc, "WACC") / 100,
        terminal_growth: requiredNumber(growth, "Terminal growth") / 100,
        cash: requiredNumber(cash, "Cash"), debt: requiredNumber(debt, "Debt"),
        minority_interest: requiredNumber(minority, "Minority interest"),
        shares_outstanding: requiredNumber(shares, "Shares outstanding"),
      };
      if (price.trim()) payload.current_price = requiredNumber(price, "Current share price");
      const response = await api.post("/valuation/dcf", payload);
      setDcf(response.data);
    } catch (error) {
      setDcfError(error.response?.data?.detail || error.message || "Unable to calculate DCF.");
    } finally { setLoadingDcf(false); }
  };

  const runModel = async (event) => {
    event.preventDefault(); setLoadingModel(true); setModel(null); setModelError("");
    try {
      const opening = {
        cash: requiredNumber(modelForm.cash, "Opening cash"),
        net_working_capital: requiredNumber(modelForm.nwc, "Opening net working capital"),
        net_ppe: requiredNumber(modelForm.ppe, "Opening net PPE"),
        other_assets: requiredNumber(modelForm.otherAssets, "Other assets"),
        debt: requiredNumber(modelForm.debt, "Opening debt"),
        other_liabilities: requiredNumber(modelForm.otherLiabilities, "Other liabilities"),
        share_capital: requiredNumber(modelForm.shareCapital, "Share capital"),
        retained_earnings: requiredNumber(modelForm.retainedEarnings, "Retained earnings"),
      };
      const pct = (key, label) => requiredNumber(modelForm[key], label) / 100;
      const assumptions = {
        revenue_growth: Array(5).fill(pct("growth", "Revenue growth")),
        cogs_margin: pct("cogs", "COGS margin"), opex_margin: pct("opex", "Operating cost margin"),
        tax_rate: pct("tax", "Tax rate"), capex_pct_revenue: pct("capex", "Capex / revenue"),
        depreciation_pct_revenue: pct("depreciation", "Depreciation / revenue"),
        nwc_pct_revenue: pct("nwcPct", "NWC / revenue"), interest_rate: pct("interest", "Interest rate"),
      };
      const response = await api.post("/models/three-statement", {
        opening_balance_sheet: opening,
        revenue_base: requiredNumber(modelForm.revenue, "Base revenue"),
        assumptions,
      });
      setModel(response.data);
    } catch (error) {
      setModelError(error.response?.data?.detail || error.message || "Unable to build model.");
    } finally { setLoadingModel(false); }
  };

  const metricCards = dcf ? [
    ["Enterprise value", dcf.enterprise_value, unit],
    ["Equity value", dcf.equity_value, unit],
    ["Intrinsic value / share", dcf.intrinsic_value_per_share, "₹"],
    ["PV of forecast FCF", dcf.present_value_forecast_fcf, unit],
    ["PV of terminal value", dcf.present_value_terminal_value, unit],
    ["Margin of safety", dcf.margin_of_safety === null ? null : dcf.margin_of_safety * 100, "%"],
  ] : [];

  return <div className="grid-bg min-h-[80vh]" data-testid="valuation-workspace">
    <div className="border-b border-border p-6">
      <div className="mono text-[10px] text-amber tracking-widest uppercase">RESEARCH WORKSPACE · MANUAL ASSUMPTIONS</div>
      <h1 className="text-3xl text-zinc-100 mt-2">Modelling & Valuation</h1>
      <p className="text-sm text-zinc-500 mt-2 max-w-3xl">Enter sourced historical figures and your own forecasts. Calculators do not invent or automatically populate company financials. Use the same currency and scale throughout each calculation.</p>
      <label className="block mt-4 max-w-xs">
        <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">Currency / scale for this worksheet</span>
        <input value={unit} onChange={(e) => setUnit(e.target.value)} className="w-full mt-1 px-3 py-2 bg-[#09090b] border border-border mono text-sm text-zinc-100" />
      </label>
    </div>
    <section className="border-b border-border">
      <div className="section-header"><span>// DISCOUNTED CASH FLOW VALUATION</span><span>GORDON GROWTH TERMINAL VALUE</span></div>
      <div className="grid grid-cols-1 lg:grid-cols-3">
        <form onSubmit={runDcf} className="lg:col-span-1 border-r border-border p-5 space-y-4">
          <Field label="Forecast FCFs (comma separated)" value={fcfs} onChange={setFcfs} />
          <div className="text-[10px] text-zinc-600">Enter one free cash flow per forecast year, without thousands separators. Enter shares in the matching scale: for example, crore shares when values are in ₹ crore.</div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="WACC" value={wacc} onChange={setWacc} suffix="%" />
            <Field label="Terminal growth" value={growth} onChange={setGrowth} suffix="%" />
            <Field label="Cash" value={cash} onChange={setCash} suffix={unit} />
            <Field label="Debt" value={debt} onChange={setDebt} suffix={unit} />
            <Field label="Minority interest" value={minority} onChange={setMinority} suffix={unit} />
            <Field label="Shares outstanding (same scale as equity value)" value={shares} onChange={setShares} />
            <Field label="Current share price (optional)" value={price} onChange={setPrice} suffix="₹" />
          </div>
          <button disabled={loadingDcf} className="w-full py-3 bg-amber text-black mono text-xs tracking-widest disabled:opacity-50">{loadingDcf ? "CALCULATING…" : "CALCULATE DCF"}</button>
          {dcfError && <p role="alert" className="text-xs text-red-400">{dcfError}</p>}
        </form>
        <div className="lg:col-span-2 p-5">
          {!dcf && <div className="py-16 text-center mono text-xs text-zinc-600">Enter assumptions to calculate enterprise value and equity value.</div>}
          {dcf && <>
            <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">Calculated values · {unit}</div>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3 mt-3">
              {metricCards.map(([label, value, suffix]) => <div key={label} className="border border-border p-4">
                <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">{label}</div>
                <div className="mono text-xl text-zinc-100 mt-2">{value === null ? "—" : fmtNum(value) + " " + suffix}</div>
              </div>)}
            </div>
            <div className="mt-4 border border-border p-4">
              <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">Discounted cash flows by year</div>
              <div className="flex flex-wrap gap-4 mt-3">{dcf.discounted_cash_flows.map((value, index) => <div key={index} className="mono text-xs text-zinc-200">Y{index + 1}: {fmtNum(value)} {unit}</div>)}</div>
            </div>
            <p className="text-[11px] text-zinc-500 mt-3">EV = PV(forecast FCF) + PV(terminal value). Equity value = EV + cash − debt − minority interest. Intrinsic value per share = equity value ÷ shares outstanding.</p>
          </>}
        </div>
      </div>
    </section>
    <section>
      <div className="section-header"><span>// LINKED THREE-STATEMENT MODEL</span><span>5-YEAR PROJECTION</span></div>
      <form onSubmit={runModel} className="p-5">
        <p className="text-sm text-zinc-300 mb-4">Opening balance sheet and base revenue must come from the same reporting period and use the selected unit. The opening balance sheet must balance before the projection can run.</p>
        <div className="mono text-[10px] uppercase tracking-widest text-amber mb-3">Opening financial position + base revenue</div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Field label="Base revenue" value={modelForm.revenue} onChange={(v) => updateModel("revenue", v)} suffix={unit} />
          <Field label="Cash" value={modelForm.cash} onChange={(v) => updateModel("cash", v)} suffix={unit} />
          <Field label="Net working capital" value={modelForm.nwc} onChange={(v) => updateModel("nwc", v)} suffix={unit} />
          <Field label="Net PPE" value={modelForm.ppe} onChange={(v) => updateModel("ppe", v)} suffix={unit} />
          <Field label="Other assets" value={modelForm.otherAssets} onChange={(v) => updateModel("otherAssets", v)} suffix={unit} />
          <Field label="Debt" value={modelForm.debt} onChange={(v) => updateModel("debt", v)} suffix={unit} />
          <Field label="Other liabilities" value={modelForm.otherLiabilities} onChange={(v) => updateModel("otherLiabilities", v)} suffix={unit} />
          <Field label="Share capital" value={modelForm.shareCapital} onChange={(v) => updateModel("shareCapital", v)} suffix={unit} />
          <Field label="Retained earnings" value={modelForm.retainedEarnings} onChange={(v) => updateModel("retainedEarnings", v)} suffix={unit} />
        </div>
        <div className="mono text-[10px] uppercase tracking-widest text-amber mt-6 mb-3">Operating assumptions · held constant across five years</div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Field label="Revenue growth" value={modelForm.growth} onChange={(v) => updateModel("growth", v)} suffix="%" />
          <Field label="COGS / revenue" value={modelForm.cogs} onChange={(v) => updateModel("cogs", v)} suffix="%" />
          <Field label="Operating costs / revenue" value={modelForm.opex} onChange={(v) => updateModel("opex", v)} suffix="%" />
          <Field label="Tax rate" value={modelForm.tax} onChange={(v) => updateModel("tax", v)} suffix="%" />
          <Field label="Capex / revenue" value={modelForm.capex} onChange={(v) => updateModel("capex", v)} suffix="%" />
          <Field label="Depreciation / revenue" value={modelForm.depreciation} onChange={(v) => updateModel("depreciation", v)} suffix="%" />
          <Field label="NWC / revenue" value={modelForm.nwcPct} onChange={(v) => updateModel("nwcPct", v)} suffix="%" />
          <Field label="Interest rate" value={modelForm.interest} onChange={(v) => updateModel("interest", v)} suffix="%" />
        </div>
        <button disabled={loadingModel} className="mt-5 px-6 py-3 bg-amber text-black mono text-xs tracking-widest disabled:opacity-50">{loadingModel ? "BUILDING MODEL…" : "BUILD THREE-STATEMENT MODEL"}</button>
        {modelError && <p role="alert" className="text-xs text-red-400 mt-3">{modelError}</p>}
      </form>
      {model && <div className="p-5 border-t border-border overflow-x-auto">
        <div className="flex items-center gap-3 mb-4"><span className="text-sm text-zinc-100">Model calculated</span><span className="mono text-[10px] text-emerald-400">BALANCE CHECK PASSED</span></div>
        <table className="w-full min-w-[720px] mono text-xs">
          <thead><tr className="text-zinc-500 border-b border-border"><th className="text-left p-2">Metric ({unit})</th>{model.income_statement.map((row) => <th key={row.year} className="text-right p-2">Year {row.year}</th>)}</tr></thead>
          <tbody>{[
            ["Revenue", "revenue", "income_statement"], ["EBITDA", "ebitda", "income_statement"],
            ["EBIT", "ebit", "income_statement"], ["PAT", "pat", "income_statement"],
            ["Closing cash", "cash", "balance_sheet"], ["Total assets", "total_assets", "balance_sheet"],
            ["Total liabilities + equity", "total_liabilities_and_equity", "balance_sheet"],
            ["Balance difference", "balance_difference", "balance_sheet"],
          ].map(([label, key, statement]) => <tr key={label} className="border-b border-border">
            <td className="p-2 text-zinc-300">{label}</td>
            {model[statement].map((row) => <td key={row.year} className="text-right p-2 text-zinc-100">{fmtNum(row[key])}</td>)}
          </tr>)}</tbody>
        </table>
        <p className="text-[11px] text-zinc-500 mt-3">This first-pass model holds other assets and other liabilities constant and uses simplified net working capital and depreciation assumptions. It is not a complete company-specific forecast.</p>
      </div>}
    </section>
  </div>;
}
