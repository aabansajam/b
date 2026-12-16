import React, { useEffect, useState } from "react";
import { api, fmtNum, fmtPct, cleanSymbol, colorClass } from "@/lib/api";
import { Link } from "react-router-dom";

export default function TickerTape() {
  const [items, setItems] = useState([]);

  const load = async () => {
    try {
      const r = await api.get("/ticker");
      setItems(r.data.items || []);
    } catch (e) {}
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, []);

  if (!items.length) return (
    <div className="h-9 border-y border-border bg-[#0A0A0A] flex items-center px-4 text-xs text-zinc-500 mono" data-testid="ticker-tape-loading">
      Market data is unavailable from the configured provider.
    </div>
  );

  const row = (item, idx) => (
    <Link
      key={`${item.symbol}-${idx}`}
      to={`/stocks/${item.symbol}`}
      className="inline-flex items-center gap-2 px-4 py-2 border-r border-border hover:bg-[#1a1a1c]"
      data-testid={`ticker-item-${cleanSymbol(item.symbol)}`}
    >
      <span className="mono text-xs text-zinc-300 font-medium">{cleanSymbol(item.symbol)}</span>
      <span className="mono text-xs text-zinc-100">{item.available && item.price !== null ? fmtNum(item.price) : "—"}</span>
      <span className={`mono text-xs ${colorClass(item.change_pct)}`}>{item.available && item.change_pct !== null ? fmtPct(item.change_pct) : "DATA N/A"}</span>
    </Link>
  );

  return (
    <div className="h-9 border-y border-border bg-[#0A0A0A] overflow-hidden relative" data-testid="ticker-tape">
      <div className="absolute left-0 top-0 h-full px-3 z-10 bg-[#0A0A0A] border-r border-border flex items-center gap-2">
        <span className="w-1.5 h-1.5 rounded-full bg-zinc-500" />
        <span className="mono text-[10px] text-amber tracking-widest">DELAY UNKNOWN</span>
      </div>
      <div className="ticker-track pl-24">
        {items.map(row)}
        {items.map((it, i) => row(it, i + items.length))}
      </div>
    </div>
  );
}
