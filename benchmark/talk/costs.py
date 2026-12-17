"""What one call of a conversation costs: the estimate shown before a campaign.

Measured on Haiku, 2026-12-14 to 16:
  ours_read   15 requests in the page's own store: 11.2k tokens in, 0.37k out, US$0.0022, 4 s
  ours_write  7 in the same store: 2.5k in, 1.7k out, US$0.0012, 10 s
  regenerate  first benchmark: US$0.0055 to 0.0089 a call, 37 to 57 s
  ai_code     first benchmark: US$0.0076 to 0.011 a call, 39 to 88 s
The two AI engines did another task there (a whole report), so their tokens out here are a guess;
tokens in follow the length of the prompt.
"""

from __future__ import annotations

IN, OUT = 0.2, 0.5  # US$ per million tokens, as Claude Code reported them
PER_CHAR = {"regenerate": 0.6, "ai_code": 0.48, "ours_read": 0.46, "ours_write": 0.46}
TOKENS_OUT = {"regenerate": 9000, "ai_code": 11200, "ours_read": 374, "ours_write": 1652}
SECONDS = {"regenerate": 45, "ai_code": 60, "ours_read": 4, "ours_write": 10}

# seconds of an average call, per engine: ours reads once and writes once
EACH = {"ours": 7, "regenerate": 45, "ai_code": 60, "resolve_once": 4, "rules_only": 0}


def call(kind: str, chars: int) -> tuple[int, int, float, int]:
    """-> (tokens in, tokens out, US$, seconds)."""
    tokens_in, tokens_out = round(PER_CHAR[kind] * chars) + 340, TOKENS_OUT[kind]
    return tokens_in, tokens_out, (tokens_in * IN + tokens_out * OUT) / 1e6, SECONDS[kind]
