# Project 3 — Efficient frontier / Markowitz optimizer: results

Headline finding: over 2021-12-27 to 2026-12-24, the average single stock among
the ten had 26.4% annualised volatility; the minimum-volatility portfolio had
12.8% (52% lower) and equal-weight had 14.9%. Diversification is
the large, reliable effect; the max-Sharpe "optimal" weights are concentrated and unstable across
lookbacks, so they should not be trusted as a forecast.

## Data

- Source actually used: **Yahoo Finance chart API**
  (`query1.finance.yahoo.com/v8/finance/chart/<TICKER>?interval=1d&events=div,split`),
  dividend- and split-adjusted daily closes (`adjclose`), downloaded **2026-12-27**.
- Stooq was tried first as instructed (`https://stooq.com/q/d/l/?s=ko.us&i=d`) but returned a
  JavaScript browser-verification page instead of CSV for every ticker, so no Stooq data was used.
- Raw downloads are in `data/<ticker>.csv` (date, close, adjclose, volume) with
  `data/<ticker>_meta.json` recording the URL, download date and split events.
- All ten series share the same 1,557 trading days,
  2020-10-14 to 2026-12-24, with no missing adjusted
  closes on common days. The 5-year analysis window is 2021-12-27 to 2026-12-24
  (1,254 daily returns); the 3-year window is 2023-12-26 to
  2026-12-24 (752 daily returns).
- Split check: Monster split 2-for-1 on 2026-08-11 (and 2023-03-28); its adjusted series has no
  −50% jump in Aug 2026 (daily returns −4.0% to +4.1%), confirming split adjustment. Walmart
  3-for-1 (2024-02-26) and NVIDIA 4-for-1 (2021-07-20) / 10-for-1 (2024-06-10) are also adjusted.
  Dividends are included via adjclose, so returns are total returns. Largest absolute daily move
  per ticker was sanity-checked in `analysis.py` output (e.g. NVDA +31.5% on 2026-11-23; no
  split-like −50%/−67%/−90% artefacts).

| Ticker | Rows | First | Last | Last close ($) | Splits in downloaded window |
|---|---|---|---|---|---|
| KO | 1557 | 2020-10-14 | 2026-12-24 | 94.07 | — |
| PEP | 1557 | 2020-10-14 | 2026-12-24 | 141.93 | — |
| MNST | 1557 | 2020-10-14 | 2026-12-24 | 44.52 | 2023-03-28 2.0:1.0; 2026-08-11 2.0:1.0 |
| AAPL | 1557 | 2020-10-14 | 2026-12-24 | 345.67 | — |
| MSFT | 1557 | 2020-10-14 | 2026-12-24 | 466.63 | — |
| JPM | 1557 | 2020-10-14 | 2026-12-24 | 311.5 | — |
| XOM | 1557 | 2020-10-14 | 2026-12-24 | 160.16 | — |
| PG | 1557 | 2020-10-14 | 2026-12-24 | 176.49 | — |
| WMT | 1557 | 2020-10-14 | 2026-12-24 | 124.71 | 2024-02-26 3.0:1.0 |
| NVDA | 1557 | 2020-10-14 | 2026-12-24 | 141.83 | 2021-07-20 4.0:1.0; 2024-06-10 10.0:1.0 |

## Method and assumptions

- Daily simple returns on adjusted closes, common trading days only.
- Annualised return = mean(daily return) × 252 (arithmetic; this is the optimiser's μ).
  CAGR is reported alongside for honesty about volatility drag.
- Annualised volatility = std(daily return, ddof=1) × √252; covariance matrix × 252.
- Long-only, weights in [0, 1], sum to 1; solved with scipy SLSQP from multiple starts.
- Risk-free rate for Sharpe / max-Sharpe: **4.5%** (editable in the page; the
  browser recomputes max-Sharpe weights from the embedded μ and Σ).
- No transaction costs, taxes, slippage or rebalancing frictions. Fully invested at all times.

## 5-year results (headline window)

Average single-stock volatility 26.4%; average pairwise correlation
0.25; KO–PEP 0.67, KO–MNST
0.45, PEP–MNST 0.45; highest pair
KO–PEP 0.67, lowest KO–NVDA -0.06.

| Ticker | Company | Ann. return | CAGR | Vol | Sharpe |
|---|---|---|---|---|---|
| KO | Coca-Cola | 13.8% | 13.1% | 16.7% | 0.56 |
| PEP | PepsiCo | 1.4% | -0.5% | 19.4% | -0.16 |
| MNST | Monster Beverage | 15.8% | 13.5% | 25.1% | 0.45 |
| AAPL | Apple | 17.4% | 14.5% | 27.9% | 0.46 |
| MSFT | Microsoft | 11.1% | 7.3% | 28.7% | 0.23 |
| JPM | JPMorgan Chase | 19.1% | 17.4% | 24.5% | 0.60 |
| XOM | Exxon Mobil | 26.1% | 25.1% | 26.7% | 0.81 |
| PG | Procter & Gamble | 6.0% | 4.4% | 18.5% | 0.08 |
| WMT | Walmart | 23.5% | 23.1% | 22.7% | 0.84 |
| NVDA | NVIDIA | 45.1% | 35.8% | 54.1% | 0.75 |

| Portfolio | Return | Vol | Sharpe | Weights |
|---|---|---|---|---|
| Max-Sharpe | 25.6% | 16.0% | 1.31 | KO 17.0%, MNST 3.2%, JPM 1.5%, XOM 30.5%, WMT 32.6%, NVDA 15.2% |
| Min-vol | 15.2% | 12.8% | 0.84 | KO 26.4%, PEP 6.4%, MNST 2.5%, MSFT 9.9%, JPM 9.7%, XOM 15.5%, PG 17.8%, WMT 10.3%, NVDA 1.3% |
| Equal-weight | 17.9% | 14.9% | 0.90 | KO 10.0%, PEP 10.0%, MNST 10.0%, AAPL 10.0%, MSFT 10.0%, JPM 10.0%, XOM 10.0%, PG 10.0%, WMT 10.0%, NVDA 10.0% |
| Beverage equal | 10.3% | 16.8% | 0.35 | KO 33.3%, PEP 33.3%, MNST 33.3% |

Diversification benefit: min-vol vol 12.8% vs average single 26.4%
(52% lower); equal-weight vol 14.9% with Sharpe 0.90 vs
max-Sharpe 1.31 in-sample. Beverage-only equal-weight: 10.3% return,
16.8% vol, Sharpe 0.35 — worse than ten-stock equal-weight on both axes.

### 5-year correlation matrix

| | KO | PEP | MNST | AAPL | MSFT | JPM | XOM | PG | WMT | NVDA |
|---|---|---|---|---|---|---|---|---|---|---|
| KO | 1.00 | 0.67 | 0.45 | 0.26 | 0.11 | 0.18 | 0.16 | 0.63 | 0.37 | -0.06 |
| PEP | 0.67 | 1.00 | 0.45 | 0.27 | 0.11 | 0.15 | 0.13 | 0.60 | 0.34 | -0.05 |
| MNST | 0.45 | 0.45 | 1.00 | 0.33 | 0.25 | 0.23 | 0.04 | 0.37 | 0.25 | 0.14 |
| AAPL | 0.26 | 0.27 | 0.33 | 1.00 | 0.53 | 0.38 | 0.17 | 0.26 | 0.27 | 0.44 |
| MSFT | 0.11 | 0.11 | 0.25 | 0.53 | 1.00 | 0.32 | 0.04 | 0.13 | 0.16 | 0.53 |
| JPM | 0.18 | 0.15 | 0.23 | 0.38 | 0.32 | 1.00 | 0.24 | 0.18 | 0.20 | 0.34 |
| XOM | 0.16 | 0.13 | 0.04 | 0.17 | 0.04 | 0.24 | 1.00 | 0.05 | 0.11 | 0.04 |
| PG | 0.63 | 0.60 | 0.37 | 0.26 | 0.13 | 0.18 | 0.05 | 1.00 | 0.38 | -0.04 |
| WMT | 0.37 | 0.34 | 0.25 | 0.27 | 0.16 | 0.20 | 0.11 | 0.38 | 1.00 | 0.07 |
| NVDA | -0.06 | -0.05 | 0.14 | 0.44 | 0.53 | 0.34 | 0.04 | -0.04 | 0.07 | 1.00 |

## 3-year results (sensitivity window)

Average single-stock volatility 25.8%; average pairwise correlation
0.16.

| Ticker | Company | Ann. return | CAGR | Vol | Sharpe |
|---|---|---|---|---|---|
| KO | Coca-Cola | 20.1% | 20.5% | 16.6% | 0.94 |
| PEP | PepsiCo | 0.0% | -2.1% | 20.7% | -0.22 |
| MNST | Monster Beverage | 18.1% | 16.2% | 24.7% | 0.55 |
| AAPL | Apple | 23.6% | 22.0% | 27.2% | 0.70 |
| MSFT | Microsoft | 11.8% | 8.4% | 27.2% | 0.27 |
| JPM | JPMorgan Chase | 25.6% | 25.4% | 23.7% | 0.89 |
| XOM | Exxon Mobil | 21.1% | 20.0% | 23.8% | 0.70 |
| PG | Procter & Gamble | 10.7% | 9.4% | 18.3% | 0.34 |
| WMT | Walmart | 32.9% | 35.1% | 23.2% | 1.22 |
| NVDA | NVIDIA | 49.1% | 42.5% | 52.5% | 0.85 |

| Portfolio | Return | Vol | Sharpe | Weights |
|---|---|---|---|---|
| Max-Sharpe | 27.9% | 12.9% | 1.81 | KO 34.7%, MNST 1.6%, JPM 10.4%, XOM 14.6%, WMT 25.6%, NVDA 13.2% |
| Min-vol | 19.2% | 11.0% | 1.33 | KO 26.2%, PEP 3.9%, MNST 4.9%, MSFT 12.3%, JPM 8.9%, XOM 16.2%, PG 18.0%, WMT 4.8%, NVDA 4.8% |
| Equal-weight | 21.3% | 12.4% | 1.35 | KO 10.0%, PEP 10.0%, MNST 10.0%, AAPL 10.0%, MSFT 10.0%, JPM 10.0%, XOM 10.0%, PG 10.0%, WMT 10.0%, NVDA 10.0% |
| Beverage equal | 12.7% | 16.5% | 0.50 | KO 33.3%, PEP 33.3%, MNST 33.3% |

Note the max-Sharpe instability: KO 17.0% (5y) → 34.7% (3y);
XOM 30.5% → 14.6%. This is quoted in the page as evidence
that historical-mean frontiers are estimation-error-sensitive.

## Exact figures quoted in section.html

Every number in `section.html` is generated from `results.json` by `build_outputs.py`; none is
typed by hand. The static (pre-JS) figures are the 5-year, 4.5% risk-free values:

- Headline: average single-stock vol 26.4%; min-vol 12.8%
  (52% lower); equal-weight 14.9%.
- Cards: max-Sharpe Sharpe 1.31 (25.6% return, 16.0% vol);
  min-vol 12.8% vol (15.2% return, Sharpe 0.84);
  equal-weight 14.9% vol (17.9% return, Sharpe 0.90);
  average single 26.4% vol.
- Max-Sharpe weights: KO 17.0%, MNST 3.2%, JPM 1.5%, XOM 30.5%, WMT 32.6%, NVDA 15.2%; zero weights: PEP, AAPL, MSFT, PG;
  top two (WMT + XOM) = 63%.
- Best single-stock Sharpe WMT 0.84; worst
  PEP -0.16 (1.4% return).
  NVDA 45.1% arithmetic / 35.8% CAGR at 54.1% vol.
- Beverage-only: 10.3% return, 16.8% vol, Sharpe 0.35;
  KO–PEP corr 0.67.
- 3-year max-Sharpe: KO 34.7%, MNST 1.6%, JPM 10.4%, XOM 14.6%, WMT 25.6%, NVDA 13.2%, Sharpe 1.81.
- Per-asset and weights tables: exactly the 5-year tables above (weights for all ten tickers,
  including 0.0% entries, are in `results.json`).

Interactive behaviour: changing lookback (5y/3y) or risk-free rate recomputes max-Sharpe weights,
headline cards, both tables and the chart in JS from embedded μ/Σ per lookback (projected-gradient
optimiser, verified against the Python SLSQP solution). Min-vol / equal-weight / beverage weights
are precomputed per lookback (they do not depend on the risk-free rate); their Sharpe ratios update
with the risk-free input. The chart axes are zoomed to 8–32% vol / 0–32% return; NVDA is off-chart
and that is stated in the caption.

## Limitations (stated on the page)

- Historical average returns are noisy; the frontier is most sensitive to exactly those inputs, so
  "optimal" weights are in-sample artefacts (demonstrated by the 3y vs 5y shift).
- Ten large caps chosen today: survivorship/selection bias.
- Correlations from a mostly rising market may understate crisis correlations.
- No costs/taxes/slippage; frictionless rebalancing assumed.
- Educational project, not investment advice.

## Adding to the site

`section.html` is a standalone page for preview, but the deliverable is the block between
`<!-- SECTION START -->` and `<!-- SECTION END -->`: paste that into the site's `index.html`
where Project 3 belongs. Styles are scoped under `.ef-`, the script is an IIFE, and there are no
external requests, so it will not clash with Projects 1–2.

## Reproduce

```
python3 analysis.py          # loads data/*.csv (add --refresh to re-download), prints all numbers
python3 build_outputs.py     # regenerates section.html and this file from results.json
```
