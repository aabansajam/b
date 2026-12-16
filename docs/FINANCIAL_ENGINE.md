# Financial calculation engine

The provider-independent engine in \`backend/finance_engine.py\` contains the first tested calculation layer.

## Calculation conventions

- All monetary inputs must use one currency and scale within a calculation (for example, INR crore).
- Ratios are decimal values (0.20 means 20%); the interface should format them as percentages.
- Missing or mathematically undefined ratios return \`null\`/Python \`None\`. They are not converted to zero.
- The three-statement projection requires an already balanced opening balance sheet.
- DCF uses unlevered free cash flows and a Gordon-growth terminal value. WACC must exceed terminal growth.
- DCF equity value is enterprise value plus cash, less debt and minority interest; per-share value divides by shares outstanding.
- Comparable multiples with negative or zero earnings/EBITDA/book value/sales are unavailable rather than misleading.

## Three-statement model scope

The initial model links revenue, operating costs, D&A, EBIT, interest, taxes and PAT; working-capital changes and capital expenditure flow into cash flow; debt, equity issuance and dividends flow into financing cash flow; retained earnings, net PP&E, working capital and cash roll into the balance sheet. It verifies that each forecast balance sheet balances.

This is a useful first-pass operating model, not yet a full company-specific model. Separate schedules for tax-loss carryforwards, leases, minority interests, depreciation vintages, detailed receivables/payables/inventory, acquisitions, foreign exchange and share-based compensation remain future extensions.

## Tests

Run the backend unit tests with:

\`\`\`bash
cd backend
python -m unittest -v
\`\`\`

The test suite independently checks the DCF arithmetic, WACC weights, ratio handling, sensitivity validity, three-statement links and balance-sheet integrity.
