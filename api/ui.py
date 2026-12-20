"""The demo page: pick a case, get a plain answer, see the records behind it."""

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Context War - does this student qualify?</title>
<meta name="description" content="Check whether a student qualifies for a placement drive, and see the exact records that prove it.">
<style>
  :root{
    --bg:#f3eee5; --card:#fffdf9; --ink:#1a1510; --body:#3d372f; --muted:#6f6558;
    --line:#e3d9c7; --line-soft:#efe8da;
    --brand:#a45b2b; --brand-soft:#f7e9db;
    --ink-strong:#1c1712;
    --ok:#2e6a4e; --ok-soft:#eaf2ec; --ok-line:#cbe3d4;
    --bad:#9c3b2c; --bad-soft:#f9ece8; --bad-line:#eed0c7;
    --warn:#8a6512; --warn-soft:#f8f0dc; --warn-line:#e9d8ac;
    --radius:20px;
  }
  *{box-sizing:border-box}
  html{-webkit-text-size-adjust:100%}
  body{
    margin:0;color:var(--body);
    background-color:#f3eee5;
    background-image:radial-gradient(120% 50% at 50% -10%,#fbf7ef 0%,rgba(251,247,239,0) 70%);
    background-repeat:no-repeat;
    font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Inter,"Helvetica Neue",Arial,sans-serif;
    -webkit-font-smoothing:antialiased;
  }
  .page{max-width:860px;margin:0 auto;padding:18px 18px 64px}

  /* top bar */
  .bar{display:flex;align-items:center;justify-content:space-between;gap:12px;
    padding:6px 2px 18px;margin-bottom:22px;border-bottom:1px solid var(--line)}
  .brand{display:flex;align-items:center;gap:10px;font-weight:650;color:var(--ink);font-size:15px}
  .logo{width:30px;height:30px;border-radius:10px;background:var(--brand);color:#fff8f0;
    display:grid;place-items:center;font-size:12px;font-weight:750;letter-spacing:.02em}
  .bar .tag{font-size:13px;color:var(--muted)}

  /* intro */
  .intro{padding:6px 2px 26px}
  .intro h1{margin:0 0 10px;color:var(--ink);font-size:40px;line-height:1.12;
    letter-spacing:-.022em;font-weight:700;max-width:15ch}
  .intro p{margin:0;font-size:17px;max-width:52ch;color:var(--muted)}

  /* cards */
  .card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
    box-shadow:0 1px 2px rgba(26,21,16,.05),0 8px 24px -18px rgba(26,21,16,.25);margin-bottom:16px}
  .pad{padding:22px}
  .step-head{display:flex;gap:12px;align-items:flex-start;margin-bottom:16px}
  .step-num{flex:0 0 auto;width:26px;height:26px;border-radius:999px;background:var(--brand-soft);
    color:var(--brand);font-size:13px;font-weight:700;display:grid;place-items:center;margin-top:2px}
  .step-head h2{margin:0;font-size:18px;color:var(--ink);font-weight:650;letter-spacing:-.01em}
  .step-head p{margin:3px 0 0;font-size:14px;color:var(--muted)}

  /* case picker */
  .cases{display:grid;grid-template-columns:1fr 1fr;gap:10px}
  .case{display:block;width:100%;text-align:left;cursor:pointer;font:inherit;
    background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 15px;
    transition:border-color .12s ease,background .12s ease,box-shadow .12s ease}
  .case:hover{border-color:#d9cdb8;background:#fffcf7}
  .case:focus-visible{outline:3px solid rgba(164,91,43,.32);outline-offset:2px}
  .case[aria-pressed="true"]{border-color:var(--brand);background:var(--brand-soft);
    box-shadow:inset 0 0 0 1px var(--brand)}
  .case .who{display:flex;align-items:center;gap:8px;color:var(--ink);font-weight:600;font-size:15px}
  .case .dot{width:8px;height:8px;border-radius:999px;background:#d5c9b4;flex:0 0 auto}
  .case[aria-pressed="true"] .dot{background:var(--brand)}
  .case .what{display:block;margin-top:4px;font-size:13.5px;color:var(--muted);line-height:1.45}

  /* primary action */
  .action{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-top:18px}
  .btn{font:inherit;font-weight:600;border-radius:12px;cursor:pointer;border:1px solid transparent;
    transition:transform .06s ease,background .12s ease,border-color .12s ease}
  .btn:active{transform:translateY(1px)}
  .btn:focus-visible{outline:3px solid rgba(164,91,43,.32);outline-offset:2px}
  .btn-primary{background:var(--brand);color:#fff8f0;padding:14px 22px;font-size:16px;
    box-shadow:0 1px 2px rgba(120,63,26,.25)}
  .btn-primary:hover{background:#8f4d23}
  .btn-primary[disabled]{opacity:.6;cursor:default}
  .btn-quiet{background:#fff;color:var(--body);border-color:var(--line);padding:13px 18px;font-size:15px}
  .btn-quiet:hover{border-color:#d9cdb8;background:#fffcf7}
  .action .note{font-size:13.5px;color:var(--muted)}

  /* result */
  .result{margin:26px 0 16px}
  .step-label{display:flex;align-items:center;gap:10px;margin:0 0 10px;font-size:14px;
    font-weight:650;color:var(--ink);letter-spacing:-.01em}
  .step-label .step-num{margin-top:0}
  .result-card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
    box-shadow:0 1px 2px rgba(26,21,16,.05),0 10px 30px -22px rgba(26,21,16,.3);
    overflow:hidden;animation:rise .22s ease both}
  @keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
  @media (prefers-reduced-motion: reduce){.result-card{animation:none}}

  .verdict{padding:24px 24px 22px;border-bottom:1px solid var(--line-soft);display:flex;gap:16px;align-items:flex-start}
  .vicon{flex:0 0 auto;width:46px;height:46px;border-radius:999px;display:grid;place-items:center}
  .vicon svg{width:24px;height:24px}
  .v-eligible .vicon{background:var(--ok-soft);color:var(--ok)}
  .v-ineligible .vicon{background:var(--bad-soft);color:var(--bad)}
  .v-insufficient_info .vicon{background:var(--warn-soft);color:var(--warn)}
  .vtext{min-width:0}
  .pill{display:inline-block;font-size:12.5px;font-weight:700;letter-spacing:.04em;
    text-transform:uppercase;padding:4px 10px;border-radius:999px;border:1px solid}
  .v-eligible .pill{color:var(--ok);background:var(--ok-soft);border-color:var(--ok-line)}
  .v-ineligible .pill{color:var(--bad);background:var(--bad-soft);border-color:var(--bad-line)}
  .v-insufficient_info .pill{color:var(--warn);background:var(--warn-soft);border-color:var(--warn-line)}
  .vq{margin:10px 0 6px;font-size:24px;line-height:1.25;color:var(--ink);font-weight:650;letter-spacing:-.015em}
  .vsub{margin:0;font-size:16px;color:var(--body)}
  .vexp{margin:10px 0 0;font-size:14px;color:var(--muted)}

  .sect{padding:22px 24px;border-bottom:1px solid var(--line-soft)}
  .sect:last-child{border-bottom:0}
  .sect h3{margin:0 0 4px;font-size:15px;color:var(--ink);font-weight:650}
  .sect .sub{margin:0 0 14px;font-size:13.5px;color:var(--muted)}

  /* evidence */
  .src{display:flex;gap:14px;padding:16px 0;border-top:1px solid var(--line-soft)}
  .src:first-of-type{border-top:0;padding-top:4px}
  .src-num{flex:0 0 auto;width:28px;height:28px;border-radius:9px;background:var(--brand-soft);
    color:var(--brand);font-size:13.5px;font-weight:700;display:grid;place-items:center}
  .src-body{min-width:0}
  .src-text{margin:0;font-size:15.5px;color:var(--ink);line-height:1.5}
  .src-meta{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:8px}
  .chip{font-size:12px;font-weight:600;color:var(--body);background:#f7f2e8;
    border:1px solid var(--line);border-radius:999px;padding:2px 9px}
  .src-date{font-size:12.5px;color:var(--muted)}
  .src-why{margin:8px 0 0;font-size:13.5px;color:var(--muted)}

  /* notice (missing / conflict) */
  .notice{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--warn-line);
    background:var(--warn-soft);border-radius:14px;padding:14px 16px;margin:0 0 14px}
  .notice svg{width:20px;height:20px;flex:0 0 auto;color:var(--warn);margin-top:2px}
  .notice p{margin:0;font-size:14.5px;color:#5a4514}
  .notice b{color:#3a2c08}

  /* details */
  .fold{border-top:1px solid var(--line-soft)}
  .fold > summary{cursor:pointer;list-style:none;padding:16px 24px;font-size:14.5px;font-weight:600;
    color:var(--body);display:flex;align-items:center;gap:10px}
  .fold > summary::-webkit-details-marker{display:none}
  .fold > summary:hover{background:#fbf7f0}
  .fold > summary:focus-visible{outline:3px solid rgba(164,91,43,.32);outline-offset:-3px}
  .fold > summary .chev{margin-left:auto;transition:transform .15s ease;color:var(--muted)}
  .fold[open] > summary .chev{transform:rotate(180deg)}
  .fold .inner{padding:0 24px 20px}
  .left-row{display:flex;gap:12px;padding:12px 0;border-top:1px solid var(--line-soft);font-size:14px}
  .left-row:first-child{border-top:0}
  .left-row .tag{flex:0 0 auto;font-size:12px;font-weight:700;color:var(--muted);
    background:#f7f2e8;border:1px solid var(--line);border-radius:6px;padding:0 7px;height:fit-content}
  .left-row .txt{min-width:0;color:var(--body)}
  .left-row .why{display:block;color:var(--muted);font-size:13px;margin-top:2px}

  table{width:100%;border-collapse:collapse;font-size:14px}
  th{text-align:left;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;
    color:var(--muted);font-weight:650;padding:0 10px 8px 0;border-bottom:1px solid var(--line)}
  td{padding:11px 10px 11px 0;border-bottom:1px solid var(--line-soft);vertical-align:top;color:var(--body)}
  tr:last-child td{border-bottom:0}
  td.ok{color:var(--ok);font-weight:650;white-space:nowrap}
  td.no{color:var(--bad);font-weight:650;white-space:nowrap}
  .policy{font-size:14px;color:var(--muted);margin:0 0 14px}
  .policy b{color:var(--body)}

  /* own case */
  .own textarea{width:100%;min-height:190px;border:1px solid var(--line);border-radius:12px;
    padding:14px;font:13.5px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
    color:var(--body);background:#fcfaf5;resize:vertical}
  .own textarea:focus{outline:none;border-color:var(--brand);box-shadow:0 0 0 3px rgba(164,91,43,.14)}
  .own .row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:12px}
  .own .hint{font-size:13px;color:var(--muted);margin:0 0 10px}

  .err{border:1px solid var(--bad-line);background:var(--bad-soft);color:#7a2a20;
    border-radius:12px;padding:12px 14px;font-size:14px;margin-top:12px;display:none}
  .err.show{display:block}

  footer{padding:8px 4px 0;font-size:12.5px;color:var(--muted);display:flex;gap:8px;
    flex-wrap:wrap;align-items:center}
  footer .sep{opacity:.5}
  code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;
    background:#efe8d9;border-radius:5px;padding:1px 5px}

  @media (max-width:640px){
    .page{padding:14px 14px 48px}
    .bar .tag{display:none}
    .intro h1{font-size:30px}
    .intro p{font-size:16px}
    .cases{grid-template-columns:1fr}
    .pad{padding:18px}
    .verdict{padding:20px 18px}
    .vq{font-size:20px}
    .sect{padding:20px 18px}
    .fold > summary{padding:15px 18px}
    .fold .inner{padding:0 18px 18px}
    .btn-primary{width:100%}
    .action{gap:10px}
    .action .note{width:100%}
  }
</style>
</head>
<body>
<div class="page">

  <div class="bar">
    <div class="brand"><span class="logo">CW</span><span>Context War</span></div>
    <span class="tag">Placement office check</span>
  </div>

  <div class="intro">
    <h1>Does this student qualify?</h1>
    <p>Pick a case, tap check, and see the exact records that decide it.</p>
  </div>

  <section class="card pad">
    <div class="step-head">
      <span class="step-num">1</span>
      <div>
        <h2>Choose a case</h2>
        <p>Each one is a small packet a placement office would really get.</p>
      </div>
    </div>
    <div class="cases" id="cases"></div>

    <div class="action">
      <button class="btn btn-primary" id="run">Check eligibility</button>
      <span class="note" id="picknote">Ready-made cases, one tap each.</span>
    </div>
  </section>

  <div class="result" id="result" aria-live="polite"></div>

  <details class="card own">
    <summary class="fold-summary" style="list-style:none;cursor:pointer;padding:18px 22px;display:flex;align-items:center;gap:10px;font-weight:600;color:var(--ink);font-size:15px">
      <span style="width:26px;height:26px;border-radius:999px;background:var(--brand-soft);color:var(--brand);display:grid;place-items:center;font-size:15px;font-weight:700;line-height:1">+</span>
      Use your own case
      <span style="margin-left:auto;color:var(--muted);font-size:13px;font-weight:500">optional</span>
    </summary>
    <div class="inner" style="padding:0 22px 22px">
      <p class="hint">Paste a packet with a <code>question</code> and a list of <code>documents</code>, then check it.</p>
      <textarea id="input" spellcheck="false" aria-label="Case packet as JSON"></textarea>
      <div class="row">
        <button class="btn btn-quiet" id="checkown">Check this case</button>
        <button class="btn btn-quiet" id="fill" style="font-size:14px;padding:11px 15px">Load the selected case here</button>
      </div>
      <div class="err" id="err"></div>
    </div>
  </details>

  <footer>
    <span>Context War</span><span class="sep">&middot;</span>
    <span>Klymb Vibe Code 2026, Problem 1</span><span class="sep">&middot;</span>
    <span>API: <code>POST /api/context-war</code></span>
  </footer>
</div>

<script>
const $ = (id) => document.getElementById(id);
let SAMPLES = [];
let CURRENT = null;   // the packet currently shown in the picker
let CURRENT_KEY = null;

const ICON = {
  eligible: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
  ineligible: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg>',
  insufficient_info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.6 2.6 0 1 1 3.4 2.5c-.6.2-.9.8-.9 1.4v.3"/><path d="M12 17h.01"/></svg>',
  warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 8v5"/><path d="M12 17h.01"/><circle cx="12" cy="12" r="9"/></svg>',
  chev: '<svg class="chev" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>'
};

const VERDICT = {
  eligible: {label: "Eligible", line: (n) => n === 1 ? "Yes. One record proves it." : "Yes. " + n + " records prove it."},
  ineligible: {label: "Not eligible", line: (n) => n === 1 ? "No. One record settles it." : "No. " + n + " records settle it."},
  insufficient_info: {label: "Not enough information", line: () => "We can't answer yet."}
};

const LABEL = {
  demo: "Final policy beats an old draft",
  draft: "An old draft is out of date",
  correction: "A correction changes a record",
  missing: "One record is missing",
  conflict: "Two records disagree",
  message: "A message asks for a favour",
  flip: "One changed fact flips it",
  distractor: "The packet mixes two students"
};

const KIND = {
  final_policy: "Final policy",
  draft_policy: "Draft policy",
  official_record: "Official record",
  correction: "Correction",
  message: "Message"
};

function esc(s){
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function kindLabel(t){
  if (!t) return "Record";
  return KIND[String(t).toLowerCase()] || String(t).replace(/_/g, " ");
}

function shortDate(d){
  if (!d) return "";
  const parsed = new Date(String(d) + (String(d).length === 10 ? "T00:00:00" : ""));
  if (isNaN(parsed)) return String(d);
  return parsed.toLocaleDateString("en-GB", {day: "numeric", month: "short", year: "numeric"});
}

function docsOf(packet){
  if (!packet) return [];
  const raw = packet.documents || packet.docs || packet.records || [];
  return Array.isArray(raw) ? raw : [];
}

function docById(packet, id){
  return docsOf(packet).find(d => String(d.id) === String(id)) || null;
}

/* ---------- case picker ---------- */

function renderCases(){
  $("cases").innerHTML = SAMPLES.map(s => {
    const q = (s.case && s.case.question) || s.label;
    const who = q.replace(/^(does|is|can|has|will|should)\s+/i, "").replace(/\?$/, "");
    const name = who.split(/\s+(qualify|eligible|get)\b/i)[0] || who;
    return `<button class="case" type="button" data-key="${esc(s.key)}" aria-pressed="false">
      <span class="who"><span class="dot"></span>${esc(cap(name))}</span>
      <span class="what">${esc(LABEL[s.key] || s.label)}</span>
    </button>`;
  }).join("");
  $("cases").querySelectorAll(".case").forEach(btn => {
    btn.onclick = () => select(btn.dataset.key, true);
  });
}

function cap(s){
  s = String(s || "").trim();
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
}

function select(key, doRun){
  const found = SAMPLES.find(s => s.key === key) || SAMPLES[0];
  if (!found) return;
  CURRENT = found.case;
  CURRENT_KEY = found.key;
  $("cases").querySelectorAll(".case").forEach(b => {
    b.setAttribute("aria-pressed", b.dataset.key === found.key ? "true" : "false");
  });
  $("picknote").textContent = LABEL[found.key] || found.label;
  try { history.replaceState(null, "", "?case=" + encodeURIComponent(found.key)); } catch (e) {}
  if (doRun) run(CURRENT, found.key).then(() => {
    const box = $("result");
    if (box && box.firstElementChild) box.scrollIntoView({behavior: "smooth", block: "start"});
  });
}

/* ---------- run + render ---------- */

async function run(packet, key){
  const btn = $("run");
  btn.disabled = true;
  btn.textContent = "Checking...";
  $("err").classList.remove("show");
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(packet)
    });
    const data = await res.json();
    render(data, packet, key);
  } catch (e) {
    $("err").textContent = "Could not reach the checker: " + e.message;
    $("err").classList.add("show");
  } finally {
    btn.disabled = false;
    btn.textContent = "Check eligibility";
  }
}

function showExplanation(decision, trace){
  const hasNotice = (trace.missing || []).length || (trace.conflicts || []).length;
  if (decision === "ineligible") return true;
  if (decision === "insufficient_info" && !hasNotice) return true;
  return false;
}

function render(data, packet, key){
  const decision = data.decision || "insufficient_info";
  const v = VERDICT[decision] || VERDICT.insufficient_info;
  const cited = data.cited || [];
  const notCited = data.not_cited || [];
  const trace = data.trace || {};
  const question = (packet && packet.question) || "Does this student qualify?";
  const evidenceCount = (data.evidence || cited.map(c => c.id)).length;

  let html = `<p class="step-label"><span class="step-num">3</span> The answer</p>`;
  html += `<div class="result-card v-${esc(decision)}">`;

  /* verdict */
  html += `<div class="verdict">
    <div class="vicon">${ICON[decision] || ICON.insufficient_info}</div>
    <div class="vtext">
      <span class="pill">${esc(v.label)}</span>
      <h2 class="vq">${esc(question)}</h2>
      <p class="vsub">${esc(v.line(evidenceCount))}</p>
      ${showExplanation(decision, trace) ? `<p class="vexp">${esc(data.explanation)}</p>` : ""}
    </div>
  </div>`;

  /* what is missing / what disagrees */
  const missing = trace.missing || [];
  const conflicts = trace.conflicts || [];
  if (missing.length || conflicts.length){
    html += `<div class="sect">`;
    missing.forEach(m => {
      html += `<div class="notice">${ICON.warn}<p><b>Missing record: ${esc(m.requirement)}.</b><br>
        Nothing in this packet proves it, so the answer can't be settled.</p></div>`;
    });
    conflicts.forEach(c => {
      const vals = (c.values && c.values.length) ? " (" + c.values.map((val, i) =>
        esc((c.records && c.records[i]) || "") + " says " + val).join(", ") + ")" : "";
      html += `<div class="notice">${ICON.warn}<p><b>Two records disagree on ${esc(c.requirement)}.</b><br>
        Equal authority, different values${vals}. One of them has to be corrected.</p></div>`;
    });
    html += `</div>`;
  }

  /* evidence */
  if (cited.length){
    html += `<div class="sect">
      <h3>${decision === "insufficient_info" ? "What the packet does show" : "The records that prove it"}</h3>
      <p class="sub">${cited.length === 1 ? "One record." : cited.length + " records, nothing extra."}</p>`;
    cited.forEach((item, i) => {
      const doc = docById(packet, item.id);
      const text = doc && doc.text ? doc.text : item.reason;
      const meta = [];
      if (doc) meta.push(`<span class="chip">${esc(kindLabel(doc.type || doc.kind))}</span>`);
      if (doc && doc.date) meta.push(`<span class="src-date">${esc(shortDate(doc.date))}</span>`);
      html += `<article class="src">
        <div class="src-num">${i + 1}</div>
        <div class="src-body">
          <p class="src-text">${esc(text)}</p>
          <div class="src-meta">${meta.join("")}</div>
          <p class="src-why">Why it matters: ${esc(item.reason)}</p>
        </div>
      </article>`;
    });
    html += `</div>`;
  }

  /* left out */
  if (notCited.length){
    html += `<details class="fold">
      <summary>${notCited.length === 1 ? "1 record was" : notCited.length + " records were"} left out
        <span style="font-weight:500;color:var(--muted);font-size:13.5px">&nbsp;see why</span>${ICON.chev}</summary>
      <div class="inner">`;
    notCited.forEach(item => {
      const doc = docById(packet, item.id);
      const text = doc && doc.text ? doc.text : "";
      html += `<div class="left-row">
        <span class="tag">${esc(item.id)}</span>
        <span class="txt">${esc(text)}
          <span class="why">${esc(item.reason)}</span></span>
      </div>`;
    });
    html += `</div></details>`;
  }

  /* how it was decided */
  const policy = trace.governing_policy;
  const reqs = trace.requirements || [];
  if (policy || reqs.length){
    html += `<details class="fold">
      <summary>How this was decided${ICON.chev}</summary>
      <div class="inner">`;
    if (policy){
      html += `<p class="policy">Rulebook used: <b>${esc(policy.id)}</b> &middot; ${esc(policy.kind || "")}</p>`;
    }
    if (reqs.length){
      html += `<table><thead><tr><th>Requirement</th><th>On file</th><th>Record</th><th>Result</th></tr></thead><tbody>`;
      reqs.forEach(r => {
        html += `<tr>
          <td>${esc(r.requirement)}</td>
          <td>${esc(r.actual)}</td>
          <td>${esc(r.source)}</td>
          <td class="${r.pass ? "ok" : "no"}">${r.pass ? "Met" : "Not met"}</td>
        </tr>`;
      });
      html += `</tbody></table>`;
    }
    html += `</div></details>`;
  }

  html += `</div>`;
  $("result").innerHTML = html;
}

/* ---------- own case ---------- */

function checkOwn(){
  $("err").classList.remove("show");
  let packet;
  try {
    packet = JSON.parse($("input").value);
  } catch (e) {
    $("err").textContent = "That isn't valid JSON: " + e.message;
    $("err").classList.add("show");
    return;
  }
  CURRENT = packet;
  run(packet, null);
  $("result").scrollIntoView({behavior: "smooth", block: "start"});
}

function fillSelected(){
  if (CURRENT) $("input").value = JSON.stringify(CURRENT, null, 2);
}

/* ---------- boot ---------- */

async function boot(){
  $("run").onclick = () => { if (CURRENT) run(CURRENT, CURRENT_KEY); };
  $("checkown").onclick = checkOwn;
  $("fill").onclick = fillSelected;

  try {
    const res = await fetch("/api/samples");
    const data = await res.json();
    SAMPLES = data.samples || [];
  } catch (e) {
    SAMPLES = [];
  }

  if (!SAMPLES.length){
    $("picknote").textContent = "No sample cases loaded. Use your own case below.";
    return;
  }

  renderCases();
  const wanted = new URLSearchParams(location.search).get("case");
  const start = SAMPLES.find(s => s.key === wanted) || SAMPLES[0];
  select(start.key, false);
  $("input").value = JSON.stringify(start.case, null, 2);
  run(start.case, start.key);
}

boot();
</script>
</body>
</html>
"""


def page():
    return HTML
