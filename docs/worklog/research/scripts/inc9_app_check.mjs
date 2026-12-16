// Compares /app in Portuguese and in English, in a real browser, for every user over several months.
//
//   python3 -m cashflow.web.server --port 8790 --model none &
//   node docs/worklog/research/scripts/inc9_app_check.mjs http://127.0.0.1:8790 [months per user, 4] [path to Chrome]
//
// It changes nothing and calls no model. Checked: (1) the two answers of the server, for the page, for each figure opened and
// for the history of each row shown, are the same but for their sentences: every number, yes or no, code, date and order is
// equal; (2) every section shows the same figures, read back from the text of each language; (3) nothing on the page is
// "undefined", "NaN" or an unfilled {value}; (4) nothing is wider than the window, at 1280 and 390 px. Exit code 1 otherwise.
import {spawn} from "node:child_process"; import fs from "node:fs"; import os from "node:os"; import path from "node:path";
const url = process.argv[2] || "http://127.0.0.1:8765", months = +(process.argv[3] || 4), chrome = process.argv[4] || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const wait = ms => new Promise(r => setTimeout(r, ms)), dir = fs.mkdtempSync(path.join(os.tmpdir(), "app-check-")), port = 9347;
const browser = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, "--user-data-dir=" + dir, "about:blank"], {stdio: "ignore"});
process.on("exit", () => browser.kill());  // also when the check itself fails: a browser left open would go on working
for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(s, () => process.exit(1));  // a signal alone would skip the line above
let tab; for (let i = 0; i < 60 && !tab; i++) { await wait(250); try { tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === "page"); } catch { /* not up yet */ } }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise(r => { ws.onopen = r; });
let id = 0; const open = {}, errors = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) open[m.id](m.result || m.error); else if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || "error"); };
const send = (method, params = {}) => new Promise(r => { open[++id] = r; ws.send(JSON.stringify({id, method, params})); });

async function inPage(months) {
  const wait = ms => new Promise(r => setTimeout(r, ms)), bad = [], count = {states: 0, figures: 0, details: 0, rows: 0};
  const pick = async l => { const was = S.d; document.querySelector(`[data-lang] button[value=${l}]`).click(); for (let i = 0; i < 200 && S.d === was; i++) await wait(50); await wait(500); };
  const get = async (p, q, l) => { const r = await fetch(p + "?" + new URLSearchParams(q), {headers: {"X-Lang": l}}); return r.json(); };
  // texts that the language may change; everything else must be equal
  const said = new Set(["name", "title", "text", "why", "what", "lead", "label", "type", "filter", "about", "question", "reason", "facts", "limits", "settled", "notice", "options", "examples", "sub", "spread", "left", "partial", "likely", "pending"]);
  const same = (a, b, at) => {
    if (a && b && typeof a === "object" && typeof b === "object") {
      const x = Object.keys(a), y = Object.keys(b);
      if (x.join() !== y.join()) { bad.push(at + ": other fields"); return; }
      for (const k of x) same(a[k], b[k], at + "/" + k);
    } else if (a !== b) { const keys = at.split("/"); if (keys[keys.length - 1] === "confidence" ? {alta: "high", "média": "medium", baixa: "low"}[a] !== b : typeof a !== "string" || typeof b !== "string" || !keys.some(k => said.has(k))) bad.push(`${at}: ${a} / ${b}`); }
  };
  const read = (s, l) => {  // the figures of a text, with nothing left of the language; a date keeps its day
    if (l === "pt") s = s.replace(/\b(\d\d)\/(\d\d)(?=\D|$)/g, (m, d) => String(+d));
    return (s.match(/\d[\d.,]*/g) || []).map(x => x.replace(/[.,]$/, "")).map(x => l === "pt" ? x.replace(/\./g, "").replace(",", ".") : x.replace(/,/g, "")).sort();
  };
  for (const u of S.d.users) {
    await load(u, "");
    const cuts = S.d.cuts, n = Math.min(months, cuts.length), chosen = [...new Set([...Array(n).keys()].map(i => cuts[Math.round(i * (cuts.length - 1) / Math.max(1, n - 1))]))];
    for (const c of chosen) {
      const m = c.slice(0, 7), shown = {};
      await load(u, m);
      for (const l of ["pt", "en"]) {
        await pick(l);
        for (const d of document.querySelectorAll("main details")) d.open = true;
        shown[l] = [...document.querySelectorAll("main > section, main > footer, #stats, #mine")].map(x => [x.id || x.tagName, x.innerText]);
        if (document.documentElement.scrollWidth > innerWidth) bad.push(`U${u} ${m} ${l}: wider than the window`);
        for (const [id, text] of shown[l]) if (/undefined|NaN|\{\w+\}|\[object/.test(text)) bad.push(`U${u} ${m} ${l} ${id}: ${text.match(/.{0,40}(undefined|NaN|\{\w+\}|\[object).{0,20}/)[0]}`);
      }
      shown.pt.forEach(([id, text], i) => {
        const a = read(text, "pt"), b = read(shown.en[i][1], "en"); count.states++; count.figures += a.length;
        if (a.join(" ") !== b.join(" ")) bad.push(`U${u} ${m} ${id}: ${a.filter(x => !b.includes(x)).slice(0, 4)} in Portuguese, ${b.filter(x => !a.includes(x)).slice(0, 4)} in English`);
      });
      const [p, e] = await Promise.all(["pt", "en"].map(l => get("/api/page", {u, m}, l))); same(p, e, `U${u} ${m}`);
      const scopes = new Set(); (function walk(x) { if (x && typeof x === "object") { if (typeof x.scope === "string") scopes.add(x.scope); Object.values(x).forEach(walk); } })(p);
      for (const scope of scopes) {
        const [a, b] = await Promise.all(["pt", "en"].map(l => get("/api/detail", {u, m, scope, month: ""}, l))); count.details++; same(a, b, `U${u} ${m} ${scope}`);
        for (const row of (a.rows || []).slice(0, 2)) { const [x, y] = await Promise.all(["pt", "en"].map(l => get("/api/trace", {u, m, row: row.ref}, l))); count.rows++; same(x, y, `U${u} ${m} row`); }
      }
    }
  }
  return {bad: [...new Set(bad)], count};
}

let wrong = 0;
await send("Runtime.enable"); await send("Page.enable");
for (const width of [1280, 390]) {
  await send("Emulation.setDeviceMetricsOverride", {width, height: 900, deviceScaleFactor: 1, mobile: width < 600});
  await send("Page.navigate", {url: url + "/app"}); await wait(3000);
  const r = await send("Runtime.evaluate", {expression: `(${inPage})(${months})`, awaitPromise: true, returnByValue: true});
  if (!r.result?.value) { console.log(JSON.stringify(r).slice(0, 600)); wrong++; continue; }
  const {bad, count} = r.result.value; wrong += bad.length + errors.length;
  console.log(`${width} px: ${count.states} sections, ${count.figures} figures, ${count.details} figures opened, ${count.rows} row histories; ${bad.length + errors.length} problems`);
  for (const b of bad.concat(errors).slice(0, 40)) console.log("  " + b); errors.length = 0;
}
browser.kill(); await wait(500); fs.rmSync(dir, {recursive: true, force: true, maxRetries: 5});
process.exit(wrong ? 1 : 0);
