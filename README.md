# Tithi Singh: Finance Analyst Portfolio

Four projects built on real data:

1. **Coca-Cola vs PepsiCo vs Monster**: five years of financial-statement analysis from SEC filings (growth, margins, DuPont ROE, working capital, leverage, free cash flow, shareholder payouts).
2. **Monster Beverage valuation**: TTM build, CAPM/WACC, five-year DCF with live sliders, WACC x terminal-growth sensitivity, reverse DCF, trading comps and a football field.
3. **Efficient frontier optimisation**: ten large-cap stocks on five years of adjusted prices; max-Sharpe, minimum-volatility and equal-weight portfolios, with lookback and risk-free-rate controls. Code and data in `projects/efficient-frontier/`.
4. **Credit-card fraud detection**: gradient boosting vs logistic regression on the ULB dataset (284,807 transactions, 492 frauds), scored by precision/recall/PR-AUC with a cost-chosen alarm threshold. Code and results in `projects/fraud-detection/`.

Live site: https://tithisingh8174-crypto.github.io/

## Files
- `index.html` is the whole site (Chart.js loads from a CDN).
- `data.py` holds every figure taken from the filings, with accession numbers listed on the page.
- `analysis.py` checks and computes the results; `build.py` + `page.js` generate `index.html` from `results.json`, `profile.json` and the Project 3/4 sections in `projects/`.
- `profile.json` holds name, email, LinkedIn and GitHub.

## Rebuild
```bash
python analysis.py && python build.py   # from the repo root; writes index.html
```

Educational projects, not investment advice. Share prices for Projects 1-2 were taken from public quote pages on Oct 14-15, 2026.
