import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function News() {
  const [items, setItems] = useState([]);
  const [region, setRegion] = useState("");

  const load = () => {
    const q = region ? `?region=${region}&limit=80` : "?limit=80";
    api.get(`/news${q}`).then((r) => setItems(r.data.items || []));
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
    // eslint-disable-next-line
  }, [region]);

  const tabs = [
    { id: "", label: "ALL" },
    { id: "india", label: "INDIA" },
    { id: "world", label: "WORLD" },
  ];

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="news-page">
      <div className="section-header">
        <span>// MARKET NEWSWIRE · RSS SOURCES</span>
        <div className="flex gap-1">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setRegion(t.id)}
              className={`px-3 py-1 mono text-[10px] tracking-widest ${region === t.id ? "bg-amber text-black" : "text-zinc-400 hover:text-zinc-100"}`}
              style={region === t.id ? { background: "#FF9800", color: "#000" } : {}}
              data-testid={`news-tab-${t.id || "all"}`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>
      <div className="divide-y divide-border">
        {items.map((n, idx) => (
          <a key={idx} href={n.link} target="_blank" rel="noreferrer" className="block px-6 py-4 cmd-row" data-testid={`news-row-${idx}`}>
            <div className="flex items-start gap-6">
              <div className="mono text-[10px] text-zinc-600 min-w-[100px] pt-1">
                {n.published ? new Date(n.published).toLocaleString("en-IN", { dateStyle: "short", timeStyle: "short" }) : "DATE UNKNOWN"}
              </div>
              <div className="flex-1">
                <div className="text-base text-zinc-100 leading-snug">{n.title}</div>
                {n.summary && <div className="text-xs text-zinc-500 mt-1 line-clamp-2">{n.summary}</div>}
                <div className="flex gap-3 mt-2 mono text-[10px] text-zinc-600 uppercase tracking-widest">
                  <span className="text-amber">{n.source}</span>
                  <span>{n.region}</span>
                </div>
              </div>
            </div>
          </a>
        ))}
        {!items.length && <div className="p-8 mono text-xs text-zinc-500">Loading newswire…</div>}
      </div>
    </div>
  );
}
