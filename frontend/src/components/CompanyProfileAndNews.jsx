import React, { useState } from "react";
import { api } from "@/lib/api";
import { Building2, Newspaper, ExternalLink, RefreshCw } from "lucide-react";

const profileFields = [
  ["companyName", "Registered company name"],
  ["symbol", "Provider symbol"],
  ["exchangeFullName", "Exchange"],
  ["sector", "Sector"],
  ["industry", "Industry"],
  ["ceo", "Chief executive"],
  ["fullTimeEmployees", "Employees"],
  ["ipoDate", "IPO date"],
  ["country", "Country"],
  ["city", "City"],
  ["website", "Website"],
];

export default function CompanyProfileAndNews({ symbol }) {
  const [profile, setProfile] = useState(null);
  const [profileError, setProfileError] = useState("");
  const [profileLoading, setProfileLoading] = useState(false);
  const [news, setNews] = useState(null);
  const [newsError, setNewsError] = useState("");
  const [newsLoading, setNewsLoading] = useState(false);

  const loadProfile = async () => {
    setProfileLoading(true);
    setProfileError("");
    setProfile(null);
    try {
      const response = await api.get(`/companies/${encodeURIComponent(symbol)}/profile`);
      setProfile(response.data);
    } catch (error) {
      setProfileError(error?.response?.data?.detail || error?.message || "Company profile unavailable.");
    } finally {
      setProfileLoading(false);
    }
  };

  const loadNews = async () => {
    setNewsLoading(true);
    setNewsError("");
    setNews(null);
    try {
      const response = await api.get(`/companies/${encodeURIComponent(symbol)}/news`, { params: { limit: 10 } });
      setNews(response.data);
    } catch (error) {
      setNewsError(error?.response?.data?.detail || error?.message || "Company news unavailable.");
    } finally {
      setNewsLoading(false);
    }
  };

  const record = profile?.profile;

  return (
    <section className="border-b border-border" data-testid="company-profile-news-panel">
      <div className="section-header">
        <span className="flex items-center gap-2"><Building2 className="w-3 h-3" /> // COMPANY INFORMATION</span>
        <span className="mono text-[10px] text-zinc-600">FMP · ON-DEMAND</span>
      </div>
      <div className="p-6">
        <div className="flex flex-wrap gap-3">
          <button type="button" onClick={loadProfile} disabled={profileLoading} className="flex items-center gap-2 border border-border px-4 py-2 mono text-[10px] tracking-widest text-zinc-300 hover:border-amber disabled:opacity-50" data-testid="load-company-profile">
            <Building2 className="w-3 h-3" /> {profileLoading ? "LOADING…" : "LOAD COMPANY PROFILE"}
          </button>
          <button type="button" onClick={loadNews} disabled={newsLoading} className="flex items-center gap-2 border border-border px-4 py-2 mono text-[10px] tracking-widest text-zinc-300 hover:border-amber disabled:opacity-50" data-testid="load-company-news">
            <Newspaper className="w-3 h-3" /> {newsLoading ? "LOADING…" : "LOAD COMPANY NEWS"}
          </button>
        </div>

        {profileError && <div className="mt-4 text-sm text-red-300" role="alert">{profileError}</div>}
        {profile?.status === "not_configured" && <div className="mt-4 p-4 border border-border text-sm text-zinc-400">{profile.message}</div>}
        {profile?.status === "no_records" && <div className="mt-4 p-4 border border-border text-sm text-zinc-400">No matching company profile was returned for {symbol}.</div>}
        {record && (
          <div className="mt-5 border border-border p-4" data-testid="company-profile-result">
            <div className="flex flex-wrap justify-between gap-3">
              <div className="text-lg text-zinc-100">{record.companyName || record.symbol}</div>
              <div className="mono text-[10px] text-zinc-500">RETRIEVED {profile.retrieved_at ? new Date(profile.retrieved_at).toLocaleString("en-IN") : "UNKNOWN"}</div>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4">
              {profileFields.map(([key, label]) => {
                const value = record[key];
                if (value === null || value === undefined || value === "") return null;
                if (key === "website") {
                  return <div key={key}><div className="mono text-[10px] text-zinc-500 uppercase">{label}</div><a href={value} target="_blank" rel="noreferrer" className="text-xs text-amber underline break-all">{value}</a></div>;
                }
                return <div key={key}><div className="mono text-[10px] text-zinc-500 uppercase">{label}</div><div className="text-xs text-zinc-200 mt-1">{String(value)}</div></div>;
              })}
            </div>
            {record.description && (
              <div className="mt-5 pt-4 border-t border-border">
                <div className="mono text-[10px] text-zinc-500 uppercase tracking-widest">Provider business description</div>
                <p className="text-sm text-zinc-300 mt-2 leading-relaxed">{record.description}</p>
              </div>
            )}
            <div className="mono text-[10px] text-zinc-600 mt-4">Source: {profile.provider} · Values shown as returned; not independently verified against company filings.</div>
          </div>
        )}

        {newsError && <div className="mt-4 text-sm text-red-300" role="alert">{newsError}</div>}
        {news?.status === "not_configured" && <div className="mt-4 p-4 border border-border text-sm text-zinc-400">{news.message}</div>}
        {news && news.status !== "not_configured" && (
          <div className="mt-5" data-testid="company-news-results">
            <div className="mono text-[10px] uppercase tracking-widest text-amber mb-3">Company-linked headlines · {news.items.length} results</div>
            {news.items.length ? news.items.map((item, index) => (
              <a key={item.url || index} href={item.url} target="_blank" rel="noreferrer" className="block border-t border-border py-3 hover:bg-[#101012]">
                <div className="flex flex-wrap justify-between gap-2">
                  <span className="text-sm text-zinc-100">{item.title}</span>
                  <span className="mono text-[10px] text-zinc-500">{item.publishedDate || "DATE UNKNOWN"}</span>
                </div>
                <div className="mono text-[10px] text-amber mt-1">{item.publisher || item.site || news.provider} · {item.symbol}</div>
                {item.text && <p className="text-xs text-zinc-400 mt-2 leading-relaxed">{item.text}</p>}
                <span className="mono text-[10px] text-zinc-600 mt-2 inline-flex items-center gap-1">OPEN SOURCE <ExternalLink className="w-3 h-3" /></span>
              </a>
            )) : <div className="p-4 border border-border mono text-xs text-zinc-500">No company-linked news returned for this symbol.</div>}
            <div className="mono text-[10px] text-zinc-600 mt-3">Retrieved {news.retrieved_at ? new Date(news.retrieved_at).toLocaleString("en-IN") : "at unknown time"} · Articles remain the property of their publishers.</div>
          </div>
        )}
      </div>
    </section>
  );
}
