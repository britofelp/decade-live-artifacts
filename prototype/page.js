// Shared by the three pages: drawing helpers, number formats and the two ways to ask the server.
"use strict";
// Every text goes in through textContent (h, below), so nothing from the data is ever parsed as HTML.
const $ = id => document.getElementById(id);
function add(el, kids) { for (const k of kids.flat(9)) if (k !== null && k !== undefined && k !== false) el.append(k); return el; }
function h(tag, at, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(at || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "css") Object.assign(el.style, v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  return add(el, kids);
}
function s(tag, at, ...kids) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(at || {})) k.startsWith("on") ? el.addEventListener(k.slice(2), v) : el.setAttribute(k, v);
  return add(el, kids);
}
const LONG = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(" ");
const nf = new Intl.NumberFormat("pt-BR", {minimumFractionDigits: 2, maximumFractionDigits: 2});
const brl = c => (c < 0 ? "−" : "") + "R$\u00a0" + nf.format(Math.abs(c) / 100);
const n1 = x => (x < 0 ? "−" : "") + Math.abs(x).toLocaleString("pt-BR", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const pct = x => n1(100 * x) + "%";
const pct0 = x => x > 0 && x < .01 ? "<1%" : Math.round(100 * x) + "%";
const plus = (v, f) => (v > 0 ? "+" : "") + f(v);
const mon = m => { const t = LONG[+m.slice(5) - 1].slice(0, 3); return t[0].toUpperCase() + t.slice(1); };
const monY = m => mon(m).toLowerCase() + "/" + m.slice(0, 4);
const monthL = m => LONG[+m.slice(5, 7) - 1] + " de " + m.slice(0, 4);
const cap = t => t[0].toUpperCase() + t.slice(1);
const day = d => +d.slice(8) + " " + mon(d.slice(0, 7)).toLowerCase();
const axis = c => { const v = Math.abs(c) / 100, g = c < 0 ? "−" : "";
  return g + "R$\u00a0" + (v >= 1e6 ? (v / 1e6).toLocaleString("pt-BR", {maximumFractionDigits: 1}) + " mi" : v >= 1e3 ? (v / 1e3).toLocaleString("pt-BR", {maximumFractionDigits: 1}) + " mil" : v.toLocaleString("pt-BR", {maximumFractionDigits: 0})); };
const num = (n, a, b) => n.toLocaleString("pt-BR") + " " + (n === 1 ? a : b);
const REDS = ["#8f2f2f", "#b34a48", "#c4605e", "#d07c7a", "#d99795"], BLUES = ["#42527f", "#6379b8", "#7f92c8", "#98a8d4", "#aebbdd"], GREENS = ["#2f6b40", "#3f8652", "#63a174", "#83b592", "#9cc4a8"];
const shade = (ramp, i) => ramp[Math.min(i, ramp.length - 1)];

async function api(path, q) {
  const r = await fetch(path + "?" + new URLSearchParams(q)), j = await r.json();
  if (!r.ok) throw new Error(j.error);
  return j;
}
async function post(path, body) {
  let r;
  try { r = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}); } catch (e) { throw new Error("Sem resposta do servidor. Ele ainda está rodando?"); }
  const j = await r.json();
  if (!r.ok) throw new Error(j.error);
  return j;
}
const nice = v => { const p = 10 ** Math.floor(Math.log10(v)), f = v / p; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p; };
const topRound = (x, y, w, t, r) => t <= 0 ? "" : `M${x} ${y + t}V${y + Math.min(r, t)}Q${x} ${y} ${x + r} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + Math.min(r, t)}V${y + t}Z`;
// The side panel as a menu on a narrow screen: Escape, the backdrop or a choice closes it, and focus goes back.
function menu() {
  const root = document.documentElement, rest = [...document.querySelectorAll("main, .top")];
  const set = (on, back) => { root.classList.toggle("menu", on); $("menu").setAttribute("aria-expanded", String(on)); for (const x of rest) x.inert = on; if (on) $("shut").focus(); else if (back) $("menu").focus(); };
  $("menu").addEventListener("click", () => set(true));
  for (const x of [$("shut"), $("scrim")]) x.addEventListener("click", () => set(false, true));
  addEventListener("keydown", e => { if (e.key === "Escape" && root.classList.contains("menu")) set(false, true); });
  $("side").addEventListener("click", e => { if (e.target.closest("a, .reset") && root.classList.contains("menu")) set(false); });
  matchMedia("(min-width: 1041px)").addEventListener("change", e => { if (e.matches) set(false); });
}
let seen = null;
function follow() {  // marks in the panel the section being read
  if (seen) seen.disconnect();
  seen = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) for (const a of $("nav").children) a.getAttribute("href") === "#" + e.target.id ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"); }, {rootMargin: "-25% 0px -70% 0px"});
  for (const x of $("main").querySelectorAll("section[id]")) seen.observe(x);
}
