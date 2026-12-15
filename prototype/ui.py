"""Web UI: one page per user and cut, served on this machine only. Standard library, no model call, no outside request.

  python3 prototype/ui.py                 # http://127.0.0.1:8765
  python3 prototype/ui.py --port 9000
  python3 prototype/ui.py --reset         # throw the UI's copies (and the answers in them) away and start again

On first use runs/u<N>/store.sqlite is copied to runs/ui/u<N>/store.sqlite without the demonstration corrections
(report.without). Only that copy is ever written to: an answer typed on the page never reaches the main store.
The page data is in ui_data.py, the page itself in ui.html.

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
from urllib.parse import parse_qs, quote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import decisions as dec  # noqa: E402
import privacy as pv  # noqa: E402
import report  # noqa: E402
import ui_data as ud  # noqa: E402
from run import ROOT, find_export  # noqa: E402

MAX_BODY = 4096
MAX_VIEWS = 8  # each holds a copy of the store in memory


class Missing(Exception):
    """This user cannot be shown yet; (what is missing, the command to run)."""


class App:
    def __init__(self, runs_root, data_root, export_dir=None):
        self.runs_root, self.data_root, self.export_dir = runs_root, data_root, export_dir
        self.lock = threading.Lock()  # one request at a time: the holder's denylist is a module global
        self.views, self.late, self.holder_of = collections.OrderedDict(), {}, None

    def users(self):
        found = {int(m.group(1)) for m in (re.match(r"^u(\d+)$", d) for d in (
            os.listdir(self.runs_root) if os.path.isdir(self.runs_root) else ())) if m}
        return sorted(found if self.export_dir else found | {1, 2, 3})

    def _path(self, n):
        return os.path.join(self.runs_root, "ui", "u%d" % n, "store.sqlite")

    def reset(self):
        shutil.rmtree(os.path.join(self.runs_root, "ui"), ignore_errors=True)
        self.views.clear()
        self.late.clear()

    def _store(self, n):
        """Connection to the UI's own copy for user n, made on first use from the main store (opened read-only)."""
        main, path = os.path.join(self.runs_root, "u%d" % n, "store.sqlite"), self._path(n)
        cmd = "python3 prototype/run.py --user %d --all-cuts" % n
        if not os.path.exists(path):
            if not os.path.exists(main):
                raise Missing("Ainda não há dados processados para U%d." % n, cmd)
            src = sqlite3.connect("file:%s?mode=ro" % quote(main), uri=True)
            try:
                if not src.execute("SELECT 1 FROM sqlite_master WHERE name='sync_log'").fetchone() or not ud.cuts_of(src):
                    raise Missing("Ainda não há nenhum mês processado para U%d." % n, cmd)
                mem = report.without(src, report.demo_ids(src))
            finally:
                src.close()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = sqlite3.connect(path + ".tmp")
            mem.backup(tmp)
            mem.close()
            dec.init(tmp)  # puts back the triggers that keep the log append-only
            tmp.commit()
            tmp.close()
            os.replace(path + ".tmp", path)
        if self.holder_of != n:
            try:
                export = self.export_dir or find_export(self.data_root, n)
            except (OSError, SystemExit):
                raise Missing("Os dados de origem de U%d não estão em data/openfinance. Sem eles não dá para esconder o nome "
                              "do titular, então a página não é mostrada. O passo 2 do README diz onde colocá-los." % n, "")
            pv.load_holder(os.path.join(export, "customer_data.json"))
            self.holder_of = n
        return sqlite3.connect(path)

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
        return dict(self._with(u, cut, lambda s, v: ud.page(v)), users=self.users())

    def detail(self, u, cut, scope, month):
        return self._with(u, cut, lambda s, v: ud.detail(v, scope, month))

    def trace(self, u, cut, row):
        return self._with(u, cut, lambda s, v: ud.trace(v, row))

    def answer(self, u, cut, ref, text):
        def go(store, v):
            before = ud.unexplained(v)["both"]
            label, new = ud.answer(store, v, ref, text)
            for k in [k for k in self.views if k[0] == self._user(u)]:
                self.views.pop(k).conn.close()
            s2, v2 = self._view(self._user(u), v.cut)
            s2.close()
            after = ud.page(v2)
            return {"page": dict(after, users=self.users()), "ref": ref, "label": v2.label(label), "new": new,
                    "before": before, "after": after["unexplained"]["both"]}
        return self._with(u, cut, go)


def handler(app):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version, sys_version = "ui", ""
        timeout = 30

        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8", csp="default-src 'none'"):
            b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            for k, v in (("Content-Type", ctype), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"),
                         ("Content-Security-Policy", csp + "; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"),
                         ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                         ("Cross-Origin-Resource-Policy", "same-origin")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def _host_ok(self):
            port = self.server.server_address[1]
            return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)

        def _run(self, fn):
            try:
                self._send(200, fn())
            except Missing as e:
                self._send(200, {"missing": {"text": e.args[0], "command": e.args[1]}, "users": app.users()})
            except ud.Refused as e:
                self._send(422, {"error": str(e)})
            except (KeyError, IndexError):
                self._send(404, {"error": "Não encontrado."})
            except Exception as e:  # the type only: a message could carry data
                sys.stderr.write("ui: %s\n" % type(e).__name__)
                self._send(500, {"error": "Algo deu errado ao calcular esta página."})

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, {"error": "Host recusado."})
            url = urlsplit(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            u, m = q.get("u", ""), q.get("m")
            if url.path == "/":
                nonce = secrets.token_urlsafe(16)
                with open(os.path.join(HERE, "ui.html"), encoding="utf-8") as f:
                    html = f.read().replace("{{nonce}}", nonce)
                return self._send(200, html.encode("utf-8"), "text/html; charset=utf-8",
                                  "default-src 'none'; script-src 'nonce-%s'; style-src 'nonce-%s'; connect-src 'self'; "
                                  "img-src data:" % (nonce, nonce))
            if url.path == "/api/page":
                return self._run(lambda: app.page(u or app.users()[0], m))
            if url.path == "/api/detail":
                return self._run(lambda: app.detail(u, m, q.get("scope", ""), q.get("month")))
            if url.path == "/api/trace":
                return self._run(lambda: app.trace(u, m, q.get("row", "")))
            return self._send(404, {"error": "Não encontrado."})

        def do_POST(self):
            self.close_connection = True
            origin = self.headers.get("Origin")
            if not self._host_ok() or origin != "http://" + self.headers["Host"]:
                return self._send(403, {"error": "Origem recusada."})
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                return self._send(415, {"error": "Só JSON."})
            size = self.headers.get("Content-Length") or ""
            if not size.isdigit() or int(size) > MAX_BODY:
                return self._send(413, {"error": "Pedido grande demais."})
            try:
                d = json.loads(self.rfile.read(int(size)).decode("utf-8"))
                args = [d[k] for k in ("u", "m", "ref", "text")]
                assert all(isinstance(a, (str, int)) for a in args)
            except (ValueError, KeyError, TypeError, AssertionError):
                return self._send(400, {"error": "Pedido inválido."})
            if urlsplit(self.path).path != "/api/answer":
                return self._send(404, {"error": "Não encontrado."})
            return self._run(lambda: app.answer(args[0], str(args[1]), str(args[2]), str(args[3])))
    return Handler


def serve(app, port):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler(app))
    srv.daemon_threads = True
    return srv


def main(argv=None):
    ap = argparse.ArgumentParser(description="Web UI over the stores in runs/ (a copy is used; no model call)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--reset", action="store_true", help="recreate the UI's copies; answers given on the page are lost")
    ap.add_argument("--runs-root", default=os.path.join(ROOT, "runs"))
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--export-dir", help="override the export directory (synthetic fixtures)")
    a = ap.parse_args(argv)
    app = App(a.runs_root, a.data_root, a.export_dir)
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
