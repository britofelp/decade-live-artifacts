"""What one model call costs, fitted to 101 recorded calls (runs/u1-u3 and runs/engines,
2026-12-14 and 15).

Recorded, for comparison:
  regenerate, Haiku   1,402 rows: 71k tokens out, US$0.039. 2,399 rows: 105k to 108k, US$0.053 to
      0.060. 2,993: 126k, US$0.071
  code, Sonnet        7.8k in, 10k to 13k out, US$0.105 to 0.156
  labels              a batch of 1 to 32 payees: Haiku US$0.0002 to 0.0019, Sonnet US$0.003 to 0.022
  request, Haiku      10k in, 0.2k to 0.8k out, US$0.002
Never recorded, so a guess: either AI engine on the other model (assumed to write as much),
and regenerate below 1,402 rows (a straight line, extended).
"""

from __future__ import annotations

# US$ per million tokens, list prices as Claude Code reported them.
# Input is dearer in long calls, which write to the cache.
OUT = {"haiku": 0.5, "sonnet": 10.0}
IN_SHORT = {"haiku": 0.12, "sonnet": 2.2}
IN_LONG = {"haiku": 0.2, "sonnet": 4.0}
SENT_TO_SONNET = 0.55  # share of payees Haiku was unsure about: 161 of 289


def tokens(kind: str, chars: int, size: int) -> tuple[int, int]:
    """kind: regenerate (size = rows), code, labels_haiku, labels_sonnet (size = payees),
    request -> (in, out)."""
    if kind == "regenerate":
        return round(0.6 * chars), 14000 + 37 * size
    if kind == "code":
        return round(0.48 * chars), 11200
    out = {"labels_haiku": 300 + 80 * size, "labels_sonnet": 60 + 60 * size, "request": 440}[kind]
    return 340 + round(0.46 * chars), out


def dollars(kind: str, model: str, tokens_in: int, tokens_out: int) -> float:
    price_in = IN_LONG if kind in ("regenerate", "code") else IN_SHORT
    return (tokens_in * price_in[model] + tokens_out * OUT[model]) / 1e6
