"""One model client interface, two implementations (D-004, D-013). Follows D-001 (accepted 2026-12-14).

Every call, including a failed one or a retry, goes through Client.call and is counted there, so "0 calls" is a
measurement. tokens_in = input + cache creation + cache read tokens. cost_usd = total_cost_usd as reported by Claude
Code: list price, including Claude Code's own prompt overhead.
"""

import json
import os
import subprocess
import tempfile

COST_NOTE = (
    "total_cost_usd as reported by Claude Code: list price, includes Claude Code prompt overhead"
)
TIMEOUT_S = 240


class BudgetExceeded(Exception):
    """Raised before a call that could cross the cap. Stops the run; nothing is decided."""


class Client:
    def __init__(self):
        self.stats = {"calls": {}, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}

    def call(self, model, system, prompt):
        """-> {ok, text, error, model_id, tokens_in, tokens_out, cost_usd}. Never raises on a bad reply."""
        self._before()
        self.stats["calls"][model] = self.stats["calls"].get(model, 0) + 1
        r = {
            "ok": False,
            "text": "",
            "error": "",
            "model_id": model,
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0.0,
        }
        r.update(self._send(model, system, prompt))
        for k in ("tokens_in", "tokens_out", "cost_usd"):
            self.stats[k] += r[k]
        self._after(r)
        return r

    def snapshot(self):
        return json.loads(json.dumps(self.stats))

    def _before(self):
        pass

    def _after(self, reply):
        pass

    def _send(self, model, system, prompt):
        raise NotImplementedError


class FakeClient(Client):
    """Replies from a fixture: {"raw": [texts served first, in order], "low": [descriptors Haiku is unsure of],
    "labels": {descriptor: label}, "default": label}. Reads the items the prompt carries; keeps prompts for tests."""

    def __init__(self, fixture):
        Client.__init__(self)
        if isinstance(fixture, str):
            with open(fixture, encoding="utf-8") as f:
                fixture = json.load(f)
        self.fx, self.raw, self.prompts = fixture, list(fixture.get("raw", [])), []

    def _send(self, model, system, prompt):
        self.prompts.append(system + "\n" + prompt)
        if self.raw:
            text = self.raw.pop(0)
        else:
            out = []
            for it in json.loads(prompt[prompt.index("[") :]):
                d = it.get("descriptor", "")
                low = d in self.fx.get("low", []) and (
                    model == "haiku" or d in self.fx.get("low_sonnet", [])
                )
                out.append(
                    {
                        "i": it["i"],
                        "label": self.fx.get("labels", {}).get(d, self.fx["default"]),
                        "confidence": "low" if low else "high",
                        "reason": "fixture",
                    }
                )
            text = json.dumps({"items": out})
        return {
            "ok": True,
            "text": text,
            "model_id": "fake-" + model,
            "tokens_in": 10,
            "tokens_out": 5,
        }


class ClaudeCodeClient(Client):
    """Headless Claude Code on the user's login (D-013). budget_path keeps a running total across users and runs."""

    def __init__(self, budget_path, max_calls=300, max_cost=5.0):
        Client.__init__(self)
        self.budget_path, self.max_calls, self.max_cost = budget_path, max_calls, max_cost
        self.cwd = tempfile.mkdtemp(prefix="decade-llm-")  # empty, outside the repo

    def _spent(self):
        if os.path.exists(self.budget_path):
            with open(self.budget_path, encoding="utf-8") as f:
                return json.load(f)
        return {"calls": 0, "cost_usd": 0.0, "tokens_in": 0, "tokens_out": 0}

    def _before(self):
        s = self._spent()
        if s["calls"] >= self.max_calls or s["cost_usd"] >= self.max_cost:
            raise BudgetExceeded(
                "model budget reached: %d calls, US$%.2f" % (s["calls"], s["cost_usd"])
            )

    def _after(self, r):
        s = self._spent()
        s["calls"] += 1
        for k in ("cost_usd", "tokens_in", "tokens_out"):
            s[k] += r[k]
        with open(self.budget_path, "w", encoding="utf-8") as f:
            json.dump(s, f, sort_keys=True)

    def _send(self, model, system, prompt):
        cmd = [
            "claude",
            "-p",
            "--model",
            model,
            "--output-format",
            "json",
            "--system-prompt",
            system,
            "--tools",
            "",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
        ]
        try:
            p = subprocess.run(
                cmd,
                input=prompt,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.cwd,
                universal_newlines=True,
                timeout=TIMEOUT_S,
                env=dict(os.environ, DISABLE_OMC="1"),
            )
            d = json.loads(p.stdout)
        except subprocess.TimeoutExpired:
            return {"error": "timeout"}
        except (OSError, ValueError) as e:
            return {"error": type(e).__name__}
        if not isinstance(d, dict):
            return {"error": "unexpected output shape"}
        u = d.get("usage") or {}
        tin = sum(
            int(u.get(k) or 0)
            for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
        )
        bad = bool(d.get("is_error")) or not isinstance(d.get("result"), str)
        used = d.get("modelUsage") or {}
        return {
            "ok": not bad,
            "text": d.get("result") if not bad else "",
            "error": "is_error" if bad else "",
            "model_id": "+".join(sorted(used)) or model,
            "tokens_in": tin,
            "tokens_out": int(u.get("output_tokens") or 0),
            "cost_usd": float(d.get("total_cost_usd") or 0.0),
        }
