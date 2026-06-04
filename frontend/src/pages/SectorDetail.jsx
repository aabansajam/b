import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, fmtNum, fmtPct, fmtCr, colorClass, cleanSymbol } from "@/lib/api";

export default function SectorDetail() {
  const { sectorId } = useParams();
  const [data, setData] = useState(null);

  useEffect(() => {
    const load = () => api.get(`/sectors/${sectorId}`).then((r) => setData(r.data));
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, [sectorId]);

  if (!data) return <div className="p-8 mono text-sm text-zinc-500" data-testid="sector-loading">Loading sector data…</div>;

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="sector-detail-page">
      <div className="border-b border-border p-6 flex items-end justify-between">
        <div>
          <div className="mono text-[10px] uppercase tracking-widest text-amber">SECTOR</div>
          <div className="text-4xl mt-1 text-zinc-100">{data.sector.name}</div>
          <div className="text-sm text-zinc-500 mt-2">{data.sector.description}</div>
        </div>
        <div className="text-right">
          <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Avg Change</div>
          <div className={`mono text-3xl ${colorClass(data.avg_change_pct)}`}>{fmtPct(data.avg_change_pct)}</div>
        </div>
      </div>

      <div className="section-header"><span>// STOCKS IN SECTOR</span><span>{data.stocks.length} STOCKS</span></div>
      <table className="w-full mono text-xs">
        <thead>
          <tr className="border-b border-border text-[10px] uppercase tracking-widest text-zinc-500">
            <th className="text-left p-3">Symbol</th>
            <th className="text-left p-3">Name</th>
            <th className="text-right p-3">Price (₹)</th>
            <th className="text-right p-3">Change</th>
            <th className="text-right p-3">%</th>
            <th className="text-right p-3">Mkt Cap</th>
            <th className="text-right p-3">P/E</th>
            <th className="text-right p-3">Volume</th>
          </tr>
        </thead>
        <tbody>
          {data.stocks.map((s) => (
            <tr key={s.symbol} className="border-b border-border cmd-row" data-testid={`stock-row-${cleanSymbol(s.symbol)}`}>
              <td className="p-3">
                <Link to={`/stocks/${s.symbol}`} className="text-amber hover:underline">
                  {cleanSymbol(s.symbol)}
                </Link>
              </td>
              <td className="p-3 text-zinc-200">{s.name}</td>
              <td className="text-right p-3 text-zinc-100">{fmtNum(s.price)}</td>
              <td className={`text-right p-3 ${colorClass(s.change)}`}>{fmtNum(s.change)}</td>
              <td className={`text-right p-3 ${colorClass(s.change_pct)}`}>{fmtPct(s.change_pct)}</td>
              <td className="text-right p-3 text-zinc-300">{fmtCr(s.market_cap_cr)}</td>
              <td className="text-right p-3 text-zinc-300">{fmtNum(s.pe, 1)}</td>
              <td className="text-right p-3 text-zinc-500">{Number(s.volume || 0).toLocaleString("en-IN")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
