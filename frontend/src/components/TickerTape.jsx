import React, { useEffect, useState } from "react";
import { api, fmtNum, fmtPct, cleanSymbol, colorClass } from "@/lib/api";
import { Link } from "react-router-dom";

export default function TickerTape() {
  const [items, setItems] = useState([]);
  useEffect(() => {
    const load = async () => {
      try {
        const response = await api.get("/ticker");
        setItems(response.data.items || []);
      } catch (error) { setItems([]); }
    };
    load();
    const timer = setInterval(load, 30000);
    return () => clearInterval(timer);
  }, []);
  if (!items.length) return <div className="min-h-9 border-y border-border bg-[#0A0A0A] flex items-center px-4 text-[10px] text-zinc-500 mono">
    MARKET DATA UNAVAILABLE · Provider has not returned ticker observations.
  </div>;
  return <div className="min-h-9 border-y border-border bg-[#0A0A0A] overflow-hidden relative" data-testid="ticker-tape">
    <div className="absolute left-0 top-0 h-full px-3 z-10 bg-[#0A0A0A] border-r border-border flex items-center">
      <span className="mono text-[10px] text-amber tracking-widest">MARKET DATA</span>
    </div>
    <div className="ticker-track pl-28">
      {[...items, ...items].map((item, index) => <Link key={item.symbol + "-" + index} to={"/stocks/" + item.symbol}
        className="inline-flex items-center gap-2 px-4 py-2 border-r border-border hover:bg-[#1a1a1c]">
        <span className="mono text-xs text-zinc-300">{cleanSymbol(item.symbol)}</span>
        <span className="mono text-xs text-zinc-100">{item.price === null ? "—" : fmtNum(item.price)}</span>
        <span className={"mono text-xs " + colorClass(item.change_pct)}>{item.change_pct === null ? "—" : fmtPct(item.change_pct)}</span>
        <span className="mono text-[9px] text-zinc-600">{item.status === "unavailable" ? "N/A" : "UNOFFICIAL"}</span>
      </Link>)}
    </div>
  </div>;
}
