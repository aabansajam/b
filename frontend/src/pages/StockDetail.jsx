import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, fmtNum, fmtPct, fmtCr, colorClass, cleanSymbol } from "@/lib/api";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, AreaChart, Area } from "recharts";
import { Brain, AlertTriangle, TrendingUp } from "lucide-react";

const verdictColor = (v) => {
  if (v?.includes("BULLISH")) return "#86EFAC";
  if (v?.includes("BEARISH")) return "#FB923C";
  if (v?.includes("NEUTRAL")) return "#FF9800";
  return "#71717A";
};

export default function StockDetail() {
  const { symbol } = useParams();
  const [data, setData] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loadingAi, setLoadingAi] = useState(false);

  useEffect(() => {
    setData(null); setAnalysis(null);
    const load = () => api.get(`/stocks/${symbol}`).then((r) => setData(r.data));
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, [symbol]);

  useEffect(() => {
    if (!symbol) return;
    setLoadingAi(true);
    api.get(`/stocks/${symbol}/analysis`).then((r) => setAnalysis(r.data)).finally(() => setLoadingAi(false));
  }, [symbol]);

  if (!data) return <div className="p-8 mono text-sm text-zinc-500" data-testid="stock-loading">Loading {symbol}…</div>;

  const q = data.quote;
  const chartData = (data.history || []).map((h) => ({
    date: new Date(h.date).toLocaleDateString("en-IN", { month: "short", day: "numeric" }),
    close: h.close,
  }));

  return (
    <div className="grid-bg" data-testid="stock-detail-page">
      {/* Header */}
      <div className="border-b border-border p-6 flex items-start justify-between gap-6 flex-wrap">
        <div>
          <div className="mono text-[10px] uppercase tracking-widest text-amber">
            {data.sector?.name || "STOCK"} · NSE
          </div>
          <div className="text-4xl mt-1 text-zinc-100">{data.name}</div>
          <div className="mono text-sm text-zinc-500 mt-1">{cleanSymbol(symbol)} · {symbol}</div>
        </div>
        <div className="text-right">
          <div className="mono text-5xl text-zinc-100" data-testid="stock-price">₹{fmtNum(q.price)}</div>
          <div className={`mono text-lg ${colorClass(q.change_pct)}`} data-testid="stock-change">
            {fmtNum(q.change)} · {fmtPct(q.change_pct)}
          </div>
          <div className="mono text-[10px] text-zinc-600 uppercase tracking-widest mt-1">
            {q.available
              ? `${q.source} · Delay: ${q.delay_status} · Retrieved ${q.retrieved_at ? new Date(q.retrieved_at).toLocaleString("en-IN") : "unknown"}`
              : `QUOTE UNAVAILABLE · ${q.error || "Provider data unavailable"}`}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3">
        {/* Chart */}
        <div className="lg:col-span-2 border-r border-b border-border">
          <div className="section-header"><span>// PRICE · 3 MONTHS</span></div>
          <div className="p-4 h-[360px]" data-testid="stock-chart">
            {chartData.length > 0 ? (
            <ResponsiveContainer>
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#FF9800" stopOpacity={0.4} />
                    <stop offset="100%" stopColor="#FF9800" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: "#71717A", fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "#27272A" }} tickLine={false} interval="preserveStartEnd" />
                <YAxis tick={{ fontSize: 10, fill: "#71717A", fontFamily: "JetBrains Mono" }} axisLine={{ stroke: "#27272A" }} tickLine={false} domain={["dataMin", "dataMax"]} />
                <Tooltip contentStyle={{ background: "#0A0A0A", border: "1px solid #27272A", fontFamily: "JetBrains Mono", fontSize: 11 }} />
                <Area type="monotone" dataKey="close" stroke="#FF9800" strokeWidth={2} fill="url(#g)" />
              </AreaChart>
            </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center mono text-xs text-zinc-500">
                Historical price data is unavailable from the configured provider.
              </div>
            )}
          </div>

          {/* Stats grid */}
          <div className="grid grid-cols-4 border-t border-border">
            {[
              ["Open", fmtNum(q.open)],
              ["High", fmtNum(q.high)],
              ["Low", fmtNum(q.low)],
              ["Prev Close", fmtNum(q.prev_close)],
              ["Volume", Number(q.volume || 0).toLocaleString("en-IN")],
              ["Market Cap", fmtCr(data.meta.market_cap_cr)],
              ["P/E", fmtNum(data.meta.pe, 1)],
              ["Sector", data.sector?.name || "—"],
            ].map(([k, v]) => (
              <div key={k} className="p-4 border-r border-b border-border last:border-r-0" data-testid={`stat-${k.toLowerCase().replace(/\s/g, '-')}`}>
                <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{k}</div>
                <div className="mono text-base text-zinc-100 mt-1">{v}</div>
              </div>
            ))}
          </div>
        </div>

        {/* AI Verdict */}
        <div className="border-b border-border" data-testid="ai-analysis-panel">
          <div className="section-header"><span className="flex items-center gap-2"><Brain className="w-3 h-3" /> // AI VERDICT</span></div>
          {!analysis && (
            <div className="p-6 mono text-xs text-zinc-500">{loadingAi ? "Computing signals…" : ""}</div>
          )}
          {analysis && (
            <div className="p-6">
              <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Verdict</div>
              <div
                className="mono text-3xl mt-1 tracking-tight"
                style={{ color: verdictColor(analysis.technical.verdict) }}
                data-testid="ai-verdict"
              >
                {analysis.technical.verdict}
              </div>
              <div className="mt-2 flex items-center gap-3">
                <div className="flex-1 h-2 bg-[#1a1a1c]">
                  <div
                    className="h-full"
                    style={{ width: `${Number(analysis.technical.score || 0)}%`, background: verdictColor(analysis.technical.verdict) }}
                  />
                </div>
                <span className="mono text-xs text-zinc-300">{analysis.technical.score === null ? "—" : `${analysis.technical.score}/100`}</span>
              </div>

              <div className="mt-6 grid grid-cols-3 gap-3 mono text-xs">
                <div><div className="text-zinc-500 text-[10px] uppercase">RSI</div><div className="text-zinc-100">{analysis.technical.rsi}</div></div>
                <div><div className="text-zinc-500 text-[10px] uppercase">SMA20</div><div className="text-zinc-100">{fmtNum(analysis.technical.sma20)}</div></div>
                <div><div className="text-zinc-500 text-[10px] uppercase">SMA50</div><div className="text-zinc-100">{fmtNum(analysis.technical.sma50)}</div></div>
              </div>

              <div className="mt-6">
                <div className="mono text-[10px] uppercase tracking-widest text-amber">Signals</div>
                <ul className="mt-2 space-y-1.5 text-xs text-zinc-300">
                  {analysis.technical.reasons.map((r, i) => (
                    <li key={i} className="flex gap-2"><span className="text-amber">›</span>{r}</li>
                  ))}
                </ul>
              </div>

              <div className="mt-6 pt-6 border-t border-border">
                <div className="mono text-[10px] uppercase tracking-widest text-cyan flex items-center gap-2">
                  <TrendingUp className="w-3 h-3" /> Analyst Note
                </div>
                <p className="text-sm text-zinc-200 leading-relaxed mt-2" data-testid="ai-commentary">
                  {analysis.ai_commentary}
                </p>
              </div>

              <div className="mt-6 pt-4 border-t border-border flex items-start gap-2 text-[10px] mono text-zinc-600">
                <AlertTriangle className="w-3 h-3 mt-0.5" />
                Rule-based + AI. Not financial advice.
              </div>
            </div>
          )}
        </div>
      </div>

      {/* News */}
      <div className="border-b border-border">
        <div className="section-header"><span>// RELATED NEWS</span></div>
        <div>
          {(analysis?.news || []).map((n, idx) => (
            <a key={idx} href={n.link} target="_blank" rel="noreferrer" className="block px-4 py-3 cmd-row flex items-start gap-3" data-testid={`stock-news-${idx}`}>
              <div className="mono text-[10px] text-zinc-600 min-w-[80px]">{n.published ? new Date(n.published).toLocaleString("en-IN", { dateStyle: "short", timeStyle: "short" }) : "DATE UNKNOWN"}</div>
              <div className="flex-1">
                <div className="text-sm text-zinc-100">{n.title}</div>
                <div className="mono text-[10px] text-amber uppercase tracking-widest mt-1">{n.source}</div>
              </div>
            </a>
          ))}
          {analysis && (analysis.news?.length || 0) === 0 && (
            <div className="p-6 mono text-xs text-zinc-500">No directly related headlines.</div>
          )}
        </div>
      </div>
    </div>
  );
}
