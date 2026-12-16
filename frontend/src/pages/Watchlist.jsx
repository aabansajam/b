import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, fmtNum, fmtPct, colorClass, cleanSymbol } from "@/lib/api";

const STORAGE_KEY = "terminal99.watchlist.v1";
function readSaved() {
  try {
    const value = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(value) ? value.filter((x) => typeof x === "string") : [];
  } catch { return []; }
}

export default function Watchlist() {
  const [symbols, setSymbols] = useState(readSaved);
  const [entry, setEntry] = useState("");
  const [quotes, setQuotes] = useState({});
  const [message, setMessage] = useState("");

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(symbols));
  }, [symbols]);

  useEffect(() => {
    let active = true;
    Promise.all(symbols.map(async (symbol) => {
      try {
        const response = await api.get("/stocks/" + encodeURIComponent(symbol));
        return [symbol, response.data.quote || {}];
      } catch { return [symbol, { status: "unavailable", price: null }]; }
    })).then((items) => {
      if (active) setQuotes(Object.fromEntries(items));
    });
    return () => { active = false; };
  }, [symbols]);

  const add = (event) => {
    event.preventDefault();
    const symbol = entry.trim().toUpperCase();
    if (!/^[A-Z0-9&._-]{1,24}\.(NS|BO)$/.test(symbol)) {
      setMessage("Enter an NSE or BSE provider symbol, for example RELIANCE.NS or 500325.BO.");
      return;
    }
    if (symbols.includes(symbol)) {
      setMessage("That instrument is already in this watchlist.");
      return;
    }
    setSymbols((items) => [...items, symbol]);
    setEntry(""); setMessage("");
  };

  return <div className="grid-bg min-h-[80vh]">
    <div className="border-b border-border p-6">
      <div className="mono text-[10px] text-amber tracking-widest uppercase">PERSONAL RESEARCH WORKSPACE</div>
      <h1 className="text-3xl text-zinc-100 mt-2">Watchlist</h1>
      <p className="text-sm text-zinc-500 mt-2">Saved on this browser only. Quotes are optional third-party observations and may be delayed or unavailable.</p>
    </div>
    <div className="p-5 border-b border-border">
      <form onSubmit={add} className="flex gap-2 max-w-xl">
        <input value={entry} onChange={(e) => setEntry(e.target.value)} placeholder="NSE or BSE symbol, e.g. RELIANCE.NS"
          className="flex-1 px-3 py-2 bg-[#09090b] border border-border mono text-sm text-zinc-100 outline-none focus:border-amber" />
        <button className="px-4 py-2 bg-amber text-black mono text-xs">ADD</button>
      </form>
      {message && <p role="alert" className="text-xs text-red-400 mt-2">{message}</p>}
    </div>
    <div className="overflow-x-auto">
      <table className="w-full min-w-[650px] mono text-xs">
        <thead><tr className="text-zinc-500 border-b border-border">
          <th className="text-left p-4">Instrument</th><th className="text-right p-4">Price</th>
          <th className="text-right p-4">Change</th><th className="text-left p-4">Source / status</th><th className="p-4"></th>
        </tr></thead>
        <tbody>{symbols.map((symbol) => {
          const quote = quotes[symbol] || {};
          return <tr key={symbol} className="border-b border-border hover:bg-[#101012]">
            <td className="p-4"><Link to={"/stocks/" + symbol} className="text-zinc-100 hover:text-amber">{cleanSymbol(symbol)}</Link><div className="text-zinc-600 mt-1">{symbol.endsWith(".NS") ? "NSE" : "BSE"}</div></td>
            <td className="p-4 text-right">{quote.price === null || quote.price === undefined ? "N/A" : "₹" + fmtNum(quote.price)}</td>
            <td className={"p-4 text-right " + colorClass(quote.change_pct)}>{quote.change_pct === null || quote.change_pct === undefined ? "N/A" : fmtPct(quote.change_pct)}</td>
            <td className="p-4 text-zinc-500">{quote.status === "available" ? quote.source : "Quote unavailable"}<div className="text-[10px] mt-1">{quote.fetched_at ? new Date(quote.fetched_at).toLocaleString("en-IN") : "No timestamp"}</div></td>
            <td className="p-4 text-right"><button onClick={() => setSymbols((items) => items.filter((item) => item !== symbol))} className="text-zinc-500 hover:text-red-400">REMOVE</button></td>
          </tr>;
        })}</tbody>
      </table>
      {!symbols.length && <div className="p-10 text-center text-xs text-zinc-500">Your watchlist is empty. Add an NSE or BSE symbol to begin.</div>}
    </div>
  </div>;
}
