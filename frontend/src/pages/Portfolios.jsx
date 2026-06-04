import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, fmtNum, fmtPct, fmtCr, colorClass, cleanSymbol } from "@/lib/api";
import { Briefcase, Building2, User } from "lucide-react";

function PortfoliosList() {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    api.get("/portfolios").then((r) => setItems(r.data.portfolios || []));
  }, []);

  const filtered = filter === "all" ? items : items.filter((p) => p.type.toLowerCase().includes(filter));

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="portfolios-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber">POLITICIANS · INDUSTRIALISTS · BIG INVESTORS</div>
        <div className="text-3xl mt-2 text-zinc-100">Public Portfolios</div>
        <div className="text-sm text-zinc-500 mt-2 max-w-2xl">
          Curated from BSE/NSE promoter filings, ADR/MyNeta electoral affidavits, and disclosed shareholder filings. Live valuations where data is available.
        </div>
      </div>

      <div className="section-header">
        <span>// {filtered.length} TRACKED</span>
        <div className="flex gap-1">
          {["all", "politician", "industrialist", "investor"].map((t) => (
            <button
              key={t}
              onClick={() => setFilter(t)}
              className={`px-3 py-1 mono text-[10px] tracking-widest uppercase ${filter === t ? "bg-amber text-black" : "text-zinc-400 hover:text-zinc-100"}`}
              style={filter === t ? { background: "#FF9800", color: "#000" } : {}}
              data-testid={`portfolio-filter-${t}`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
        {filtered.map((p) => {
          const Icon = p.type === "Politician" ? User : p.type === "Industrialist" ? Building2 : Briefcase;
          return (
            <Link
              key={p.id}
              to={`/portfolios/${p.id}`}
              className="p-6 border-r border-b border-border hover:bg-[#101012]"
              data-testid={`portfolio-card-${p.id}`}
            >
              <div className="flex items-start gap-4">
                <div className="w-12 h-12 bg-[#1a1a1c] border border-border flex items-center justify-center">
                  <Icon className="w-5 h-5 text-amber" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-lg text-zinc-100 truncate">{p.name}</div>
                  <div className="mono text-[10px] uppercase tracking-widest text-zinc-500 mt-0.5">{p.type}</div>
                </div>
              </div>
              <div className="text-sm text-zinc-400 mt-3">{p.role}</div>
              <div className="grid grid-cols-2 gap-4 mt-6">
                <div>
                  <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Net Worth</div>
                  <div className="mono text-lg text-zinc-100">{fmtCr(p.net_worth_cr)}</div>
                </div>
                <div>
                  <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Holdings</div>
                  <div className="mono text-lg text-amber">{p.holdings_count}</div>
                </div>
              </div>
              {p.live_holdings_value_cr && (
                <div className="mt-4 pt-4 border-t border-border">
                  <div className="mono text-[10px] uppercase tracking-widest text-cyan">Live Value</div>
                  <div className="mono text-base text-zinc-100">{fmtCr(p.live_holdings_value_cr)}</div>
                </div>
              )}
            </Link>
          );
        })}
      </div>
    </div>
  );
}

function PortfolioDetail() {
  const { id } = useParams();
  const [p, setP] = useState(null);
  useEffect(() => {
    const load = () => api.get(`/portfolios/${id}`).then((r) => setP(r.data));
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, [id]);
  if (!p) return <div className="p-8 mono text-sm text-zinc-500">Loading portfolio…</div>;

  return (
    <div className="grid-bg" data-testid="portfolio-detail-page">
      <div className="border-b border-border p-6 flex items-end justify-between gap-6 flex-wrap">
        <div>
          <div className="mono text-[10px] uppercase tracking-widest text-amber">{p.type}</div>
          <div className="text-4xl mt-1 text-zinc-100">{p.name}</div>
          <div className="text-sm text-zinc-400 mt-1">{p.role}</div>
        </div>
        <div className="text-right">
          <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Total Live Value</div>
          <div className="mono text-3xl text-zinc-100">{fmtCr(p.total_value_cr)}</div>
          <div className="mono text-[10px] mt-1 text-zinc-500">Net Worth: {fmtCr(p.net_worth_cr)}</div>
        </div>
      </div>

      <div className="section-header"><span>// DISCLOSED HOLDINGS</span></div>
      <table className="w-full mono text-xs">
        <thead>
          <tr className="border-b border-border text-[10px] uppercase tracking-widest text-zinc-500">
            <th className="text-left p-3">Stock</th>
            <th className="text-right p-3">Shares</th>
            <th className="text-right p-3">Stake</th>
            <th className="text-right p-3">Price</th>
            <th className="text-right p-3">Change</th>
            <th className="text-right p-3">Value</th>
            <th className="text-left p-3">Note</th>
          </tr>
        </thead>
        <tbody>
          {p.holdings.map((h, idx) => (
            <tr key={idx} className="border-b border-border cmd-row" data-testid={`holding-row-${idx}`}>
              <td className="p-3">
                {h.price ? (
                  <Link to={`/stocks/${h.symbol}`} className="text-amber hover:underline">{h.name || cleanSymbol(h.symbol)}</Link>
                ) : <span className="text-zinc-300">{h.name || cleanSymbol(h.symbol)}</span>}
              </td>
              <td className="text-right p-3 text-zinc-200">{Number(h.shares || 0).toLocaleString("en-IN")}</td>
              <td className="text-right p-3 text-zinc-300">{h.stake_pct ? `${h.stake_pct}%` : "—"}</td>
              <td className="text-right p-3 text-zinc-100">{h.price ? `₹${fmtNum(h.price)}` : "—"}</td>
              <td className={`text-right p-3 ${colorClass(h.change_pct || 0)}`}>{h.change_pct !== null && h.change_pct !== undefined ? fmtPct(h.change_pct) : "—"}</td>
              <td className="text-right p-3 text-zinc-100">{h.value_cr ? fmtCr(h.value_cr) : "—"}</td>
              <td className="p-3 text-zinc-500 text-[11px]">{h.value_note || ""}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="border-t border-border p-6 bg-[#0A0A0A]">
        <div className="mono text-[10px] uppercase tracking-widest text-cyan">// SPECULATION</div>
        <div className="text-base text-zinc-200 mt-2 max-w-3xl">{p.speculation}</div>
        <div className="mono text-[10px] text-zinc-600 mt-4">Source: ADR/MyNeta affidavits + BSE/NSE disclosed shareholding. Indicative only.</div>
      </div>
    </div>
  );
}

export { PortfoliosList, PortfolioDetail };
