import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, fmtNum, fmtPct } from "@/lib/api";
import { Briefcase, Plus, LogIn, LogOut, RefreshCw, Trash2, Eye, EyeOff } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const TOKEN_KEY = "terminal99_access_token";

function ActionButton({ children, onClick, disabled = false, variant = "secondary", type = "button" }) {
  const primary = variant === "primary";
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex items-center justify-center gap-2 px-4 py-2 mono text-[10px] tracking-widest border disabled:opacity-40 ${primary ? "bg-amber text-black border-amber" : "border-border text-zinc-300 hover:border-amber"}`}
      style={primary ? { background: "#FF9800" } : {}}
    >
      {children}
    </button>
  );
}

function TextInput({ label, value, onChange, placeholder, type = "text", required = false, min, step }) {
  return (
    <label className="block min-w-0">
      {label && <span className="mono text-[10px] uppercase tracking-widest text-zinc-500">{label}</span>}
      <input
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        required={required}
        min={min}
        step={step}
        className="w-full mt-1 px-3 py-2 bg-[#09090B] border border-border focus:border-amber outline-none mono text-xs text-zinc-100 placeholder:text-zinc-700"
      />
    </label>
  );
}

function Workspace() {
  const { id: routePortfolioId } = useParams();
  const [token, setToken] = useState("");
  const [user, setUser] = useState(null);
  const [workspaceStatus, setWorkspaceStatus] = useState("checking");
  const [workspaceHealth, setWorkspaceHealth] = useState(null);
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [watchlists, setWatchlists] = useState([]);
  const [watchlistQuotes, setWatchlistQuotes] = useState({});
  const [portfolios, setPortfolios] = useState([]);
  const [watchlistName, setWatchlistName] = useState("");
  const [portfolioName, setPortfolioName] = useState("");
  const [watchSymbols, setWatchSymbols] = useState({});
  const [positionForms, setPositionForms] = useState({});
  const [valuations, setValuations] = useState({});
  const [valuationHistory, setValuationHistory] = useState({});
  const [selectedPortfolio, setSelectedPortfolio] = useState(routePortfolioId || "");

  const setAuthHeader = useCallback((value) => {
    if (value) api.defaults.headers.common.Authorization = `Bearer ${value}`;
    else delete api.defaults.headers.common.Authorization;
  }, []);

  const signOut = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY);
    setAuthHeader("");
    setToken("");
    setUser(null);
    setWatchlists([]);
    setPortfolios([]);
    setValuations({});
    setValuationHistory({});
    setWatchlistQuotes({});
    setSelectedPortfolio("");
    setNotice("Signed out.");
    setError("");
  }, [setAuthHeader]);

  const loadWorkspace = useCallback(async () => {
    setBusy(true);
    setError("");
    try {
      const [me, watch, paper] = await Promise.all([
        api.get("/auth/me"),
        api.get("/watchlists"),
        api.get("/paper-portfolios"),
      ]);
      setUser(me.data.user);
      setWatchlists(watch.data.watchlists || []);
      setWatchlistQuotes({});
      setPortfolios(paper.data.portfolios || []);
      setNotice("");
    } catch (requestError) {
      const status = requestError?.response?.status;
      if (status === 401) signOut();
      setError(
        requestError?.response?.data?.detail ||
        requestError?.message ||
        "Workspace data could not be loaded."
      );
    } finally {
      setBusy(false);
    }
  }, [signOut]);

  useEffect(() => {
    let active = true;
    api.get("/health")
      .then((response) => {
        if (!active) return;
        setWorkspaceHealth(response.data);
        setWorkspaceStatus(response.data.workspace_auth_configured ? "ready" : "not_configured");
      })
      .catch(() => {
        if (active) setWorkspaceStatus("unavailable");
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const stored = sessionStorage.getItem(TOKEN_KEY);
    if (!stored) return;
    setToken(stored);
    setAuthHeader(stored);
    loadWorkspace();
  }, [setAuthHeader, loadWorkspace]);

  useEffect(() => {
    if (routePortfolioId) setSelectedPortfolio(routePortfolioId);
  }, [routePortfolioId]);

  const authenticate = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const endpoint = mode === "register" ? "/auth/register" : "/auth/login";
      const response = await api.post(endpoint, { email, password });
      const accessToken = response.data.access_token;
      sessionStorage.setItem(TOKEN_KEY, accessToken);
      setToken(accessToken);
      setAuthHeader(accessToken);
      setUser(response.data.user);
      setPassword("");
      await loadWorkspace();
      setNotice(mode === "register" ? "Account created." : "Signed in.");
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
        requestError?.message ||
        "Authentication failed."
      );
    } finally {
      setLoading(false);
    }
  };

  const createWatchlist = async (event) => {
    event.preventDefault();
    if (!watchlistName.trim()) return;
    setBusy(true);
    setError("");
    try {
      await api.post("/watchlists", { name: watchlistName.trim() });
      setWatchlistName("");
      await loadWorkspace();
      setNotice("Watchlist created.");
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not create watchlist.");
    } finally {
      setBusy(false);
    }
  };

  const updateWatchSymbol = async (event, watchlistId, action) => {
    event.preventDefault();
    const inputKey = action === "remove" ? `remove-${watchlistId}` : watchlistId;
    const symbol = (watchSymbols[inputKey] || "").trim().toUpperCase();
    if (!symbol) return;
    setBusy(true);
    setError("");
    try {
      await api.put(`/watchlists/${watchlistId}/symbols`, { symbol, action });
      setWatchSymbols((current) => ({ ...current, [inputKey]: "" }));
      await loadWorkspace();
      setNotice(action === "add" ? `${symbol} added.` : `${symbol} removed.`);
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not update watchlist.");
    } finally {
      setBusy(false);
    }
  };

  const loadWatchlistQuotes = async (watchlistId) => {
    setError("");
    setBusy(true);
    try {
      const response = await api.get(`/watchlists/${watchlistId}/quotes`);
      setWatchlistQuotes((current) => ({ ...current, [watchlistId]: response.data }));
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not refresh watchlist quotes.");
    } finally {
      setBusy(false);
    }
  };

  const deleteWatchlist = async (watchlistId) => {
    setBusy(true);
    setError("");
    try {
      await api.delete(`/watchlists/${watchlistId}`);
      await loadWorkspace();
      setNotice("Watchlist deleted.");
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not delete watchlist.");
    } finally {
      setBusy(false);
    }
  };

  const createPortfolio = async (event) => {
    event.preventDefault();
    if (!portfolioName.trim()) return;
    setBusy(true);
    setError("");
    try {
      const response = await api.post("/paper-portfolios", { name: portfolioName.trim() });
      setPortfolioName("");
      setSelectedPortfolio(response.data.id);
      await loadWorkspace();
      setNotice("Paper portfolio created.");
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not create paper portfolio.");
    } finally {
      setBusy(false);
    }
  };

  const setPositionField = (portfolioId, field, value) => {
    setPositionForms((current) => ({
      ...current,
      [portfolioId]: { symbol: "", shares: "", average_cost: "", ...(current[portfolioId] || {}), [field]: value },
    }));
  };

  const addPosition = async (event, portfolioId) => {
    event.preventDefault();
    const form = positionForms[portfolioId] || {};
    setBusy(true);
    setError("");
    try {
      await api.put(`/paper-portfolios/${portfolioId}/positions`, {
        symbol: form.symbol,
        shares: Number(form.shares),
        average_cost: Number(form.average_cost),
      });
      setPositionForms((current) => ({ ...current, [portfolioId]: { symbol: "", shares: "", average_cost: "" } }));
      await loadValuation(portfolioId);
      await loadWorkspace();
      setNotice("Paper position saved.");
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not save paper position.");
    } finally {
      setBusy(false);
    }
  };

  const deletePaperPosition = async (portfolioId, symbol) => {
    setBusy(true);
    setError("");
    try {
      await api.delete(`/paper-portfolios/${portfolioId}/positions/${encodeURIComponent(symbol)}`);
      await loadValuation(portfolioId);
      await loadWorkspace();
      setNotice(`${symbol} removed from the paper portfolio.`);
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not remove paper position.");
    } finally {
      setBusy(false);
    }
  };

  const loadValuation = async (portfolioId) => {
    setError("");
    try {
      // Valuation writes a snapshot. Fetch history only after that request completes.
      const valuationResponse = await api.get(`/paper-portfolios/${portfolioId}/valuation`);
      const historyResponse = await api.get(`/paper-portfolios/${portfolioId}/history`);
      setValuations((current) => ({ ...current, [portfolioId]: valuationResponse.data }));
      setValuationHistory((current) => ({ ...current, [portfolioId]: historyResponse.data.history || [] }));
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Could not value this paper portfolio.");
    }
  };

  if (!token || !user) {
    return (
      <div className="grid-bg min-h-[80vh]" data-testid="portfolios-page">
        <div className="border-b border-border p-6">
          <div className="mono text-[10px] uppercase tracking-widest text-amber">PERSONAL WORKSPACE</div>
          <div className="text-3xl mt-2 text-zinc-100">Watchlists & Paper Portfolios</div>
          <p className="text-sm text-zinc-500 mt-2 max-w-2xl">
            Create a Terminal99 account to save your own watchlists and paper positions.
            This tracks hypothetical positions only; it does not place real orders.
          </p>
        </div>
        <div className="p-6">
          {workspaceStatus === "checking" && (
            <div className="max-w-md border border-border p-4 mono text-xs text-zinc-500">CHECKING DATABASE AND AUTHENTICATION CONFIGURATION…</div>
          )}
          {workspaceStatus === "unavailable" && (
            <div className="max-w-md border border-border p-4">
              <div className="mono text-xs text-amber">BACKEND UNAVAILABLE</div>
              <p className="text-sm text-zinc-400 mt-2">The workspace health endpoint could not be reached. Check the backend service and try again.</p>
            </div>
          )}
          {workspaceStatus === "not_configured" && (
            <div className="max-w-md border border-border p-4" data-testid="workspace-not-configured">
              <div className="mono text-xs text-amber">WORKSPACE SETUP REQUIRED</div>
              <p className="text-sm text-zinc-300 mt-2">Account registration and saved portfolios are disabled until the server has a reachable MongoDB database and a JWT signing secret of at least 32 bytes.</p>
              <div className="mono text-[10px] text-zinc-600 mt-3">DATABASE: {workspaceHealth?.database || "unknown"} · AUTH: NOT CONFIGURED</div>
            </div>
          )}
          {workspaceStatus === "ready" && (
          <form onSubmit={authenticate} className="max-w-md border border-border p-5">
            <div className="mono text-[10px] uppercase tracking-widest text-amber">{mode === "register" ? "CREATE ACCOUNT" : "SIGN IN"}</div>
            <div className="mt-5 space-y-4">
              <TextInput label="Email" value={email} onChange={setEmail} type="email" required placeholder="you@example.com" />
              <div className="relative">
                <TextInput label="Password · at least 12 characters" value={password} onChange={setPassword} type={showPassword ? "text" : "password"} required placeholder="Enter password" />
                <button type="button" onClick={() => setShowPassword((value) => !value)} className="absolute right-3 bottom-2 text-zinc-500" aria-label={showPassword ? "Hide password" : "Show password"}>
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <ActionButton type="submit" variant="primary" disabled={loading}>
                <LogIn className="w-3 h-3" /> {loading ? "PLEASE WAIT…" : mode === "register" ? "CREATE ACCOUNT" : "SIGN IN"}
              </ActionButton>
            </div>
            <div className="mt-5 pt-4 border-t border-border text-xs text-zinc-500">
              {mode === "register" ? "Already have an account?" : "New to Terminal99?"}{" "}
              <button type="button" onClick={() => { setMode(mode === "register" ? "login" : "register"); setError(""); }} className="text-amber underline">
                {mode === "register" ? "Sign in" : "Create an account"}
              </button>
            </div>
            <p className="mt-4 text-[10px] leading-relaxed text-zinc-600">
              Workspace access requires server-side MongoDB and JWT configuration. Passwords are stored as scrypt hashes; the access token is kept in this browser tab's session storage.
            </p>
          </form>
          )}
          {error && <div className="mt-4 max-w-md border border-red-900/70 bg-red-950/20 p-3 text-sm text-red-300" role="alert">{error}</div>}
          {notice && <div className="mt-4 max-w-md text-sm text-zinc-400">{notice}</div>}
        </div>
      </div>
    );
  }

  const selected = portfolios.find((portfolio) => portfolio.id === selectedPortfolio);
  const selectedValuation = valuations[selectedPortfolio];

  return (
    <div className="grid-bg min-h-[80vh]" data-testid="portfolios-page">
      <div className="border-b border-border p-6 flex justify-between gap-4 flex-wrap">
        <div>
          <div className="mono text-[10px] uppercase tracking-widest text-amber">PERSONAL WORKSPACE</div>
          <div className="text-3xl mt-2 text-zinc-100">Watchlists & Paper Portfolios</div>
          <div className="text-sm text-zinc-500 mt-2">Signed in as {user.email}</div>
        </div>
        <div className="flex gap-2 items-start">
          <ActionButton onClick={loadWorkspace} disabled={busy}><RefreshCw className="w-3 h-3" /> REFRESH</ActionButton>
          <ActionButton onClick={signOut}><LogOut className="w-3 h-3" /> SIGN OUT</ActionButton>
        </div>
      </div>

      {error && <div className="mx-6 mt-5 border border-red-900/70 bg-red-950/20 p-3 text-sm text-red-300" role="alert">{error}</div>}
      {notice && <div className="mx-6 mt-5 text-xs text-zinc-400">{notice}</div>}

      <section className="border-b border-border">
        <div className="section-header"><span>// SAVED WATCHLISTS · {watchlists.length}</span></div>
        <div className="p-6">
          <form onSubmit={createWatchlist} className="flex flex-wrap gap-2 max-w-xl">
            <div className="flex-1 min-w-[220px]"><TextInput label="New watchlist name" value={watchlistName} onChange={setWatchlistName} required placeholder="e.g. Long-term research" /></div>
            <div className="self-end"><ActionButton type="submit" variant="primary" disabled={busy || !watchlistName.trim()}><Plus className="w-3 h-3" /> CREATE WATCHLIST</ActionButton></div>
          </form>

          {watchlists.length === 0 && <p className="text-xs text-zinc-600 mt-5">No watchlists yet.</p>}
          <div className="mt-5 grid grid-cols-1 xl:grid-cols-2 gap-3">
            {watchlists.map((watchlist) => (
              <div key={watchlist.id} className="border border-border p-4">
                <div className="flex justify-between gap-3">
                  <div className="text-sm text-zinc-100">{watchlist.name}</div>
                  <button type="button" onClick={() => deleteWatchlist(watchlist.id)} disabled={busy} className="text-zinc-600 hover:text-red-300" aria-label="Delete watchlist"><Trash2 className="w-4 h-4" /></button>
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2 mt-3">
                  <div className="mono text-[10px] text-zinc-600">{watchlist.symbols?.length || 0} SAVED SYMBOLS</div>
                  <ActionButton onClick={() => loadWatchlistQuotes(watchlist.id)} disabled={busy || !watchlist.symbols?.length}><RefreshCw className="w-3 h-3" /> REFRESH QUOTES</ActionButton>
                </div>
                <div className="overflow-x-auto mt-2">
                  <table className="w-full min-w-[420px] mono text-[10px]">
                    <tbody>
                      {(watchlistQuotes[watchlist.id]?.quotes || []).map((quote) => (
                        <tr key={quote.symbol} className="border-t border-border">
                          <td className="py-2 text-zinc-300">{quote.symbol}</td>
                          <td className="py-2 text-right text-zinc-100">{quote.available && quote.price !== null ? `₹${fmtNum(quote.price)}` : "—"}</td>
                          <td className={`py-2 text-right ${quote.change_pct === null || quote.change_pct === undefined ? "text-zinc-600" : quote.change_pct >= 0 ? "text-pos" : "text-neg"}`}>{quote.change_pct === null || quote.change_pct === undefined ? "N/A" : fmtPct(quote.change_pct)}</td>
                          <td className="py-2 text-right text-zinc-600">{quote.source || "NO DATA"}</td>
                        </tr>
                      ))}
                      {!watchlistQuotes[watchlist.id]?.quotes?.length && (watchlist.symbols || []).map((symbol) => (
                        <tr key={symbol} className="border-t border-border"><td className="py-2 text-zinc-300" colSpan="4">{symbol} · quote not refreshed</td></tr>
                      ))}
                      {!watchlist.symbols?.length && <tr><td className="py-2 text-[11px] text-zinc-600">No symbols saved.</td></tr>}
                    </tbody>
                  </table>
                </div>
                <form onSubmit={(event) => updateWatchSymbol(event, watchlist.id, "add")} className="flex gap-2 mt-4">
                  <div className="flex-1"><TextInput label="Add NSE/BSE symbol" value={watchSymbols[watchlist.id] || ""} onChange={(value) => setWatchSymbols((current) => ({ ...current, [watchlist.id]: value }))} placeholder="e.g. TCS.NS" /></div>
                  <div className="self-end"><ActionButton type="submit" disabled={busy}>ADD</ActionButton></div>
                </form>
                {watchlist.symbols?.length > 0 && (
                  <form onSubmit={(event) => updateWatchSymbol(event, watchlist.id, "remove")} className="flex gap-2 mt-2">
                    <div className="flex-1"><TextInput label="Remove symbol" value={watchSymbols[`remove-${watchlist.id}`] || ""} onChange={(value) => setWatchSymbols((current) => ({ ...current, [`remove-${watchlist.id}`]: value }))} placeholder="Enter exact symbol" /></div>
                    <div className="self-end"><ActionButton type="submit" disabled={busy} >REMOVE</ActionButton></div>
                  </form>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      <section>
        <div className="section-header"><span>// PAPER PORTFOLIOS · {portfolios.length}</span></div>
        <div className="p-6">
          <form onSubmit={createPortfolio} className="flex flex-wrap gap-2 max-w-xl">
            <div className="flex-1 min-w-[220px]"><TextInput label="New paper portfolio name" value={portfolioName} onChange={setPortfolioName} required placeholder="e.g. Practice portfolio" /></div>
            <div className="self-end"><ActionButton type="submit" variant="primary" disabled={busy || !portfolioName.trim()}><Plus className="w-3 h-3" /> CREATE PAPER PORTFOLIO</ActionButton></div>
          </form>

          {portfolios.length === 0 && <p className="text-xs text-zinc-600 mt-5">No paper portfolios yet.</p>}
          <div className="mt-5 grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-4">
            <div className="space-y-2">
              {portfolios.map((portfolio) => (
                <button key={portfolio.id} type="button" onClick={() => { setSelectedPortfolio(portfolio.id); setError(""); }} className={`w-full text-left border p-3 ${selectedPortfolio === portfolio.id ? "border-amber bg-amber-faint" : "border-border"}`}>
                  <div className="text-sm text-zinc-100">{portfolio.name}</div>
                  <div className="mono text-[10px] text-zinc-500 mt-1">{portfolio.positions?.length || 0} positions</div>
                </button>
              ))}
            </div>

            {selected ? (
              <div className="border border-border p-4">
                <div className="flex justify-between gap-3 flex-wrap items-start">
                  <div>
                    <div className="mono text-[10px] text-amber uppercase tracking-widest">PAPER PORTFOLIO</div>
                    <div className="text-lg text-zinc-100 mt-1">{selected.name}</div>
                  </div>
                  <ActionButton onClick={() => loadValuation(selected.id)} disabled={busy}><RefreshCw className="w-3 h-3" /> REFRESH VALUATION</ActionButton>
                </div>
                <form onSubmit={(event) => addPosition(event, selected.id)} className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-5">
                  <TextInput label="Symbol" value={positionForms[selected.id]?.symbol || ""} onChange={(value) => setPositionField(selected.id, "symbol", value)} required placeholder="e.g. INFY.NS" />
                  <TextInput label="Quantity" value={positionForms[selected.id]?.shares || ""} onChange={(value) => setPositionField(selected.id, "shares", value)} type="number" min="0.000001" step="any" required />
                  <TextInput label="Average cost · ₹" value={positionForms[selected.id]?.average_cost || ""} onChange={(value) => setPositionField(selected.id, "average_cost", value)} type="number" min="0.000001" step="any" required />
                  <div className="sm:col-span-3"><ActionButton type="submit" variant="primary" disabled={busy}><Plus className="w-3 h-3" /> SAVE / UPDATE POSITION</ActionButton></div>
                </form>

                {selectedValuation && (
                  <div className="mt-5 grid grid-cols-2 md:grid-cols-4 gap-2">
                    <div className="border border-border p-3"><div className="mono text-[10px] text-zinc-500">Cost basis</div><div className="mono text-sm text-zinc-100 mt-1">₹{fmtNum(selectedValuation.total_cost, 2)}</div></div>
                    <div className="border border-border p-3"><div className="mono text-[10px] text-zinc-500">Market value</div><div className="mono text-sm text-zinc-100 mt-1">{selectedValuation.total_market_value === null ? "Partial data" : `₹${fmtNum(selectedValuation.total_market_value, 2)}`}</div></div>
                    <div className="border border-border p-3"><div className="mono text-[10px] text-zinc-500">Unrealised P&L</div><div className={`mono text-sm mt-1 ${selectedValuation.unrealised_pnl === null ? "text-zinc-500" : selectedValuation.unrealised_pnl >= 0 ? "text-pos" : "text-neg"}`}>{selectedValuation.unrealised_pnl === null ? "—" : `₹${fmtNum(selectedValuation.unrealised_pnl, 2)}`}</div></div>
                    <div className="border border-border p-3"><div className="mono text-[10px] text-zinc-500">Quotes unavailable</div><div className="mono text-sm text-zinc-100 mt-1">{selectedValuation.unavailable_positions}</div></div>
                  </div>
                )}


                <div className="mt-5 border-t border-border pt-4">
                  <div className="mono text-[10px] uppercase tracking-widest text-amber mb-2">Paper portfolio value history</div>
                  {valuationHistory[selected.id]?.length > 1 ? (
                    <div className="h-[220px]" data-testid="paper-portfolio-history-chart">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={valuationHistory[selected.id]}>
                          <CartesianGrid stroke="#27272A" strokeDasharray="3 5" />
                          <XAxis dataKey="recorded_at" tick={{ fill: "#71717A", fontSize: 9 }} tickFormatter={(value) => new Date(value).toLocaleDateString("en-IN", { day: "numeric", month: "short" })} />
                          <YAxis tick={{ fill: "#71717A", fontSize: 9 }} tickFormatter={(value) => fmtNum(value, 0)} />
                          <Tooltip contentStyle={{ background: "#09090B", border: "1px solid #27272A", fontSize: 11 }} labelFormatter={(value) => new Date(value).toLocaleString("en-IN")} formatter={(value) => [`₹${fmtNum(value, 2)}`, "Market value"]} />
                          <Line type="monotone" dataKey="total_market_value" stroke="#FF9800" strokeWidth={2} dot={false} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <div className="text-[11px] text-zinc-600">
                      {valuationHistory[selected.id]?.length === 1
                        ? "One valuation snapshot saved. Refresh again later to build a history."
                        : "No valuation history yet. Refresh valuation to save the first snapshot; snapshots are recorded only when all position quotes are available."}
                    </div>
                  )}
                </div>
                <div className="overflow-x-auto mt-5">
                  <table className="w-full min-w-[560px] mono text-xs">
                    <thead><tr className="border-y border-border text-[10px] uppercase text-zinc-500"><th className="p-3 text-left">Symbol</th><th className="p-3 text-right">Shares</th><th className="p-3 text-right">Avg cost</th><th className="p-3 text-right">Market price</th><th className="p-3 text-right">Market value</th><th className="p-3 text-right">P&L</th><th className="p-3 text-right">Action</th></tr></thead>
                    <tbody>
                      {(selectedValuation?.positions || selected.positions || []).map((position) => (
                        <tr key={position.symbol} className="border-b border-border">
                          <td className="p-3 text-zinc-100">{position.symbol}</td>
                          <td className="p-3 text-right">{fmtNum(position.shares, 4)}</td>
                          <td className="p-3 text-right">₹{fmtNum(position.average_cost, 2)}</td>
                          <td className="p-3 text-right">{position.market_price === null || position.market_price === undefined ? "—" : `₹${fmtNum(position.market_price, 2)}`}</td>
                          <td className="p-3 text-right">{position.market_value === null || position.market_value === undefined ? "—" : `₹${fmtNum(position.market_value, 2)}`}</td>
                          <td className={`p-3 text-right ${position.unrealised_pnl === null || position.unrealised_pnl === undefined ? "text-zinc-500" : position.unrealised_pnl >= 0 ? "text-pos" : "text-neg"}`}>{position.unrealised_pnl === null || position.unrealised_pnl === undefined ? "—" : `₹${fmtNum(position.unrealised_pnl, 2)}`}</td>
                          <td className="p-3 text-right"><button type="button" onClick={() => deletePaperPosition(selected.id, position.symbol)} disabled={busy} className="text-zinc-600 hover:text-red-300" aria-label={`Remove ${position.symbol}`}><Trash2 className="w-3.5 h-3.5 inline" /></button></td>
                        </tr>
                      ))}
                      {!selected.positions?.length && !selectedValuation?.positions?.length && <tr><td colSpan="7" className="p-4 text-zinc-600">No positions added yet.</td></tr>}
                    </tbody>
                  </table>
                </div>
                <div className="mt-4 text-[10px] text-zinc-600">Paper tracking only. Prices depend on the configured provider; delay status may be unknown. No real trade or broker order is placed.</div>
              </div>
            ) : (
              <div className="border border-border p-6 flex items-center gap-3 text-zinc-500 mono text-xs">
                <Briefcase className="w-4 h-4" /> Select a paper portfolio to manage its positions.
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}

export function PortfoliosList() {
  return <Workspace />;
}

export function PortfolioDetail() {
  return <Workspace />;
}
