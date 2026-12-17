import React, { useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { Search, LayoutGrid, Newspaper, Briefcase, PieChart, Sparkles, Activity, Calculator, Scale } from "lucide-react";
import TickerTape from "@/components/TickerTape";
import SearchPalette from "@/components/SearchPalette";

const NAV = [
  { to: "/", label: "TERMINAL", icon: Activity, testid: "nav-terminal" },
  { to: "/sectors", label: "SECTORS", icon: LayoutGrid, testid: "nav-sectors" },
  { to: "/news", label: "NEWS", icon: Newspaper, testid: "nav-news" },
  { to: "/models", label: "MODELS", icon: Calculator, testid: "nav-models" },
  { to: "/valuation", label: "VALUATION", icon: Scale, testid: "nav-valuation" },
  { to: "/portfolios", label: "PORTFOLIOS", icon: Briefcase, testid: "nav-portfolios" },
  { to: "/mutual-funds", label: "MUTUAL FUNDS", icon: PieChart, testid: "nav-mutual-funds" },
  { to: "/recommend", label: "AI ADVISOR", icon: Sparkles, testid: "nav-recommend" },
];

export default function Layout() {
  const [searchOpen, setSearchOpen] = useState(false);

  return (
    <div className="min-h-screen bg-black text-zinc-100 flex flex-col">
      {/* Top Header */}
      <header className="h-12 border-b border-border bg-[#0A0A0A] flex items-center px-4 gap-6 sticky top-0 z-40">
        <Link to="/" className="flex items-center gap-2" data-testid="header-logo">
          <div className="w-2 h-6 bg-amber" style={{ background: "#FF9800" }} />
          <span className="mono text-sm tracking-widest text-zinc-100">TERMINAL<span className="text-amber">99</span></span>
        </Link>
        <nav className="flex items-center gap-1">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.to === "/"}
              className={({ isActive }) =>
                `mono text-[11px] tracking-widest px-3 py-1.5 flex items-center gap-1.5 transition-colors ${
                  isActive ? "text-amber bg-amber-faint" : "text-zinc-400 hover:text-zinc-100"
                }`
              }
              data-testid={n.testid}
            >
              <n.icon className="w-3 h-3" />
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="flex-1" />
        <button
          onClick={() => setSearchOpen(true)}
          className="flex items-center gap-2 px-3 py-1.5 border border-border hover:border-amber transition-colors mono text-[11px] text-zinc-400"
          data-testid="header-search-btn"
        >
          <Search className="w-3 h-3" />
          SEARCH STOCK
          <kbd className="px-1.5 py-0.5 bg-[#1a1a1c] text-[10px]">⌘K</kbd>
        </button>
        <div className="flex items-center gap-2 text-[11px] mono text-zinc-500">
          <span className="w-1.5 h-1.5 rounded-full bg-zinc-500" />
          NSE • BSE • PROVIDER STATUS
        </div>
      </header>

      <TickerTape />

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="h-9 border-t border-border bg-[#0A0A0A] px-4 flex items-center justify-between mono text-[10px] text-zinc-500 tracking-widest">
        <span>TERMINAL99 · MARKET DATA: UNOFFICIAL PROVIDER · DELAY STATUS UNKNOWN</span>
        <span>UNVERIFIED FINANCIAL FIGURES DISABLED · RESEARCH MODULES IN DEVELOPMENT</span>
      </footer>

      <SearchPalette open={searchOpen} onClose={setSearchOpen} />
    </div>
  );
}
