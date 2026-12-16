#!/usr/bin/env python3
"""Check that every URL cited in a doc resolves. Resolution only: no quote matching.

Usage:  python3 -I docs/worklog/process/scripts/check_citations.py <doc.md> [<doc.md> ...]
Each URL gets one status:
  ok            2xx/3xx after redirects (final URL shown if it changed)
  dead          404 / 410 / DNS failure / connection refused
  unverifiable  401 / 403 / 429 / 5xx / timeout / TLS error: bot-blocked or flaky.
                The main loop checks these once with WebFetch and records the result in the doc.
Exit 1 if any URL is dead, 2 on usage error or an unreadable file, else 0.
Only URLs are sent over the network; no doc content.
"""
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

# Allows balanced parentheses inside a URL (e.g. Wikipedia's Event_(computing)).
URL_RE = re.compile(r"https?://(?:[^\s()\]>`'\"|,]|\([^\s()]*\))+")
UA = "Mozilla/5.0 (compatible; citation-check/1.0)"


def check(url, hops=0):
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                final = r.geturl()
                return "ok", r.status, (final if final != url else "")
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location") if e.headers else None
            if 300 <= e.code < 400 and loc and hops < 5:  # urllib (py3.9) doesn't follow 307/308
                status, code, note = check(urllib.parse.urljoin(url, loc), hops + 1)
                return status, code, note or urllib.parse.urljoin(url, loc)
            if method == "HEAD" and e.code in (400, 403, 405, 429, 501):
                continue  # some servers reject HEAD; retry with GET
            if e.code in (404, 410):
                return "dead", e.code, ""
            return "unverifiable", e.code, ""
        except (urllib.error.URLError, socket.timeout, ssl.SSLError, ConnectionError) as e:
            reason = getattr(e, "reason", e)
            if isinstance(reason, socket.gaierror) or "refused" in str(reason).lower():
                return "dead", 0, str(reason)[:60]
            return "unverifiable", 0, str(reason)[:60]
    return "unverifiable", 0, "HEAD and GET both rejected"


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    any_dead, unreadable = False, False
    for path in argv[1:]:
        try:
            with open(path, encoding="utf-8") as f:
                urls = sorted({u.rstrip(".;:") for u in URL_RE.findall(f.read())})
        except (OSError, UnicodeDecodeError) as e:
            print(f"ERROR {path}: cannot read ({e.__class__.__name__})")
            unreadable = True
            continue
        print(f"# {path}: {len(urls)} URL(s)")
        counts = {"ok": 0, "dead": 0, "unverifiable": 0}
        for u in urls:
            status, code, note = check(u)
            counts[status] += 1
            any_dead |= status == "dead"
            print(f"{status:13} {code or '-':>4}  {u}" + (f"  -> {note}" if note else ""))
        print(f"# summary: {counts}")
    if unreadable:
        return 2
    return 1 if any_dead else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
