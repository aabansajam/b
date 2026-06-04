import React, { useEffect, useState } from "react";
import { api, fmtNum, fmtCr, colorClass } from "@/lib/api";
import { Star } from "lucide-react";

export default function MutualFunds() {
  const [items, setItems] = useState([]);
  const [cats, setCats] = useState([]);
  const [cat, setCat] = useState("");
  const [selected, setSelected] = useState(null);
  const [sip, setSip] = useState(5000);
  const [years, setYears] = useState(10);

  useEffect(() => {
    const q = cat ? `?category=${cat}` : "";
    api.get(`/mutual-funds${q}`).then((r) => {
      setItems(r.data.items || []);
      setCats(r.data.categories || []);
    });
  }, [cat]);

  const projectSip = (f) => {
    const r = f.returns_5y / 100 / 12;
    const n = years * 12;
    const future = sip * ((Math.pow(1 + r, n) - 1) / r) * (1 + r);
    return future;
  };

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="mutual-funds-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber">MUTUAL FUNDS</div>
        <div className="text-3xl mt-2 text-zinc-100">Top Indian Funds</div>
        <div className="text-sm text-zinc-500 mt-2">Interactive SIP calculator. Click a fund to project returns.</div>
      </div>

      <div className="section-header">
        <span>// {items.length} FUNDS</span>
        <div className="flex gap-1 flex-wrap">
          <button onClick={() => setCat("")} className={`px-3 py-1 mono text-[10px] tracking-widest ${cat === "" ? "bg-amber text-black" : "text-zinc-400"}`} style={cat === "" ? { background: "#FF9800", color: "#000" } : {}} data-testid="mf-cat-all">ALL</button>
          {cats.map((c) => (
            <button key={c} onClick={() => setCat(c)} className={`px-3 py-1 mono text-[10px] tracking-widest uppercase ${cat === c ? "bg-amber text-black" : "text-zinc-400"}`} style={cat === c ? { background: "#FF9800", color: "#000" } : {}} data-testid={`mf-cat-${c.toLowerCase().replace(/\s/g, "-")}`}>
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3">
        <div className="lg:col-span-2 border-r border-border">
          <table className="w-full mono text-xs">
            <thead>
              <tr className="border-b border-border text-[10px] uppercase tracking-widest text-zinc-500">
                <th className="text-left p-3">Fund</th>
                <th className="text-left p-3">Category</th>
                <th className="text-right p-3">NAV</th>
                <th className="text-right p-3">1Y</th>
                <th className="text-right p-3">3Y</th>
                <th className="text-right p-3">5Y</th>
                <th className="text-right p-3">AUM</th>
                <th className="text-center p-3">★</th>
              </tr>
            </thead>
            <tbody>
              {items.map((f) => (
                <tr
                  key={f.id}
                  onClick={() => setSelected(f)}
                  className={`border-b border-border cmd-row cursor-pointer ${selected?.id === f.id ? "bg-amber-faint" : ""}`}
                  data-testid={`mf-row-${f.id}`}
                >
                  <td className="p-3 text-zinc-100">{f.name}</td>
                  <td className="p-3 text-zinc-400">{f.category}</td>
                  <td className="text-right p-3 text-zinc-100">{fmtNum(f.nav)}</td>
                  <td className={`text-right p-3 ${colorClass(f.returns_1y)}`}>{f.returns_1y}%</td>
                  <td className={`text-right p-3 ${colorClass(f.returns_3y)}`}>{f.returns_3y}%</td>
                  <td className={`text-right p-3 ${colorClass(f.returns_5y)}`}>{f.returns_5y}%</td>
                  <td className="text-right p-3 text-zinc-300">{fmtCr(f.aum_cr)}</td>
                  <td className="text-center p-3 text-amber">{"★".repeat(f.rating)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="p-6" data-testid="mf-sip-calc">
          <div className="mono text-[10px] uppercase tracking-widest text-amber">SIP CALCULATOR</div>
          {!selected && (
            <div className="text-sm text-zinc-500 mt-4">Select a fund from the list to project returns.</div>
          )}
          {selected && (
            <>
              <div className="text-lg text-zinc-100 mt-2">{selected.name}</div>
              <div className="mono text-[10px] text-zinc-500 uppercase mt-1">{selected.category} · {selected.risk}</div>

              <div className="mt-6">
                <label className="mono text-[10px] uppercase tracking-widest text-zinc-500">Monthly SIP (₹)</label>
                <input
                  type="number"
                  value={sip}
                  onChange={(e) => setSip(Number(e.target.value) || 0)}
                  className="w-full mt-2 px-3 py-2 bg-[#0A0A0A] border border-border mono text-sm text-zinc-100 focus:border-amber outline-none"
                  data-testid="mf-sip-input"
                />
              </div>

              <div className="mt-4">
                <label className="mono text-[10px] uppercase tracking-widest text-zinc-500">Years</label>
                <input
                  type="range"
                  min="1"
                  max="30"
                  value={years}
                  onChange={(e) => setYears(Number(e.target.value))}
                  className="w-full mt-2"
                  data-testid="mf-years-input"
                />
                <div className="mono text-xs text-zinc-300 mt-1">{years} years</div>
              </div>

              <div className="mt-6 pt-6 border-t border-border">
                <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">Projected Corpus</div>
                <div className="mono text-3xl text-pos mt-1" data-testid="mf-projection">
                  ₹{fmtNum(projectSip(selected), 0)}
                </div>
                <div className="mono text-xs text-zinc-500 mt-1">@ {selected.returns_5y}% CAGR (5Y trailing)</div>
                <div className="mono text-[10px] text-zinc-600 mt-2">Invested: ₹{fmtNum(sip * years * 12, 0)}</div>
              </div>

              <div className="mt-6 grid grid-cols-2 gap-3 mono text-xs">
                <div><div className="text-zinc-500 text-[10px] uppercase">Expense Ratio</div><div className="text-zinc-100">{selected.expense_ratio}%</div></div>
                <div><div className="text-zinc-500 text-[10px] uppercase">Min SIP</div><div className="text-zinc-100">₹{selected.min_sip}</div></div>
                <div><div className="text-zinc-500 text-[10px] uppercase">AUM</div><div className="text-zinc-100">{fmtCr(selected.aum_cr)}</div></div>
                <div><div className="text-zinc-500 text-[10px] uppercase">Rating</div><div className="text-amber">{"★".repeat(selected.rating)}</div></div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
