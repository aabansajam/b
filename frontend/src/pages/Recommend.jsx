import React from "react";

export default function Recommend() {
  return (
    <div className="grid-bg min-h-[80vh]" data-testid="recommend-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber">AI EQUITY RESEARCH</div>
        <div className="text-3xl mt-2 text-zinc-100">Research Analyst</div>
        <div className="text-sm text-zinc-500 mt-2 max-w-2xl">
          Evidence-backed company research will require verified statements,
          official filings and retrievable citations.
        </div>
      </div>
      <div className="p-6">
        <div className="border border-border p-5 max-w-2xl">
          <div className="mono text-xs text-amber">NOT ENABLED</div>
          <p className="text-sm text-zinc-300 mt-3">
            AI-generated equity conclusions and portfolio allocations are disabled.
            The current system does not yet have the verified company data, source
            retrieval and risk controls required to support them responsibly.
          </p>
        </div>
      </div>
    </div>
  );
}
