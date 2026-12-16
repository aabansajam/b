import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, fmtNum, cleanSymbol } from "@/lib/api";

const STORAGE_KEY = "terminal99.paper-portfolio.v1";
function readSaved() {
  try {
    const value = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "[]");
    return Array.isArray(value) ? value.filter((x) => x && typeof x.symbol === "string") : [];
  } catch { return []; }
}

export default function PaperPortfolio() {
  const [holdings, setHoldings] = useState(readSaved);
  const [form, setForm] = useState({ symbol: "", quantity: "", averageCost: "" });
  const [quotes, setQuotes] = useState({});
  const [message, setMessage] = useState("");

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(holdings));
  }, [holdings]);

  useEffect(() => {
    let active = true;
    Promise.all(holdings.map(async (holding) => {
      try {
        const response = await api.get("/stocks/" + encodeURIComponent(holding.symbol));
        return [holding.symbol, response.data.quote || {}];
      } catch { return [holding.symbol, { status: "unavailable", price: null }]; }
    })).then((items) => { if (active) setQuotes(Object.fromEntries(items)); });
    return () => { active = false; };
  }, [holdings]);

  const addHolding = (event) => {
    event.preventDefault();
    const symbol = form.symbol.trim().toUpperCase();
    const quantity = Number(form.quantity);
    const averageCost = Number(form.averageCost);
    if (!/^[A-Z0-9&._-]{1,24}\.(NS|BO)$/.test(symbol) ||
        !Number.isFinite(quantity) || quantity <= 0 ||
        !Number.isFinite(averageCost) || averageCost <= 0) {
      setMessage("Enter a valid .NS or .BO symbol, a positive quantity and a positive average cost.");
      return;
    }
    setHoldings((items) => [...items, { id: String(Date.now()) + "-" + symbol, symbol, quantity, averageCost }]);
    setForm({ symbol: "", quantity: "", averageCost: "" }); setMessage("");
  };

  const knownRows = holdings.map((holding) => {
    const quote = quotes[holding.symbol] || {};
    const currentPrice = quote.price === null || quote.price === undefined ? null : Number(quote.price);
    const costValue = holding.quantity * holding.averageCost;
    const currentValue = currentPrice === null ? null : holding.quantity * currentPrice;
    return { ...holding, quote, currentPrice, costValue, currentValue, pnl: currentValue === null ? null : currentValue - costValue };
  });
  const priced = knownRows.filter((row) => row.currentValue !== null);
  const totalCost = knownRows.reduce((sum, row) => sum + row.costValue, 0);
  const totalValue = priced.reduce((sum, row) => sum + row.currentValue, 0);
  const totalPnl = priced.reduce((sum, row) => sum + row.pnl, 0);
  const allPriced = priced.length === knownRows.length;

  return <div className="grid-bg min-h-[80vh]">
    <div className="border-b border-border p-6">
      <div className="mono text-[10px] text-amber tracking-widest uppercase">EDUCATIONAL SIMULATION · NO TRADES</div>
      <h1 className="text-3xl text-zinc-100 mt-2">Paper Portfolio</h1>
      <p className="text-sm text-zinc-500 mt-2">Holdings are stored locally in this browser. No orders are sent and this is not a brokerage account.</p>
    </div>
    <div className="grid grid-cols-1 md:grid-cols-3 border-b border-border">
      {[
        ["Cost basis", allPriced ? totalCost : null],
        ["Observed market value", allPriced ? totalValue : null],
        ["Unrealised P/L", allPriced ? totalPnl : null],
      ].map(([label, value]) => <div key={label} className="p-5 border-r border-border">
        <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</div>
        <div className="mono text-2xl text-zinc-100 mt-2">{value === null ? "N/A" : "₹" + fmtNum(value)}</div>
      </div>)}
    </div>
    <div className="p-5 border-b border-border">
      <form onSubmit={addHolding} className="grid grid-cols-1 md:grid-cols-4 gap-3 max-w-5xl">
        <label><span className="mono text-[10px] text-zinc-500">NSE / BSE symbol</span><input value={form.symbol} onChange={(e) => setForm((old) => ({ ...old, symbol: e.target.value }))} placeholder="RELIANCE.NS" className="w-full mt-1 px-3 py-2 bg-[#09090b] border border-border mono text-sm" /></label>
        <label><span className="mono text-[10px] text-zinc-500">Quantity</span><input type="number" min="0" step="any" value={form.quantity} onChange={(e) => setForm((old) => ({ ...old, quantity: e.target.value }))} className="w-full mt-1 px-3 py-2 bg-[#09090b] border border-border mono text-sm" /></label>
        <label><span className="mono text-[10px] text-zinc-500">Paper average cost / share (₹)</span><input type="number" min="0" step="any" value={form.averageCost} onChange={(e) => setForm((old) => ({ ...old, averageCost: e.target.value }))} className="w-full mt-1 px-3 py-2 bg-[#09090b] border border-border mono text-sm" /></label>
        <button className="self-end py-2 px-4 bg-amber text-black mono text-xs">ADD PAPER HOLDING</button>
      </form>
      {message && <p role="alert" className="text-xs text-red-400 mt-2">{message}</p>}
    </div>
    <div className="overflow-x-auto">
      <table className="w-full min-w-[850px] mono text-xs">
        <thead><tr className="text-zinc-500 border-b border-border">
          <th className="text-left p-4">Instrument</th><th className="text-right p-4">Quantity</th><th className="text-right p-4">Avg cost</th>
          <th className="text-right p-4">Observed price</th><th className="text-right p-4">Paper value</th><th className="text-right p-4">P/L</th><th></th>
        </tr></thead>
        <tbody>{knownRows.map((row) => <tr key={row.id} className="border-b border-border">
          <td className="p-4"><Link to={"/stocks/" + row.symbol} className="text-zinc-100 hover:text-amber">{cleanSymbol(row.symbol)}</Link><div className="text-zinc-600 mt-1">{row.quote.status === "available" ? row.quote.source : "Quote unavailable"}</div></td>
          <td className="p-4 text-right">{fmtNum(row.quantity, 4)}</td><td className="p-4 text-right">₹{fmtNum(row.averageCost)}</td>
          <td className="p-4 text-right">{row.currentPrice === null ? "N/A" : "₹" + fmtNum(row.currentPrice)}</td>
          <td className="p-4 text-right">{row.currentValue === null ? "N/A" : "₹" + fmtNum(row.currentValue)}</td>
          <td className={"p-4 text-right " + (row.pnl === null ? "text-zinc-500" : row.pnl >= 0 ? "text-pos" : "text-neg")}>{row.pnl === null ? "N/A" : "₹" + fmtNum(row.pnl)}</td>
          <td className="p-4 text-right"><button onClick={() => setHoldings((items) => items.filter((item) => item.id !== row.id))} className="text-zinc-500 hover:text-red-400">REMOVE</button></td>
        </tr>)}</tbody>
      </table>
      {!holdings.length && <div className="p-10 text-center text-xs text-zinc-500">No paper holdings yet.</div>}
    </div>
    <p className="p-5 text-[10px] text-zinc-600">Portfolio values are based only on provider quotes actually returned. Missing quotes cause aggregate values to show N/A. This simulation is local and is not synced or authenticated.</p>
  </div>;
}
