import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, fmtPct, fmtCr, colorClass, cleanSymbol } from "@/lib/api";
import { ArrowRight } from "lucide-react";

export default function Sectors() {
  const [sectors, setSectors] = useState([]);

  useEffect(() => {
    api.get("/sectors").then((r) => setSectors(r.data.sectors || []));
    const t = setInterval(() => api.get("/sectors").then((r) => setSectors(r.data.sectors || [])), 30000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="sectors-page">
      <div className="section-header"><span>// ALL SECTORS</span><span className="text-zinc-600">{sectors.length} TRACKED</span></div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
        {sectors.map((s) => {
          const positive = s.avg_change_pct !== null && s.avg_change_pct !== undefined && s.avg_change_pct >= 0;
          return (
            <Link
              to={`/sectors/${s.id}`}
              key={s.id}
              className={`p-6 border-r border-b border-border hover:bg-[#101012] ${s.avg_change_pct === null ? "" : positive ? "bg-pos-faint" : "bg-neg-faint"}`}
              data-testid={`sector-row-${s.id}`}
            >
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-xl text-zinc-100 font-medium">{s.name}</div>
                  <div className="text-sm text-zinc-500 mt-1">{s.description}</div>
                </div>
                <div className={`mono text-lg ${colorClass(s.avg_change_pct)}`}>{fmtPct(s.avg_change_pct)}</div>
              </div>
              <div className="mt-6 flex justify-between items-end">
                <div>
                  <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">Market Cap</div>
                  <div className="mono text-base text-zinc-100">{fmtCr(s.market_cap_cr)}</div>
                </div>
                <div className="flex gap-1 flex-wrap justify-end">
                  {s.top_stocks.map((t) => (
                    <span key={t.symbol} className="mono text-[10px] px-2 py-0.5 border border-border text-zinc-400">
                      {cleanSymbol(t.symbol)}
                    </span>
                  ))}
                </div>
                <ArrowRight className="w-4 h-4 text-amber" />
              </div>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
