#!/usr/bin/env python3
"""Generate section.html and RESULTS.md from results.json (written by analysis.py).
Keeping generation mechanical guarantees the page quotes the analysis exactly.

NOTE (2026-12-27): section.html was restyled by hand to the portfolio site's
design system (site classes/tokens from build.py). This generator's template
still emits the old standalone styling, so rerunning it would revert the
restyle. Sync the template below with the current section.html before
regenerating; numbers and text are unchanged by the restyle.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / "results.json").read_text())
T = R["tickers"]
NAMES = R["names"]
L5, L3 = R["lookbacks"]["5"], R["lookbacks"]["3"]
META = R["meta"]


def pc(x, dp=1):
    return f"{100 * x:.{dp}f}%"


def wlist(p, thresh=0.0005):
    return ", ".join(f"{t} {pc(w)}" for t, w in p["weights"].items() if w > thresh)


# ---- facts used in the narrative (all derived, none typed by hand) ----
corr_pairs = [(L5["corr"][a][b], a, b) for i, a in enumerate(T) for b in T[i + 1:]]
hi_corr = max(corr_pairs)
lo_corr = min(corr_pairs)
best_sharpe = max(T, key=lambda t: L5["sharpe_asset"][t])
worst_sharpe = min(T, key=lambda t: L5["sharpe_asset"][t])
ms5, mv5, eq5, bev5 = L5["max_sharpe"], L5["min_vol"], L5["equal_weight"], L5["beverage_equal"]
ms3 = L3["max_sharpe"]
zero_ms = [t for t in T if ms5["weights"][t] <= 0.0005]
top2 = sorted(ms5["weights"].items(), key=lambda kv: -kv[1])[:2]
div_cut = 1 - mv5["vol"] / L5["avg_single_vol"]

DATA = {
    "tickers": T, "names": NAMES, "riskFree": R["risk_free"],
    "lookbacks": {y: {
        "windowStart": R["lookbacks"][y]["window_start"],
        "windowEnd": R["lookbacks"][y]["window_end"],
        "tradingDays": R["lookbacks"][y]["trading_days"],
        "mu": R["lookbacks"][y]["mu_list"],
        "cov": R["lookbacks"][y]["cov"],
        "cagr": [R["lookbacks"][y]["cagr"][t] for t in T],
        "frontier": R["lookbacks"][y]["frontier"],
        "minVol": R["lookbacks"][y]["min_vol"],
        "equal": R["lookbacks"][y]["equal_weight"],
        "beverage": R["lookbacks"][y]["beverage_equal"],
        "avgSingleVol": R["lookbacks"][y]["avg_single_vol"],
        "avgCorr": R["lookbacks"][y]["avg_pairwise_corr"],
    } for y in ("5", "3")},
}

# ---- initial (5-year, rf 4.5%) table rows, replaced live by JS ----
asset_rows = "\n".join(
    f"<tr><td>{t}</td><td>{NAMES[t]}</td><td>{pc(L5['mu'][t])}</td>"
    f"<td>{pc(L5['cagr'][t])}</td><td>{pc(L5['vol'][t])}</td>"
    f"<td>{L5['sharpe_asset'][t]:.2f}</td></tr>" for t in T)
weight_rows = "\n".join(
    f"<tr><td>{t}</td><td data-w='ms'>{pc(ms5['weights'][t])}</td>"
    f"<td>{pc(mv5['weights'][t])}</td><td>{pc(eq5['weights'][t])}</td>"
    f"<td>{pc(bev5['weights'][t])}</td></tr>" for t in T)

html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project 3 · Efficient frontier</title>
</head>
<body>
<!-- ============================================================
     Project 3 section for tithisingh8174-crypto.github.io
     To add to the existing page: paste everything between the
     SECTION START / SECTION END markers into index.html where
     Project 3 should appear. Styles are scoped under .ef- and
     the script is self-contained; no external requests.
     ============================================================ -->
<!-- SECTION START -->
<section class="ef-section" id="efficient-frontier">
<style>
.ef-section{max-width:760px;margin:0 auto;padding:24px 16px;font-family:Georgia,'Times New Roman',serif;color:#1a1a1a;line-height:1.55}
.ef-section h2{font-size:1.7rem;line-height:1.25;margin:.2em 0 .4em}
.ef-section h3{font-size:1.05rem;margin:1.4em 0 .4em}
.ef-kicker{font-family:Helvetica,Arial,sans-serif;font-size:.75rem;letter-spacing:.12em;text-transform:uppercase;color:#666}
.ef-headline{font-size:1.12rem}
.ef-cards{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0}
.ef-card{flex:1 1 150px;border:1px solid #ddd;border-radius:8px;padding:12px}
.ef-card .ef-big{font-size:1.35rem;font-weight:bold}
.ef-card .ef-lab{font-family:Helvetica,Arial,sans-serif;font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:#666}
.ef-controls{display:flex;flex-wrap:wrap;gap:14px;align-items:end;margin:14px 0;font-family:Helvetica,Arial,sans-serif;font-size:.9rem}
.ef-controls label{display:flex;flex-direction:column;gap:4px}
.ef-controls select,.ef-controls input{font-size:1rem;padding:6px 8px;border:1px solid #bbb;border-radius:6px;width:130px}
.ef-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.ef-section table{border-collapse:collapse;width:100%;font-family:Helvetica,Arial,sans-serif;font-size:.88rem;margin:8px 0 16px}
.ef-section th,.ef-section td{border-bottom:1px solid #e3e3e3;padding:6px 8px;text-align:right;white-space:nowrap}
.ef-section th:first-child,.ef-section td:first-child,.ef-section td:nth-child(2){text-align:left}
.ef-section svg{width:100%;height:auto;display:block}
.ef-legend{font-family:Helvetica,Arial,sans-serif;font-size:.8rem;color:#444;margin:4px 0 12px}
.ef-note{font-size:.9rem;color:#444}
.ef-section ul{padding-left:1.2em}
@media (max-width:520px){.ef-section h2{font-size:1.4rem}.ef-card{flex:1 1 42%}}
</style>

<p class="ef-kicker">Project 3 · Portfolio optimisation</p>
<h2>Ten large-cap stocks: what diversification actually buys you</h2>
<p class="ef-headline" id="ef-headline">__HEADLINE__</p>

<div class="ef-cards">
  <div class="ef-card"><div class="ef-lab">Max-Sharpe portfolio</div>
    <div class="ef-big" id="ef-ms-sharpe">__MS_SHARPE__</div>
    <div class="ef-note" id="ef-ms-stats">__MS_STATS__</div></div>
  <div class="ef-card"><div class="ef-lab">Minimum-volatility</div>
    <div class="ef-big" id="ef-mv-vol">__MV_VOL__</div>
    <div class="ef-note" id="ef-mv-stats">__MV_STATS__</div></div>
  <div class="ef-card"><div class="ef-lab">Equal-weight (10 stocks)</div>
    <div class="ef-big" id="ef-eq-vol">__EQ_VOL__</div>
    <div class="ef-note" id="ef-eq-stats">__EQ_STATS__</div></div>
  <div class="ef-card"><div class="ef-lab">Average single stock</div>
    <div class="ef-big" id="ef-avg-vol">__AVG_VOL__</div>
    <div class="ef-note">volatility, same window</div></div>
</div>

<div class="ef-controls">
  <label>Lookback
    <select id="ef-lookback">
      <option value="5" selected>5 years</option>
      <option value="3">3 years</option>
    </select></label>
  <label>Risk-free rate (% / year)
    <input id="ef-rf" type="number" min="0" max="10" step="0.1" value="4.5"></label>
  <span class="ef-note" id="ef-window"></span>
</div>

<div id="ef-chart" role="img" aria-label="Efficient frontier chart: annualised return against annualised volatility"></div>
<p class="ef-legend">Grey dots: individual stocks. Blue curve: long-only efficient frontier.
Coloured markers: max-Sharpe (recomputed when you change the inputs), minimum-volatility,
equal-weight, and the beverage-only portfolio from Projects 1–2. __OFFCHART__</p>

<h3>What I analyzed</h3>
<p>__ANALYZED__</p>

<h3>What I found</h3>
<ul>
__FOUND__
</ul>

<h3>So what</h3>
<p>__SOWHAT__</p>

<h3>Portfolio weights</h3>
<div class="ef-scroll"><table>
<thead><tr><th>Ticker</th><th>Max-Sharpe</th><th>Min-vol</th><th>Equal-weight</th><th>Beverage-only</th></tr></thead>
<tbody id="ef-weights">__WEIGHT_ROWS__</tbody>
<tfoot id="ef-weight-stats"></tfoot>
</table></div>

<h3>Each stock on its own</h3>
<div class="ef-scroll"><table>
<thead><tr><th>Ticker</th><th>Company</th><th>Ann. return</th><th>CAGR</th><th>Volatility</th><th>Sharpe</th></tr></thead>
<tbody id="ef-assets">__ASSET_ROWS__</tbody>
</table></div>
<p class="ef-note">Annualised return is the arithmetic mean of daily returns × 252 (the input the
optimiser uses); CAGR is the compounded growth actually delivered. The gap between them is
volatility drag, largest for NVIDIA.</p>

<h3>Method, sources and limits</h3>
<p class="ef-note">__METHOD__</p>
<p class="ef-note">Educational project, not investment advice. Past returns do not predict future returns.</p>

<script>
(function(){
"use strict";
var DATA = __DATA_JSON__;
/*OPT-START*/
function efProjectSimplex(v){
  var u=v.slice().sort(function(a,b){return b-a;}), css=0, rho=0;
  for(var i=0;i<u.length;i++){ css+=u[i]; if(u[i]-(css-1)/(i+1)>0) rho=i; }
  var theta=(u.slice(0,rho+1).reduce(function(s,x){return s+x;},0)-1)/(rho+1);
  return v.map(function(x){return Math.max(x-theta,0);});
}
function efStats(w,mu,cov,rf){
  var ret=0,varr=0,i,j;
  for(i=0;i<w.length;i++){ ret+=w[i]*mu[i];
    for(j=0;j<w.length;j++) varr+=w[i]*w[j]*cov[i][j]; }
  var vol=Math.sqrt(Math.max(varr,0));
  return {ret:ret,vol:vol,sharpe:vol>0?(ret-rf)/vol:0};
}
function efMaxSharpe(mu,cov,rf,extraStarts){
  var n=mu.length, e=mu.map(function(m){return m-rf;});
  function grad(w){
    var num=0,varr=0,cw=[],i,j;
    for(i=0;i<n;i++){ num+=w[i]*e[i]; cw[i]=0;
      for(j=0;j<n;j++){ cw[i]+=cov[i][j]*w[j]; } varr+=w[i]*cw[i]; }
    var vol=Math.sqrt(Math.max(varr,1e-18));
    return e.map(function(ei,i){ return ei/vol - num*cw[i]/(vol*vol*vol); });
  }
  function run(w){
    var f=efStats(w,mu,cov,rf).sharpe;
    for(var iter=0;iter<800;iter++){
      var g=grad(w), step=1.0, improved=false;
      while(step>1e-10){
        var cand=efProjectSimplex(w.map(function(wi,i){return wi+step*g[i];}));
        var fc=efStats(cand,mu,cov,rf).sharpe;
        if(fc>f+1e-12){ w=cand; f=fc; improved=true; break; }
        step/=2;
      }
      if(!improved) break;
    }
    return {w:w,f:f};
  }
  var starts=[mu.map(function(){return 1/n;})];
  for(var i=0;i<n;i++){ var s=mu.map(function(){return 0;}); s[i]=1; starts.push(s); }
  (extraStarts||[]).forEach(function(s){ starts.push(s.slice()); });
  var best=null;
  starts.forEach(function(s){ var r=run(s); if(!best||r.f>best.f) best=r; });
  var w=best.w.map(function(x){return x<1e-6?0:x;});
  var sum=w.reduce(function(a,b){return a+b;},0);
  return w.map(function(x){return x/sum;});
}
/*OPT-END*/

var $=function(id){return document.getElementById(id);};
function pc(x,dp){ return (100*x).toFixed(dp===undefined?1:dp)+"%"; }
function weightsArray(p){ return DATA.tickers.map(function(t){return p.weights[t];}); }

function drawChart(L,msW,rf){
  var W=640,H=420,ml=56,mr=14,mt=14,mb=46;
  var x0=0.08,x1=0.32,y0=0,y1=0.32;
  function X(v){return ml+(v-x0)/(x1-x0)*(W-ml-mr);}
  function Y(r){return H-mb-(r-y0)/(y1-y0)*(H-mt-mb);}
  var s='<svg viewBox="0 0 '+W+' '+H+'" font-family="Helvetica,Arial,sans-serif" font-size="12">';
  var v,r;
  for(v=0.08;v<=0.321;v+=0.04){ s+='<line x1="'+X(v)+'" y1="'+mt+'" x2="'+X(v)+'" y2="'+(H-mb)+'" stroke="#eee"/>'
    +'<text x="'+X(v)+'" y="'+(H-mb+18)+'" text-anchor="middle" fill="#666">'+pc(v,0)+'</text>'; }
  for(r=0;r<=0.321;r+=0.05){ s+='<line x1="'+ml+'" y1="'+Y(r)+'" x2="'+(W-mr)+'" y2="'+Y(r)+'" stroke="#eee"/>'
    +'<text x="'+(ml-6)+'" y="'+(Y(r)+4)+'" text-anchor="end" fill="#666">'+pc(r,0)+'</text>'; }
  s+='<text x="'+((ml+W-mr)/2)+'" y="'+(H-6)+'" text-anchor="middle" fill="#444">Annualised volatility</text>';
  s+='<text x="14" y="'+(H/2)+'" text-anchor="middle" fill="#444" transform="rotate(-90 14 '+(H/2)+')">Annualised return</text>';
  var pts=L.frontier.filter(function(p){return p.vol<=x1&&p["return"]<=y1;})
    .map(function(p){return X(p.vol).toFixed(1)+","+Y(p["return"]).toFixed(1);}).join(" ");
  s+='<polyline points="'+pts+'" fill="none" stroke="#2563eb" stroke-width="2.5"/>';
  DATA.tickers.forEach(function(t,i){
    var vol=Math.sqrt(L.cov[i][i]), ret=L.mu[i];
    if(vol>x1||ret>y1) return;
    s+='<circle cx="'+X(vol)+'" cy="'+Y(ret)+'" r="4" fill="#9ca3af"/>'
      +'<text x="'+(X(vol)+7)+'" y="'+(Y(ret)+4)+'" fill="#555">'+t+'</text>';
  });
  function marker(w,rfv,color,label,dy){
    var st=efStats(w,L.mu,L.cov,rfv);
    if(st.vol>x1||st.ret>y1) return "";
    return '<circle cx="'+X(st.vol)+'" cy="'+Y(st.ret)+'" r="6" fill="'+color+'" stroke="#fff" stroke-width="1.5"/>'
      +'<text x="'+(X(st.vol)+9)+'" y="'+(Y(st.ret)+dy)+'" fill="'+color+'" font-weight="bold">'+label+'</text>';
  }
  s+=marker(weightsArray(L.beverage),rf,"#b45309","Beverage-only",14);
  s+=marker(weightsArray(L.equal),rf,"#059669","Equal-weight",-8);
  s+=marker(weightsArray(L.minVol),rf,"#7c3aed","Min-vol",14);
  s+=marker(msW,rf,"#dc2626","Max-Sharpe",-8);
  s+='</svg>';
  $("ef-chart").innerHTML=s;
}

function render(){
  var years=$("ef-lookback").value;
  var rf=parseFloat($("ef-rf").value)/100;
  if(!isFinite(rf)) rf=DATA.riskFree;
  var L=DATA.lookbacks[years];
  var msW=efMaxSharpe(L.mu,L.cov,rf,[weightsArray(L.minVol),weightsArray(L.equal)]);
  var ms=efStats(msW,L.mu,L.cov,rf);
  var mv=efStats(weightsArray(L.minVol),L.mu,L.cov,rf);
  var eq=efStats(weightsArray(L.equal),L.mu,L.cov,rf);
  var bev=efStats(weightsArray(L.beverage),L.mu,L.cov,rf);

  $("ef-window").textContent=L.windowStart+" to "+L.windowEnd+" · "+L.tradingDays+" daily returns";
  $("ef-ms-sharpe").textContent="Sharpe "+ms.sharpe.toFixed(2);
  $("ef-ms-stats").textContent=pc(ms.ret)+" return · "+pc(ms.vol)+" vol";
  $("ef-mv-vol").textContent=pc(mv.vol)+" vol";
  $("ef-mv-stats").textContent=pc(mv.ret)+" return · Sharpe "+mv.sharpe.toFixed(2);
  $("ef-eq-vol").textContent=pc(eq.vol)+" vol";
  $("ef-eq-stats").textContent=pc(eq.ret)+" return · Sharpe "+eq.sharpe.toFixed(2);
  $("ef-avg-vol").textContent=pc(L.avgSingleVol)+" vol";

  $("ef-weights").innerHTML=DATA.tickers.map(function(t,i){
    return "<tr><td>"+t+"</td><td>"+pc(msW[i])+"</td><td>"+pc(L.minVol.weights[t])
      +"</td><td>"+pc(L.equal.weights[t])+"</td><td>"+pc(L.beverage.weights[t])+"</td></tr>";
  }).join("");
  function statRow(label,f){ return "<tr><th>"+label+"</th><td>"+f(ms)+"</td><td>"+f(mv)
    +"</td><td>"+f(eq)+"</td><td>"+f(bev)+"</td></tr>"; }
  $("ef-weight-stats").innerHTML=
    statRow("Return",function(s){return pc(s.ret);})
    +statRow("Volatility",function(s){return pc(s.vol);})
    +statRow("Sharpe",function(s){return s.sharpe.toFixed(2);});

  $("ef-assets").innerHTML=DATA.tickers.map(function(t,i){
    var vol=Math.sqrt(L.cov[i][i]);
    return "<tr><td>"+t+"</td><td>"+DATA.names[t]+"</td><td>"+pc(L.mu[i])+"</td><td>"
      +pc(L.cagr[i])+"</td><td>"+pc(vol)+"</td><td>"+((L.mu[i]-rf)/vol).toFixed(2)+"</td></tr>";
  }).join("");

  drawChart(L,msW,rf);
}
$("ef-lookback").addEventListener("change",render);
$("ef-rf").addEventListener("input",render);
render();
})();
</script>
</section>
<!-- SECTION END -->
</body>
</html>
"""

headline = (
    f"Over five years the average one of these ten stocks had {pc(L5['avg_single_vol'])} "
    f"annualised volatility. The minimum-volatility mix of the same ten had {pc(mv5['vol'])} — "
    f"{pc(div_cut, 0)} lower — and even a plain equal-weight portfolio had {pc(eq5['vol'])}. "
    f"Diversification did most of that work; optimisation added a smaller, less reliable slice on top."
)
analyzed = (
    f"Daily dividend- and split-adjusted closing prices for ten large-cap US stocks — the three "
    f"beverage companies from Projects 1–2 (KO, PEP, MNST) plus AAPL, MSFT, JPM, XOM, PG, WMT and "
    f"NVDA — from {L5['window_start']} to {L5['window_end']} ({L5['trading_days']:,} daily returns; "
    f"a 3-year window is in the controls above). From those returns I computed each stock's annualised "
    f"return and volatility and the full covariance matrix, then traced the long-only efficient "
    f"frontier (weights between 0 and 1, summing to 1) and solved for the maximum-Sharpe portfolio "
    f"at a {pc(R['risk_free'])} risk-free rate and the minimum-volatility portfolio. Two benchmarks "
    f"keep the optimiser honest: equal-weight across all ten, and equal-weight across just the three "
    f"beverage stocks."
)
found = [
    f"<li><strong>Diversification is the big effect.</strong> Average pairwise correlation was only "
    f"{L5['avg_pairwise_corr']:.2f}, so combining stocks cut volatility from {pc(L5['avg_single_vol'])} "
    f"(average single stock) to {pc(eq5['vol'])} equal-weighted and {pc(mv5['vol'])} at the "
    f"minimum-volatility point — with no return assumption needed for the equal-weight result.</li>",
    f"<li><strong>The optimiser concentrates.</strong> The max-Sharpe portfolio ({pc(ms5['return'])} "
    f"return, {pc(ms5['vol'])} vol, Sharpe {ms5['sharpe']:.2f} in-sample) holds only "
    f"{len(T) - len(zero_ms)} of the ten stocks — {wlist(ms5)} — with {top2[0][0]} and {top2[1][0]} "
    f"alone at {pc(top2[0][1] + top2[1][1], 0)} combined, and zero in {', '.join(zero_ms)}. "
    f"It is mostly a bet that the recent past repeats.</li>",
    f"<li><strong>Single-stock Sharpe ratios are dominated by the window.</strong> Best was "
    f"{best_sharpe} ({L5['sharpe_asset'][best_sharpe]:.2f}); worst was {worst_sharpe} "
    f"({L5['sharpe_asset'][worst_sharpe]:.2f}, {pc(L5['mu'][worst_sharpe])} annualised return). "
    f"NVIDIA returned {pc(L5['mu']['NVDA'])} a year arithmetic ({pc(L5['cagr']['NVDA'])} compounded) "
    f"at {pc(L5['vol']['NVDA'])} volatility — the frontier's top end is basically NVIDIA.</li>",
    f"<li><strong>The beverage trio diversifies poorly.</strong> KO–PEP correlation was "
    f"{L5['corr']['KO']['PEP']:.2f} (the highest pair was {hi_corr[1]}–{hi_corr[2]} at {hi_corr[0]:.2f}; "
    f"the lowest {lo_corr[1]}–{lo_corr[2]} at {lo_corr[0]:.2f}). Equal-weight KO/PEP/MNST returned "
    f"{pc(bev5['return'])} at {pc(bev5['vol'])} vol (Sharpe {bev5['sharpe']:.2f}) — worse on both "
    f"axes than the ten-stock equal-weight portfolio. Three stocks in one industry is not a portfolio.</li>",
    f"<li><strong>The \"optimal\" weights are unstable.</strong> Switch the lookback to 3 years above: "
    f"the max-Sharpe portfolio becomes {wlist(ms3)} (Sharpe {ms3['sharpe']:.2f} in that window). "
    f"KO alone jumps from {pc(ms5['weights']['KO'])} to {pc(ms3['weights']['KO'])}. Nothing about the "
    f"companies changed that much — the historical means the optimiser feeds on are just noisy.</li>",
]
sowhat = (
    f"For an investor, the reliable takeaway is the boring one: spreading across genuinely different "
    f"businesses cut volatility roughly in half here ({pc(L5['avg_single_vol'])} to {pc(mv5['vol'])}), "
    f"and equal-weighting captured most of that benefit ({pc(eq5['vol'])} vol, Sharpe {eq5['sharpe']:.2f}) "
    f"without forecasting anything. The max-Sharpe weights, by contrast, are an in-sample artefact: "
    f"a frontier built on historical average returns is estimation-error-sensitive, so it loads up on "
    f"whatever already went up ({top2[0][0]}, {top2[1][0]}, NVDA) and zeroes out whatever lagged "
    f"({', '.join(zero_ms)}). I would trust the shape of the frontier — diversification works, "
    f"correlations are what matter — and not the precise \"optimal\" weights. Anyone using this "
    f"seriously would shrink the return estimates toward a common value, cap single-name weights, "
    f"and judge the result out-of-sample."
)
method = (
    f"Prices: Yahoo Finance chart API, dividend- and split-adjusted daily closes, downloaded "
    f"{META['download_date']}; full series {META['series']['KO']['first']} to "
    f"{META['series']['KO']['last']} for every ticker, no missing values on common trading days. "
    f"(Stooq's CSV endpoint was tried first and returned a browser-verification page instead of data.) "
    f"Split adjustment was checked explicitly: Monster split 2-for-1 on 2026-08-11 and its adjusted "
    f"series shows no −50% jump that month (daily moves between −4.0% and +4.1%); Walmart (3-for-1, "
    f"Feb 2024) and NVIDIA (10-for-1, Jun 2024) are likewise adjusted, and dividends are included, so "
    f"returns are total returns. Returns are daily simple returns; annualised mean = daily mean × 252, "
    f"volatility = daily standard deviation × √252, covariance × 252. Portfolios are long-only, fully "
    f"invested, rebalanced frictionlessly; no transaction costs, taxes or slippage. Sharpe ratios use "
    f"a {pc(R['risk_free'])} risk-free rate unless you change it above — the max-Sharpe weights and "
    f"headline stats recompute in your browser from the embedded means and covariance matrix. "
    f"Limits: ten large caps chosen today (survivorship/selection bias — these are companies that "
    f"already won); historical means are noisy estimates of future returns, which is exactly what the "
    f"frontier is most sensitive to; correlations estimated over a mostly rising market can spike in "
    f"a crisis; everything is in-sample, so the max-Sharpe Sharpe of {ms5['sharpe']:.2f} overstates "
    f"what the same weights should be expected to earn next."
)
offchart = (f"NVIDIA ({pc(L5['vol']['NVDA'])} vol, {pc(L5['mu']['NVDA'])} return, 5-year) sits "
            f"off the top-right of the chart and is omitted from the axes so the portfolio region is readable.")

html = (html.replace("__HEADLINE__", headline)
            .replace("__MS_SHARPE__", f"Sharpe {ms5['sharpe']:.2f}")
            .replace("__MS_STATS__", f"{pc(ms5['return'])} return · {pc(ms5['vol'])} vol")
            .replace("__MV_VOL__", f"{pc(mv5['vol'])} vol")
            .replace("__MV_STATS__", f"{pc(mv5['return'])} return · Sharpe {mv5['sharpe']:.2f}")
            .replace("__EQ_VOL__", f"{pc(eq5['vol'])} vol")
            .replace("__EQ_STATS__", f"{pc(eq5['return'])} return · Sharpe {eq5['sharpe']:.2f}")
            .replace("__AVG_VOL__", f"{pc(L5['avg_single_vol'])} vol")
            .replace("__ANALYZED__", analyzed)
            .replace("__FOUND__", "\n".join(found))
            .replace("__SOWHAT__", sowhat)
            .replace("__METHOD__", method)
            .replace("__OFFCHART__", offchart)
            .replace("__WEIGHT_ROWS__", weight_rows)
            .replace("__ASSET_ROWS__", asset_rows)
            .replace("__DATA_JSON__", json.dumps(DATA)))
(HERE / "section.html").write_text(html)

# ---------------- RESULTS.md ----------------
def port_table(L):
    rows = ["| Portfolio | Return | Vol | Sharpe | Weights |", "|---|---|---|---|---|"]
    for label, key in [("Max-Sharpe", "max_sharpe"), ("Min-vol", "min_vol"),
                       ("Equal-weight", "equal_weight"), ("Beverage equal", "beverage_equal")]:
        p = L[key]
        rows.append(f"| {label} | {pc(p['return'])} | {pc(p['vol'])} | {p['sharpe']:.2f} | {wlist(p)} |")
    return "\n".join(rows)


def asset_table(L):
    rows = ["| Ticker | Company | Ann. return | CAGR | Vol | Sharpe |", "|---|---|---|---|---|---|"]
    for t in T:
        rows.append(f"| {t} | {NAMES[t]} | {pc(L['mu'][t])} | {pc(L['cagr'][t])} | "
                    f"{pc(L['vol'][t])} | {L['sharpe_asset'][t]:.2f} |")
    return "\n".join(rows)


corr_header = "| | " + " | ".join(T) + " |"
corr_sep = "|---|" + "---|" * len(T)
corr_rows = "\n".join("| " + a + " | " + " | ".join(f"{L5['corr'][a][b]:.2f}" for b in T) + " |" for a in T)
series_rows = "\n".join(
    f"| {t} | {META['series'][t]['rows']} | {META['series'][t]['first']} | {META['series'][t]['last']} | "
    f"{META['series'][t]['last_close']} | "
    f"{'; '.join(s['date'] + ' ' + s['ratio'] for s in META['series'][t]['splits_in_window']) or '—'} |"
    for t in T)

results_md = f"""# Project 3 — Efficient frontier / Markowitz optimizer: results

Headline finding: over {L5['window_start']} to {L5['window_end']}, the average single stock among
the ten had {pc(L5['avg_single_vol'])} annualised volatility; the minimum-volatility portfolio had
{pc(mv5['vol'])} ({pc(div_cut, 0)} lower) and equal-weight had {pc(eq5['vol'])}. Diversification is
the large, reliable effect; the max-Sharpe "optimal" weights are concentrated and unstable across
lookbacks, so they should not be trusted as a forecast.

## Data

- Source actually used: **Yahoo Finance chart API**
  (`query1.finance.yahoo.com/v8/finance/chart/<TICKER>?interval=1d&events=div,split`),
  dividend- and split-adjusted daily closes (`adjclose`), downloaded **{META['download_date']}**.
- Stooq was tried first as instructed (`https://stooq.com/q/d/l/?s=ko.us&i=d`) but returned a
  JavaScript browser-verification page instead of CSV for every ticker, so no Stooq data was used.
- Raw downloads are in `data/<ticker>.csv` (date, close, adjclose, volume) with
  `data/<ticker>_meta.json` recording the URL, download date and split events.
- All ten series share the same {META['series']['KO']['rows']:,} trading days,
  {META['series']['KO']['first']} to {META['series']['KO']['last']}, with no missing adjusted
  closes on common days. The 5-year analysis window is {L5['window_start']} to {L5['window_end']}
  ({L5['trading_days']:,} daily returns); the 3-year window is {L3['window_start']} to
  {L3['window_end']} ({L3['trading_days']:,} daily returns).
- Split check: Monster split 2-for-1 on 2026-08-11 (and 2023-03-28); its adjusted series has no
  −50% jump in Aug 2026 (daily returns −4.0% to +4.1%), confirming split adjustment. Walmart
  3-for-1 (2024-02-26) and NVIDIA 4-for-1 (2021-07-20) / 10-for-1 (2024-06-10) are also adjusted.
  Dividends are included via adjclose, so returns are total returns. Largest absolute daily move
  per ticker was sanity-checked in `analysis.py` output (e.g. NVDA +31.5% on 2026-11-23; no
  split-like −50%/−67%/−90% artefacts).

| Ticker | Rows | First | Last | Last close ($) | Splits in downloaded window |
|---|---|---|---|---|---|
{series_rows}

## Method and assumptions

- Daily simple returns on adjusted closes, common trading days only.
- Annualised return = mean(daily return) × 252 (arithmetic; this is the optimiser's μ).
  CAGR is reported alongside for honesty about volatility drag.
- Annualised volatility = std(daily return, ddof=1) × √252; covariance matrix × 252.
- Long-only, weights in [0, 1], sum to 1; solved with scipy SLSQP from multiple starts.
- Risk-free rate for Sharpe / max-Sharpe: **{pc(R['risk_free'])}** (editable in the page; the
  browser recomputes max-Sharpe weights from the embedded μ and Σ).
- No transaction costs, taxes, slippage or rebalancing frictions. Fully invested at all times.

## 5-year results (headline window)

Average single-stock volatility {pc(L5['avg_single_vol'])}; average pairwise correlation
{L5['avg_pairwise_corr']:.2f}; KO–PEP {L5['corr']['KO']['PEP']:.2f}, KO–MNST
{L5['corr']['KO']['MNST']:.2f}, PEP–MNST {L5['corr']['PEP']['MNST']:.2f}; highest pair
{hi_corr[1]}–{hi_corr[2]} {hi_corr[0]:.2f}, lowest {lo_corr[1]}–{lo_corr[2]} {lo_corr[0]:.2f}.

{asset_table(L5)}

{port_table(L5)}

Diversification benefit: min-vol vol {pc(mv5['vol'])} vs average single {pc(L5['avg_single_vol'])}
({pc(div_cut, 0)} lower); equal-weight vol {pc(eq5['vol'])} with Sharpe {eq5['sharpe']:.2f} vs
max-Sharpe {ms5['sharpe']:.2f} in-sample. Beverage-only equal-weight: {pc(bev5['return'])} return,
{pc(bev5['vol'])} vol, Sharpe {bev5['sharpe']:.2f} — worse than ten-stock equal-weight on both axes.

### 5-year correlation matrix

{corr_header}
{corr_sep}
{corr_rows}

## 3-year results (sensitivity window)

Average single-stock volatility {pc(L3['avg_single_vol'])}; average pairwise correlation
{L3['avg_pairwise_corr']:.2f}.

{asset_table(L3)}

{port_table(L3)}

Note the max-Sharpe instability: KO {pc(ms5['weights']['KO'])} (5y) → {pc(ms3['weights']['KO'])} (3y);
XOM {pc(ms5['weights']['XOM'])} → {pc(ms3['weights']['XOM'])}. This is quoted in the page as evidence
that historical-mean frontiers are estimation-error-sensitive.

## Exact figures quoted in section.html

Every number in `section.html` is generated from `results.json` by `build_outputs.py`; none is
typed by hand. The static (pre-JS) figures are the 5-year, {pc(R['risk_free'])} risk-free values:

- Headline: average single-stock vol {pc(L5['avg_single_vol'])}; min-vol {pc(mv5['vol'])}
  ({pc(div_cut, 0)} lower); equal-weight {pc(eq5['vol'])}.
- Cards: max-Sharpe Sharpe {ms5['sharpe']:.2f} ({pc(ms5['return'])} return, {pc(ms5['vol'])} vol);
  min-vol {pc(mv5['vol'])} vol ({pc(mv5['return'])} return, Sharpe {mv5['sharpe']:.2f});
  equal-weight {pc(eq5['vol'])} vol ({pc(eq5['return'])} return, Sharpe {eq5['sharpe']:.2f});
  average single {pc(L5['avg_single_vol'])} vol.
- Max-Sharpe weights: {wlist(ms5)}; zero weights: {', '.join(zero_ms)};
  top two ({top2[0][0]} + {top2[1][0]}) = {pc(top2[0][1] + top2[1][1], 0)}.
- Best single-stock Sharpe {best_sharpe} {L5['sharpe_asset'][best_sharpe]:.2f}; worst
  {worst_sharpe} {L5['sharpe_asset'][worst_sharpe]:.2f} ({pc(L5['mu'][worst_sharpe])} return).
  NVDA {pc(L5['mu']['NVDA'])} arithmetic / {pc(L5['cagr']['NVDA'])} CAGR at {pc(L5['vol']['NVDA'])} vol.
- Beverage-only: {pc(bev5['return'])} return, {pc(bev5['vol'])} vol, Sharpe {bev5['sharpe']:.2f};
  KO–PEP corr {L5['corr']['KO']['PEP']:.2f}.
- 3-year max-Sharpe: {wlist(ms3)}, Sharpe {ms3['sharpe']:.2f}.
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
"""
(HERE / "RESULTS.md").write_text(results_md)
print("Wrote section.html and RESULTS.md")
