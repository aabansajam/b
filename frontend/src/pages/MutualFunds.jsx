import React from "react";

export default function MutualFunds() {
  return (
    <div className="grid-bg min-h-[80vh]" data-testid="mutual-funds-page">
      <div className="border-b border-border p-6">
        <div className="mono text-[10px] uppercase tracking-widest text-amber">RESEARCH DATA STATUS</div>
        <div className="text-3xl mt-2 text-zinc-100">Mutual Fund Data</div>
        <div className="text-sm text-zinc-500 mt-2 max-w-2xl">
          NAV, AUM, expense ratios and historical performance require a verified
          provider and dated source records.
        </div>
      </div>
      <div className="p-6">
        <div className="border border-border p-5 max-w-2xl">
          <div className="mono text-xs text-amber">DATA NOT CONNECTED</div>
          <p className="text-sm text-zinc-300 mt-3">
            No fund returns or projected SIP corpus are shown until reliable fund
            NAV and historical return data are connected. The previous static figures
            have been removed from the interface.
          </p>
        </div>
      </div>
    </div>
  );
}
