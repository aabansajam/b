import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, cleanSymbol } from "@/lib/api";
import { Search, X } from "lucide-react";

export default function SearchPalette({ open, onClose }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const nav = useNavigate();

  useEffect(() => {
    if (!q) { setResults([]); return; }
    let cancelled = false;
    const id = setTimeout(async () => {
      try {
        const r = await api.get(`/search?q=${encodeURIComponent(q)}`);
        if (!cancelled) setResults(r.data.matches || []);
      } catch (e) {}
    }, 150);
    return () => { cancelled = true; clearTimeout(id); };
  }, [q]);

  useEffect(() => {
    if (open) setQ("");
  }, [open]);

  useEffect(() => {
    const h = (e) => {
      if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        onClose(true);
      }
      if (e.key === "Escape") onClose(false);
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [onClose]);

  if (!open) return null;

  const pick = (sym) => {
    nav(`/stocks/${sym}`);
    onClose(false);
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-black/80 flex items-start justify-center pt-32"
      onClick={() => onClose(false)}
      data-testid="search-palette-overlay"
    >
      <div
        className="w-full max-w-2xl bg-[#0A0A0A] border border-border"
        onClick={(e) => e.stopPropagation()}
        data-testid="search-palette"
      >
        <div className="flex items-center gap-3 px-4 py-3 border-b border-border">
          <Search className="w-4 h-4 text-amber" />
          <input
            autoFocus
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search indexed companies by name or symbol…"
            className="flex-1 bg-transparent outline-none text-sm text-zinc-100 placeholder-zinc-500 mono"
            data-testid="search-palette-input"
          />
          <button onClick={() => onClose(false)} data-testid="search-palette-close">
            <X className="w-4 h-4 text-zinc-500 hover:text-zinc-200" />
          </button>
        </div>
        <div className="max-h-96 overflow-auto">
          {results.length === 0 && q && (
            <div className="px-4 py-6 text-sm text-zinc-500 mono">No matches.</div>
          )}
          {results.length === 0 && !q && (
            <div className="px-4 py-6 text-xs text-zinc-500 mono">
              Try: <span className="text-amber">RELIANCE</span>, <span className="text-amber">TCS</span>, <span className="text-amber">HDFC</span>… ⌘K to toggle.
            </div>
          )}
          {results.map((r) => (
            <button
              key={r.symbol}
              onClick={() => pick(r.symbol)}
              className="w-full text-left px-4 py-3 cmd-row flex justify-between items-center"
              data-testid={`search-result-${cleanSymbol(r.symbol)}`}
            >
              <div>
                <div className="text-sm text-zinc-100">{r.name}</div>
                <div className="mono text-[10px] uppercase tracking-widest text-zinc-500">{r.sector_id}</div>
              </div>
              <span className="mono text-xs text-amber">{cleanSymbol(r.symbol)}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
