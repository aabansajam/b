import React, { useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { Search, LayoutGrid, Newspaper, Activity, Calculator, Bookmark, BriefcaseBusiness } from "lucide-react";
import TickerTape from "@/components/TickerTape";
import SearchPalette from "@/components/SearchPalette";

const NAV = [
  { to: "/", label: "MARKET", icon: Activity, testid: "nav-terminal" },
  { to: "/sectors", label: "SECTORS", icon: LayoutGrid, testid: "nav-sectors" },
  { to: "/valuation", label: "MODELLING", icon: Calculator, testid: "nav-valuation" },
  { to: "/watchlist", label: "WATCHLIST", icon: Bookmark, testid: "nav-watchlist" },
  { to: "/portfolio", label: "PAPER", icon: BriefcaseBusiness, testid: "nav-paper-portfolio" },
  { to: "/news", label: "NEWS", icon: Newspaper, testid: "nav-news" },
];

export default function Layout() {
  const [searchOpen, setSearchOpen] = useState(false);
  return <div className="min-h-screen bg-black text-zinc-100 flex flex-col">
    <header className="min-h-12 border-b border-border bg-[#0A0A0A] flex items-center px-4 gap-6 sticky top-0 z-40 flex-wrap">
      <Link to="/" className="flex items-center gap-2 shrink-0" data-testid="header-logo">
        <div className="w-2 h-6 bg-amber" style={{ background: "#FF9800" }} />
        <span className="mono text-sm tracking-widest text-zinc-100">TERMINAL<span className="text-amber">99</span></span>
      </Link>
      <nav className="flex items-center gap-1 flex-wrap">
        {NAV.map((n) => <NavLink key={n.to} to={n.to} end={n.to === "/"}
          className={({ isActive }) => "mono text-[11px] tracking-widest px-3 py-1.5 flex items-center gap-1.5 " + (isActive ? "text-amber bg-amber-faint" : "text-zinc-400 hover:text-zinc-100")}
          data-testid={n.testid}><n.icon className="w-3 h-3" />{n.label}</NavLink>)}
      </nav>
      <div className="flex-1" />
      <button onClick={() => setSearchOpen(true)} className="flex items-center gap-2 px-3 py-1.5 border border-border hover:border-amber mono text-[11px] text-zinc-400" data-testid="header-search-btn">
        <Search className="w-3 h-3" />SEARCH COMPANY<kbd className="px-1.5 py-0.5 bg-[#1a1a1c] text-[10px]">Ctrl K</kbd>
      </button>
      <div className="mono text-[10px] text-amber tracking-widest">DATA SOURCE: UNOFFICIAL</div>
    </header>
    <TickerTape />
    <main className="flex-1"><Outlet /></main>
    <footer className="min-h-9 border-t border-border bg-[#0A0A0A] px-4 py-2 flex items-center justify-between gap-3 flex-wrap mono text-[10px] text-zinc-500 tracking-widest">
      <span>TERMINAL99 · YAHOO FINANCE / YFINANCE (UNOFFICIAL) · RSS NEWS</span>
      <span>LATENCY UNKNOWN · NOT EXCHANGE-CERTIFIED · RESEARCH ONLY</span>
    </footer>
    <SearchPalette open={searchOpen} onClose={setSearchOpen} />
  </div>;
}
