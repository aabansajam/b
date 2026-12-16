import React from "react";

export function PortfoliosList() {
  return (
    <div className="grid-bg min-h-[80vh]" data-testid="portfolios-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber">USER WORKSPACE</div>
        <div className="text-3xl mt-2 text-zinc-100">Paper Portfolios</div>
        <div className="text-sm text-zinc-500 mt-2 max-w-2xl">
          This section will hold your own watchlists and paper-investing transactions.
          It is not connected to a database yet.
        </div>
      </div>
      <div className="p-6">
        <div className="border border-border p-5 max-w-2xl">
          <div className="mono text-xs text-amber">NOT YET CONNECTED</div>
          <p className="text-sm text-zinc-300 mt-3">
            Portfolio persistence, user accounts, transaction history and performance
            calculations have not been implemented. No public investor holdings or
            estimated net-worth figures are displayed because their source records
            have not been verified.
          </p>
        </div>
      </div>
    </div>
  );
}

export function PortfolioDetail() {
  return <PortfoliosList />;
}
