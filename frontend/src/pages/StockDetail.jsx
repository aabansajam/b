import React, { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { api, fmtNum, fmtPct, fmtCr, colorClass, cleanSymbol } from "@/lib/api";
import { AlertTriangle, TrendingUp } from "lucide-react";
import FinancialStatements from "@/components/FinancialStatements";
import CompanyProfileAndNews from "@/components/CompanyProfileAndNews";

const trendColor = (value) => {
  if (value?.includes("BULLISH")) return "#86EFAC";
  if (value?.includes("BEARISH")) return "#FB923C";
  if (value?.includes("NEUTRAL")) return "#FF9800";
  return "#71717A";
};

function CandlestickChart({ rows }) {
  const width = 900;
  const height = 350;
  const pad = { top: 18, right: 62, bottom: 30, left: 14 };
  const plotWidth = width - pad.left - pad.right;
  const totalPlotHeight = height - pad.top - pad.bottom;
  const pricePlotHeight = totalPlotHeight - 62;
  const volumeHeight = 42;
  const volumeTop = pad.top + pricePlotHeight + 12;
  const volumeBottom = volumeTop + volumeHeight;
  const highs = rows.map((row) => row.high);
  const lows = rows.map((row) => row.low);
  const maxPrice = Math.max(...highs);
  const minPrice = Math.min(...lows);
  const priceRange = maxPrice - minPrice || 1;
  const y = (price) => pad.top + ((maxPrice - price) / priceRange) * pricePlotHeight;
  const maxVolume = Math.max(1, ...rows.map((row) => Number(row.volume) || 0));
  const candleWidth = Math.max(2, Math.min(10, (plotWidth / rows.length) * 0.56));
  const labelEvery = Math.max(1, Math.floor(rows.length / 6));

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label="Historical OHLC candlestick chart with volume"
      className="w-full h-full"
      data-testid="candlestick-chart"
    >
      {[0, 0.25, 0.5, 0.75, 1].map((fraction) => {
        const yy = pad.top + fraction * pricePlotHeight;
        const value = maxPrice - fraction * priceRange;
        return (
          <g key={fraction}>
            <line x1={pad.left} x2={width - pad.right} y1={yy} y2={yy} stroke="#27272A" strokeDasharray="3 5" />
            <text x={width - pad.right + 7} y={yy + 4} fill="#71717A" fontSize="10">{fmtNum(value, 0)}</text>
          </g>
        );
      })}
      <text x={pad.left} y={volumeTop - 2} fill="#71717A" fontSize="9" letterSpacing="1.5">VOLUME</text>
      <line x1={pad.left} x2={width - pad.right} y1={volumeTop} y2={volumeTop} stroke="#27272A" />
      {rows.map((row, index) => {
        const x = pad.left + ((index + 0.5) / rows.length) * plotWidth;
        const up = row.close >= row.open;
        const color = up ? "#4ADE80" : "#F87171";
        const bodyTop = Math.min(y(row.open), y(row.close));
        const bodyHeight = Math.max(1.5, Math.abs(y(row.open) - y(row.close)));
        const volume = Number(row.volume) || 0;
        const volumeBarHeight = (volume / maxVolume) * volumeHeight;
        return (
          <g key={`${row.date}-${index}`}>
            <line x1={x} x2={x} y1={y(row.high)} y2={y(row.low)} stroke={color} strokeWidth="1.2" />
            <rect
              x={x - candleWidth / 2}
              y={bodyTop}
              width={candleWidth}
              height={bodyHeight}
              fill={color}
              stroke={color}
              strokeWidth="1"
            />
            {volume > 0 && (
              <rect
                x={x - candleWidth / 2}
                y={volumeBottom - volumeBarHeight}
                width={candleWidth}
                height={volumeBarHeight}
                fill={color}
                opacity="0.45"
              />
            )}
            {index % labelEvery === 0 && (
              <text x={x} y={height - 10} textAnchor="middle" fill="#71717A" fontSize="9">{row.date}</text>
            )}
          </g>
        );
      })}
    </svg>
  );
}
function Indicator({ label, value, suffix = "" }) {
  return (
    <div className="min-w-0">
      <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</div>
      <div className="mono text-sm text-zinc-100 mt-1 break-words">{value === null || value === undefined ? "—" : `${value}${suffix}`}</div>
    </div>
  );
}

export default function StockDetail() {
  const { symbol } = useParams();
  const [data, setData] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    setData(null);
    setAnalysis(null);

    const loadCompany = async () => {
      try {
        const response = await api.get(`/stocks/${encodeURIComponent(symbol)}`);
        if (active) setData(response.data);
      } catch (requestError) {
        if (active) setError("Company data could not be retrieved from the backend.");
      } finally {
        if (active) setLoading(false);
      }
    };
    const loadAnalysis = async () => {
      try {
        const response = await api.get(`/stocks/${encodeURIComponent(symbol)}/analysis`);
        if (active) setAnalysis(response.data);
      } catch (requestError) {
        if (active) setAnalysis(null);
      }
    };

    loadCompany();
    loadAnalysis();
    return () => { active = false; };
  }, [symbol]);

  const chartData = useMemo(() => (data?.history || [])
    .filter((row) => [row.open, row.high, row.low, row.close].every((value) => Number.isFinite(Number(value))))
    .map((row) => ({
      date: new Date(row.date).toLocaleDateString("en-IN", { month: "short", day: "numeric" }),
      open: Number(row.open),
      high: Number(row.high),
      low: Number(row.low),
      close: Number(row.close),
      volume: row.volume === null || row.volume === undefined ? null : Number(row.volume),
    })), [data]);

  if (loading) {
    return <div className="p-8 mono text-sm text-zinc-500" data-testid="stock-loading">Loading {symbol}…</div>;
  }
  if (error || !data) {
    return <div className="p-8 mono text-sm text-zinc-500" data-testid="stock-error">{error || "Company record unavailable."}</div>;
  }

  const quote = data.quote || {};
  const technical = analysis?.technical || {};
  const exchange = symbol?.endsWith(".BO") ? "BSE" : "NSE";

  return (
    <div className="grid-bg" data-testid="stock-detail-page">
      <div className="border-b border-border p-6 flex items-start justify-between gap-6 flex-wrap">
        <div>
          <div className="mono text-[10px] uppercase tracking-widest text-amber">{data.sector?.name || "STOCK"} · {exchange}</div>
          <div className="text-4xl mt-1 text-zinc-100">{data.name}</div>
          <div className="mono text-sm text-zinc-500 mt-1">{cleanSymbol(symbol)} · {symbol}</div>
        </div>
        <div className="text-right max-w-xl">
          <div className="mono text-5xl text-zinc-100" data-testid="stock-price">
            {quote.available && quote.price !== null ? `₹${fmtNum(quote.price)}` : "—"}
          </div>
          <div className={`mono text-lg ${quote.change_pct === null ? "text-zinc-500" : colorClass(quote.change_pct)}`} data-testid="stock-change">
            {quote.change_pct === null || quote.change_pct === undefined
              ? "CHANGE UNAVAILABLE"
              : `${fmtNum(quote.change)} · ${fmtPct(quote.change_pct)}`}
          </div>
          <div className="mono text-[10px] text-zinc-600 uppercase tracking-widest mt-1">
            {quote.available
              ? `${quote.source} · Delay: ${quote.delay_status} · Retrieved ${quote.retrieved_at ? new Date(quote.retrieved_at).toLocaleString("en-IN") : "unknown"}`
              : `QUOTE UNAVAILABLE · ${quote.error || "Provider data unavailable"}`}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3">
        <div className="lg:col-span-2 border-r border-b border-border">
          <div className="section-header">
            <span>// DAILY OHLC · PROVIDER HISTORY</span>
            <span className="mono text-[10px] text-zinc-500">SOURCE: {chartData.length ? "YFINANCE ADAPTER" : "UNAVAILABLE"}</span>
          </div>
          <div className="p-4 h-[360px]" data-testid="stock-chart">
            {chartData.length > 0 ? (
              <CandlestickChart rows={chartData} />
            ) : (
              <div className="h-full flex items-center justify-center mono text-xs text-zinc-500">
                Historical OHLC data is unavailable from the configured provider.
              </div>
            )}
          </div>
          <div className="grid grid-cols-4 border-t border-border">
            {[
              ["Open", fmtNum(quote.open)],
              ["High", fmtNum(quote.high)],
              ["Low", fmtNum(quote.low)],
              ["Previous close", fmtNum(quote.prev_close)],
              ["Volume", quote.volume === null || quote.volume === undefined ? "—" : Number(quote.volume).toLocaleString("en-IN")],
              ["Market cap", fmtCr(data.meta?.market_cap_cr)],
              ["P/E", fmtNum(data.meta?.pe, 1)],
              ["Sector", data.sector?.name || "—"],
            ].map(([label, value]) => (
              <div key={label} className="p-4 border-r border-b border-border" data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}>
                <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</div>
                <div className="mono text-sm text-zinc-100 mt-1">{value}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="border-b border-border" data-testid="technical-analysis-panel">
          <div className="section-header"><span>// TECHNICAL ANALYSIS</span></div>
          {!analysis && <div className="p-6 mono text-xs text-zinc-500">Technical indicators unavailable.</div>}
          {analysis && (
            <div className="p-6">
              <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Trend assessment · Not a recommendation</div>
              <div className="mono text-2xl mt-1" style={{ color: trendColor(technical.verdict) }} data-testid="technical-trend">
                {technical.verdict || "UNAVAILABLE"}
              </div>
              <div className="mt-2 flex items-center gap-3">
                <div className="flex-1 h-2 bg-[#1a1a1c]">
                  <div className="h-full" style={{ width: `${Number(technical.score || 0)}%`, background: trendColor(technical.verdict) }} />
                </div>
                <span className="mono text-xs text-zinc-300">{technical.score === null || technical.score === undefined ? "—" : `${technical.score}/100`}</span>
              </div>
              <div className="mt-6 grid grid-cols-2 gap-4">
                <Indicator label="RSI · 14" value={technical.rsi} />
                <Indicator label="SMA · 20" value={fmtNum(technical.sma20)} />
                <Indicator label="SMA · 50" value={fmtNum(technical.sma50)} />
                <Indicator label="MACD" value={fmtNum(technical.macd?.line, 4)} />
                <Indicator label="MACD signal" value={fmtNum(technical.macd?.signal, 4)} />
                <Indicator label="MACD histogram" value={fmtNum(technical.macd?.histogram, 4)} />
                <Indicator label="Bollinger upper" value={fmtNum(technical.bollinger_bands?.upper)} />
                <Indicator label="Bollinger middle" value={fmtNum(technical.bollinger_bands?.middle)} />
                <Indicator label="Bollinger lower" value={fmtNum(technical.bollinger_bands?.lower)} />
                <Indicator label="20-session observed low" value={fmtNum(technical.recent_20d_low)} />
                <Indicator label="20-session observed high" value={fmtNum(technical.recent_20d_high)} />
                <Indicator label="Volume vs 20D avg" value={technical.volume_vs_average_pct === null || technical.volume_vs_average_pct === undefined ? "—" : fmtNum(technical.volume_vs_average_pct)} suffix={technical.volume_vs_average_pct === null || technical.volume_vs_average_pct === undefined ? "" : "%"} />
              </div>

              <p className="text-[10px] text-zinc-600 mt-4">20-session low/high are observed historical extremes, not forecasts or guaranteed support/resistance levels.</p>
              <div className="mt-6">
                <div className="mono text-[10px] uppercase tracking-widest text-amber">Indicator notes</div>
                <ul className="mt-2 space-y-1.5 text-xs text-zinc-300">
                  {(technical.reasons || []).map((reason, index) => (
                    <li key={index} className="flex gap-2"><span className="text-amber">›</span>{reason}</li>
                  ))}
                </ul>
              </div>

              <div className="mt-6 pt-6 border-t border-border">
                <div className="mono text-[10px] uppercase tracking-widest text-cyan flex items-center gap-2">
                  <TrendingUp className="w-3 h-3" /> AI RESEARCH STATUS
                </div>
                <p className="text-sm text-zinc-200 leading-relaxed mt-2" data-testid="ai-commentary">
                  {analysis.ai_commentary}
                </p>
              </div>
              <div className="mt-6 pt-4 border-t border-border flex items-start gap-2 text-[10px] mono text-zinc-600">
                <AlertTriangle className="w-3 h-3 mt-0.5" />
                Technical trend indicators are descriptive, not investment recommendations.
              </div>
            </div>
          )}
        </div>
      </div>

      <CompanyProfileAndNews symbol={symbol} />
      <FinancialStatements symbol={symbol} />

      <div className="border-b border-border">
        <div className="section-header"><span>// RELATED MARKET NEWS · RSS</span></div>
        <div>
          {(analysis?.news || []).map((item, index) => (
            <a key={item.id || index} href={item.link} target="_blank" rel="noreferrer" className="block px-4 py-3 cmd-row flex items-start gap-3" data-testid={`stock-news-${index}`}>
              <div className="mono text-[10px] text-zinc-600 min-w-[90px]">
                {item.published ? new Date(item.published).toLocaleString("en-IN", { dateStyle: "short", timeStyle: "short" }) : "DATE UNKNOWN"}
              </div>
              <div className="flex-1">
                <div className="text-sm text-zinc-100">{item.title}</div>
                <div className="mono text-[10px] text-amber uppercase tracking-widest mt-1">{item.source}</div>
              </div>
            </a>
          ))}
          {analysis && (analysis.news?.length || 0) === 0 && (
            <div className="p-6 mono text-xs text-zinc-500">No related RSS headlines were returned.</div>
          )}
        </div>
      </div>
    </div>
  );
}
