import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, fmtNum, fmtPct, cleanSymbol, colorClass } from "@/lib/api";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

function StatementTable({ title, statement }) {
  if (!statement || !statement.periods?.length || !statement.line_items?.length) {
    return <section className="border-b border-border">
      <div className="section-header"><span>// {title}</span></div>
      <div className="p-5 text-xs text-zinc-500">Statement unavailable from the current provider.</div>
    </section>;
  }
  return <section className="border-b border-border">
    <div className="section-header"><span>// {title}</span><span>{statement.periods.length} PERIODS</span></div>
    <div className="overflow-x-auto">
      <table className="w-full min-w-[680px] mono text-xs">
        <thead><tr className="border-b border-border text-zinc-500"><th className="text-left p-3">Line item</th>
          {statement.periods.map((period) => <th key={period} className="text-right p-3">{period}</th>)}
        </tr></thead>
        <tbody>{statement.line_items.map((item) => <tr key={item.line_item} className="border-b border-border">
          <td className="p-3 text-zinc-300">{item.line_item}</td>
          {item.values.map((value, index) => <td key={index} className="text-right p-3 text-zinc-100">{fmtNum(value, 0)}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
  </section>;
}

export default function StockDetail() {
  const { symbol } = useParams();
  const [data, setData] = useState(null);
  const [profile, setProfile] = useState(null);
  const [financials, setFinancials] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [frequency, setFrequency] = useState("annual");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setData(null); setProfile(null); setAnalysis(null); setError("");
    Promise.all([
      api.get("/stocks/" + encodeURIComponent(symbol)),
      api.get("/stocks/" + encodeURIComponent(symbol) + "/profile"),
      api.get("/stocks/" + encodeURIComponent(symbol) + "/analysis"),
    ]).then(([stock, companyProfile, technical]) => {
      if (!active) return;
      setData(stock.data); setProfile(companyProfile.data); setAnalysis(technical.data);
    }).catch((e) => {
      if (active) setError(e.response?.data?.detail || "Company data could not be loaded.");
    });
    return () => { active = false; };
  }, [symbol]);

  useEffect(() => {
    let active = true;
    setFinancials(null);
    api.get("/stocks/" + encodeURIComponent(symbol) + "/financials?frequency=" + frequency)
      .then((response) => { if (active) setFinancials(response.data); })
      .catch(() => { if (active) setFinancials({ status: "unavailable", statements: {} }); });
    return () => { active = false; };
  }, [symbol, frequency]);

  if (error) return <div className="p-8 text-sm text-red-400" role="alert">{error}</div>;
  if (!data) return <div className="p-8 mono text-sm text-zinc-500">Loading company data…</div>;

  const quote = data.quote || {};
  const history = (data.history || []).map((row) => ({
    date: new Date(row.date).toLocaleDateString("en-IN", { month: "short", day: "numeric" }),
    close: row.close,
  }));
  const technical = analysis?.technical || {};
  const statements = financials?.statements || {};

  return <div className="grid-bg min-h-[80vh]" data-testid="stock-detail-page">
    <div className="border-b border-border p-6 flex items-start justify-between gap-6 flex-wrap">
      <div>
        <div className="mono text-[10px] uppercase tracking-widest text-amber">{data.sector?.name || "LISTED COMPANY"} · SYMBOL {cleanSymbol(symbol)}</div>
        <h1 className="text-3xl text-zinc-100 mt-1">{profile?.profile?.name || data.name}</h1>
        <div className="mono text-xs text-zinc-500 mt-2">{symbol} · {profile?.profile?.exchange || "Exchange mapping not verified"}</div>
      </div>
      <div className="text-right">
        <div className="mono text-4xl text-zinc-100" data-testid="stock-price">{quote.price === null ? "—" : "₹" + fmtNum(quote.price)}</div>
        <div className={"mono text-sm mt-1 " + colorClass(quote.change_pct)}>{fmtNum(quote.change)} · {fmtPct(quote.change_pct)}</div>
        <div className="mono text-[10px] text-zinc-500 mt-2">{quote.status === "available" ? "SOURCE: " + quote.source : "QUOTE UNAVAILABLE"}</div>
        <div className="mono text-[10px] text-zinc-600 mt-1">{quote.fetched_at ? "Fetched " + new Date(quote.fetched_at).toLocaleString("en-IN") : ""}</div>
        <div className="mono text-[10px] text-amber mt-1">Latency unknown · not exchange-certified real-time</div>
      </div>
    </div>

    <div className="grid grid-cols-1 lg:grid-cols-3 border-b border-border">
      <div className="lg:col-span-2 lg:border-r border-border">
        <div className="section-header"><span>// HISTORICAL PRICE OBSERVATIONS</span><span>{history.length ? history.length + " POINTS" : "UNAVAILABLE"}</span></div>
        <div className="p-4 h-[320px]">
          {history.length ? <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={history}>
              <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#71717A" }} />
              <YAxis tick={{ fontSize: 10, fill: "#71717A" }} domain={["auto", "auto"]} />
              <Tooltip contentStyle={{ background: "#0A0A0A", border: "1px solid #27272A" }} />
              <Area type="monotone" dataKey="close" stroke="#FF9800" fill="#FF9800" fillOpacity={0.12} />
            </AreaChart>
          </ResponsiveContainer> : <div className="h-full flex items-center justify-center text-xs text-zinc-500">No historical price observations returned.</div>}
        </div>
      </div>
      <div>
        <div className="section-header"><span>// TECHNICAL OBSERVATIONS</span></div>
        <div className="p-5">
          <div className="text-xs text-zinc-500">No investment recommendation is generated from these indicators.</div>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-5 mono">
            <div><div className="text-[10px] text-zinc-500">RSI 14</div><div className="text-sm text-zinc-100">{fmtNum(technical.rsi, 2)}</div></div>
            <div><div className="text-[10px] text-zinc-500">SMA 20</div><div className="text-sm text-zinc-100">{fmtNum(technical.sma20)}</div></div>
            <div><div className="text-[10px] text-zinc-500">SMA 50</div><div className="text-sm text-zinc-100">{fmtNum(technical.sma50)}</div></div>
            <div><div className="text-[10px] text-zinc-500">MACD HISTOGRAM</div><div className="text-sm text-zinc-100">{fmtNum(technical.macd?.histogram, 4)}</div></div>
            <div><div className="text-[10px] text-zinc-500">BOLLINGER (20, 2)</div><div className="text-sm text-zinc-100">{fmtNum(technical.bollinger?.lower)} – {fmtNum(technical.bollinger?.upper)}</div></div>
            <div><div className="text-[10px] text-zinc-500">VOLUME / AVG 20</div><div className="text-sm text-zinc-100">{fmtNum(technical.volume?.latest, 0)} / {fmtNum(technical.volume?.average20, 0)}</div></div>
            <div><div className="text-[10px] text-zinc-500">60-SESSION LOW CLOSE</div><div className="text-sm text-zinc-100">{fmtNum(technical.support_resistance_60d?.support_observation)}</div></div>
            <div><div className="text-[10px] text-zinc-500">60-SESSION HIGH CLOSE</div><div className="text-sm text-zinc-100">{fmtNum(technical.support_resistance_60d?.resistance_observation)}</div></div>
          </div>
          <div className="mt-5 text-sm text-zinc-200">{technical.trend_observation || "Technical indicators unavailable."}</div>
          <div className="mt-4 text-[10px] text-zinc-600">Source: {technical.source || "Unavailable"} · Observation: {technical.last_observation_date || "date unavailable"}</div>
          <div className="mt-5 border-t border-border pt-4">
            <div className="mono text-[10px] text-amber tracking-widest uppercase">AI research</div>
            <p className="text-xs text-zinc-400 mt-2">{analysis?.ai_commentary || "Research commentary is not enabled until evidence and citations are available."}</p>
          </div>
        </div>
      </div>
    </div>

    <section className="border-b border-border">
      <div className="section-header"><span>// COMPANY PROFILE</span></div>
      <div className="p-5">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mono text-xs">
          {[["Sector", profile?.profile?.sector], ["Industry", profile?.profile?.industry], ["Country", profile?.profile?.country], ["Currency", profile?.profile?.currency]].map(([label, value]) => <div key={label}>
            <div className="text-[10px] text-zinc-500 uppercase">{label}</div><div className="text-zinc-200 mt-1">{value || "—"}</div>
          </div>)}
        </div>
        {profile?.profile?.business_description && <p className="text-sm text-zinc-300 leading-relaxed mt-4">{profile.profile.business_description}</p>}
        <div className="mono text-[10px] text-zinc-600 mt-3">Profile source: {profile?.source || "Unavailable"} · Data is not independently verified against issuer filings.</div>
      </div>
    </section>

    <section>
      <div className="section-header">
        <span>// FINANCIAL STATEMENTS · SOURCE-NATIVE VALUES</span>
        <div className="flex gap-2">
          {["annual", "quarterly"].map((item) => <button key={item} onClick={() => setFrequency(item)}
            className={"mono text-[10px] px-3 py-1 " + (frequency === item ? "bg-amber text-black" : "text-zinc-400")}>{item.toUpperCase()}</button>)}
        </div>
      </div>
      <div className="p-4 text-[11px] text-zinc-500">
        Source: {financials?.source || "Loading provider"} · Retrieved: {financials?.retrieved_at ? new Date(financials.retrieved_at).toLocaleString("en-IN") : "—"}
        <p className="mt-1">{financials?.unit || "Provider currency and scale are not yet confirmed."} · {financials?.reporting_scope || ""}</p>
      </div>
      {financials?.limitations?.map((item, index) => <p key={index} className="px-4 text-[10px] text-amber">• {item}</p>)}
      <StatementTable title="INCOME STATEMENT" statement={statements.income_statement} />
      <StatementTable title="BALANCE SHEET" statement={statements.balance_sheet} />
      <StatementTable title="CASH FLOW STATEMENT" statement={statements.cash_flow_statement} />
    </section>

    <section className="border-t border-border">
      <div className="section-header"><span>// RELATED NEWS</span></div>
      {(analysis?.news || []).map((item, index) => <a key={index} href={item.link} target="_blank" rel="noreferrer" className="block px-5 py-3 cmd-row">
        <div className="text-sm text-zinc-200">{item.title}</div>
        <div className="mono text-[10px] text-zinc-500 mt-1">{item.source} · {item.published ? new Date(item.published).toLocaleString("en-IN") : "Publication date unavailable"}</div>
      </a>)}
      {analysis && !(analysis.news || []).length && <div className="p-5 text-xs text-zinc-500">No relevant RSS news found.</div>}
    </section>
  </div>;
}
