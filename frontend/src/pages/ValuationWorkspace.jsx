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
  const [waccForm, setWaccForm] = useState({ cost_of_equity: "", cost_of_debt: "", tax_rate: "", market_value_equity: "", market_value_debt: "" });
  const [waccError, setWaccError] = useState("");
  const [waccLoading, setWaccLoading] = useState(false);
  const [growth, setGrowth] = useState("");
  const [cash, setCash] = useState("");
  const [debt, setDebt] = useState("");
  const [minority, setMinority] = useState("");
  const [shares, setShares] = useState("");
  const [price, setPrice] = useState("");
  const [dcf, setDcf] = useState(null);
  const [sensitivity, setSensitivity] = useState([]);
  const [sensitivityError, setSensitivityError] = useState("");
  const [dcfError, setDcfError] = useState("");
  const [multipleForm, setMultipleForm] = useState({
    market_cap: "", enterprise_value: "", revenue: "", ebitda: "", pat: "", book_equity: "",
  });
  const [multipleResult, setMultipleResult] = useState(null);
  const [multipleError, setMultipleError] = useState("");
  const [multipleLoading, setMultipleLoading] = useState(false);
  const [modelForm, setModelForm] = useState(blankModel);
  const [model, setModel] = useState(null);
  const [modelError, setModelError] = useState("");
  const [loadingDcf, setLoadingDcf] = useState(false);
  const [loadingModel, setLoadingModel] = useState(false);
  const updateModel = (key, value) => setModelForm((prev) => ({ ...prev, [key]: value }));

  const runDcf = async (event) => {
    event.preventDefault(); setLoadingDcf(true); setDcf(null); setSensitivity([]); setSensitivityError(""); setDcfError("");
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
      try {
        const rate = payload.wacc;
        const growthRate = payload.terminal_growth;
        const sensitivityResponse = await api.post("/valuation/dcf/sensitivity", {
          free_cash_flows: payload.free_cash_flows,
          wacc_values: [Math.max(0.0001, rate - 0.02), rate, Math.min(0.99, rate + 0.02)],
          growth_values: [growthRate - 0.01, growthRate, growthRate + 0.01],
          cash: payload.cash, debt: payload.debt,
          shares_outstanding: payload.shares_outstanding,
          minority_interest: payload.minority_interest,
        });
        setSensitivity(sensitivityResponse.data.sensitivity || []);
      } catch (sensitivityFailure) {
        setSensitivityError(sensitivityFailure.response?.data?.detail || "Sensitivity grid could not be calculated.");
      }
    } catch (error) {
      setDcfError(error.response?.data?.detail || error.message || "Unable to calculate DCF.");
    } finally { setLoadingDcf(false); }
  };

  const runWacc = async (event) => {
    event.preventDefault(); setWaccLoading(true); setWaccError("");
    try {
      const payload = {};
      for (const key of Object.keys(waccForm)) {
        payload[key] = requiredNumber(waccForm[key], key.replaceAll("_", " ")) / 100;
      }
      payload.market_value_equity = requiredNumber(waccForm.market_value_equity, "Market value of equity");
      payload.market_value_debt = requiredNumber(waccForm.market_value_debt, "Market value of debt");
      const response = await api.post("/valuation/wacc", payload);
      setWacc((response.data.wacc * 100).toFixed(2));
    } catch (error) {
      setWaccError(error.response?.data?.detail || error.message || "Unable to calculate WACC.");
    } finally { setWaccLoading(false); }
  };

  const runMultiples = async (event) => {
    event.preventDefault();
    setMultipleLoading(true); setMultipleResult(null); setMultipleError("");
    try {
      const payload = {};
      for (const key of Object.keys(multipleForm)) {
        const raw = multipleForm[key];
        payload[key] = raw.trim() === "" ? null : requiredNumber(raw, key.replaceAll("_", " "));
      }
      const response = await api.post("/valuation/multiples", payload);
      setMultipleResult(response.data);
    } catch (error) {
      setMultipleError(error.response?.data?.detail || error.message || "Unable to calculate multiples.");
    } finally {
      setMultipleLoading(false);
    }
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
    <section className="border-b border-border p-5">
      <div className="mono text-[10px] uppercase tracking-widest text-amber">// WEIGHTED AVERAGE COST OF CAPITAL</div>
      <p className="text-sm text-zinc-400 mt-2">Calculate WACC from your sourced cost-of-equity, cost-of-debt, tax and market-value assumptions. All rates are entered as percentages; capital values use the worksheet currency and scale.</p>
      <form onSubmit={runWacc} className="grid grid-cols-2 md:grid-cols-5 gap-3 mt-4">
        {[
          ["cost_of_equity", "Cost of equity %"],
          ["cost_of_debt", "Pre-tax cost of debt %"],
          ["tax_rate", "Tax rate %"],
          ["market_value_equity", "Market value equity"],
          ["market_value_debt", "Market value debt"],
        ].map(([key, label]) => <Field key={key} label={label} value={waccForm[key]}
          onChange={(value) => setWaccForm((old) => ({ ...old, [key]: value }))}
          suffix={key.includes("value_") ? unit : "%"} />)}
        <div className="md:col-span-5 flex items-center gap-4 flex-wrap">
          <button disabled={waccLoading} className="px-5 py-2 bg-amber text-black mono text-xs tracking-widest disabled:opacity-50">{waccLoading ? "CALCULATING…" : "CALCULATE WACC"}</button>
          {waccError && <span role="alert" className="text-xs text-red-400">{waccError}</span>}
          {wacc !== "" && <span className="mono text-sm text-zinc-100">Calculated DCF WACC: {wacc}%</span>}
        </div>
      </form>
    </section>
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
            <div className="mt-5 border border-border p-4 overflow-x-auto">
              <div className="mono text-[10px] text-amber tracking-widest uppercase">DCF sensitivity · intrinsic value per share</div>
              {sensitivityError && <p role="alert" className="text-xs text-red-400 mt-2">{sensitivityError}</p>}
              {sensitivity.length > 0 ? <table className="w-full min-w-[520px] mono text-xs mt-3">
                <thead><tr className="text-zinc-500 border-b border-border">
                  <th className="text-left p-2">WACC / terminal growth</th>
                  {[...new Set(sensitivity.map((row) => row.terminal_growth))].map((value) => <th key={value} className="text-right p-2">{(value * 100).toFixed(1)}%</th>)}
                </tr></thead>
                <tbody>{[...new Set(sensitivity.map((row) => row.wacc))].map((rate) => <tr key={rate} className="border-b border-border">
                  <td className="p-2 text-zinc-300">{(rate * 100).toFixed(1)}%</td>
                  {[...new Set(sensitivity.map((row) => row.terminal_growth))].map((g) => {
                    const cell = sensitivity.find((row) => row.wacc === rate && row.terminal_growth === g);
                    return <td key={g} className="text-right p-2 text-zinc-100">{cell?.value_per_share === null || cell?.value_per_share === undefined ? "N/A" : "₹" + fmtNum(cell.value_per_share)}</td>;
                  })}
                </tr>)}</tbody>
              </table> : !sensitivityError && <p className="text-xs text-zinc-500 mt-2">Sensitivity grid unavailable.</p>}
              <p className="text-[10px] text-zinc-600 mt-3">The table changes WACC and terminal growth by ±2.0 and ±1.0 percentage points around your inputs. Invalid WACC/growth combinations remain unavailable.</p>
            </div>
          </>}
        </div>
      </div>
    </section>
    <section className="border-b border-border">
      <div className="section-header"><span>// RELATIVE VALUATION MULTIPLES</span><span>MANUAL SOURCE-DERIVED INPUTS</span></div>
      <form onSubmit={runMultiples} className="p-5">
        <p className="text-sm text-zinc-400 mb-4">Enter comparable market and financial values in the same currency and scale, sourced from the same date and reporting scope. Non-positive or missing denominators produce N/A.</p>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {[
            ["market_cap", "Market capitalisation"], ["enterprise_value", "Enterprise value"],
            ["revenue", "Revenue"], ["ebitda", "EBITDA"], ["pat", "PAT"], ["book_equity", "Book equity"],
          ].map(([key, label]) => <Field key={key} label={label} value={multipleForm[key]}
            onChange={(value) => setMultipleForm((old) => ({ ...old, [key]: value }))} suffix={unit} />)}
        </div>
        <button disabled={multipleLoading} className="mt-5 px-6 py-3 bg-amber text-black mono text-xs tracking-widest disabled:opacity-50">
          {multipleLoading ? "CALCULATING…" : "CALCULATE TRADING MULTIPLES"}
        </button>
        {multipleError && <p role="alert" className="text-xs text-red-400 mt-3">{multipleError}</p>}
        {multipleResult && <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-5">
          {[
            ["P/E", multipleResult.pe], ["P/B", multipleResult.pb],
            ["EV / EBITDA", multipleResult.ev_ebitda], ["EV / Sales", multipleResult.ev_sales],
          ].map(([label, value]) => <div key={label} className="border border-border p-4">
            <div className="mono text-[10px] text-zinc-500">{label}</div>
            <div className="mono text-xl text-zinc-100 mt-2">{value === null ? "N/A" : fmtNum(value, 2) + "x"}</div>
          </div>)}
        </div>}
      </form>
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
