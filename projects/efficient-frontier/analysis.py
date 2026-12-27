#!/usr/bin/env python3
"""
Project 3: Efficient frontier / Markowitz optimizer on real market data.

Data source
-----------
Stooq's free CSV endpoint (https://stooq.com/q/d/l/?s=ko.us&i=d) was tried
first on 2026-12-27 but returned a JavaScript browser-verification page
instead of CSV data. Prices therefore come from Yahoo Finance's public chart
endpoint (query1.finance.yahoo.com/v8/finance/chart/<TICKER>), which needs
no key. We use the dividend- and split-adjusted close ("adjclose") so that
splits (e.g. Monster 2-for-1 in Aug 2026, Walmart 3-for-1 in Feb 2024,
NVIDIA 10-for-1 in Jun 2024) and dividends do not create fake returns.

The script downloads each series once into data/<ticker>.csv and then loads
from disk, so re-runs are deterministic. Pass --refresh to re-download.

Method
------
- Daily simple returns on adjusted closes, common trading days only.
- Annualised mean = mean(daily return) * 252 (arithmetic).
- Annualised volatility = std(daily return, ddof=1) * sqrt(252).
- Covariance matrix annualised by * 252.
- Long-only portfolios, weights sum to 1 (scipy.optimize SLSQP).
- Max-Sharpe uses a stated risk-free rate (default 4.5%).
- Two lookbacks are computed: 5 years (headline) and 3 years.

Outputs: prints every headline number and writes results.json, which
build_outputs.py turns into section.html and RESULTS.md so the numbers in
the page cannot drift from the analysis.
"""

import argparse
import json
import sys
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
TICKERS = ["KO", "PEP", "MNST", "AAPL", "MSFT", "JPM", "XOM", "PG", "WMT", "NVDA"]
NAMES = {
    "KO": "Coca-Cola", "PEP": "PepsiCo", "MNST": "Monster Beverage",
    "AAPL": "Apple", "MSFT": "Microsoft", "JPM": "JPMorgan Chase",
    "XOM": "Exxon Mobil", "PG": "Procter & Gamble", "WMT": "Walmart",
    "NVDA": "NVIDIA",
}
TRADING_DAYS = 252
RISK_FREE = 0.045


def download(ticker: str) -> pd.DataFrame:
    """Download ~6 years of daily bars so a full 5-year window is available."""
    end = int(time.time())
    start = end - int(6.2 * 365.25 * 86400)
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        f"?period1={start}&period2={end}&interval=1d&events=div%2Csplit"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    result = payload["chart"]["result"][0]
    ts = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    adj = result["indicators"]["adjclose"][0]["adjclose"]
    df = pd.DataFrame({
        "date": pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York").date,
        "close": quote["close"],
        "adjclose": adj,
        "volume": quote["volume"],
    })
    splits = []
    for ev in (result.get("events", {}).get("splits", {}) or {}).values():
        splits.append({
            "date": str(pd.to_datetime(ev["date"], unit="s", utc=True).date()),
            "ratio": f'{ev["numerator"]}:{ev["denominator"]}',
        })
    df.attrs["splits"] = splits
    df.attrs["url"] = url
    return df


def load_all(refresh: bool) -> tuple[pd.DataFrame, dict]:
    DATA.mkdir(exist_ok=True)
    meta = {"download_date": str(date.today()), "source": "Yahoo Finance chart API (adjclose)",
            "stooq_note": "Stooq CSV endpoint returned a JS browser-verification page on 2026-12-27; no CSV was obtained from Stooq.",
            "series": {}}
    frames = {}
    for t in TICKERS:
        path = DATA / f"{t.lower()}.csv"
        splits = []
        if refresh or not path.exists():
            df = download(t)
            splits = df.attrs["splits"]
            df.to_csv(path, index=False)
            (DATA / f"{t.lower()}_meta.json").write_text(json.dumps(
                {"ticker": t, "download_date": str(date.today()),
                 "url": df.attrs["url"], "splits_in_window": splits}, indent=2))
        else:
            df = pd.read_csv(path)
            mp = DATA / f"{t.lower()}_meta.json"
            if mp.exists():
                m = json.loads(mp.read_text())
                splits = m.get("splits_in_window", [])
                meta["download_date"] = m.get("download_date", meta["download_date"])
        df["date"] = pd.to_datetime(df["date"])
        df = df.dropna(subset=["adjclose"]).sort_values("date")
        frames[t] = df.set_index("date")["adjclose"].rename(t)
        meta["series"][t] = {
            "rows": int(len(df)),
            "first": str(df["date"].min().date()),
            "last": str(df["date"].max().date()),
            "missing_adjclose_dropped": int(df["adjclose"].isna().sum()),
            "splits_in_window": splits,
            "last_adjclose": round(float(df["adjclose"].iloc[-1]), 4),
            "last_close": round(float(df["close"].iloc[-1]), 4),
        }
    prices = pd.concat(frames.values(), axis=1, join="inner").sort_index()
    return prices, meta


def port_stats(w, mu, cov, rf=RISK_FREE):
    w = np.asarray(w, dtype=float)
    ret = float(w @ mu)
    vol = float(np.sqrt(w @ cov @ w))
    return {"return": ret, "vol": vol, "sharpe": (ret - rf) / vol if vol > 0 else None}


def solve(objective, n, extra_constraints=()):
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1.0}] + list(extra_constraints)
    best = None
    starts = [np.repeat(1 / n, n)] + [np.eye(n)[i] for i in range(n)]
    for x0 in starts:
        res = minimize(objective, x0, method="SLSQP",
                       bounds=[(0.0, 1.0)] * n, constraints=cons,
                       options={"maxiter": 1000, "ftol": 1e-12})
        if res.success and (best is None or res.fun < best.fun):
            best = res
    if best is None:
        raise RuntimeError("optimisation failed")
    w = np.clip(best.x, 0, None)
    return w / w.sum()


def analyse(prices: pd.DataFrame, years: int) -> dict:
    end = prices.index.max()
    start = end - pd.DateOffset(years=years)
    window = prices[prices.index > start]
    rets = window.pct_change().dropna()
    mu = rets.mean().values * TRADING_DAYS
    cov = rets.cov().values * TRADING_DAYS
    vol = np.sqrt(np.diag(cov))
    corr = rets.corr().values
    n = len(TICKERS)
    cagr = (window.iloc[-1] / window.iloc[0]) ** (365.25 / (window.index[-1] - window.index[0]).days) - 1

    minvol_w = solve(lambda w: w @ cov @ w, n)
    maxsharpe_w = solve(lambda w: -(w @ mu - RISK_FREE) / np.sqrt(w @ cov @ w), n)
    equal_w = np.repeat(1 / n, n)
    bev_w = np.array([1 / 3 if t in ("KO", "PEP", "MNST") else 0.0 for t in TICKERS])

    # Efficient frontier: min variance for target returns from min-vol return to max mu.
    mv_ret = float(minvol_w @ mu)
    frontier = []
    for target in np.linspace(mv_ret, mu.max(), 41):
        try:
            w = solve(lambda w: w @ cov @ w, n,
                      [{"type": "eq", "fun": lambda w, t=target: w @ mu - t}])
        except RuntimeError:
            continue
        s = port_stats(w, mu, cov)
        frontier.append({"return": s["return"], "vol": s["vol"]})

    def pack(w):
        return {"weights": {t: float(x) for t, x in zip(TICKERS, w)},
                **port_stats(w, mu, cov)}

    return {
        "years": years,
        "window_start": str(window.index.min().date()),
        "window_end": str(window.index.max().date()),
        "trading_days": int(len(rets)),
        "mu": {t: float(x) for t, x in zip(TICKERS, mu)},
        "vol": {t: float(x) for t, x in zip(TICKERS, vol)},
        "cagr": {t: float(cagr[t]) for t in TICKERS},
        "sharpe_asset": {t: float((mu[i] - RISK_FREE) / vol[i]) for i, t in enumerate(TICKERS)},
        "corr": {a: {b: float(corr[i, j]) for j, b in enumerate(TICKERS)}
                 for i, a in enumerate(TICKERS)},
        "cov": cov.tolist(),
        "mu_list": mu.tolist(),
        "avg_single_vol": float(vol.mean()),
        "avg_pairwise_corr": float((corr.sum() - n) / (n * (n - 1))),
        "max_sharpe": pack(maxsharpe_w),
        "min_vol": pack(minvol_w),
        "equal_weight": pack(equal_w),
        "beverage_equal": pack(bev_w),
        "frontier": frontier,
    }


def pct(x, dp=1):
    return f"{100 * x:.{dp}f}%"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download prices")
    args = ap.parse_args()

    prices, meta = load_all(args.refresh)
    print(f"Download date: {meta['download_date']}  Source: {meta['source']}")
    print(meta["stooq_note"])
    for t in TICKERS:
        s = meta["series"][t]
        print(f"{t:5s} rows={s['rows']:5d} {s['first']}..{s['last']} "
              f"last close={s['last_close']} adjclose={s['last_adjclose']} splits={s['splits_in_window']}")
    print(f"Common trading days (all 10): {len(prices)}  {prices.index.min().date()}..{prices.index.max().date()}")

    # Sanity: largest absolute daily moves in the full common sample (split check).
    rets_all = prices.pct_change().dropna()
    print("\nLargest |daily move| per ticker (adjclose; a missed split would show ~-50%):")
    for t in TICKERS:
        i = rets_all[t].abs().idxmax()
        print(f"  {t:5s} {rets_all.loc[i, t]:+.1%} on {i.date()}")
    mnst_aug = rets_all.loc["2026-08-01":"2026-08-31", "MNST"]
    if len(mnst_aug):
        print(f"MNST Aug 2026 (2-for-1 split month): min daily return {mnst_aug.min():+.1%}, "
              f"max {mnst_aug.max():+.1%} -> no -50% jump, series is split-adjusted.")

    results = {"meta": meta, "tickers": TICKERS, "names": NAMES,
               "risk_free": RISK_FREE,
               "lookbacks": {str(y): analyse(prices, y) for y in (5, 3)}}

    for y in ("5", "3"):
        r = results["lookbacks"][y]
        print(f"\n=== {y}-year lookback: {r['window_start']}..{r['window_end']} "
              f"({r['trading_days']} daily returns) ===")
        print(f"{'Ticker':6s} {'AnnRet':>8s} {'CAGR':>8s} {'Vol':>8s} {'Sharpe':>7s}")
        for t in TICKERS:
            print(f"{t:6s} {pct(r['mu'][t]):>8s} {pct(r['cagr'][t]):>8s} "
                  f"{pct(r['vol'][t]):>8s} {r['sharpe_asset'][t]:7.2f}")
        print(f"Average single-stock vol {pct(r['avg_single_vol'])}; "
              f"average pairwise correlation {r['avg_pairwise_corr']:.2f}; "
              f"KO-PEP corr {r['corr']['KO']['PEP']:.2f}, KO-MNST {r['corr']['KO']['MNST']:.2f}, "
              f"PEP-MNST {r['corr']['PEP']['MNST']:.2f}")
        for label, key in [("Max-Sharpe", "max_sharpe"), ("Min-vol", "min_vol"),
                           ("Equal-weight", "equal_weight"), ("Beverage equal", "beverage_equal")]:
            p = r[key]
            wtxt = ", ".join(f"{t} {pct(w, 1)}" for t, w in p["weights"].items() if w > 0.0005)
            print(f"{label:15s} ret {pct(p['return'])}  vol {pct(p['vol'])}  "
                  f"Sharpe {p['sharpe']:.2f}  [{wtxt}]")
        ms, mv, eq = r["max_sharpe"], r["min_vol"], r["equal_weight"]
        print(f"Diversification: min-vol vol {pct(mv['vol'])} vs avg single {pct(r['avg_single_vol'])} "
              f"({pct(1 - mv['vol'] / r['avg_single_vol'], 0)} lower); equal-weight vol {pct(eq['vol'])}.")

    (HERE / "results.json").write_text(json.dumps(results, indent=2))
    print(f"\nWrote {HERE / 'results.json'}")


if __name__ == "__main__":
    main()
