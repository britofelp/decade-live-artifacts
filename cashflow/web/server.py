"""Web UI, served on this machine only: / the opening, /app one person at one month, /explore the
engines compared. Standard library; opening a page never calls a model.

  python3 -m cashflow.web.server                 # http://127.0.0.1:8765
  python3 -m cashflow.web.server --port 9000
  python3 -m cashflow.web.server --model claude
      # the two boxes that take free text may call Claude, only on submit
  python3 -m cashflow.web.server --reset
      # throw the UI's copies (and the answers in them) away and start again

On first use the store in storage/ (work/ if a run made one, else main/) is copied to
storage/page/u<N>/store.sqlite without the demonstration corrections (report.without). Only that
copy is ever written to: an answer typed on the page never reaches the main store. Requests in free
text go through corrections.propose on a copy of that store that stops at the month shown; the call,
the prompt and the proposal are then kept in the UI's store with that month. They apply only after
Confirmar, and only as previewed: if something changed since, the page shows a new preview. An
answer that is a category name applies at once. Months added to the main store later are brought
into the copy when the page is loaded; the person's corrections keep their months (App._sync). The
button at the top puts one person back to the original: the changed copy is kept beside it as
snapshot-<n>.sqlite, so the reset can be undone, and a new copy is made from the main store. The
product's data is in ui_data.py and its page in ui.html; the opening is home.html; the exploration
is explore.py and explore.html, and reads saved results only, never a person's copy. page.css and
page.js are shared by the three. Addresses from before the opening existed (/?u=1&m=2026-04) forward
to /app.

Safety: bound to 127.0.0.1; every request needs a localhost Host header (DNS rebinding); a POST also
needs the page's own Origin and a JSON body. The holder's details are read from the export into
memory, as in cli.py, so names are masked the same way; without the export the page is refused
rather than shown unmasked."""

from __future__ import annotations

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
from collections.abc import Callable
from typing import Any, cast
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from cashflow import llm, paths
from cashflow.analyse import oneoff, report
from cashflow.chat import (
    asking,
    conversation,
    followup,
    helping,
    pointing,
    questions,
    reuse,
    steps,
)
from cashflow.cli import find_export
from cashflow.decide import corrections
from cashflow.decide import decisions as dec
from cashflow.decide import privacy as pv
from cashflow.engines import live
from cashflow.llm import ClaudeCodeClient, FakeClient
from cashflow.util import Json
from cashflow.web import explore, texts
from cashflow.web import ui_data as ud

HERE = os.path.dirname(os.path.abspath(__file__))

MAX_BODY = 8192
MAX_VIEWS = 8  # each holds a copy of the store in memory
PAGES = {"/": "home.html", "/app": "ui.html", "/explore": "explore.html"}
ASSETS = {"/page.css": "text/css; charset=utf-8", "/page.js": "text/javascript; charset=utf-8"}


class Missing(Exception):
    """This user cannot be shown yet; (what is missing, the command to run)."""


class _Waiting:
    """The model client as the engine sees it. While a call is out, other requests for the page may
    be served; the holder's words are loaded again before the engine goes on, since another person
    may have been shown meanwhile."""

    def __init__(self, app: App, n: int, client: llm.Client) -> None:
        self.app, self.n, self.client = app, n, client

    def call(self, model: str, system: str, prompt: str) -> llm.Reply:
        self.app.lock.release()
        try:
            return self.client.call(model, system, prompt)
        finally:
            self.app.lock.acquire()
            self.app._holder(self.n)


class App:
    def __init__(
        self,
        folders: paths.Folders,
        data_root: str,
        export_dir: str | None = None,
        ui_root: str | None = None,
        client: llm.Client | None = None,
        model: str = "none",
    ) -> None:
        self.folders, self.data_root, self.export_dir = folders, data_root, export_dir
        self.ui_root = ui_root or folders.page
        self.client, self.model, self.asking = client, model, threading.Lock()
        self.working: dict[int, list[steps.Log]] = {}  # per user: the messages being answered
        # one request at a time: the holder's denylist is a module global
        self.lock = threading.Lock()
        self.views: collections.OrderedDict[tuple[int, str], ud.View] = collections.OrderedDict()
        self.late: dict[int, dict[str, str]] = {}  # per user: the names as of the newest month
        self.holder_of: int | None = None
        # real calls, or the benchmark's stand-in when the page itself runs on a fake model
        cases = (
            live.BenchmarkCases("claude", client.budget_path)
            if model == "claude" and isinstance(client, ClaudeCodeClient)
            else live.BenchmarkCases("fake:good")
        )
        self.live = explore.LiveTest(
            client, model, self.asking, os.path.join(folders.outputs, "live"), cases
        )
        # per user: the main store's file stamp last compared, and (key, reason) of what went wrong
        self.synced: dict[int, list[tuple[int, int]]] = {}
        self.notice: dict[int, tuple[str, str] | None] = {}

    def users(self) -> list[int]:
        found = self.folders.users()
        return sorted(found if self.export_dir else found | {1, 2, 3})

    def _path(self, n: int) -> str:
        return os.path.join(self.ui_root, "u%d" % n, "store.sqlite")

    def reset(self) -> None:
        for n in self.users():
            shutil.rmtree(os.path.dirname(self._path(n)), ignore_errors=True)
            self._drop(n)

    def _drop(self, n: int) -> None:
        """Forget what was computed for this person: the store changed."""
        for k in [k for k in self.views if k[0] == n]:
            self.views.pop(k).conn.close()

    def _snapshots(self, n: int) -> list[str]:
        """Changed copies kept by earlier resets, oldest first."""
        d = os.path.dirname(self._path(n))
        found = (
            re.match(r"^snapshot-(\d+)\.sqlite$", f)
            for f in (os.listdir(d) if os.path.isdir(d) else ())
        )
        return [
            os.path.join(d, "snapshot-%d.sqlite" % i)
            for i in sorted(int(m.group(1)) for m in found if m)
        ]

    def _changes(self, n: int, store: sqlite3.Connection) -> int:
        """How many corrections the person made here: those that came with the main store are not
        theirs to undo."""
        return len(self._own(n, store, tables=("corrections",))["corrections"])

    def _own(
        self, n: int, store: sqlite3.Connection, *others: Any, **kw: Any
    ) -> dict[str, list[int]]:
        main = self.folders.newest(n)
        src = (
            sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True)
            if os.path.exists(main)
            else sqlite3.connect(":memory:")
        )
        try:
            return ud.own_ids(store, src, *others, **kw)
        finally:
            src.close()

    def restore(self, u: int | str, undo: bool = False) -> Json:
        """One person back to the original data, or, with undo, back to the copy the last reset set
        aside. Nothing is deleted but an unchanged copy, so neither direction loses a change."""
        # the call would store its proposal in the copy being set aside
        if not self.asking.acquire(blocking=False):
            raise ud.Refused(texts.say("busy.wait"))
        try:
            with self.lock:
                n = self._user(u)
                path, kept = self._path(n), self._snapshots(n)
                store = self._store(n)
                try:
                    changes, talk = self._changes(n, store), bool(conversation.thread(store))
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
                    number = re.search(r"(\d+)\.sqlite$", kept[-1]) if kept else None
                    last = int(number.group(1)) if number else 0
                    os.replace(
                        path, os.path.join(os.path.dirname(path), "snapshot-%d.sqlite" % (last + 1))
                    )
                self._drop(n)
                self.late.pop(n, None)
                self.synced.pop(n, None)
                self.notice.pop(n, None)
                return {"status": "restored" if undo else "reset", "changes": changes}
        finally:
            self.asking.release()

    def _keep_calls(self, n: int, path: str, kept: str) -> None:
        """The copy an undo drops has no changes, but may hold model calls and messages: they go to
        the one restored."""
        cur, back = sqlite3.connect(path), sqlite3.connect(kept)
        try:
            dec.migrate(cur)
            dec.migrate(back)
            # all since the reset, even what repeats the kept copy word for word
            own = self._own(n, cur)
            corrections._proposals(back)
            last = ud._last(back, "correction_proposals")
            ud.append(cur, back, dict(own, corrections=[]))
            back.execute(
                "UPDATE correction_proposals SET status='discarded' WHERE id>? AND "
                "status='proposed'",
                (last,),
            )
            back.commit()
        finally:
            cur.close()
            back.close()

    def _store(self, n: int) -> sqlite3.Connection:
        """Connection to the UI's own copy for user n, made on first use from the main store (opened
        read-only)."""
        main, path = self.folders.newest(n), self._path(n)
        cmd = "python3 -m cashflow --user %d --all-cuts" % n
        if not os.path.exists(path):
            if not os.path.exists(main):
                raise Missing(texts.say("missing.user", user=n), cmd)
            src = sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True)
            try:
                if not src.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='sync_log'"
                ).fetchone() or not ud.cuts_of(src):
                    raise Missing(texts.say("missing.months", user=n), cmd)
                mem = report.without(src, report.demo_ids(src))
            finally:
                src.close()
            self._save(mem, path)
        self._holder(n)
        conn = sqlite3.connect(path)
        dec.migrate(conn)
        return conn

    def _sync(self, n: int) -> None:
        """Bring months the main store gained since the copy was made. The copy is built again from
        the main store and the person's own corrections, model calls and proposals are appended to
        it, in order and with their months. Only if all the copy took from the main store is still
        there as it was; otherwise the copy stays and the page says so."""
        main, path = self.folders.newest(n), self._path(n)
        if not os.path.exists(main) or not os.path.exists(path):
            return
        stamp = [
            (s.st_mtime_ns, s.st_size)
            for s in (os.stat(main + x) for x in ("", "-wal") if os.path.exists(main + x))
        ]
        if self.synced.get(n) == stamp:
            return
        src, ui = sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True), sqlite3.connect(path)
        try:
            if not src.execute(
                "SELECT 1 FROM sqlite_master WHERE name='decisions'"
            ).fetchone() or not ud.cuts_of(src):
                return
            new = report.without(src, report.demo_ids(src))
            dec.migrate(ui)
            dec.migrate(new)
            told = ud.bring(ui, new)
            self.notice[n] = None if told in (None, "new") else (str(told), "")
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
    def _save(mem: sqlite3.Connection, path: str) -> None:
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

    def _holder(self, n: int) -> None:
        if self.holder_of != n:
            try:
                export = self.export_dir or find_export(self.data_root, n)
            except (OSError, SystemExit):
                raise Missing(texts.say("missing.source", user=n), "") from None
            pv.load_holder(os.path.join(export, "customer_data.json"))
            oneoff.load_taken(export)
            self.holder_of = n

    def _view(self, n: int, cut: str | None) -> tuple[sqlite3.Connection, ud.View]:
        """(store, view); the caller holds the lock and closes the store. cut may be a month; none
        or unknown: newest."""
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

    def _user(self, u: int | str) -> int:
        n = int(u) if str(u).isdigit() else 0
        if n not in self.users():
            raise KeyError("user")
        return n

    def _with(self, u: int | str, cut: str | None, fn: Callable[..., Any]) -> Any:
        with self.lock:
            store, v = self._view(self._user(u), cut)
            try:
                return fn(store, v)
            finally:
                store.close()

    def page(self, u: int | str, cut: str | None) -> Json:
        with self.lock:
            if not self.asking.locked():  # a call under way will write to the copy it read
                self._sync(self._user(u))
        out: Json = self._with(u, cut, lambda s, v: self._page(v))
        return out

    def detail(self, u: int | str, cut: str | None, scope: str, month: str | None) -> Json:
        out: Json = self._with(u, cut, lambda s, v: ud.detail(v, scope, month))
        return out

    def trace(self, u: int | str, cut: str | None, row: str) -> Json:
        out: Json = self._with(u, cut, lambda s, v: ud.trace(v, row))
        return out

    def _page(self, v: ud.View) -> Json:
        n = int(v.user[1:])
        store = self._store(n)
        try:
            changes, talk, cost = (
                self._changes(n, store),
                conversation.thread(store),
                conversation.cost(store, v.cut),
            )
        finally:
            store.close()
        page = ud.page(v)
        if page["requests"]:
            page["requests"].update(cost)
        wrong = self.notice.get(n)
        return dict(
            page,
            users=self.users(),
            model=self.model,
            changes=changes,
            chat=talk,
            notice=texts.say(wrong[0], why=wrong[1]) if wrong else None,
            undo=not changes and bool(self._snapshots(n)),
        )

    def _fresh(self, n: int, cut: str) -> ud.View:
        """The view again after something was stored for this person."""
        self._drop(n)
        store, v = self._view(n, cut)
        store.close()
        return v

    def answer(
        self,
        u: int | str,
        cut: str | None,
        ref: str,
        text: str,
        create: bool = False,
        choices: list[str] | None = None,
    ) -> Json:
        """A category name applies at once. Anything else is a proposal about that payee, or, with
        the model off, a refusal that offers to create a category with exactly that name."""

        def go(store: sqlite3.Connection, v: ud.View) -> Json | None:
            before = ud.unexplained(v)["both"]
            done = ud.answer(store, v, ref, text, create)
            if not done:
                return None
            v2 = self._fresh(self._user(u), v.cut)
            return {
                "status": "applied",
                "page": self._page(v2),
                "ref": ref,
                "label": v2.label(done[0]),
                "new": done[1],
                "before": before,
                "after": ud.unexplained(v2)["both"],
            }

        out: Json | None = self._with(u, cut, go)
        if out:
            return out
        text = ud.clean_answer(text)
        if self.client is None:
            out = {"status": "refused", "code": "no_model", "reason": texts.say("answer.no_model")}
        else:
            out = self.ask(u, cut, text, choices, ref)
        new = out["status"] == "refused" and self._with(u, cut, lambda s, v: ud.can_create(v, text))
        return dict(out, create=text if new else None)

    def ask(
        self,
        u: int | str,
        cut: str | None,
        text: str,
        choices: list[str] | None = None,
        ref: str | None = None,
        chosen: Json | None = None,
    ) -> Json:
        """One request in free text -> proposal, question or refusal. With ref it can only be about
        that question's payee."""
        choices = choices or []
        if not self.asking.acquire(blocking=False):
            return {"status": "refused", "code": "busy", "reason": texts.say("busy.already")}
        try:
            with self.lock:
                n = self._user(u)
                store, v = self._view(n, cut)
                try:
                    cut, about = v.cut, ud.target(store, v, ref)[1] if ref else None
                    client = _Waiting(self, n, self.client) if self.client else None
                    # about this chat, or about the answer before it: no model call
                    if not (ref or choices or chosen):
                        topic = helping.topic_of(text)
                        r = (
                            helping.reply(v, topic)
                            if topic
                            else followup.reply(store, v, cut, text, conversation.turns(store))
                        )
                        if r:
                            return r
                    # the engine cuts it, after dropping repeats (reuse.context)
                    turns = [] if ref else conversation.turns(store, conversation.SHOWN)
                    before, by_model = conversation.asked_before(store)
                    # "fix that transfer": which one?
                    fix = (
                        None
                        if ref
                        else pointing.reply(
                            store, v, text, choices, chosen, turns[-conversation.TURNS :], before
                        )
                    )
                    if fix and fix["status"] != "chosen":
                        return fix
                    chosen = fix["option"] if fix else chosen
                    kept = None if ref else reuse.Kept(store, cut)
                    r = ud.propose(
                        store,
                        cut,
                        text,
                        client,
                        choices,
                        about,
                        questions=not ref,
                        turns=turns,
                        kept=kept,
                        chosen=chosen,
                        again=not ref and (bool(choices) or bool(chosen) or by_model),
                    )
                    if client and r["status"] in ("question", "no_answer"):
                        # another request may have dropped it during the call
                        again, v = self._view(n, cut)
                        again.close()
                        return questions.answer(store, v, text, r, client, kept)
                finally:
                    store.close()
                # another request may have dropped the view during the call
                store, v = self._view(n, cut)
                try:
                    if r["status"] == "help":
                        return helping.reply(v, r["topic"], r["id"])
                    lost = (
                        r.get("code") == "model_refused"
                        and r["reason"] == texts.say("refuse.other")
                        or r["status"] == "unclear"
                        and not r["options"]
                    )
                    if lost and not ref:
                        fix = pointing.reply(
                            store,
                            v,
                            text,
                            choices,
                            chosen,
                            turns[-conversation.TURNS :],
                            before,
                            sure=False,
                        )
                        if fix and fix["status"] != "chosen":
                            return fix
                    if r["status"] == "unclear":
                        return asking.question(v, r)
                    return ud.reply_json(v, r, store)
                finally:
                    store.close()
        finally:
            self.asking.release()

    def progress(self, u: int | str) -> Json:
        """The step of the message being answered, or nothing. Takes no lock: it is asked while the
        answer is being worked out."""
        logs = self.working.get(self._user(u))
        return logs[-1].now() if logs else {}

    def chat(
        self,
        u: int | str,
        cut: str | None,
        text: str | None,
        after: int | None = None,
        choice: str | None = None,
    ) -> dict[str, list[Json]]:
        """As _chat, with a log of its steps, which the page can follow."""
        n, log = self._user(u), steps.Log()
        # one sent while the reply before it is being saved is the one the page waits for
        logs = self.working.setdefault(n, [])
        logs.append(log)
        try:
            with steps.watch(log):
                steps.on("prepare")
                return self._chat(u, cut, text, after, choice, log)
        finally:
            logs.remove(log)

    def _chat(
        self,
        u: int | str,
        cut: str | None,
        text: str | None,
        after: int | None,
        choice: str | None,
        log: steps.Log,
    ) -> dict[str, list[Json]]:
        """One message of the conversation, stored with its reply. after, choice: the answer to a
        "which one?"; that request goes on where it stopped, about the month it was typed in. -> the
        conversation"""
        choices: list[str] = []
        n, chosen, typed = self._user(u), None, text
        asked, pick = after or 0, choice or ""  # the question, and what was picked
        if after is not None:
            cut, text, choices, offered = self._with(
                u, cut, lambda s, v: conversation.waiting(s, asked)
            )
            if choice not in offered:
                raise ud.Refused(texts.say("which.pick"))
            choices = choices + [pick]
            chosen = self._with(u, cut, lambda s, v: conversation.picked(s, asked, pick))
        text = " ".join(str(text or "").split())
        # typed under "which one?" or "what should it be?" instead of picking
        if after is None and text:
            said = text
            cut, text, choices, chosen = self._with(
                u, cut, lambda s, v: conversation.goes_on(s, v, said)
            )
        if not text:
            raise ud.Refused(texts.say("chat.empty"))
        if len(text) > 1000:
            raise ud.Refused(texts.say("chat.too_long"))
        cut, lang = (
            self._with(u, cut, lambda s, v: v.cut),
            texts.language_of(text) or helping.tongue(text) or texts.now(),
        )
        # the reply is in the language of the message, whatever the page is in
        with texts.use(lang):
            try:
                # they say it again in their own words, and are not asked a second time
                if choice == asking.OTHER:
                    r = {
                        "status": "no_answer",
                        "reason": texts.say(
                            self._with(u, cut, lambda s, v: conversation.in_own_words(s, asked))
                        ),
                        "reworded": True,
                    }
                else:
                    r = self.ask(
                        u, cut, text, [c for c in choices if not c.startswith("=")], chosen=chosen
                    )
            except ud.Refused as e:
                r = {"status": "refused", "reason": str(e)}
            # and what can be done next
            r = self._with(u, cut, lambda s, v: helping.after_refusal(v, r))
        r["lang"] = lang
        if r.get("code") == "busy":
            raise ud.Refused(texts.say("busy.already"))
        # "can you make a view?" is no mistake
        if r["status"] == "proposed" and "?" in text and r.get("kind") != "view":
            r["asked"] = True
        with self.lock:
            steps.on("save")
            store, v = self._view(n, cut)
            try:
                conversation.add(store, v, text, dict(r, log=log.done()), choices, after, typed)
                return {"chat": conversation.thread(store)}
            finally:
                store.close()

    def clear(self, u: int | str) -> Json:
        """Empty the conversation only. Corrections, views and the record of model calls stay."""
        if not self.asking.acquire(blocking=False):
            raise ud.Refused(texts.say("busy.wait"))
        try:
            self._with(u, None, lambda s, v: conversation.clear(s))
            return {"chat": []}
        finally:
            self.asking.release()

    def decide(self, u: int | str, pid: int, tok: str, yes: bool) -> Json:
        """Confirm or discard a proposal of this person. It applies at the month it was made for,
        whatever is on screen. If another change was stored since its preview, nothing applies and
        the new preview is returned instead."""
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
                    with texts.use(conversation.lang_of(store, pid)):
                        again = ud.reply_json(v, again, store)
                    conversation.renew(store, pid, again)
                    return again
            finally:
                store.close()
            self._drop(n)
            return {"status": "confirmed", "cut": cut}


def handler(app: App) -> type[Any]:
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version, sys_version = "ui", ""
        timeout = 30

        def log_message(self, *a: str) -> None:
            pass

        def _send(
            self,
            code: int,
            body: Json | bytes,
            ctype: str = "application/json; charset=utf-8",
            csp: str = "default-src 'none'",
            location: str | None = None,
        ) -> None:
            b = (
                body
                if isinstance(body, bytes)
                else json.dumps(body, ensure_ascii=False).encode("utf-8")
            )
            self.send_response(code)
            for k, v in (
                ("Content-Type", ctype),
                ("Content-Length", str(len(b))),
                ("Cache-Control", "no-store"),
                (
                    "Content-Security-Policy",
                    csp + "; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
                ),
                ("X-Content-Type-Options", "nosniff"),
                ("Referrer-Policy", "no-referrer"),
                ("Cross-Origin-Resource-Policy", "same-origin"),
            ):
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
            self._send(
                200,
                html.encode("utf-8"),
                "text/html; charset=utf-8",
                "default-src 'none'; script-src 'nonce-%s'; style-src 'nonce-%s'; connect-src "
                "'self'; img-src data:" % (nonce, nonce),
            )

        def _host_ok(self) -> bool:
            port = cast(http.server.HTTPServer, self.server).server_port
            return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)

        def _say(self, key: str) -> str:
            """One of the server's own sentences, in the language the page says it is in."""
            with texts.use(self.headers.get("X-Lang")):
                return texts.say(key)

        def _run(self, fn: Callable[..., Any]) -> None:
            try:
                with texts.use(self.headers.get("X-Lang")):
                    out = fn()
                self._send(200, out)
            except Missing as e:
                self._send(
                    200,
                    {"missing": {"text": e.args[0], "command": e.args[1]}, "users": app.users()},
                )
            except explore.Refused as e:
                self._send(422, {"error": self._say(str(e))})
            except ud.Refused as e:
                self._send(422, {"error": str(e)})
            except (KeyError, IndexError):
                self._send(404, {"error": self._say("error.not_found")})
            except Exception as e:  # the type only: a message could carry data
                sys.stderr.write("ui: %s\n" % type(e).__name__)
                self._send(500, {"error": self._say("error.internal")})

        def do_GET(self) -> None:
            if not self._host_ok():
                return self._send(403, {"error": self._say("error.host")})
            url = urlsplit(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            u, m = q.get("u", ""), q.get("m")
            old = {
                k: v
                for k, v, ok in (("u", u, r"\d{1,4}"), ("m", m or "", r"\d{4}-\d{2}"))
                if re.fullmatch(ok, v, re.ASCII)
            }
            if url.path == "/" and old:
                return self._send(
                    302, b"", "text/plain; charset=utf-8", location="/app?" + urlencode(old)
                )
            if url.path in PAGES:
                return self._page(PAGES[url.path])
            if url.path in ASSETS:
                with open(os.path.join(HERE, url.path[1:]), "rb") as f:
                    return self._send(200, f.read(), ASSETS[url.path])
            if url.path == "/texts.js":
                return self._send(
                    200,
                    ("const TEXTS = %s;" % json.dumps(texts.TEXTS)).encode("utf-8"),
                    ASSETS["/page.js"],
                )
            if url.path == "/api/home":
                return self._run(lambda: {"users": app.users(), "model": app.model})
            if url.path == "/api/explore":
                return self._run(lambda: dict(explore.page(), live=app.live.status()))
            if url.path == "/api/page":
                return self._run(lambda: app.page(u or app.users()[0], m))
            if url.path == "/api/progress":
                return self._run(lambda: app.progress(u))
            if url.path == "/api/detail":
                return self._run(lambda: app.detail(u, m, q.get("scope", ""), q.get("month")))
            if url.path == "/api/trace":
                return self._run(lambda: app.trace(u, m, q.get("row", "")))
            return self._send(404, {"error": self._say("error.not_found")})

        def do_POST(self) -> None:
            self.close_connection = True
            origin = self.headers.get("Origin")
            if not self._host_ok() or origin != "http://" + self.headers["Host"]:
                return self._send(403, {"error": self._say("error.origin")})
            if (self.headers.get("Content-Type") or "").split(";")[
                0
            ].strip().lower() != "application/json":
                return self._send(415, {"error": self._say("error.json")})
            size = self.headers.get("Content-Length") or ""
            if not size.isdigit() or int(size) > MAX_BODY:
                return self._send(413, {"error": self._say("error.too_big")})
            try:
                d = json.loads(self.rfile.read(int(size)).decode("utf-8"))
                path = urlsplit(self.path).path
                kind = {
                    "/api/answer": {"u", "m", "ref", "text"},
                    "/api/chat": {"u", "m", "text"},
                    "/api/pick": {"u", "m", "after", "choice"},
                    "/api/clear-chat": {"u"},
                    "/api/confirm": {"u", "id", "token"},
                    "/api/discard": {"u", "id", "token"},
                    "/api/reset": {"u"},
                    "/api/undo-reset": {"u"},
                    "/api/route": {"text"},
                    "/api/live/estimate": {"case", "engine"},
                    "/api/live/run": {"token"},
                }.get(path)
                if kind is None:
                    return self._send(404, {"error": self._say("error.not_found")})
                if not (isinstance(d, dict) and kind <= set(d)):
                    raise ValueError
                # no text and no code for the live test
                if path.startswith("/api/live/") and kind != set(d):
                    raise ValueError
                if not all(isinstance(d[k], (str, int)) for k in kind):
                    raise ValueError
                choices = d.get("choices", [])
                if not (
                    isinstance(choices, list)
                    and len(choices) <= 10
                    and all(isinstance(c, str) for c in choices)
                ):
                    raise ValueError
                if "id" in kind and type(d["id"]) is not int:
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                return self._send(400, {"error": self._say("error.invalid")})
            if path == "/api/route":
                return self._run(lambda: explore.route(str(d["text"])))
            if path == "/api/live/estimate":
                return self._run(lambda: app.live.estimate(str(d["case"]), str(d["engine"])))
            if path == "/api/live/run":
                return self._run(lambda: app.live.run(str(d["token"])))
            if path == "/api/answer":
                return self._run(
                    lambda: app.answer(
                        d["u"],
                        str(d["m"]),
                        str(d["ref"]),
                        str(d["text"]),
                        d.get("create") is True,
                        choices,
                    )
                )
            if path in ("/api/reset", "/api/undo-reset"):
                return self._run(lambda: app.restore(d["u"], path == "/api/undo-reset"))
            if path == "/api/chat":
                return self._run(lambda: app.chat(d["u"], str(d["m"]), str(d["text"])))
            if path == "/api/pick":
                return self._run(
                    lambda: app.chat(
                        d["u"],
                        str(d["m"]),
                        "",
                        int(d["after"]) if str(d["after"]).isdigit() else 0,
                        str(d["choice"]),
                    )
                )
            if path == "/api/clear-chat":
                return self._run(lambda: app.clear(d["u"]))
            return self._run(
                lambda: app.decide(d["u"], d["id"], str(d["token"]), path == "/api/confirm")
            )

    return Handler


def serve(app: App, port: int) -> http.server.ThreadingHTTPServer:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler(app))
    srv.daemon_threads = True
    return srv


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Web UI over the stores in storage/ (a copy is used)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument(
        "--reset",
        action="store_true",
        help="recreate the UI's copies; answers given on the page are lost",
    )
    paths.add_options(ap)
    ap.add_argument("--data-root", default=paths.DATA)
    ap.add_argument("--export-dir", help="override the export directory (synthetic fixtures)")
    ap.add_argument(
        "--ui-root",
        help="where the page keeps its copies and answers (default: page/ in the storage folder)",
    )
    ap.add_argument(
        "--model",
        default="none",
        help="none (default, free), claude, or fake:<fixture.json>; used only by the two "
        "boxes that take free text, on submit",
    )
    a = ap.parse_args(argv)
    folders = paths.chosen(a)
    client: llm.Client | None = None
    if a.model == "claude":
        client = ClaudeCodeClient(folders.budget)  # shared limit: see llm.py
    elif a.model.startswith("fake:"):
        client = FakeClient(a.model[5:])
    elif a.model != "none":
        ap.error("--model is none, claude or fake:<fixture>")
    app = App(folders, a.data_root, a.export_dir, a.ui_root, client, a.model.split(":")[0])
    if a.reset:
        app.reset()
    try:
        srv = serve(app, a.port)
    except OSError:
        raise SystemExit("port %d is in use: try --port %d" % (a.port, a.port + 1)) from None
    print("http://127.0.0.1:%d   (Ctrl+C to stop)" % srv.server_address[1], flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
