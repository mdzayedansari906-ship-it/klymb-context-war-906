"""The demo page: paste a packet, see the decision and why."""

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Context War - evidence engine</title>
<style>
  :root{
    --bg:#0a0c10; --panel:#11151c; --panel2:#151a23; --line:#222a36;
    --ink:#e8edf5; --muted:#8b97a8; --dim:#5d6878;
    --ok:#3ddc97; --bad:#ff6f6f; --warn:#f5c451; --accent:#7aa2ff;
    --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Inter,sans-serif;
    -webkit-font-smoothing:antialiased}
  a{color:var(--accent);text-decoration:none}
  .wrap{max-width:1240px;margin:0 auto;padding:22px 20px 60px}
  header{display:flex;align-items:center;justify-content:space-between;gap:16px;
    padding-bottom:18px;border-bottom:1px solid var(--line);flex-wrap:wrap}
  .brand{display:flex;align-items:center;gap:11px}
  .mark{width:30px;height:30px;border-radius:9px;background:linear-gradient(140deg,#7aa2ff,#3ddc97);
    display:grid;place-items:center;color:#07090c;font-weight:800;font-size:14px}
  .brand h1{font-size:16px;margin:0;letter-spacing:.14em;text-transform:uppercase}
  .brand p{margin:1px 0 0;color:var(--muted);font-size:12.5px}
  .pills{display:flex;gap:8px;flex-wrap:wrap}
  .pill{font-size:11.5px;color:var(--muted);border:1px solid var(--line);
    background:var(--panel);padding:5px 10px;border-radius:999px}
  .pill b{color:var(--ink);font-weight:600}
  .hero{margin:26px 0 22px}
  .hero h2{font-size:26px;margin:0 0 8px;letter-spacing:-.01em}
  .hero p{margin:0;color:var(--muted);max-width:70ch}
  .grid{display:grid;grid-template-columns:minmax(0,1.02fr) minmax(0,1fr);gap:18px;align-items:start}
  @media (max-width:940px){.grid{grid-template-columns:1fr}}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden}
  .card > h3{margin:0;padding:13px 16px;font-size:12px;letter-spacing:.12em;
    text-transform:uppercase;color:var(--muted);border-bottom:1px solid var(--line);
    display:flex;justify-content:space-between;align-items:center;gap:10px;font-weight:600}
  .body{padding:16px}
  select,textarea,button{font:inherit;color:var(--ink)}
  select{width:100%;background:var(--panel2);border:1px solid var(--line);
    border-radius:9px;padding:9px 11px;margin-bottom:11px}
  textarea{width:100%;min-height:360px;background:#0c1016;border:1px solid var(--line);
    border-radius:10px;padding:12px;font-family:var(--mono);font-size:12.5px;
    line-height:1.5;resize:vertical;color:#cfd8e6}
  .row{display:flex;gap:9px;margin-top:11px;flex-wrap:wrap;align-items:center}
  button{cursor:pointer;border-radius:9px;border:1px solid var(--line);
    background:var(--panel2);padding:9px 15px;font-weight:600;font-size:13.5px}
  button:hover{border-color:#31405a}
  button.primary{background:linear-gradient(140deg,#7aa2ff,#5b8bff);border-color:transparent;color:#06090f}
  button.ghost{background:transparent;color:var(--muted);font-weight:500}
  .hint{color:var(--dim);font-size:12px;margin-left:auto}
  .verdict{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
  .badge{font-family:var(--mono);font-size:13px;font-weight:700;letter-spacing:.04em;
    padding:7px 13px;border-radius:999px;border:1px solid}
  .badge.eligible{color:var(--ok);border-color:rgba(61,220,151,.4);background:rgba(61,220,151,.1)}
  .badge.ineligible{color:var(--bad);border-color:rgba(255,111,111,.4);background:rgba(255,111,111,.1)}
  .badge.insufficient_info{color:var(--warn);border-color:rgba(245,196,81,.4);background:rgba(245,196,81,.1)}
  .why{color:var(--muted);font-size:13.5px;margin:12px 0 0}
  .sub{margin:20px 0 8px;font-size:11.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--dim)}
  .ev{display:flex;gap:11px;padding:10px 0;border-top:1px solid var(--line)}
  .ev:first-of-type{border-top:0}
  .id{font-family:var(--mono);font-size:12px;font-weight:700;color:var(--accent);
    background:rgba(122,162,255,.1);border:1px solid rgba(122,162,255,.25);
    border-radius:6px;padding:1px 7px;height:fit-content;white-space:nowrap}
  .ev p{margin:0;font-size:13px;color:#c3ccda}
  .ev .kind{display:block;color:var(--dim);font-size:11.5px;margin-top:2px}
  .muted-item{display:flex;gap:10px;padding:7px 0;font-size:12.5px;color:var(--dim)}
  .muted-item .id{color:var(--dim);background:transparent;border-color:var(--line)}
  table{width:100%;border-collapse:collapse;font-size:12.5px}
  th{text-align:left;color:var(--dim);font-weight:600;font-size:11px;
    letter-spacing:.08em;text-transform:uppercase;padding:6px 8px;border-bottom:1px solid var(--line)}
  td{padding:7px 8px;border-bottom:1px solid #1a212b;vertical-align:top}
  td.mono{font-family:var(--mono);color:#c3ccda}
  .tick{color:var(--ok);font-weight:700}
  .cross{color:var(--bad);font-weight:700}
  footer{margin-top:26px;color:var(--dim);font-size:12px;line-height:1.7}
  code{font-family:var(--mono);font-size:12px;background:#0c1016;border:1px solid var(--line);
    border-radius:5px;padding:1px 5px}
  .err{color:var(--bad);font-size:12.5px;margin-top:10px;display:none}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <div class="mark">CW</div>
      <div>
        <h1>Context War</h1>
        <p>Which records actually prove the answer? &middot; Klymb Vibe Code, Problem 1</p>
      </div>
    </div>
    <div class="pills">
      <span class="pill"><b>deterministic</b> rules, no model in the decision</span>
      <span class="pill">POST <b>/api/context-war</b></span>
      <span class="pill">max <b>5</b> citations</span>
    </div>
  </header>

  <div class="hero">
    <h2>Paste a case packet. Get a decision and the smallest set of records that proves it.</h2>
    <p>A final policy replaces its draft. A correction replaces the earlier record. A persuasive
       message proves nothing. When a required record is missing, or two records of equal
       authority disagree, the answer is <code>insufficient_info</code> and the engine cites
       exactly what is in the way.</p>
  </div>

  <div class="grid">
    <section class="card">
      <h3>Case packet <span class="hint" id="count"></span></h3>
      <div class="body">
        <select id="sample"></select>
        <textarea id="input" spellcheck="false"></textarea>
        <div class="row">
          <button class="primary" id="run">Decide</button>
          <button class="ghost" id="tidy">Tidy JSON</button>
          <span class="hint">POST /api/analyze</span>
        </div>
        <div class="err" id="err"></div>
      </div>
    </section>

    <section class="card">
      <h3>Verdict <span class="hint" id="elapsed"></span></h3>
      <div class="body">
        <div class="verdict">
          <span class="badge insufficient_info" id="badge">waiting</span>
          <span class="hint" id="caseid"></span>
        </div>
        <p class="why" id="explain">Loading the demo case...</p>
        <div class="sub">Cited evidence</div>
        <div id="cited"></div>
        <div class="sub">Deliberately not cited</div>
        <div id="notcited"></div>
        <div class="sub">Why: requirements vs records</div>
        <div id="trace"></div>
      </div>
    </section>
  </div>

  <footer>
    Scoring this is built for: decision 40 points, evidence 60 points as
    <code>120 &times; matching / (submitted + expected)</code>, so padding the citation list
    loses marks. Invalid output (unknown id, duplicate, more than five, missing key, 500) scores
    zero, which is why every route answers with a valid body.
  </footer>
</div>

<script>
const $ = (id) => document.getElementById(id);
let SAMPLES = [];

function setBadge(decision){
  const b = $("badge");
  b.textContent = decision;
  b.className = "badge " + decision;
}

function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

function renderCited(list){
  if(!list || !list.length){ $("cited").innerHTML = '<div class="muted-item">none</div>'; return; }
  $("cited").innerHTML = list.map((item, i) => `
    <div class="ev">
      <span class="id">${esc(item.id)}</span>
      <p>${esc(item.reason)}<span class="kind">evidence ${i + 1}</span></p>
    </div>`).join("");
}

function renderNotCited(list){
  if(!list || !list.length){ $("notcited").innerHTML = '<div class="muted-item">nothing left over</div>'; return; }
  $("notcited").innerHTML = list.map(item => `
    <div class="muted-item">
      <span class="id">${esc(item.id)}</span>
      <span>${esc(item.reason)}</span>
    </div>`).join("");
}

function renderTrace(trace){
  if(!trace){ $("trace").innerHTML = ""; return; }
  let html = "";
  const policy = trace.governing_policy;
  if(policy){
    html += `<p class="why" style="margin-top:0">Governing document:
      <span class="id">${esc(policy.id)}</span> ${esc(policy.kind)}</p>`;
  }
  const reqs = trace.requirements || [];
  if(reqs.length){
    html += `<table><thead><tr><th>Requirement</th><th>On file</th><th>Record</th><th></th></tr></thead><tbody>`;
    html += reqs.map(r => `<tr>
        <td>${esc(r.requirement)}</td>
        <td class="mono">${esc(r.actual)}</td>
        <td class="mono">${esc(r.source)}</td>
        <td class="${r.pass ? "tick" : "cross"}">${r.pass ? "pass" : "fail"}</td>
      </tr>`).join("");
    html += `</tbody></table>`;
  }
  const missing = trace.missing || [];
  if(missing.length){
    html += `<p class="why">Missing from the packet:
      ${missing.map(m => esc(m.requirement)).join("; ")}</p>`;
  }
  const conflicts = trace.conflicts || [];
  if(conflicts.length){
    html += `<p class="why">Conflicts of equal authority:
      ${conflicts.map(c => esc(c.requirement) + " (" + c.records.map(esc).join(" vs ") + ")").join("; ")}</p>`;
  }
  const sup = trace.superseded || {};
  const keys = Object.keys(sup);
  if(keys.length){
    html += `<p class="why">Resolved away:
      ${keys.map(k => `<span class="id">${esc(k)}</span> ${esc(sup[k])}`).join("<br>")}</p>`;
  }
  $("trace").innerHTML = html;
}

async function decide(){
  const started = performance.now();
  $("err").style.display = "none";
  let payload;
  try { payload = JSON.parse($("input").value); }
  catch (e) { $("err").textContent = "That is not valid JSON: " + e.message; $("err").style.display = "block"; return; }
  try {
    const res = await fetch("/api/analyze", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    setBadge(data.decision || "insufficient_info");
    $("caseid").textContent = data.case_id ? "case " + data.case_id : "";
    $("explain").textContent = data.explanation || "";
    renderCited(data.cited);
    renderNotCited(data.not_cited);
    renderTrace(data.trace);
    $("elapsed").textContent = Math.round(performance.now() - started) + " ms";
  } catch (e) {
    $("err").textContent = "Request failed: " + e.message;
    $("err").style.display = "block";
  }
}

function loadSample(key){
  const found = SAMPLES.find(s => s.key === key) || SAMPLES[0];
  if(!found) return;
  $("input").value = JSON.stringify(found.case, null, 2);
  updateCount();
  decide();
}

function updateCount(){
  try {
    const p = JSON.parse($("input").value);
    const docs = p.documents || p.docs || p.records || [];
    $("count").textContent = (Array.isArray(docs) ? docs.length : 0) + " records";
  } catch (e) { $("count").textContent = ""; }
}

async function boot(){
  try {
    const res = await fetch("/api/samples");
    const data = await res.json();
    SAMPLES = data.samples || [];
  } catch (e) { SAMPLES = []; }
  const sel = $("sample");
  sel.innerHTML = SAMPLES.map(s => `<option value="${esc(s.key)}">${esc(s.label)}</option>`).join("");
  sel.onchange = () => loadSample(sel.value);
  $("run").onclick = decide;
  $("tidy").onclick = () => { try { $("input").value = JSON.stringify(JSON.parse($("input").value), null, 2); } catch (e) {} };
  $("input").addEventListener("input", updateCount);
  const wanted = new URLSearchParams(location.search).get("case");
  const start = SAMPLES.find(s => s.key === wanted) || SAMPLES[0];
  if (start) { sel.value = start.key; }
  loadSample(start ? start.key : null);
}

boot();
</script>
</body>
</html>
"""


def page():
    return HTML
