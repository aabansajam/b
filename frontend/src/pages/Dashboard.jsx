import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, fmtNum, fmtPct, fmtCr, colorClass, cleanSymbol } from "@/lib/api";
import { TrendingUp, TrendingDown, ArrowRight, Newspaper } from "lucide-react";

export default function Dashboard() {
  const [indices, setIndices] = useState([]);
  const [sectors, setSectors] = useState([]);
  const [news, setNews] = useState([]);

  const load = async () => {
    try {
      const [i, s, n] = await Promise.all([
        api.get("/indices"),
        api.get("/sectors"),
        api.get("/news?limit=15&region=india"),
      ]);
      setIndices(i.data.indices || []);
      setSectors(s.data.sectors || []);
      setNews(n.data.items || []);
    } catch (e) {}
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="grid-bg">
      {/* Indices strip */}
      <section className="border-b border-border" data-testid="indices-section">
        <div className="section-header">
          <span>// INDICES</span>
          <span className="text-zinc-600">REFRESH 30s</span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-5">
          {indices.map((ix) => (
            <div key={ix.symbol} className="border-r border-border last:border-r-0 p-4" data-testid={`index-${ix.symbol}`}>
              <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{ix.name}</div>
              <div className="mono text-2xl mt-2 text-zinc-100 tracking-tight">{fmtNum(ix.price)}</div>
              <div className={`mono text-xs mt-1 ${colorClass(ix.change_pct)} flex items-center gap-1`}>
                {ix.change_pct >= 0 ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                {fmtNum(ix.change)} ({fmtPct(ix.change_pct)})
              </div>
            </div>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3">
        {/* Sectors heatmap */}
        <section className="lg:col-span-2 border-r border-b border-border" data-testid="sectors-grid-section">
          <div className="section-header">
            <span>// SECTOR HEATMAP</span>
            <Link to="/sectors" className="text-amber hover:underline flex items-center gap-1" data-testid="sectors-view-all">
              VIEW ALL <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4">
            {sectors.map((sec) => {
              const positive = sec.avg_change_pct !== null && sec.avg_change_pct !== undefined && sec.avg_change_pct >= 0;
              return (
                <Link
                  key={sec.id}
                  to={`/sectors/${sec.id}`}
                  className={`border-r border-b border-border p-4 hover:bg-[#101012] transition-colors ${sec.avg_change_pct === null ? "" : positive ? "bg-pos-faint" : "bg-neg-faint"}`}
                  data-testid={`sector-card-${sec.id}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="text-sm font-medium text-zinc-100">{sec.name}</div>
                    <div className={`mono text-xs ${colorClass(sec.avg_change_pct)}`}>{sec.avg_change_pct === null ? "N/A" : fmtPct(sec.avg_change_pct)}</div>
                  </div>
                  <div className="mt-3 mono text-[10px] text-zinc-500 uppercase tracking-widest">
                    {sec.stock_count} stocks · {fmtCr(sec.market_cap_cr)}
                  </div>
                  <div className="mt-3 flex gap-1 flex-wrap">
                    {sec.top_stocks.map((s) => (
                      <span key={s.symbol} className="mono text-[10px] px-1.5 py-0.5 bg-[#0a0a0a] border border-border text-zinc-400">
                        {cleanSymbol(s.symbol)}
                      </span>
                    ))}
                  </div>
                </Link>
              );
            })}
          </div>
        </section>

        {/* News feed */}
        <section className="border-b border-border" data-testid="news-feed-section">
          <div className="section-header">
            <span className="flex items-center gap-2"><Newspaper className="w-3 h-3" /> // NEWS FEED · INDIA</span>
            <Link to="/news" className="text-amber hover:underline">ALL →</Link>
          </div>
          <div className="max-h-[600px] overflow-auto">
            {news.map((n, idx) => (
              <a
                key={n.id || idx}
                href={n.link}
                target="_blank"
                rel="noreferrer"
                className="block px-4 py-3 cmd-row"
                data-testid={`news-item-${idx}`}
              >
                <div className="flex items-start gap-3">
                  <div className="mono text-[10px] text-zinc-600 min-w-[60px] pt-0.5">
                    {new Date(n.published).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })}
                  </div>
                  <div className="flex-1">
                    <div className="text-sm text-zinc-100 leading-snug">{n.title}</div>
                    <div className="mono text-[10px] text-amber mt-1 uppercase tracking-widest">{n.source}</div>
                  </div>
                </div>
              </a>
            ))}
            {!news.length && (
              <div className="px-4 py-8 mono text-xs text-zinc-500">No news observations available from RSS providers.</div>
            )}
          </div>
        </section>
      </div>

      {/* AI Advisor teaser */}
      <section className="border-b border-border" data-testid="ai-teaser">
        <div className="section-header"><span>// AI INSIGHT</span></div>
        <div className="p-8 flex items-center justify-between gap-6">
          <div>
            <div className="mono text-[10px] text-amber tracking-widest">CLAUDE SONNET 4.6 · ALLOCATION ENGINE</div>
            <div className="text-2xl mt-2 text-zinc-100">Tell me how much to invest. I'll size your positions.</div>
            <div className="text-sm text-zinc-400 mt-2">Risk-adjusted allocation across large/mid/small-cap with live NIFTY context.</div>
          </div>
          <Link
            to="/recommend"
            className="px-6 py-3 bg-amber text-black mono text-xs tracking-widest hover:bg-zinc-100"
            style={{ background: "#FF9800" }}
            data-testid="ai-teaser-cta"
          >
            BUILD MY PORTFOLIO →
          </Link>
        </div>
      </section>
    </div>
  );
}
