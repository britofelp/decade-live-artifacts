"""Chrome, driven from the standard library: it is started with --remote-debugging-pipe and spoken to in JSON over two pipes.

No driver and no package to install. Chrome is looked for in the usual places, or at $CHROME.
"""

import json
import os
import select
import shutil
import subprocess
import time

PLACES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
)
WAIT = 20  # seconds for anything the page has to do


def find():
    """The path of an installed Chrome, or None. $CHROME, when set, is the only place looked at."""
    places = (os.environ["CHROME"],) if os.environ.get("CHROME") else PLACES
    return next((p for p in map(shutil.which, places) if p), None)


class Page:
    """One tab. Errors thrown by the page's own code are kept in errors."""

    def __init__(self, chrome, profile):
        to_chrome, self._out = os.pipe()
        self._in, from_chrome = os.pipe()
        flags = [
            "--headless=new",
            "--remote-debugging-pipe",
            "--user-data-dir=" + str(profile),
            "--no-first-run",
            "--disable-gpu",
            "--lang=en",
        ]
        if os.environ.get("CI"):
            flags.append(
                "--no-sandbox"
            )  # the runner is thrown away, and only this repository's own pages are opened
        # Chrome reads file 3 and writes file 4: the shell puts the pipes there, then becomes Chrome
        self.process = subprocess.Popen(  # noqa: S603 - fixed arguments
            [
                "/bin/bash",
                "-c",
                'exec "$@" 3<&%d 4>&%d' % (to_chrome, from_chrome),
                "chrome",
                chrome,
                *flags,
                "about:blank",
            ],
            pass_fds=(to_chrome, from_chrome),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        os.close(to_chrome)
        os.close(from_chrome)
        self._id, self._buffer, self._session, self.errors = 0, b"", None, []
        try:
            self._attach()
        except BaseException:  # Ctrl-C too: nobody else can close this browser yet
            self.close()
            raise

    def _attach(self):
        tab = next(t for t in self._send("Target.getTargets")["targetInfos"] if t["type"] == "page")
        self._session = self._send("Target.attachToTarget", targetId=tab["targetId"], flatten=True)[
            "sessionId"
        ]
        self._send("Runtime.enable")
        self._send("Page.enable")

    def _read(self, until):
        while b"\0" not in self._buffer:
            if not select.select([self._in], [], [], max(0, until - time.monotonic()))[0]:
                raise TimeoutError("Chrome did not answer")
            data = os.read(self._in, 1 << 16)
            if not data:
                raise ConnectionError("Chrome closed")
            self._buffer += data
        message, self._buffer = self._buffer.split(b"\0", 1)
        return json.loads(message)

    def _send(self, method, **params):
        self._id += 1
        message = {"id": self._id, "method": method, "params": params}
        if self._session:
            message["sessionId"] = self._session
        os.write(self._out, json.dumps(message).encode() + b"\0")
        until = time.monotonic() + WAIT
        while True:
            m = self._read(until)
            if m.get("method") == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]
                self.errors.append(d.get("exception", {}).get("description") or d["text"])
            if m.get("id") == self._id:
                if "error" in m:
                    raise RuntimeError("%s: %s" % (method, m["error"]["message"]))
                return m["result"]

    def js(self, expression):
        """The value of a JavaScript expression in the page."""
        r = self._send(
            "Runtime.evaluate", expression=expression, awaitPromise=True, returnByValue=True
        )
        if "exceptionDetails" in r:
            raise RuntimeError(
                r["exceptionDetails"].get("exception", {}).get("description", "error in the page")
            )
        return r["result"].get("value")

    def wait(self, condition):
        """Wait until a JavaScript expression is true, across a change of page, and return it."""
        until, last = time.monotonic() + WAIT, None
        while time.monotonic() < until:
            try:
                last = self.js(condition)
            except RuntimeError as e:  # the page is changing
                last = e
            else:
                if last:
                    return last
            time.sleep(0.05)
        raise AssertionError(
            "still not true after %d s: %s (last: %r); the page says: %s"
            % (WAIT, condition, last, self.text()[-600:])
        )

    def open(self, url):
        self._send("Page.navigate", url=url)
        self.wait(
            "location.href.startsWith(%s) && document.readyState === 'complete'" % json.dumps(url)
        )

    def width(self, pixels):
        self._send(
            "Emulation.setDeviceMetricsOverride",
            width=pixels,
            height=900,
            deviceScaleFactor=1,
            mobile=pixels < 600,
        )

    def text(self, where="body"):
        """What a person can read there."""
        return self.js("document.querySelector(%s)?.innerText || ''" % json.dumps(where))

    def wait_text(self, words, where="body"):
        self.wait(
            "(document.querySelector(%s)?.innerText || '').includes(%s)"
            % (json.dumps(where), json.dumps(words))
        )

    def click(self, words, where="body"):
        """Click the last button or link that shows these words, as a person would: it has to be visible and enabled."""
        found = (
            "[...document.querySelectorAll(%s)].flatMap(x => [...x.querySelectorAll('button, a, summary')])"
            ".filter(b => b.innerText.trim().startsWith(%s) && b.offsetParent && !b.disabled).pop()"
        ) % (json.dumps(where), json.dumps(words))
        self.wait("!!%s" % found)
        box = self.js(
            "(b => { b.scrollIntoView({block: 'center', behavior: 'instant'}); const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })(%s)"
            % found
        )
        for kind in ("mousePressed", "mouseReleased"):
            self._send(
                "Input.dispatchMouseEvent",
                type=kind,
                x=box[0],
                y=box[1],
                button="left",
                clickCount=1,
            )

    def type(self, words, where):
        """Type into a box and press Enter."""
        self.wait("!!document.querySelector(%s)" % json.dumps(where))
        self.js("document.querySelector(%s).focus()" % json.dumps(where))
        self._send("Input.insertText", text=words)
        for kind in ("keyDown", "keyUp"):
            self._send(
                "Input.dispatchKeyEvent",
                type=kind,
                key="Enter",
                code="Enter",
                windowsVirtualKeyCode=13,
                text="\r" if kind == "keyDown" else "",
            )

    def close(self):
        try:
            self._session = None
            self._send("Browser.close")
            self.process.wait(10)
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            pass
        finally:  # whatever happened above, interrupted or not, no browser is left
            self.process.kill()
            self.process.wait()
            os.close(self._out)
            os.close(self._in)
