"""Web UI, served on this machine only: / the opening, /app one person at one month, /explore the engines compared.
Standard library; opening a page never calls a model.

  python3 prototype/ui.py                 # http://127.0.0.1:8765
  python3 prototype/ui.py --port 9000
  python3 prototype/ui.py --model claude  # the two boxes that take free text may call Claude, only on submit
  python3 prototype/ui.py --reset         # throw the UI's copies (and the answers in them) away and start again

On first use runs/u<N>/store.sqlite is copied to runs/ui/u<N>/store.sqlite without the demonstration corrections
(report.without). Only that copy is ever written to: an answer typed on the page never reaches the main store.
Requests in free text go through corrections.propose on a copy of that store that stops at the month shown; the call, the
prompt and the proposal are then kept in the UI's store with that month. They apply only after Confirmar, and only as
previewed: if something changed since, the page shows a new preview. An answer that is a category name applies at once.
Months added to the main store later are brought into the copy when the page is loaded; the person's corrections keep
their months (App._sync).
The button at the top puts one person back to the original: the changed copy is kept beside it as snapshot-<n>.sqlite, so
the reset can be undone, and a new copy is made from the main store.
The product's data is in ui_data.py and its page in ui.html; the opening is home.html; the exploration is explore.py and
explore.html, and reads saved results only, never a person's copy. page.css and page.js are shared by the three.
Addresses from before the opening existed (/?u=1&m=2026-04) forward to /app.

Safety: bound to 127.0.0.1; every request needs a localhost Host header (DNS rebinding); a POST also needs the page's own
Origin and a JSON body. The holder's details are read from the export into memory, as in run.py, so names are masked the
same way; without the export the page is refused rather than shown unmasked.
"""
import argparse
import collections
import http.server
import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
import threading
from urllib.parse import parse_qs, quote, urlencode, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import asking  # noqa: E402
import chat  # noqa: E402
import corrections  # noqa: E402
import decisions as dec  # noqa: E402
import explore  # noqa: E402
import followup  # noqa: E402
import helping  # noqa: E402
import live  # noqa: E402
import pointing  # noqa: E402
import privacy as pv  # noqa: E402
import questions  # noqa: E402
import report  # noqa: E402
import reuse  # noqa: E402
import texts  # noqa: E402
import ui_data as ud  # noqa: E402
from llm import ClaudeCodeClient, FakeClient  # noqa: E402
from run import ROOT, find_export  # noqa: E402

MAX_BODY = 8192
MAX_VIEWS = 8  # each holds a copy of the store in memory
PAGES = {"/": "home.html", "/app": "ui.html", "/explore": "explore.html"}
ASSETS = {"/page.css": "text/css; charset=utf-8", "/page.js": "text/javascript; charset=utf-8"}


class Missing(Exception):
    """This user cannot be shown yet; (what is missing, the command to run)."""


class _Waiting:
    """The model client as the engine sees it. While a call is out, other requests for the page may be served; the holder's
    words are loaded again before the engine goes on, since another person may have been shown meanwhile."""

    def __init__(self, app, n):
        self.app, self.n = app, n

    def call(self, *a):
        self.app.lock.release()
        try:
            return self.app.client.call(*a)
        finally:
            self.app.lock.acquire()
            self.app._holder(self.n)


class App:
    def __init__(self, runs_root, data_root, export_dir=None, ui_root=None, client=None, model="none"):
        self.runs_root, self.data_root, self.export_dir = runs_root, data_root, export_dir
        self.ui_root = ui_root or os.path.join(runs_root, "ui")
        self.client, self.model, self.asking = client, model, threading.Lock()
        self.lock = threading.Lock()  # one request at a time: the holder's denylist is a module global
        self.views, self.late, self.holder_of = collections.OrderedDict(), {}, None
        # real calls, or the benchmark's stand-in when the page itself runs on a fake model
        cases = live.BenchmarkCases("claude", client.budget_path) if model == "claude" and hasattr(client, "budget_path") else live.BenchmarkCases("fake:good")
        self.live = explore.LiveTest(client, model, self.asking, os.path.join(runs_root, "live"), cases)
        self.synced, self.notice = {}, {}  # per user: the main store's file stamp last compared, and (key, reason) of what went wrong

    def users(self):
        found = {int(m.group(1)) for m in (re.match(r"^u(\d+)$", d) for d in (
            os.listdir(self.runs_root) if os.path.isdir(self.runs_root) else ())) if m}
        return sorted(found if self.export_dir else found | {1, 2, 3})

    def _path(self, n):
        return os.path.join(self.ui_root, "u%d" % n, "store.sqlite")

    def reset(self):
        for n in self.users():
            shutil.rmtree(os.path.dirname(self._path(n)), ignore_errors=True)
            self._drop(n)

    def _drop(self, n):
        """Forget what was computed for this person: the store changed."""
        for k in [k for k in self.views if k[0] == n]:
            self.views.pop(k).conn.close()

    def _snapshots(self, n):
        """Changed copies kept by earlier resets, oldest first."""
        d = os.path.dirname(self._path(n))
        found = (re.match(r"^snapshot-(\d+)\.sqlite$", f) for f in (os.listdir(d) if os.path.isdir(d) else ()))
        return [os.path.join(d, "snapshot-%d.sqlite" % i) for i in sorted(int(m.group(1)) for m in found if m)]

    def _changes(self, n, store):
        """How many corrections the person made here: those that came with the main store are not theirs to undo."""
        return len(self._own(n, store, tables=("corrections",))["corrections"])

    def _own(self, n, store, *others, **kw):
        main = os.path.join(self.runs_root, "u%d" % n, "store.sqlite")
        src = sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True) if os.path.exists(main) else sqlite3.connect(":memory:")
        try:
            return ud.own_ids(store, src, *others, **kw)
        finally:
            src.close()

    def restore(self, u, undo=False):
        """One person back to the original data, or, with undo, back to the copy the last reset set aside. Nothing is
        deleted but an unchanged copy, so neither direction loses a change."""
        if not self.asking.acquire(blocking=False):  # the call would store its proposal in the copy being set aside
            raise ud.Refused(texts.say("busy.wait"))
        try:
            with self.lock:
                n = self._user(u)
                path, kept = self._path(n), self._snapshots(n)
                store = self._store(n)
                try:
                    changes, talk = self._changes(n, store), bool(chat.thread(store))
                finally:
                    store.close()
                if undo and changes:
                    raise ud.Refused(texts.say("reset.newer"))
                if undo and not kept:
                    raise ud.Refused(texts.say("reset.no_earlier"))
                if not undo and not changes and not talk:
                    raise ud.Refused(texts.say("reset.nothing"))
                if undo:
                    self._keep_calls(n, path, kept[-1])
                    os.replace(kept[-1], path)
                else:
                    last = int(re.search(r"(\d+)\.sqlite$", kept[-1]).group(1)) if kept else 0
                    os.replace(path, os.path.join(os.path.dirname(path), "snapshot-%d.sqlite" % (last + 1)))
                self._drop(n)
                for d in (self.late, self.synced, self.notice):
                    d.pop(n, None)
                return {"status": "restored" if undo else "reset", "changes": changes}
        finally:
            self.asking.release()

    def _keep_calls(self, n, path, kept):
        """The copy an undo drops has no changes, but may hold model calls and messages: they go to the one restored."""
        cur, back = sqlite3.connect(path), sqlite3.connect(kept)
        try:
            dec.migrate(cur)
            dec.migrate(back)
            own = self._own(n, cur)  # all since the reset, even what repeats the kept copy word for word
            corrections._proposals(back)
            last = ud._last(back, "correction_proposals")
            ud.append(cur, back, dict(own, corrections=[]))
            back.execute("UPDATE correction_proposals SET status='discarded' WHERE id>? AND status='proposed'", (last,))
            back.commit()
        finally:
            cur.close()
            back.close()

    def _store(self, n):
        """Connection to the UI's own copy for user n, made on first use from the main store (opened read-only)."""
        main, path = os.path.join(self.runs_root, "u%d" % n, "store.sqlite"), self._path(n)
        cmd = "python3 prototype/run.py --user %d --all-cuts" % n
        if not os.path.exists(path):
            if not os.path.exists(main):
                raise Missing(texts.say("missing.user", user=n), cmd)
            src = sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True)
            try:
                if not src.execute("SELECT 1 FROM sqlite_master WHERE name='sync_log'").fetchone() or not ud.cuts_of(src):
                    raise Missing(texts.say("missing.months", user=n), cmd)
                mem = report.without(src, report.demo_ids(src))
            finally:
                src.close()
            self._save(mem, path)
        self._holder(n)
        conn = sqlite3.connect(path)
        dec.migrate(conn)
        return conn

    def _sync(self, n):
        """Bring months the main store gained since the copy was made. The copy is built again from the main store and the
        person's own corrections, model calls and proposals are appended to it, in order and with their months. Only if
        all the copy took from the main store is still there as it was; otherwise the copy stays and the page says so."""
        main, path = os.path.join(self.runs_root, "u%d" % n, "store.sqlite"), self._path(n)
        if not os.path.exists(main) or not os.path.exists(path):
            return
        stamp = [(s.st_mtime_ns, s.st_size) for s in (os.stat(main + x) for x in ("", "-wal") if os.path.exists(main + x))]
        if self.synced.get(n) == stamp:
            return
        src, ui = sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True), sqlite3.connect(path)
        try:
            if not src.execute("SELECT 1 FROM sqlite_master WHERE name='decisions'").fetchone() or not ud.cuts_of(src):
                return
            new = report.without(src, report.demo_ids(src))
            dec.migrate(ui)
            dec.migrate(new)
            told = ud.bring(ui, new)
            self.notice[n] = None if told in (None, "new") else (told, "")
            if told == "new":
                self._save(new, path)
                self._drop(n)
                self.late.pop(n, None)
            self.synced[n] = stamp
        except sqlite3.OperationalError as e:
            if "locked" in str(e) or "busy" in str(e):  # a run is writing: next page load
                return
            print("U%d: the new months could not be added: %s" % (n, e), file=sys.stderr)
            self.notice[n] = ("sync.failed", str(e))
        finally:
            src.close()
            ui.close()

    @staticmethod
    def _save(mem, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path + ".tmp"):
            os.remove(path + ".tmp")
        tmp = sqlite3.connect(path + ".tmp")
        mem.backup(tmp)
        mem.close()
        dec.init(tmp)  # puts back the triggers that keep the log append-only
        tmp.commit()
        tmp.close()
        os.replace(path + ".tmp", path)

    def _holder(self, n):
        if self.holder_of != n:
            try:
                export = self.export_dir or find_export(self.data_root, n)
            except (OSError, SystemExit):
                raise Missing(texts.say("missing.source", user=n), "")
            pv.load_holder(os.path.join(export, "customer_data.json"))
            self.holder_of = n

    def _view(self, n, cut):
        """(store, view); the caller holds the lock and closes the store. cut may be a month; none or unknown: newest."""
        store = self._store(n)
        cuts = ud.cuts_of(store)
        cut = next((c for c in cuts if cut and c[:7] == cut[:7]), cuts[-1])
        if n not in self.late:
            v = ud.View(store, "U%d" % n, cuts[-1])
            self.late[n] = {e["dkey"]: e["name"] for e in v.rows}
        if (n, cut) not in self.views:
            self.views[(n, cut)] = ud.View(store, "U%d" % n, cut, self.late[n])
            while len(self.views) > MAX_VIEWS:
                self.views.popitem(last=False)[1].conn.close()
        self.views.move_to_end((n, cut))
        return store, self.views[(n, cut)]

    def _user(self, u):
        n = int(u) if str(u).isdigit() else 0
        if n not in self.users():
            raise KeyError("user")
        return n

    def _with(self, u, cut, fn):
        with self.lock:
            store, v = self._view(self._user(u), cut)
            try:
                return fn(store, v)
            finally:
                store.close()

    def page(self, u, cut):
        with self.lock:
            if not self.asking.locked():  # a call under way will write to the copy it read
                self._sync(self._user(u))
        return self._with(u, cut, lambda s, v: self._page(v))

    def detail(self, u, cut, scope, month):
        return self._with(u, cut, lambda s, v: ud.detail(v, scope, month))

    def trace(self, u, cut, row):
        return self._with(u, cut, lambda s, v: ud.trace(v, row))

    def _page(self, v):
        n = int(v.user[1:])
        store = self._store(n)
        try:
            changes, talk, cost = self._changes(n, store), chat.thread(store), chat.cost(store, v.cut)
        finally:
            store.close()
        page = ud.page(v)
        if page["requests"]:
            page["requests"].update(cost)
        return dict(page, users=self.users(), model=self.model, changes=changes, chat=talk, notice=texts.say(self.notice[n][0], why=self.notice[n][1]) if self.notice.get(n) else None,
                    undo=not changes and bool(self._snapshots(n)))

    def _fresh(self, n, cut):
        """The view again after something was stored for this person."""
        self._drop(n)
        store, v = self._view(n, cut)
        store.close()
        return v

    def answer(self, u, cut, ref, text, create=False, choices=()):
        """A category name applies at once. Anything else is a proposal about that payee, or, with the model off, a refusal
        that offers to create a category with exactly that name."""
        def go(store, v):
            before = ud.unexplained(v)["both"]
            done = ud.answer(store, v, ref, text, create)
            if not done:
                return None
            v2 = self._fresh(self._user(u), v.cut)
            return {"status": "applied", "page": self._page(v2), "ref": ref, "label": v2.label(done[0]), "new": done[1],
                    "before": before, "after": ud.unexplained(v2)["both"]}
        out = self._with(u, cut, go)
        if out:
            return out
        text = ud.clean_answer(text)
        if self.client is None:
            out = {"status": "refused", "code": "no_model", "reason": texts.say("answer.no_model")}
        else:
            out = self.ask(u, cut, text, choices, ref)
        new = out["status"] == "refused" and self._with(u, cut, lambda s, v: ud.can_create(v, text))
        return dict(out, create=text if new else None)

    def ask(self, u, cut, text, choices=(), ref=None, chosen=None):
        """One request in free text -> proposal, question or refusal. With ref it can only be about that question's payee."""
        if not self.asking.acquire(blocking=False):
            return {"status": "refused", "code": "busy", "reason": texts.say("busy.already")}
        try:
            with self.lock:
                n = self._user(u)
                store, v = self._view(n, cut)
                try:
                    cut, about = v.cut, ud.target(store, v, ref)[1] if ref else None
                    client = _Waiting(self, n) if self.client else None
                    if not (ref or choices or chosen):  # about this chat, or about the answer before it: no model call
                        topic = helping.topic_of(text)
                        r = helping.reply(v, topic) if topic else followup.reply(store, v, cut, text, chat.turns(store))
                        if r:
                            return r
                    turns = [] if ref else chat.turns(store)
                    before, by_model = chat.asked_before(store)
                    fix = None if ref else pointing.reply(store, v, text, choices, chosen, turns, before)  # "fix that transfer": which one?
                    if fix and fix["status"] != "chosen":
                        return fix
                    chosen = fix["option"] if fix else chosen
                    kept = None if ref else reuse.Kept(store, cut)
                    r = ud.propose(store, cut, text, client, choices, about, questions=not ref, turns=turns, kept=kept,
                                   chosen=chosen, again=not ref and (bool(choices) or bool(chosen) or by_model))
                    if r["status"] in ("question", "no_answer"):
                        again, v = self._view(n, cut)  # another request may have dropped it during the call
                        again.close()
                        return questions.answer(store, v, text, r, client, kept)
                finally:
                    store.close()
                store, v = self._view(n, cut)  # another request may have dropped the view during the call
                try:
                    if r["status"] == "help":
                        return helping.reply(v, r["topic"], r["id"])
                    lost = r.get("code") == "model_refused" and r["reason"] == texts.say("refuse.other") or r["status"] == "unclear" and not r["options"]
                    if lost and not ref:
                        fix = pointing.reply(store, v, text, choices, chosen, turns, before, sure=False)
                        if fix and fix["status"] != "chosen":
                            return fix
                    if r["status"] == "unclear":
                        return asking.question(v, r)
                    return ud.reply_json(v, r, store)
                finally:
                    store.close()
        finally:
            self.asking.release()

    def chat(self, u, cut, text, after=None, choice=None):
        """One message of the conversation, stored with its reply. after, choice: the answer to a "which one?"; that
        request goes on where it stopped, about the month it was typed in. -> the conversation"""
        choices, n, chosen, typed = [], self._user(u), None, text
        if after is not None:
            cut, text, choices, offered = self._with(u, cut, lambda s, v: chat.waiting(s, after))
            if choice not in offered:
                raise ud.Refused(texts.say("which.pick"))
            choices = choices + [choice]
            chosen = self._with(u, cut, lambda s, v: chat.picked(s, after, choice))
        text = " ".join(str(text or "").split())
        if after is None and text:  # typed under "which one?" or "what should it be?" instead of picking
            cut, text, choices, chosen = self._with(u, cut, lambda s, v: chat.goes_on(s, v, text))
        if not text:
            raise ud.Refused(texts.say("chat.empty"))
        if len(text) > 1000:
            raise ud.Refused(texts.say("chat.too_long"))
        cut, lang = self._with(u, cut, lambda s, v: v.cut), texts.language_of(text) or helping.tongue(text) or texts.now()
        with texts.use(lang):  # the reply is in the language of the message, whatever the page is in
            try:
                if choice == asking.OTHER:  # they say it again in their own words, and are not asked a second time
                    r = {"status": "no_answer", "reason": texts.say(self._with(u, cut, lambda s, v: chat.in_own_words(s, after))), "reworded": True}
                else:
                    r = self.ask(u, cut, text, [c for c in choices if not c.startswith("=")], chosen=chosen)
            except ud.Refused as e:
                r = {"status": "refused", "reason": str(e)}
            r = self._with(u, cut, lambda s, v: helping.after_refusal(v, r))  # and what can be done next
        r["lang"] = lang
        if r.get("code") == "busy":
            raise ud.Refused(texts.say("busy.already"))
        if r["status"] == "proposed" and "?" in text and r.get("kind") != "view":  # "can you make a view?" is no mistake
            r["asked"] = True
        with self.lock:
            store, v = self._view(n, cut)
            try:
                chat.add(store, v, text, r, choices, after, typed)
                return {"chat": chat.thread(store)}
            finally:
                store.close()

    def clear(self, u):
        """Empty the conversation only. Corrections, views and the record of model calls stay."""
        if not self.asking.acquire(blocking=False):
            raise ud.Refused(texts.say("busy.wait"))
        try:
            return self._with(u, None, lambda s, v: chat.clear(s) or {"chat": []})
        finally:
            self.asking.release()

    def decide(self, u, pid, tok, yes):
        """Confirm or discard a proposal of this person. It applies at the month it was made for, whatever is on screen.
        If another change was stored since its preview, nothing applies and the new preview is returned instead."""
        with self.lock:
            n = self._user(u)
            store = self._store(n)
            try:
                if not yes:
                    ud.discard(store, pid, tok)
                    return {"status": "discarded"}
                cut, again = ud.confirm(store, pid, tok)
                if again:
                    s, v = self._view(n, cut)
                    s.close()
                    with texts.use(chat.lang_of(store, pid)):
                        again = ud.reply_json(v, again, store)
                    chat.renew(store, pid, again)
                    return again
            finally:
                store.close()
            self._drop(n)
            return {"status": "confirmed", "cut": cut}


def handler(app):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version, sys_version = "ui", ""
        timeout = 30

        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8", csp="default-src 'none'", location=None):
            b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            for k, v in (("Content-Type", ctype), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"),
                         ("Content-Security-Policy", csp + "; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"),
                         ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                         ("Cross-Origin-Resource-Policy", "same-origin")):
                self.send_header(k, v)
            if location:
                self.send_header("Location", location)
            try:
                self.end_headers()
                self.wfile.write(b)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True  # the tab was closed; what was made is already saved

        def _page(self, name: str) -> None:
            nonce = secrets.token_urlsafe(16)
            with open(os.path.join(HERE, name), encoding="utf-8") as f:
                html = f.read().replace("{{nonce}}", nonce)
            self._send(200, html.encode("utf-8"), "text/html; charset=utf-8",
                       "default-src 'none'; script-src 'nonce-%s'; style-src 'nonce-%s'; connect-src 'self'; "
                       "img-src data:" % (nonce, nonce))

        def _host_ok(self):
            port = self.server.server_address[1]
            return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)

        def _say(self, key: str) -> str:
            """One of the server's own sentences, in the language the page says it is in."""
            with texts.use(self.headers.get("X-Lang")):
                return texts.say(key)

        def _run(self, fn):
            try:
                with texts.use(self.headers.get("X-Lang")):
                    out = fn()
                self._send(200, out)
            except Missing as e:
                self._send(200, {"missing": {"text": e.args[0], "command": e.args[1]}, "users": app.users()})
            except explore.Refused as e:
                self._send(422, {"error": self._say(str(e))})
            except ud.Refused as e:
                self._send(422, {"error": str(e)})
            except (KeyError, IndexError):
                self._send(404, {"error": self._say("error.not_found")})
            except Exception as e:  # the type only: a message could carry data
                sys.stderr.write("ui: %s\n" % type(e).__name__)
                self._send(500, {"error": self._say("error.internal")})

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, {"error": self._say("error.host")})
            url = urlsplit(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            u, m = q.get("u", ""), q.get("m")
            old = {k: v for k, v, ok in (("u", u, r"\d{1,4}"), ("m", m or "", r"\d{4}-\d{2}")) if re.fullmatch(ok, v, re.ASCII)}
            if url.path == "/" and old:
                return self._send(302, b"", "text/plain; charset=utf-8", location="/app?" + urlencode(old))
            if url.path in PAGES:
                return self._page(PAGES[url.path])
            if url.path in ASSETS:
                with open(os.path.join(HERE, url.path[1:]), "rb") as f:
                    return self._send(200, f.read(), ASSETS[url.path])
            if url.path == "/texts.js":
                return self._send(200, ("const TEXTS = %s;" % json.dumps(texts.TEXTS)).encode("utf-8"), ASSETS["/page.js"])
            if url.path == "/api/home":
                return self._run(lambda: {"users": app.users(), "model": app.model})
            if url.path == "/api/explore":
                return self._run(lambda: dict(explore.page(), live=app.live.status()))
            if url.path == "/api/page":
                return self._run(lambda: app.page(u or app.users()[0], m))
            if url.path == "/api/detail":
                return self._run(lambda: app.detail(u, m, q.get("scope", ""), q.get("month")))
            if url.path == "/api/trace":
                return self._run(lambda: app.trace(u, m, q.get("row", "")))
            return self._send(404, {"error": self._say("error.not_found")})

        def do_POST(self):
            self.close_connection = True
            origin = self.headers.get("Origin")
            if not self._host_ok() or origin != "http://" + self.headers["Host"]:
                return self._send(403, {"error": self._say("error.origin")})
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return self._send(415, {"error": self._say("error.json")})
            size = self.headers.get("Content-Length") or ""
            if not size.isdigit() or int(size) > MAX_BODY:
                return self._send(413, {"error": self._say("error.too_big")})
            try:
                d = json.loads(self.rfile.read(int(size)).decode("utf-8"))
                path = urlsplit(self.path).path
                kind = {"/api/answer": {"u", "m", "ref", "text"}, "/api/chat": {"u", "m", "text"}, "/api/pick": {"u", "m", "after", "choice"}, "/api/clear-chat": {"u"},
                        "/api/confirm": {"u", "id", "token"}, "/api/discard": {"u", "id", "token"},
                        "/api/reset": {"u"}, "/api/undo-reset": {"u"}, "/api/route": {"text"},
                        "/api/live/estimate": {"case", "engine"}, "/api/live/run": {"token"}}.get(path)
                if kind is None:
                    return self._send(404, {"error": self._say("error.not_found")})
                assert isinstance(d, dict) and kind <= set(d)
                assert not path.startswith("/api/live/") or kind == set(d)  # no text and no code for the live test
                assert all(isinstance(d[k], (str, int)) for k in kind)
                choices = d.get("choices", [])
                assert isinstance(choices, list) and len(choices) <= 10 and all(isinstance(c, str) for c in choices)
                if "id" in kind:
                    assert type(d["id"]) is int
            except (ValueError, KeyError, TypeError, AssertionError):
                return self._send(400, {"error": self._say("error.invalid")})
            if path == "/api/route":
                return self._run(lambda: explore.route(str(d["text"])))
            if path == "/api/live/estimate":
                return self._run(lambda: app.live.estimate(str(d["case"]), str(d["engine"])))
            if path == "/api/live/run":
                return self._run(lambda: app.live.run(str(d["token"])))
            if path == "/api/answer":
                return self._run(lambda: app.answer(d["u"], str(d["m"]), str(d["ref"]), str(d["text"]), d.get("create") is True,
                                                    choices))
            if path in ("/api/reset", "/api/undo-reset"):
                return self._run(lambda: app.restore(d["u"], path == "/api/undo-reset"))
            if path == "/api/chat":
                return self._run(lambda: app.chat(d["u"], str(d["m"]), str(d["text"])))
            if path == "/api/pick":
                return self._run(lambda: app.chat(d["u"], str(d["m"]), "", int(d["after"]) if str(d["after"]).isdigit() else 0, str(d["choice"])))
            if path == "/api/clear-chat":
                return self._run(lambda: app.clear(d["u"]))
            return self._run(lambda: app.decide(d["u"], d["id"], str(d["token"]), path == "/api/confirm"))
    return Handler


def serve(app, port):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler(app))
    srv.daemon_threads = True
    return srv


def main(argv=None):
    ap = argparse.ArgumentParser(description="Web UI over the stores in runs/ (a copy is used)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--reset", action="store_true", help="recreate the UI's copies; answers given on the page are lost")
    ap.add_argument("--runs-root", default=os.path.join(ROOT, "runs"))
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--export-dir", help="override the export directory (synthetic fixtures)")
    ap.add_argument("--ui-root", help="where the page keeps its copies and answers (default: ui/ in the runs root)")
    ap.add_argument("--model", default="none", help="none (default, free), claude, or fake:<fixture.json>; used only by the two "
                    "boxes that take free text, on submit")
    a = ap.parse_args(argv)
    client = None
    if a.model == "claude":
        client = ClaudeCodeClient(os.path.join(a.runs_root, "model_budget.json"))  # shared limit: see llm.py
    elif a.model.startswith("fake:"):
        client = FakeClient(a.model[5:])
    elif a.model != "none":
        ap.error("--model is none, claude or fake:<fixture>")
    app = App(a.runs_root, a.data_root, a.export_dir, a.ui_root, client, a.model.split(":")[0])
    if a.reset:
        app.reset()
    try:
        srv = serve(app, a.port)
    except OSError:
        raise SystemExit("port %d is in use: try --port %d" % (a.port, a.port + 1))
    print("http://127.0.0.1:%d   (Ctrl+C to stop)" % srv.server_address[1], flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
