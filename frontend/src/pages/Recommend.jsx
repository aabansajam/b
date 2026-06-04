import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api, fmtNum, fmtCr, cleanSymbol } from "@/lib/api";
import { Sparkles, Loader2 } from "lucide-react";

const RISKS = [
  { id: "low", label: "Conservative", desc: "Capital preservation, large-cap heavy" },
  { id: "medium", label: "Balanced", desc: "Mix of large + mid, moderate vol" },
  { id: "high", label: "Aggressive", desc: "Small/mid tilt, higher volatility" },
];

const HORIZONS = ["1y", "3y", "5y", "10y", "20y"];

export default function Recommend() {
  const [amount, setAmount] = useState(100000);
  const [risk, setRisk] = useState("medium");
  const [horizon, setHorizon] = useState("5y");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setLoading(true);
    setResult(null);
    try {
      const r = await api.post("/recommend", { amount: Number(amount), risk, horizon });
      setResult(r.data);
    } catch (e) {
      setResult({ error: "Failed to generate allocation" });
    } finally {
      setLoading(false);
    }
  };

  const bucketColor = {
    large_cap: "#FF9800",
    mid_cap: "#00E5FF",
    small_cap: "#A78BFA",
    debt: "#86EFAC",
    gold: "#FBBF24",
  };

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="recommend-page">
      <div className="border-b border-border p-6 flex items-center justify-between gap-6 flex-wrap">
        <div>
          <div className="mono text-[10px] uppercase tracking-widest text-amber flex items-center gap-2">
            <Sparkles className="w-3 h-3" /> AI ADVISOR · CLAUDE SONNET 4.6
          </div>
          <div className="text-4xl mt-1 text-zinc-100">Allocation Engine</div>
          <div className="text-sm text-zinc-500 mt-2 max-w-2xl">Enter how much you want to invest. We size positions across large/mid/small caps, debt and gold using your risk profile.</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3">
        <div className="lg:col-span-1 border-r border-border p-6" data-testid="recommend-form">
          <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Amount (₹)</div>
          <input
            type="number"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className="w-full mt-2 px-4 py-3 bg-[#0A0A0A] border border-border mono text-2xl text-zinc-100 focus:border-amber outline-none"
            data-testid="recommend-amount-input"
          />
          <div className="flex gap-2 mt-2">
            {[50000, 100000, 500000, 1000000].map((v) => (
              <button
                key={v}
                onClick={() => setAmount(v)}
                className="mono text-[10px] px-2 py-1 border border-border hover:border-amber text-zinc-400 hover:text-amber"
                data-testid={`recommend-quick-${v}`}
              >
                ₹{v / 1000}K
              </button>
            ))}
          </div>

          <div className="mt-8">
            <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Risk Profile</div>
            <div className="grid grid-cols-1 gap-2 mt-2">
              {RISKS.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setRisk(r.id)}
                  className={`text-left px-3 py-2 border ${risk === r.id ? "border-amber bg-amber-faint" : "border-border hover:border-zinc-600"}`}
                  data-testid={`recommend-risk-${r.id}`}
                >
                  <div className="mono text-xs uppercase tracking-widest text-zinc-100">{r.label}</div>
                  <div className="text-[11px] text-zinc-500 mt-0.5">{r.desc}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="mt-6">
            <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Horizon</div>
            <div className="flex gap-1 mt-2">
              {HORIZONS.map((h) => (
                <button
                  key={h}
                  onClick={() => setHorizon(h)}
                  className={`mono text-xs px-3 py-1.5 border ${horizon === h ? "border-amber bg-amber-faint text-amber" : "border-border text-zinc-400"}`}
                  data-testid={`recommend-horizon-${h}`}
                >
                  {h.toUpperCase()}
                </button>
              ))}
            </div>
          </div>

          <button
            onClick={submit}
            disabled={loading || !amount}
            className="w-full mt-8 py-3 mono text-sm tracking-widest bg-amber text-black hover:bg-zinc-100 disabled:opacity-50 flex items-center justify-center gap-2"
            style={{ background: loading ? "#27272A" : "#FF9800", color: loading ? "#A1A1AA" : "#000" }}
            data-testid="recommend-submit"
          >
            {loading ? <><Loader2 className="w-4 h-4 animate-spin" /> COMPUTING…</> : "BUILD MY PORTFOLIO →"}
          </button>
        </div>

        <div className="lg:col-span-2 p-6" data-testid="recommend-result">
          {!result && !loading && (
            <div className="h-full flex items-center justify-center text-zinc-600 mono text-xs uppercase tracking-widest">
              Awaiting input...
            </div>
          )}
          {loading && (
            <div className="h-full flex items-center justify-center text-amber mono text-xs uppercase tracking-widest gap-2">
              <Loader2 className="w-4 h-4 animate-spin" /> AI consulting market data...
            </div>
          )}
          {result && result.allocation && (
            <>
              <div className="mono text-[10px] uppercase tracking-widest text-amber">// AI ALLOCATION</div>
              <div className="mt-2 text-base text-zinc-200 leading-relaxed">{result.commentary}</div>

              <div className="mt-8 grid grid-cols-2 md:grid-cols-5 gap-2">
                {["large_cap", "mid_cap", "small_cap", "debt", "gold"].map((b) => {
                  const sum = result.allocation.filter(a => a.bucket === b).reduce((s, a) => s + a.weight_pct, 0);
                  return (
                    <div key={b} className="border border-border p-3">
                      <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{b.replace("_", " ")}</div>
                      <div className="mono text-xl mt-1" style={{ color: bucketColor[b] }}>{sum.toFixed(0)}%</div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-6 section-header"><span>// POSITION SIZING</span></div>
              <table className="w-full mono text-xs">
                <thead>
                  <tr className="border-b border-border text-[10px] uppercase tracking-widest text-zinc-500">
                    <th className="text-left p-3">Bucket</th>
                    <th className="text-left p-3">Instrument</th>
                    <th className="text-right p-3">Weight</th>
                    <th className="text-right p-3">Amount</th>
                    <th className="text-right p-3">Price</th>
                    <th className="text-right p-3">Shares</th>
                  </tr>
                </thead>
                <tbody>
                  {result.allocation.map((a, idx) => (
                    <tr key={idx} className="border-b border-border cmd-row" data-testid={`alloc-row-${idx}`}>
                      <td className="p-3">
                        <span className="px-2 py-0.5 text-[10px] uppercase" style={{ background: bucketColor[a.bucket] + "20", color: bucketColor[a.bucket] }}>
                          {a.bucket.replace("_", " ")}
                        </span>
                      </td>
                      <td className="p-3 text-zinc-100">
                        {a.symbol ? (
                          <Link to={`/stocks/${a.symbol}`} className="text-amber hover:underline">{a.name}</Link>
                        ) : a.instrument}
                      </td>
                      <td className="text-right p-3 text-zinc-300">{a.weight_pct}%</td>
                      <td className="text-right p-3 text-zinc-100">₹{fmtNum(a.amount, 0)}</td>
                      <td className="text-right p-3 text-zinc-400">{a.price ? `₹${fmtNum(a.price)}` : "—"}</td>
                      <td className="text-right p-3 text-amber">{a.shares !== undefined ? a.shares : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
