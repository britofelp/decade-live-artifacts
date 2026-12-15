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
// ---------------------------------------------------------------- language: the sentences, the formats and the selector
// TEXTS comes from /texts.js, which the server makes from texts/pt.json and texts/en.json. A missing key is an error, not a
// blank. texts.py has the same formats for text built in Python; tests/test_texts.py runs both and compares them.
let LANG = "pt";  // until language() runs; /app does not call it yet and is in Portuguese
const NBSP = " ";
function T(key, values) {  // the sentence in pieces, so that a {name} can be an element
  const s = TEXTS[LANG][key];
  if (s === undefined) throw new Error("no text: " + key);
  return s.split(/\{(\w+)\}/).map((x, i) => { if (i % 2 === 0) return x; if (!values || values[x] === undefined) throw new Error("no value: " + key + " " + x); return values[x]; });
}
const t = (key, values) => T(key, values).join("");
const many = (key, n, values) => T(`${key}.${n === 1 ? "one" : "other"}`, {n: number(n), ...values});
function number(v, digits = 0) {  // half up
  const p = 10 ** digits, units = Math.floor(+(Math.abs(v) * p).toFixed(6) + .5);
  return (v < 0 && units ? "−" : "") + (units / p).toLocaleString(LANG === "pt" ? "pt-BR" : "en-US", {minimumFractionDigits: digits, maximumFractionDigits: digits});
}
const coin = c => c + (LANG === "pt" ? NBSP : "");
const brl = c => (c < 0 ? "−" : "") + coin("R$") + number(Math.abs(c) / 100, 2);
const usd = (v, digits = 3) => v > 0 && v < 10 ** -digits ? t("format.under", {x: coin("US$") + number(10 ** -digits, digits)}) : coin("US$") + number(v, v ? digits : 0);
const n1 = x => number(x, 1);
const pct = x => n1(100 * x) + "%";
const pct0 = x => x > 0 && x < .01 ? "<1%" : number(100 * x) + "%";
const plus = (v, f) => (v > 0 ? "+" : "") + f(v);
const monthOf = m => t("format.months").split(" ")[+m.slice(5, 7) - 1];
const cap = t => t[0].toUpperCase() + t.slice(1);
const mon = m => cap(monthOf(m).slice(0, 3));
const monY = m => LANG === "pt" ? mon(m).toLowerCase() + "/" + m.slice(0, 4) : mon(m) + " " + m.slice(0, 4);
const monthL = m => monthOf(m) + (LANG === "pt" ? " de " : " ") + m.slice(0, 4);
const date = d => LANG === "pt" ? d.slice(0, 10).split("-").reverse().join("/") : +d.slice(8, 10) + " " + mon(d) + " " + d.slice(0, 4);
const day = d => +d.slice(8, 10) + " " + (LANG === "pt" ? mon(d).toLowerCase() : mon(d));
const secs = v => t("format.seconds", {n: number(v)}).replace(/ /g, NBSP);
function axis(c) {
  const v = Math.abs(c) / 100, [size, key] = v >= 1e6 ? [1e6, "format.million"] : v >= 1e3 ? [1e3, "format.thousand"] : [1, null], x = number(v / size, key ? 1 : 0);
  return (c < 0 ? "−" : "") + coin("R$") + (key ? x.replace(/[.,]0$/, "") + (LANG === "pt" ? NBSP : "") + t(key) : x);
}
const num = (n, a, b) => number(n) + " " + (n === 1 ? a : b);
// Elements that only show a sentence carry its key: data-t for the text, data-v for its values, data-t-x for an attribute x.
function relabel() {
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = t(el.dataset.t, JSON.parse(el.dataset.v || "{}"));
  for (const a of ["aria-label", "placeholder"]) for (const el of document.querySelectorAll(`[data-t-${a}]`)) el.setAttribute(a, t(el.getAttribute("data-t-" + a)));
}
// The PT | EN selector, in every [data-lang] of the page. draw runs now and after each change; the choice stays in this browser.
// With no choice saved it is English for everyone: the browser's own language is not looked at.
function language(draw) {
  const saved = () => { try { return localStorage.getItem("lang") === "pt" ? "pt" : "en"; } catch (e) { return "en"; } };
  const set = l => {
    LANG = l; document.documentElement.lang = l === "pt" ? "pt-BR" : "en";
    const spoken = [...document.querySelectorAll("[aria-live=polite]")];  // a conversation is not read out again in the other language
    for (const el of spoken) el.setAttribute("aria-live", "off");
    relabel();
    setTimeout(() => { for (const el of spoken) el.setAttribute("aria-live", "polite"); }, 200);
    for (const b of document.querySelectorAll("[data-lang] button")) b.setAttribute("aria-pressed", String(b.value === l));
    draw();
  };
  for (const box of document.querySelectorAll("[data-lang]")) box.replaceChildren(...["pt", "en"].map(l => h("button", {type: "button", value: l, "data-t-aria-label": "lang." + l, onclick: () => { try { localStorage.setItem("lang", l); } catch (e) { /* not kept, still applied */ } if (l !== LANG) set(l); }}, l.toUpperCase())));
  addEventListener("pageshow", e => { if (e.persisted && saved() !== LANG) set(saved()); });  // back to a page left in the other language
  set(saved());
}
const REDS = ["#8f2f2f", "#b34a48", "#c4605e", "#d07c7a", "#d99795"], BLUES = ["#42527f", "#6379b8", "#7f92c8", "#98a8d4", "#aebbdd"], GREENS = ["#2f6b40", "#3f8652", "#63a174", "#83b592", "#9cc4a8"];
const shade = (ramp, i) => ramp[Math.min(i, ramp.length - 1)];

async function ask(path, o) {  // the server answers its own errors in the language of the page
  try { return await fetch(path, {...o, headers: {...(o || {}).headers, "X-Lang": LANG}}); } catch (e) { throw new Error(t("error.server")); }
}
async function api(path, q) {
  const r = await ask(path + "?" + new URLSearchParams(q)), j = await r.json();
  if (!r.ok) throw new Error(j.error);
  return j;
}
async function post(path, body) {
  const r = await ask(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}), j = await r.json();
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
