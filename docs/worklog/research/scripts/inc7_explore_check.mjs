// Compares every figure on /explore with the saved files, in a real browser, for every user, month and pair of engines,
// in English, the language of a first visit, and in Portuguese.
//
//   python3 -m cashflow.web.server --port 8790 &
//   node docs/worklog/research/scripts/inc7_explore_check.mjs http://127.0.0.1:8790 [folder with the results: benchmark/results, or runs] [path to Chrome]
//
// It shares no code with the page or with cashflow/engines/compare.py: it reads the JSON files by itself and formats them again.
// Each figure carries the address it was read from. Checked: (1) the text equals the value in the file; (2) bars are in
// proportion to their values; (3) no digit on the page is without an address, apart from the names U1, U2, U3;
// (4) a cell says "Not run" exactly when the file has no measurement; (5) both languages show the same addresses, and the
// same value once the text is read back as a number; (6) with every fold open, every figure can be seen. Exit code 1 if anything differs.
// The overview's figures are fixed sentences: their address is "texts/<key>" (or "#<n>", the n-th of " | "), and the page must show
// texts/<language>.json as it is, with the same numbers in both languages. Which files those sentences come from is held by
// tests/unit/web/test_exploration_data.py. The ticks of the test prompts are the visitor's own and are not checked.
import {spawn} from "node:child_process"; import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import {fileURLToPath} from "node:url";
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "..", "cashflow", "engines");
const url = process.argv[2] || "http://127.0.0.1:8765", home = path.join(root, "..", ".."), saved = process.argv[3] || path.join(home, "benchmark", "results"), chrome = process.argv[4] || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

// ---- the files, read without the project's own reader
const lines = JSON.parse(fs.readFileSync(path.join(root, "engine_results.json"), "utf8")), flat = new Map(lines);
const first = JSON.parse(fs.readFileSync(path.join(root, "engine_first_prompt.json"), "utf8"));
const source = fs.readFileSync(path.join(root, "compare.py"), "utf8");
const TEXTS = Object.fromEntries(["en", "pt"].map(l => [l, JSON.parse(fs.readFileSync(path.join(root, "..", "web", "texts", l + ".json"), "utf8"))]));
const sentence = (from, l) => { const [k, n] = from.slice(6).split("#"), v = TEXTS[l][k]; return v === undefined || n === undefined ? v : v.split(" | ")[+n]; };
const digits = x => (x.match(/\d+/g) || []).sort().join(" ");
const cuts = [...new Set(lines.map(l => (l[0].match(/^\/engines\/ours\/U1\/([\d-]+)\//) || [])[1]).filter(Boolean))].sort();
const files = d => fs.existsSync(d) ? fs.readdirSync(d).sort() : [], json = f => JSON.parse(fs.readFileSync(f, "utf8"));
const cases = files(path.join(home, "benchmark", "cases")).filter(f => f.endsWith(".json")).map(f => json(path.join(home, "benchmark", "cases", f)));
const benchRun = new Map();  // engine, or "engine/what" for results kept beside the main ones -> {model, results: [{base, ...result}]}
// Read from the packed files, or from the folders benchmark/run.py wrote: there an answer is looked up in its step's own file.
const isPacked = fs.existsSync(path.join(saved, "main")), beside = {sonnet: ["benchmark", "claude-sonnet", "sonnet"], before_wording_fix: ["benchmark-replaced", null, "replaced"], after_names_fix: ["benchmark-second", null, "second"]};
const known = r => cases.some(c => c.id === r.case);
function gather(key, d, model) { if (!model) return; const out = [];
  for (const run of files(path.join(d, model)).filter(x => x.startsWith("run-"))) for (const f of files(path.join(d, model, run, "results"))) { const r = json(path.join(d, model, run, "results", f)); if (known(r)) out.push({base: path.join(d, model, run), ...r}); }
  if (out.length) benchRun.set(key, {model, results: out}); }
function unpack(key, f) { if (!fs.existsSync(f)) return; const [about, ...l] = fs.readFileSync(f, "utf8").trim().split("\n").map(x => JSON.parse(x)); benchRun.set(key, {model: about.model, results: l.filter(known)}); }
const modelOf = d => ["claude", "none"].find(m => fs.existsSync(path.join(d, m)));
const ran = isPacked ? files(path.join(saved, "main")).map(f => f.replace(/\.jsonl$/, "")) : files(path.join(saved, "benchmark"));
for (const e of ran) { const d = path.join(saved, "benchmark", e); if (isPacked) unpack(e, path.join(saved, "main", e + ".jsonl")); else gather(e, d, modelOf(d));
  for (const [what, [folder, model, set]] of Object.entries(beside)) { const b = path.join(saved, folder, e); if (isPacked) unpack(`${e}/${what}`, path.join(saved, set, e + ".jsonl")); else gather(`${e}/${what}`, b, model || modelOf(b)); } }
const walk = (x, keys) => keys.reduce((y, k) => y === undefined || y === null ? undefined : y[k], x);
const sum = (l, f) => { const v = l.map(f).filter(x => x !== undefined && x !== null); return v.length ? v.reduce((a, b) => a + b, 0) : undefined; };
function benchValue(k, only) {
  if (k[0] === "cases") {
    if (k.length === 1) return cases;
    const c = cases[+k[1]], v = walk(c, k.slice(2));
    if (k[2] === "expect") { const e = c.expect[+k[3]];
      if (k[4] === "what") return [...new Set(e.groups.map(g => g.what))].sort()[+k[5]];
      if (k[4] === "views") return walk(e.effects[k[5]].find(x => x.kind === "view").values, k.slice(6)); }
    return v !== null && typeof v === "object" ? Object.keys(v).length : v;
  }
  if (k[0] === "other") return ran.filter(e => !benchRun.has(e) || !got.E.includes(e))[+k[1]];
  if (k[0] === "beside") return benchValue(["engines", `${k[1]}/${k[2]}`, ...k.slice(3)], only);
  const {model, results: all} = benchRun.get(k[1]);
  if (k[2] === "model") return model;
  if (k[2] === "runs") return [...new Set(all.map(r => r.run))];
  if (k[2] === "new_month") { const s = new Map(); for (const r of all) for (const [n, x] of Object.entries(r.steps)) if (x.do === "new_month") s.set(r.run + n, x.usage.cost_usd); return sum([...s.values()], x => x) / s.size; }
  if (k[2] === "by_run") return benchValue(["engines", k[1], "pooled", ...k.slice(4)], k[3]);
  if (k[2] === "pooled") { const l = all.filter(r => (k[3] === "all" || r.bucket === k[3]) && (!only || String(r.run) === only));
    if (k[4] === "status") return l.filter(r => r.status === k[5]).length || undefined;
    if (k[4] === "measures") return sum(l, r => walk(r.measures, k.slice(5)));
    const steps = new Map(); for (const r of l) for (const [s, u] of Object.entries(r.steps)) steps.set(r.run + s, u.usage);
    return k[5].endsWith("_not_reported") ? [...steps.values()].filter(u => (u[k[5].slice(0, -13)] ?? null) === null).length || undefined : sum([...steps.values()], u => u[k[5]]); }
  const r = all.find(x => x.case === k[3] && String(x.run) === k[4]);
  if (k[5] !== "answers") return walk(r, k.slice(5));
  if (isPacked) return walk(r, k.slice(5));
  const c = cases.find(x => x.id === k[3]), step = c.steps.find(s => s.id === k[6]);  // the step's file: the one shared folder named by its opening
  const o = openings.get([k[1], k[3], k[4], k[6]].join("/")), file = path.join(r.base, "steps", o, "step.json"), made = json(file);
  if (!(o in r.steps) || made.do !== step.do) bad.push("answer read from another step: " + k.join("/"));
  if (k[7] === "outcome") return made.output.request.outcome;
  if (k[7] === "totals") { const [m, d] = k[8].split("|"); return walk(made.output.totals.find(x => x.month === m && x.direction === d), ["cents"]); }
  return walk(made.output.views.find(v => v.request_id === k[8]), ["values", k[9]]);
}
const openings = new Map(), bad = [];
function results(p) {
  if (flat.has(p)) return flat.get(p);
  let m = p.match(/^(.*\/shown\/categories)\/(\d+)\/months\/(.+)$/);  // a category is one line: direction, label, total, one amount per month
  if (m) { const row = flat.get(`${m[1]}/#${m[2]}`), i = flat.get(m[1].replace(/categories$/, "months")).indexOf(m[3]); return row && i >= 0 ? row[3 + i] : undefined; }
  m = p.match(/^(.*)\/(\d+)$/);  // an item of a list of plain values, or of sentences
  if (m) return flat.has(`${m[1]}/#${m[2]}`) ? flat.get(`${m[1]}/#${m[2]}`) : (flat.get(m[1]) || [])[+m[2]];
  return flat.get(p.replace(/\/(\d+)(?=\/)/g, "/#$1"));
}
const list = p => { const out = []; for (let n = 0; flat.has(`${p}/#${n}/outcome`); n++) out.push(flat.get(`${p}/#${n}/outcome`)); return out; };
function value(from) {
  const [top, ...rest] = from.split("/");
  if (top === "results") return results("/" + rest.join("/"));
  if (top === "first") return rest.reduce((x, k) => x === undefined || x === null ? undefined : x[k], first);
  if (top === "benchmark") return benchValue(rest);
  if (top === "cuts") return cuts[+rest[0]];
  if (top === "prompt") return "prompt";
}
const outcomes = from => from.startsWith("first/") ? (value(from) || []).map(r => r.outcome) : list("/" + from.split("/").slice(1).join("/"));
let lang = "en";  // the language being compared
const pt = (a, b) => lang === "pt" ? a : b;
const group = s => s.replace(/\B(?=(\d{3})+(?!\d))/g, pt(".", ","));
const cents = v => Math.round(Number(v) * 100);
const brl = c => { const a = String(Math.abs(c)).padStart(3, "0"); return (c < 0 ? "−" : "") + pt("R$ ", "R$") + group(a.slice(0, -2)) + pt(",", ".") + a.slice(-2); };
const fixed = (v, n) => { const s = String(Math.round(Number((v * 10 ** n).toFixed(6)))).padStart(n + 1, "0"); return s.slice(0, -n) + pt(",", ".") + s.slice(-n); };
const usd = (v, n) => pt("US$ ", "US$") + fixed(v, n);
const MONTHS = {pt: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"], en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]};
const OUTCOME = {absorbed: ["atendido", "absorbed"], partly: ["em parte", "partly"], refused: ["recusado", "refused"], "accepted but wrong": ["aceito, mas errado", "accepted but wrong"], "not run": ["não rodou", "not run"], done: ["feito", "done"], asked: ["perguntou", "asked"]};
const want2 = {pct: v => fixed(v, 3).replace(/^(\d+)([.,])(\d\d)(\d)$/, (_, a, s, b, c) => `${Number(a + b)}${s}${c}%`), cents: v => brl(v),
  month: v => MONTHS[lang][+v.slice(5, 7) - 1] + pt("/", " ") + v.slice(0, 4), date: v => pt(`${v.slice(8, 10)}/${v.slice(5, 7)}/${v.slice(0, 4)}`, `${+v.slice(8, 10)} ${MONTHS.en[+v.slice(5, 7) - 1]} ${v.slice(0, 4)}`),
  outcome: v => pt(...OUTCOME[v]), of: v => { const [a, b] = v.split(" of "); return group(a) + pt(" de ", " of ") + group(b); }};
// A figure as a plain number, whatever the language. Anything that is not a figure (a date, a recorded sentence) is null.
const plain = (s, l) => { const x = s.replace(/^(menos de|under) /, "").replace(/US\$|R\$| |%|\+| segundos| seconds/g, "").replace("−", "-"); return /^-?[\d.,]+$/.test(x) ? Number(l === "pt" ? x.replace(/\./g, "").replace(",", ".") : x.replace(/,/g, "")) : null; };
function want(from, as) {
  if (as === "gap") { const g = from.split("|").map(p => p ? cents(value(p)) : 0); return (g[0] > g[1] ? "+" : "") + brl(g[0] - g[1]); }
  if (as === "share") { const [a, b] = from.split("benchmark/").filter(Boolean).map(p => value("benchmark/" + p.replace(/\|$/, ""))); return want2.pct((a || 0) / b); }
  if (as === "matching") {  // categories with the same amount in both engines, to the cent
    const [a, b, m] = from.split("|"), of = p => { const q = p.replace("results", "") + "/shown/", at = flat.get(q + "months").indexOf(m), out = new Map(); for (let n = 0, r; (r = flat.get(`${q}categories/#${n}`)); n++) if (r[3 + at] !== undefined && r[3 + at] !== null) out.set(r[0] + r[1], cents(r[3 + at])); return out; };
    const [x, y] = [of(a), of(b)]; return String([...new Set([...x.keys(), ...y.keys()])].filter(k => Math.abs((x.get(k) || 0) - (y.get(k) || 0)) <= 1).length);
  }
  if (as === "zero") return group(String(value(from) || 0));
  if (as === "cell") { const [m, d] = from.split("/").pop().split("|"); return want2.month(m) + " " + pt({in: "entradas", out: "saídas"}[d], d); }
  if (as === "key") { const k = from.split("/").pop(); return /^\d{4}-/.test(k) ? want2.month(k) : pt({weekend: "fim de semana", weekday: "dia útil", total: "total"}[k], k); }
  if (as.startsWith("bucket:")) return String(cases.filter(c => c.bucket === as.slice(7)).length);
  if (as === "len" && from.startsWith("benchmark/")) return String(value(from).length);
  if (as === "len") return String(outcomes(from).length);
  if (as.startsWith("count:")) return String(outcomes(from).filter(o => o === as.slice(6)).length);
  const v = value(from);
  if (v === undefined || v === null) return undefined;
  if (as in want2) return want2[as](v);
  return {usd: () => v === 0 ? pt("US$\u00a00", "US$0") : v < .001 ? pt("menos de ", "under ") + usd(.001, 3) : usd(v, 3), usd2: () => v > 0 && v < .01 ? pt("menos de ", "under ") + usd(.01, 2) : v === 0 ? pt("US$\u00a00", "US$0") : usd(v, 2), usd4: () => v === 0 ? pt("US$\u00a00", "US$0") : usd(v, 4), int: () => group(String(v)), brl: () => brl(cents(v)), text: () => String(v), secs: () => group(String(Math.round(v))) + "\u00a0" + pt("segundos", "seconds")}[as]();
}

// ---- the page, in every state its filters allow
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "explore-check-")), port = 9377, sleep = t => new Promise(r => setTimeout(r, t));
const child = spawn(chrome, ["--headless=new", `--remote-debugging-port=${port}`, "--user-data-dir=" + profile, "about:blank"], {stdio: "ignore"});
process.on("exit", () => child.kill());  // also when the check itself fails: a browser left open would answer the next run
for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(s, () => process.exit(1));  // a signal alone would skip the line above
let tab; for (let i = 0; i < 60 && !tab; i++) { await sleep(250); try { tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === "page"); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const wait = {}, errors = [];
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) wait[m.id](m.result); else if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.text); else if (m.method === "Log.entryAdded" && m.params.entry.level === "error") errors.push(m.params.entry.text); };
const call = (method, params = {}) => new Promise(r => { wait[++id] = r; ws.send(JSON.stringify({id, method, params})); });
await call("Runtime.enable"); await call("Log.enable"); await call("Page.enable"); await call("Page.navigate", {url: url + "/explore"}); await sleep(2500);
const read = async l => JSON.parse((await call("Runtime.evaluate", {returnByValue: true, awaitPromise: true, expression: `(${async l => {
  document.querySelector(`.side [data-lang] button[value=${l}]`).click();
  const seen = new Map(), bars = [], loose = new Set(), hidden = new Set(), cells = []; let states = 0;
  const look = () => { states++;
    for (const el of document.querySelectorAll("main [data-from]")) seen.set([el.dataset.from, el.dataset.as, el.textContent].join("\u0001"), 1);
    for (const x of document.querySelectorAll("main details")) x.open = true;
    for (const el of document.querySelectorAll("main [data-from]")) if (!el.getClientRects().length) hidden.add(el.dataset.from);
    for (const t of new Set([...document.querySelectorAll("main table")].map(x => x.closest("[data-bars]") || x))) { const b = [...t.querySelectorAll("[data-bar]")].map(x => [x.dataset.bar, x.dataset.as, parseFloat(x.style.width)]); if (b.length) bars.push(b); }
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); while (walk.nextNode()) { const n = walk.currentNode, p = n.parentElement; if (/\d/.test(n.data) && !p.closest("[data-from], script, style, #live-test, .ticks")) loose.add(n.data); }
    const user = document.querySelector("#earlier [aria-pressed=true]").textContent;
    document.querySelector("#earlier table").querySelectorAll("tbody tr").forEach((r, i) => [...r.cells].slice(1).forEach((c, j) => cells.push([user, i, j, /^(Not run|Não rodou)/.test(c.textContent)]))); };
  const press = (where, n) => document.querySelectorAll(where + " .filters .seg")[n[0]].querySelectorAll("button")[n[1]].click();
  const set = (i, v) => { const s = document.querySelector(`[data-side="${i}"]`); s.value = v; s.dispatchEvent(new Event("change")); };
  const E = [...document.querySelectorAll("[data-side='0'] option")].map(o => o.value);
  for (let u = 0; u < 3; u++) { press("#side-by-side", [0, u]); for (let c = 0; c < 3; c++) { press("#side-by-side", [1, c]); for (const a of E) for (const b of E) { set(0, a); set(1, b); look(); } } }
  for (const b of document.querySelectorAll("#benchmark .filters .seg button")) { document.querySelector(`#benchmark [data-k="${b.dataset.k}"]`).click(); look(); }
  const openings = []; for (const [e, x] of Object.entries(D.benchmark.engines)) for (const [c, runs] of Object.entries(x.cases)) for (const [n, r] of Object.entries(runs)) for (const [s, a] of Object.entries(r.answers)) openings.push([[e, c, n, s].join("/"), a.opening]);
  return JSON.stringify({openings, engines: Object.keys(D.benchmark.engines), beside: Object.entries(D.benchmark.beside).flatMap(([e, x]) => Object.keys(x).map(k => `${e}/${k}`)), states, seen: [...seen.keys()].map(k => k.split("\u0001")), bars, loose: [...loose], hidden: [...hidden], cells, E});
}})("${l}")`})).result.value);
const opened = (await call("Runtime.evaluate", {returnByValue: true, expression: "document.documentElement.lang"})).result.value;  // a new browser profile: nothing saved
const both = {en: await read("en"), pt: await read("pt")}; let got = both.en;
child.kill(); await sleep(300); fs.rmSync(profile, {recursive: true, force: true});

// ---- compare
bad.push(...errors.map(e => "page error: " + e));
if (opened !== "en") bad.push("a first visit opened in " + opened);
for (const [k, o] of got.openings) openings.set(k, o);
const address = g => new Map(g.seen.map(([from, as, text]) => [from + " (" + as + ")", text])), [P, N] = [address(both.pt), address(both.en)];
for (const k of new Set([...P.keys(), ...N.keys()])) {
  if (!P.has(k) || !N.has(k)) { bad.push("shown in one language only: " + k); continue; }
  const a = P.get(k), b = N.get(k);
  if (/\(fixed\)$/.test(k)) { if (digits(a) !== digits(b)) bad.push(`${k}: other numbers in Portuguese, "${a}", than in English, "${b}"`); continue; }
  if (/\((text)\)$/.test(k) ? a !== b : plain(a, "pt") !== plain(b, "en")) bad.push(`${k}: "${a}" in Portuguese, "${b}" in English`);
}
let nbars = 0, figures = 0;
for (lang of ["en", "pt"]) { got = both[lang];
  for (const [from, as, text] of got.seen) { figures++;
    // scored from benchmark/results/conversations by the benchmark's own code, which this script does not repeat:
    // tests/unit/web/test_exploration_data.py holds them to what inc11_talk_results.py check prints
    if (from.startsWith("conversations/")) continue;
    if (as === "fixed") { if (text !== sentence(from, lang)) bad.push(`${lang} ${from} (fixed): page "${text}", texts "${sentence(from, lang)}"`); continue; }
    if (from === "prompt" || from === "first/prompt") { const [, about] = text.match(/^(.{80})/s); if (from === "prompt" ? !source.includes(about) : text !== first.prompt) bad.push("prompt differs: " + from); continue; }
    if (as === "said") {  // a sentence recorded in English: itself in English; in Portuguese, another sentence with the same figures
      const v = value(from), figs = (s, f) => (s.match(/\d[\d.,]*/g) || []).map(x => f(x.replace(/[.,]$/, ""))).sort().join(" ");
      const same = x => { const [a, b] = x.replace(/,/g, "").split("."); return group(a) + (b ? "," + b : ""); };
      const dated = v.replace(/\b\d{4}-\d\d\b/g, "@"), months = (v.match(/\b\d{4}-\d\d\b/g) || []).map(m => want2.month(m));
      if (lang === "en" ? text !== v : text === v || !months.every(m => text.includes(m)) || figs(months.reduce((s, m) => s.replace(m, "@"), text), x => x) !== figs(dated, same)) bad.push(`${lang} ${from} (said): page "${text}", file "${v}"`);
      continue;
    }
    const w = want(from, as); if (w !== text) bad.push(`${lang} ${from} (${as}): page "${text}", file "${w}"`);
  }
  for (const b of got.bars) { const v = b.map(([f, as]) => as.startsWith("count:") ? Number(want(f, as)) : Math.abs(Number(value(f)))), hi = Math.max(...v); b.forEach(([f, , w], i) => { nbars++; if (Math.abs(w - 100 * v[i] / hi) > .05) bad.push(`bar ${f}: ${w}%, should be ${100 * v[i] / hi}%`); }); }
  for (const h of got.hidden) bad.push("not visible with every fold open: " + h);
  for (const t of got.loose) if (/\d/.test(t.replace(/\bU[123]\b/g, ""))) bad.push("digit with no address: " + t);
  for (const [u, e, c, none] of got.cells) if (none !== (flat.get(`/engines/${got.E[e]}/${u}/${cuts[c]}/status`) !== "measured")) bad.push(`"Not run" is wrong for ${got.E[e]} ${u} ${cuts[c]}`);
  for (const e of [...benchRun.keys()].filter(e => got.E.includes(e.split("/")[0]))) if (![...got.engines, ...got.beside].includes(e)) bad.push("has benchmark results but is not on the page: " + e);
}
console.log(`${cases.length} benchmark cases, ${got.engines.length} engines with benchmark results\n${both.pt.states} + ${both.en.states} states in two languages, ${figures} different figures and texts, ${nbars} bars, ${both.pt.cells.length + both.en.cells.length} cells checked for "Not run", ${bad.length} problems`);
for (const b of new Set(bad)) console.log("  " + b);
process.exit(bad.length ? 1 : 0);
