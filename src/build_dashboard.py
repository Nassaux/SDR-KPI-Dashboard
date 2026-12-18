"""Build the interactive dashboard as one static HTML page (docs/index.html).

The page mirrors the Power BI report (same pages, KPIs, measures and look) and adds an
Analysis page. Data is embedded, filtering runs in the browser, so it can be hosted on
GitHub Pages with no server.

    python src/build_dashboard.py            # docs/index.html, Plotly from CDN
    python src/build_dashboard.py --local    # inline Plotly (for offline viewing / screenshots)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from findings import ROOT, compute, findings_text, load

TARGET_OPPS = 480          # yearly opportunity target (Power BI measure: Target Amount Opps)
TARGET_PIPELINE = 18_000_000  # yearly pipeline target in EUR (Power BI measure: Target Pipeline)
PLOTLY_CDN = '<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js"></script>'


def build(local: bool = False) -> Path:
    df = load()
    cols = ["lead_id", "company_name", "region", "sdr_name", "campaign_name", "date_distributed",
            "days_to_accept", "date_status_changed", "lead_status", "rejection_reason",
            "opportunity_product", "opportunity_value"]
    data = {}
    for c in cols:
        s = df[c]
        if s.dtype.kind == "M":
            s = s.dt.strftime("%Y-%m-%d")
        data[c] = [None if v != v or v is None else (int(v) if isinstance(v, float) and v.is_integer() else v)
                   for v in s.astype(object).tolist()]

    if local:
        import plotly
        js = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text()
        plotly_tag = f"<script>{js}</script>"
    else:
        plotly_tag = PLOTLY_CDN

    findings = "".join(f"<li>{t}</li>" for t in findings_text(compute(df)))
    html = (TEMPLATE.replace("__PLOTLY__", plotly_tag)
            .replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
            .replace("__FINDINGS__", findings)
            .replace("__TARGET_OPPS__", str(TARGET_OPPS))
            .replace("__TARGET_PIPE__", str(TARGET_PIPELINE)))
    out = ROOT / "docs" / ("index.local.html" if local else "index.html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SDR Performance Dashboard</title>
__PLOTLY__
<style>
  :root { --frame:#a3cffa; --navy:#12239e; --blue:#118dff; --orange:#e66c37; --ink:#252423; --ink2:#605e5c; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--frame); font-family:"Segoe UI","Segoe UI Web",-apple-system,Roboto,Helvetica,Arial,sans-serif; color:var(--ink); }
  .canvas { display:grid; grid-template-columns:220px 1fr; gap:14px; padding:14px; min-width:1180px; max-width:1500px; margin:0 auto; }
  .panel { background:#fff; }
  .side { padding:14px 14px 18px; align-self:start; position:sticky; top:14px; }
  .side h1 { color:var(--navy); font-size:18px; margin:2px 0 14px; font-weight:700; }
  .tabs { display:flex; flex-direction:column; gap:4px; margin-bottom:16px; }
  .tab { border:0; background:#eef5fd; color:var(--navy); text-align:left; padding:7px 10px; font:600 13px inherit; font-family:inherit; cursor:pointer; border-left:3px solid transparent; }
  .tab.active { background:#dbeafc; border-left-color:var(--navy); }
  .slicer { margin-bottom:12px; }
  .slicer label { display:block; font-size:13px; margin-bottom:4px; }
  .slicer select, .slicer input { width:100%; font:13px inherit; font-family:inherit; padding:5px 6px; border:1px solid #c8c6c4; background:#fff; color:var(--ink); }
  .range { display:flex; gap:6px; }
  .reset { width:100%; margin-top:4px; padding:7px; border:1px solid var(--navy); background:#fff; color:var(--navy); font:600 12px inherit; font-family:inherit; cursor:pointer; }
  .note { font-size:11px; color:var(--ink2); margin-top:14px; line-height:1.4; }
  .main { display:grid; gap:14px; }
  .kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; }
  .tile { height:170px; position:relative; }
  .tile h3, .chart h3 { margin:0; padding:8px 10px 0; font-size:15px; font-weight:400; }
  .card { display:flex; flex-direction:column; align-items:center; justify-content:center; height:170px; }
  .card .v { font-size:46px; font-weight:300; letter-spacing:1px; }
  .card .l { font-size:14px; color:var(--ink2); margin-top:4px; text-align:center; padding:0 8px; }
  .card.small .v { font-size:34px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:14px; }
  .grid3 { display:grid; grid-template-columns:1fr 1fr 1fr; gap:14px; }
  .chart { min-height:300px; }
  .plot { width:100%; height:270px; }
  .page { display:none; }
  .page.active { display:grid; gap:14px; }
  table { width:100%; border-collapse:collapse; font-size:12.5px; }
  th { text-align:left; font-weight:600; border-bottom:1px solid #c8c6c4; padding:6px 10px; }
  td { padding:5px 10px; border-bottom:1px solid #f0f0f0; }
  td.num, th.num { text-align:right; }
  .tablewrap { padding:6px 0 10px; max-height:270px; overflow:auto; }
  .findings { padding:4px 22px 14px; }
  .findings ol { margin:8px 0 0; padding-left:18px; }
  .findings li { margin:0 0 8px; font-size:13.5px; line-height:1.45; }
  .findings .sub { font-size:12px; color:var(--ink2); margin:6px 0 0; }

  .sig { max-width:1500px; min-width:1180px; margin:0 auto; padding:14px 14px 0; }
  .sig .bar { display:flex; align-items:center; justify-content:space-between; background:var(--navy); color:#fff; padding:9px 16px; }
  .sig .who { font-size:15px; } .sig .who b { font-weight:700; letter-spacing:.2px; } .sig .who span { opacity:.8; margin-left:8px; }
  .sig .badge { font-size:12px; background:rgba(255,255,255,.14); padding:4px 10px; border-radius:12px; }
  .sig .badge .live { display:inline-block; width:8px; height:8px; border-radius:50%; background:#4cd087; margin-right:6px; }
  .foot { max-width:1500px; min-width:1180px; margin:0 auto; padding:0 14px 16px; font-size:11.5px; color:var(--navy); display:flex; justify-content:space-between; }
  .foot a { color:var(--navy); }
</style>
</head>
<body>
<header class="sig"><div class="bar"><div class="who"><b>SDR Performance Dashboard</b><span>Antoine Nassaux · Business Analyst</span></div><div class="badge">Python rebuild of a Power BI report · synthetic data, 2025</div></div></header>
<div class="canvas">
  <aside class="panel side">
    <h1 id="pageTitle">Campaign Overview</h1>
    <div class="tabs">
      <button class="tab active" data-page="campaign">Campaign Overview</button>
      <button class="tab" data-page="opps">Opportunity Details</button>
      <button class="tab" data-page="sdr">SDR Performance</button>
      <button class="tab" data-page="analysis">Analysis</button>
    </div>
    <div class="slicer"><label>campaign_name</label><select id="f_campaign_name"></select></div>
    <div class="slicer"><label>opportunity_product</label><select id="f_opportunity_product"></select></div>
    <div class="slicer"><label>sdr_name</label><select id="f_sdr_name"></select></div>
    <div class="slicer"><label>region</label><select id="f_region"></select></div>
    <div class="slicer"><label>lead_status</label><select id="f_lead_status"></select></div>
    <div class="slicer"><label>quarter distributed</label><select id="f_quarter"></select></div>
    <div class="slicer"><label>opportunity_value (€)</label>
      <div class="range"><input id="f_vmin" type="number" step="1000" placeholder="min"><input id="f_vmax" type="number" step="1000" placeholder="max"></div></div>
    <button class="reset" id="reset">Reset filters</button>
    <div class="note">Synthetic data: 2,400 fictitious leads, 2025. Python rebuild of a Power BI report: same measures, same pages, plus an Analysis page.</div>
  </aside>

  <main class="main">
    <section class="kpis" id="kpis">
      <div class="panel tile"><h3>Amount of Opportunities</h3><div id="g_opps" class="plot" style="height:140px"></div></div>
      <div class="panel tile"><h3>Pipeline Value</h3><div id="g_pipe" class="plot" style="height:140px"></div></div>
      <div class="panel card"><div class="v" id="k_conv"></div><div class="l">SDR Conversion Rate</div></div>
      <div class="panel card" id="k4"><div class="v" id="k4v"></div><div class="l" id="k4l"></div></div>
    </section>

    <section class="page active" id="page_campaign">
      <div class="grid">
        <div class="panel chart"><h3>Amount of Opps per Campaign</h3><div id="c_donut" class="plot"></div></div>
        <div class="panel chart"><h3>Pipeline Value per Campaign</h3><div id="c_pipe" class="plot"></div></div>
        <div class="panel chart"><h3>Conversion Rate per Campaign</h3><div id="c_conv" class="plot"></div></div>
        <div class="panel chart"><h3>Leads Status</h3><div id="c_funnel" class="plot"></div></div>
      </div>
    </section>

    <section class="page" id="page_opps">
      <div class="grid">
        <div class="panel chart"><h3>Amount of Opportunities per Product</h3><div id="o_count" class="plot"></div></div>
        <div class="panel chart"><h3>Opportunity Value per Product</h3><div id="o_value" class="plot"></div></div>
        <div class="panel chart"><h3>Opportunities Over Time (cumulative)</h3><div id="o_cum" class="plot"></div></div>
        <div class="panel chart"><h3>Top Opportunities</h3><div class="tablewrap" id="o_table"></div></div>
      </div>
    </section>

    <section class="page" id="page_sdr">
      <div class="grid">
        <div class="panel chart"><h3>Amount of Opps per SDR and Product</h3><div id="s_opps" class="plot"></div></div>
        <div class="panel chart"><h3>Opportunity Value per SDR</h3><div id="s_value" class="plot"></div></div>
        <div class="panel chart"><h3>SDR Conversion Rate</h3><div id="s_conv" class="plot"></div></div>
        <div class="panel chart"><h3>Leads Status</h3><div id="s_status" class="plot"></div></div>
      </div>
    </section>

    <section class="page" id="page_analysis">
      <div class="grid3">
        <div class="panel chart"><h3>Conversion by Speed to Lead</h3><div id="a_speed" class="plot"></div></div>
        <div class="panel chart"><h3>SDR Conversion vs Campaign-Mix Benchmark</h3><div id="a_mix" class="plot"></div></div>
        <div class="panel chart"><h3>Pipeline per Lead vs Conversion, by Campaign</h3><div id="a_value" class="plot"></div></div>
        <div class="panel chart"><h3>Rejection Reasons by Campaign</h3><div id="a_reject" class="plot"></div></div>
        <div class="panel chart"><h3>Age of Leads Still "In Progress"</h3><div id="a_age" class="plot"></div></div>
        <div class="panel chart"><h3>Pipeline Pacing vs Target</h3><div id="a_pace" class="plot"></div></div>
      </div>
      <div class="panel findings"><h3 style="padding:12px 0 0;font-size:15px;font-weight:600">Key findings</h3>
        <ol>__FINDINGS__</ol>
        <p class="sub">Findings are computed on the full dataset; the charts above follow the filters.</p></div>
    </section>
  </main>
</div>
<footer class="foot"><div>Synthetic data: 2,400 fictitious leads, 2025. Same measures and pages as the Power BI report, plus an Analysis page.</div><div><a href="https://github.com/Nassaux/SDR-KPI-Dashboard">Code on GitHub</a> · <a href="https://github.com/Nassaux">More projects</a> · <a href="https://www.linkedin.com/in/nassaux">LinkedIn</a></div></footer>


<script>
const RAW = __DATA__;
const TARGET_OPPS = __TARGET_OPPS__, TARGET_PIPE = __TARGET_PIPE__;
const SNAPSHOT = new Date("2026-01-15");
const CONV = "Converted to Opportunity";
const C = { blue:"#118dff", navy:"#12239e", orange:"#e66c37", purple:"#6b007b", pink:"#e044a7", violet:"#744ec2", grey:"#c8c6c4", ink2:"#605e5c" };
const PAGE_TITLES = { campaign:"Campaign Overview", opps:"Opportunity Details", sdr:"SDR Performance", analysis:"Analysis" };

const keys = Object.keys(RAW);
const ROWS = RAW.lead_id.map((_, i) => { const r = {}; keys.forEach(k => r[k] = RAW[k][i]);
  r.quarter = "Q" + (Math.floor((+r.date_distributed.slice(5,7) - 1) / 3) + 1) + " " + r.date_distributed.slice(0,4); return r; });

const FILTERS = ["campaign_name","opportunity_product","sdr_name","region","lead_status","quarter"];
FILTERS.forEach(f => {
  const sel = document.getElementById("f_" + f);
  const vals = [...new Set(ROWS.map(r => r[f]).filter(v => v != null))].sort();
  sel.innerHTML = '<option value="">All</option>' + vals.map(v => `<option>${v}</option>`).join("");
  sel.addEventListener("change", render);
});
["f_vmin","f_vmax"].forEach(id => document.getElementById(id).addEventListener("input", render));
document.getElementById("reset").addEventListener("click", () => {
  FILTERS.forEach(f => document.getElementById("f_" + f).value = "");
  document.getElementById("f_vmin").value = ""; document.getElementById("f_vmax").value = ""; render();
});

let page = "campaign";
document.querySelectorAll(".tab").forEach(b => b.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach(x => x.classList.toggle("active", x === b));
  page = b.dataset.page;
  document.querySelectorAll(".page").forEach(p => p.classList.toggle("active", p.id === "page_" + page));
  document.getElementById("pageTitle").textContent = PAGE_TITLES[page];
  render();
}));

function filtered() {
  const vmin = parseFloat(document.getElementById("f_vmin").value), vmax = parseFloat(document.getElementById("f_vmax").value);
  const sel = {}; FILTERS.forEach(f => sel[f] = document.getElementById("f_" + f).value);
  return ROWS.filter(r => FILTERS.every(f => !sel[f] || r[f] === sel[f])
    && (isNaN(vmin) || (r.opportunity_value != null && r.opportunity_value >= vmin))
    && (isNaN(vmax) || (r.opportunity_value != null && r.opportunity_value <= vmax)));
}

// ---- helpers -------------------------------------------------------------
const sum = a => a.reduce((s, v) => s + (v || 0), 0);
const groupBy = (rows, k) => rows.reduce((m, r) => { const g = r[k]; if (g == null) return m; (m[g] = m[g] || []).push(r); return m; }, {});
const isOpp = r => r.lead_status === CONV;
const eur = v => v >= 1e6 ? "€ " + (v/1e6).toFixed(2) + "M" : "€ " + Math.round(v/1e3) + "K";
const pct = (v, d=2) => (100*v).toFixed(d) + "%";
const FONT = { family:'"Segoe UI",-apple-system,Roboto,Helvetica,Arial,sans-serif', size:12, color:"#605e5c" };
const CFG = { displayModeBar:false, responsive:true };
function base(extra) {
  return Object.assign({ margin:{l:60,r:20,t:14,b:46}, font:FONT, paper_bgcolor:"#fff", plot_bgcolor:"#fff", showlegend:false,
    xaxis:{ automargin:true, showgrid:false, linecolor:"#fff", tickfont:{size:12} },
    yaxis:{ automargin:true, gridcolor:"#e1dfdd", griddash:"dot", zeroline:false, tickfont:{size:12} },
    bargap:0.28 }, extra || {});
}
const plot = (id, data, layout) => Plotly.react(id, data, base(layout), CFG);
const wrap = s => s.replace(/ (?=\S+$)/, "<br>");

function gauge(id, value, target, fmt) {
  const max = target * 1.125;
  Plotly.react(id, [{ type:"indicator", mode:"gauge+number", value,
    number:{ font:{size:30, color:"#605e5c"}, valueformat: fmt === "eur" ? ".3s" : ",d", prefix: fmt === "eur" ? "€ " : "" },
    gauge:{ shape:"angular", axis:{ range:[0, max], tickvals:[0, max], ticktext: fmt === "eur" ? ["€ 0", "€ " + Math.round(max / 1e6) + "M"] : ["0", Math.round(max)], tickfont:{size:12}, ticks:"" },
      bar:{ color:C.blue, thickness:1 }, bgcolor:"#f3f2f1", borderwidth:0,
      threshold:{ line:{color:C.navy, width:3}, thickness:1, value: target } } }],
    { margin:{l:44,r:44,t:20,b:6}, font:FONT, paper_bgcolor:"#fff",
      annotations:[{ text: "target " + (fmt === "eur" ? eur(target).replace(".00M", "M") : String(target)), x:0.98, y:1.08, xref:"paper", yref:"paper", showarrow:false, font:{size:12, color:"#605e5c"} }] }, CFG);
}

// ---- render ----------------------------------------------------------------
function render() {
  const rows = filtered(), opps = rows.filter(isOpp);
  const pipe = sum(opps.map(r => r.opportunity_value));
  gauge("g_opps", opps.length, TARGET_OPPS, "n");
  gauge("g_pipe", pipe, TARGET_PIPE, "eur");
  document.getElementById("k_conv").textContent = rows.length ? pct(opps.length / rows.length) : "–";
  const k4 = { campaign:["Avg. Opportunity Value", opps.length ? eur(pipe / opps.length) : "–"],
    opps:["Top Opportunity", opps.length ? eur(Math.max(...opps.map(r => r.opportunity_value))) : "–"],
    sdr:["Top Opportunity", opps.length ? eur(Math.max(...opps.map(r => r.opportunity_value))) : "–"],
    analysis:["Stale Leads (In Progress 90+ days)", String(rows.filter(r => r.lead_status === "In Progress" && (SNAPSHOT - new Date(r.date_distributed)) / 864e5 > 90).length)] }[page];
  document.getElementById("k4l").textContent = k4[0]; document.getElementById("k4v").textContent = k4[1];
  document.getElementById("k4").classList.toggle("small", page === "analysis");
  ({ campaign:renderCampaign, opps:renderOpps, sdr:renderSdr, analysis:renderAnalysis })[page](rows, opps);
}

function renderCampaign(rows, opps) {
  const byC = groupBy(rows, "campaign_name"), names = Object.keys(byC);
  const oppsBy = names.map(n => byC[n].filter(isOpp).length);
  plot("c_donut", [{ type:"pie", hole:0.55, labels:names, values:oppsBy, sort:false, direction:"clockwise",
    marker:{ colors:[C.blue, C.navy, C.orange] }, textinfo:"value+percent", textposition:"outside", textfont:{size:12} }],
    { showlegend:true, legend:{ x:1, y:0.5, font:{size:12}, title:{text:"campaign name"} }, margin:{l:20,r:20,t:34,b:34} });
  const pv = names.map(n => sum(byC[n].filter(isOpp).map(r => r.opportunity_value)));
  const order = names.map((n, i) => [n, pv[i]]).sort((a, b) => b[1] - a[1]);
  plot("c_pipe", [{ type:"bar", x:order.map(o => wrap(o[0])), y:order.map(o => o[1]), marker:{color:C.blue},
    text:order.map(o => eur(o[1])), textposition:"outside", cliponaxis:false }], { yaxis:{ tickformat:"~s", tickprefix:"€ ", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Sum of opportunity_value", font:{size:11}} } });
  const cr = names.map(n => [n, byC[n].filter(isOpp).length / byC[n].length]).sort((a, b) => b[1] - a[1]);
  plot("c_conv", [{ type:"bar", x:cr.map(o => wrap(o[0])), y:cr.map(o => o[1]), marker:{color:C.blue},
    text:cr.map(o => pct(o[1])), textposition:"outside", cliponaxis:false }], { yaxis:{ tickformat:".0%", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"SDR Conversion Rate", font:{size:11}} } });
  const st = ["In Progress", "Rejected", CONV].map(s => [s, rows.filter(r => r.lead_status === s).length]);
  plot("c_funnel", [{ type:"funnel", y:st.map(s => s[0]), x:st.map(s => s[1]), marker:{color:C.blue}, textinfo:"value", connector:{fillcolor:"#fff"} }],
    { margin:{l:150,r:20,t:14,b:20} });
}

function renderOpps(rows, opps) {
  const byP = groupBy(opps, "opportunity_product");
  const cnt = Object.entries(byP).map(([k, v]) => [k, v.length]).sort((a, b) => a[1] - b[1]);
  plot("o_count", [{ type:"bar", orientation:"h", y:cnt.map(c => c[0]), x:cnt.map(c => c[1]), marker:{color:C.blue}, text:cnt.map(c => c[1]), textposition:"auto" }],
    { xaxis:{ title:{text:"Converted To Opportunity", font:{size:11}}, gridcolor:"#e1dfdd", griddash:"dot" }, yaxis:{automargin:true, gridcolor:"#fff"} });
  const val = Object.entries(byP).map(([k, v]) => [k, sum(v.map(r => r.opportunity_value))]).sort((a, b) => b[1] - a[1]);
  plot("o_value", [{ type:"bar", x:val.map(v => wrap(v[0])), y:val.map(v => v[1]), marker:{color:C.blue}, text:val.map(v => eur(v[1])), textposition:"outside", cliponaxis:false }],
    { yaxis:{ tickformat:"~s", tickprefix:"€ ", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Sum of opportunity_value", font:{size:11}} } });
  const dated = opps.filter(r => r.date_status_changed).sort((a, b) => a.date_status_changed < b.date_status_changed ? -1 : 1);
  plot("o_cum", [{ type:"scatter", mode:"lines", x:dated.map(r => r.date_status_changed), y:dated.map((_, i) => i + 1), fill:"tozeroy",
    line:{color:C.blue, width:2}, fillcolor:"rgba(17,141,255,0.25)" }], { yaxis:{ title:{text:"Opps Cumulative", font:{size:11}}, gridcolor:"#e1dfdd", griddash:"dot" } });
  const top = [...opps].sort((a, b) => b.opportunity_value - a.opportunity_value).slice(0, 25);
  document.getElementById("o_table").innerHTML = "<table><tr><th>company_name</th><th>opportunity_product</th><th>sdr_name</th><th class='num'>opportunity_value</th></tr>" +
    top.map(r => `<tr><td>${r.company_name}</td><td>${r.opportunity_product}</td><td>${r.sdr_name}</td><td class="num">€ ${r.opportunity_value.toLocaleString("en")}</td></tr>`).join("") + "</table>";
}

function renderSdr(rows, opps) {
  const sdrs = [...new Set(rows.map(r => r.sdr_name))];
  const byS = groupBy(rows, "sdr_name");
  const products = [...new Set(opps.map(r => r.opportunity_product))].sort();
  const totals = sdrs.map(s => [s, byS[s].filter(isOpp).length]).sort((a, b) => a[1] - b[1]).map(t => t[0]);
  const pcol = [C.blue, C.navy, C.orange, C.purple];
  plot("s_opps", products.map((p, i) => ({ type:"bar", orientation:"h", name:p, y:totals,
    x:totals.map(s => byS[s].filter(r => isOpp(r) && r.opportunity_product === p).length), marker:{color:pcol[i % 4]} })),
    { barmode:"stack", showlegend:true, legend:{orientation:"h", y:1.24, x:0, font:{size:11}}, xaxis:{ title:{text:"Converted To Opportunity", font:{size:11}}, gridcolor:"#e1dfdd", griddash:"dot" }, yaxis:{gridcolor:"#fff", automargin:true}, margin:{l:100,r:20,t:52,b:46} });
  const val = sdrs.map(s => [s, sum(byS[s].filter(isOpp).map(r => r.opportunity_value))]).sort((a, b) => b[1] - a[1]);
  plot("s_value", [{ type:"bar", x:val.map(v => v[0].replace(" ", "<br>")), y:val.map(v => v[1]), marker:{color:C.blue}, text:val.map(v => eur(v[1])), textposition:"outside", cliponaxis:false }],
    { yaxis:{ tickformat:"~s", tickprefix:"€ ", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Sum of opportunity_value", font:{size:11}} } });
  const cr = sdrs.map(s => [s, byS[s].filter(isOpp).length / byS[s].length]).sort((a, b) => b[1] - a[1]);
  plot("s_conv", [{ type:"bar", x:cr.map(v => v[0].replace(" ", "<br>")), y:cr.map(v => v[1]), marker:{color:C.blue}, text:cr.map(v => pct(v[1])), textposition:"outside", cliponaxis:false }],
    { yaxis:{ tickformat:".0%", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"SDR Conversion Rate", font:{size:11}} } });
  const order = sdrs.map(s => [s, byS[s].length]).sort((a, b) => b[1] - a[1]).map(v => v[0]);
  const stc = { [CONV]:C.blue, "In Progress":C.navy, "Rejected":C.orange };
  plot("s_status", [CONV, "In Progress", "Rejected"].map(s => ({ type:"bar", name:s, x:order.map(o => o.replace(" ", "<br>")),
    y:order.map(o => byS[o].filter(r => r.lead_status === s).length), marker:{color:stc[s]}, text:order.map(o => byS[o].filter(r => r.lead_status === s).length),
    textposition:"inside", insidetextangle:0, insidetextfont:{color:"#fff", size:11} })),
    { barmode:"stack", showlegend:true, legend:{orientation:"h", y:1.12, x:0, font:{size:11}}, yaxis:{ title:{text:"Count of date_distributed", font:{size:11}}, gridcolor:"#e1dfdd", griddash:"dot" }, uniformtext:{minsize:11, mode:"hide"}, margin:{l:60,r:20,t:30,b:46} });
}

function renderAnalysis(rows, opps) {
  // 1. Speed to lead
  const buckets = [["Same /<br>next day", d => d <= 1], ["2-3<br>days", d => d >= 2 && d <= 3], ["4-7<br>days", d => d >= 4 && d <= 7], ["8+<br>days", d => d >= 8]];
  const sp = buckets.map(([n, f]) => { const g = rows.filter(r => f(r.days_to_accept)); return [n, g.length ? g.filter(isOpp).length / g.length : 0, g.length]; });
  plot("a_speed", [{ type:"bar", x:sp.map(s => s[0]), y:sp.map(s => s[1]), marker:{color:sp.map((s, i) => i < 2 ? C.blue : C.orange)},
    text:sp.map(s => pct(s[1], 0)), textposition:"outside", cliponaxis:false, customdata:sp.map(s => s[2]),
    hovertemplate:"%{x}<br>%{y:.1%} conversion<br>%{customdata} leads<extra></extra>" }],
    { yaxis:{ tickformat:".0%", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Conversion rate", font:{size:11}} }, xaxis:{ title:{text:"Days from distribution to acceptance", font:{size:11}}, showgrid:false } });

  // 2. Mix-adjusted SDR benchmark: expected = team conversion of each campaign, weighted by the SDR's lead mix
  const byC = groupBy(rows, "campaign_name"), rate = {};
  Object.keys(byC).forEach(c => rate[c] = byC[c].filter(isOpp).length / byC[c].length);
  const byS = groupBy(rows, "sdr_name");
  const mix = Object.keys(byS).map(s => { const g = byS[s]; return [s, g.filter(isOpp).length / g.length, sum(g.map(r => rate[r.campaign_name])) / g.length]; })
    .sort((a, b) => (a[1] - a[2]) - (b[1] - b[2]));
  plot("a_mix", [
    { type:"scatter", mode:"markers", name:"Expected for campaign mix", y:mix.map(m => m[0]), x:mix.map(m => m[2]), marker:{color:C.ink2, size:18, symbol:"line-ns-open", line:{width:3, color:C.ink2}} },
    { type:"scatter", mode:"markers+text", name:"Actual", y:mix.map(m => m[0]), x:mix.map(m => m[1]), marker:{color:mix.map(m => m[1] >= m[2] ? C.blue : C.orange), size:13},
      text:mix.map(m => ((m[1] - m[2]) * 100 >= 0 ? "+" : "") + ((m[1] - m[2]) * 100).toFixed(1) + " pts"), textposition:"middle right", textfont:{size:11} }],
    { showlegend:true, legend:{orientation:"h", y:1.2, x:0, font:{size:11}}, xaxis:{ tickformat:".0%", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Conversion rate", font:{size:11}},
        range:[Math.min(...mix.map(m => Math.min(m[1], m[2]))) - 0.02, Math.max(...mix.map(m => Math.max(m[1], m[2]))) + 0.045] },
      yaxis:{ gridcolor:"#fff", automargin:true }, margin:{l:100,r:20,t:44,b:46} });

  // 3. Campaign value: conversion vs pipeline per lead, bubble = leads
  const cv = Object.keys(byC).map(c => { const g = byC[c]; return [c, g.filter(isOpp).length / g.length, sum(g.filter(isOpp).map(r => r.opportunity_value)) / g.length, g.length]; });
  plot("a_value", [{ type:"scatter", mode:"markers+text", x:cv.map(c => c[1]), y:cv.map(c => c[2]), text:cv.map(c => wrap(c[0])), textposition:"top center",
    marker:{ size:cv.map(c => 14 + 30 * Math.sqrt(c[3] / Math.max(...cv.map(x => x[3])))), color:[C.blue, C.navy, C.orange], opacity:0.85 },
    customdata:cv.map(c => c[3]), hovertemplate:"%{text}<br>%{x:.1%} conversion<br>€%{y:,.0f} pipeline per lead<br>%{customdata} leads<extra></extra>", cliponaxis:false }],
    { xaxis:{ tickformat:".0%", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Conversion rate", font:{size:11}}, range:[0.08, 0.27] },
      yaxis:{ tickprefix:"€ ", tickformat:",.0f", gridcolor:"#e1dfdd", griddash:"dot", title:{text:"Pipeline per lead", font:{size:11}}, range:[0, Math.max(...cv.map(c => c[2])) * 1.4] }, margin:{l:70,r:20,t:20,b:46} });

  // 4. Rejection reasons by campaign (share)
  const rej = rows.filter(r => r.lead_status === "Rejected"), rbyC = groupBy(rej, "campaign_name");
  const reasons = ["Wrong contact / bad data", "No budget", "Bad timing", "Not a fit", "Already using a competitor"];
  const rcol = [C.orange, "#9cc9f5", "#5fa8f0", C.blue, C.navy];
  const cs = Object.keys(rbyC);
  plot("a_reject", reasons.map((re, i) => ({ type:"bar", orientation:"h", name:re, y:cs.map(c => wrap(c)),
    x:cs.map(c => rbyC[c].filter(r => r.rejection_reason === re).length / rbyC[c].length), marker:{color:rcol[i]},
    text:cs.map(c => { const v = rbyC[c].filter(r => r.rejection_reason === re).length / rbyC[c].length; return i === 0 && v >= 0.15 ? pct(v, 0) : ""; }), textposition:"inside", insidetextangle:0, insidetextfont:{color:"#fff"},
    hovertemplate:re + ": %{x:.0%}<extra></extra>" })),
    { barmode:"stack", showlegend:true, legend:{orientation:"h", y:-0.18, x:0, font:{size:10}}, xaxis:{ tickformat:".0%", showgrid:false, range:[0,1] }, yaxis:{gridcolor:"#fff", automargin:true}, margin:{l:110,r:14,t:10,b:70} });

  // 5. Ageing of the open pile
  const open = rows.filter(r => r.lead_status === "In Progress").map(r => (SNAPSHOT - new Date(r.date_distributed)) / 864e5);
  const ab = [["0-30", 0, 30], ["31-60", 31, 60], ["61-90", 61, 90], ["91-180", 91, 180], ["180+", 181, 1e9]];
  const ac = ab.map(([n, lo, hi]) => [n, open.filter(a => a >= lo && a <= hi).length]);
  plot("a_age", [{ type:"bar", x:ac.map(a => a[0]), y:ac.map(a => a[1]), marker:{color:ac.map((a, i) => i >= 3 ? C.orange : C.blue)}, text:ac.map(a => a[1]), textposition:"outside", cliponaxis:false }],
    { xaxis:{ title:{text:"Days since distributed (as of 15 Jan 2026)", font:{size:11}}, showgrid:false }, yaxis:{ title:{text:"Leads In Progress", font:{size:11}}, gridcolor:"#e1dfdd", griddash:"dot" } });

  // 6. Pacing: cumulative pipeline by month vs straight-line target
  const months = ["2025-01","2025-02","2025-03","2025-04","2025-05","2025-06","2025-07","2025-08","2025-09","2025-10","2025-11","2025-12"];
  let run = 0; const cum = months.map(m => (run += sum(opps.filter(r => r.date_distributed.slice(0, 7) === m).map(r => r.opportunity_value))));
  plot("a_pace", [
    { type:"scatter", mode:"lines", name:"Target (straight line)", x:months, y:months.map((_, i) => TARGET_PIPE * (i + 1) / 12), line:{color:C.navy, dash:"dash", width:2} },
    { type:"scatter", mode:"lines+markers", name:"Pipeline created", x:months, y:cum, line:{color:C.blue, width:3}, marker:{size:5}, fill:"tozeroy", fillcolor:"rgba(17,141,255,0.12)" }],
    { showlegend:true, legend:{orientation:"h", y:1.14, x:0, font:{size:11}}, xaxis:{ tickformat:"%b", showgrid:false, dtick:"M1" },
      yaxis:{ tickformat:"~s", tickprefix:"€ ", gridcolor:"#e1dfdd", griddash:"dot" }, margin:{l:60,r:20,t:30,b:40} });
}

render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    print(build(local="--local" in sys.argv))
