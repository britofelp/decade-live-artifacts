"""How a case is written: one call per turn. The other files here use it, one per property."""

from __future__ import annotations

from typing import Any

from benchmark.conversations.cases import PROPERTIES, Case, Expected, Figure

JUL, AUG = "2026-07-31", "2026-08-31"


class Talk:
    """A case, written turn by turn."""

    made: list[Case] = []

    def __init__(self, case_id: str, kind: str, title: str, why: str, user: str = "casa", today: str = JUL, unsure: str = "") -> None:
        prop = {p[0]: p for p in PROPERTIES}[case_id[0]]
        self.case = Case(case_id, title, prop, kind, why, user, today, [], unsure)
        self.user, self.today, self.number = user, today, 1
        Talk.made.append(self.case)

    def _add(self, do: str, **more: Any) -> Talk:
        wrong = [Figure(f.cents, f.label) for f in more.pop("must_not_give", [])]
        self.case.turns.append(Expected(do, self.user, self.today, self.number, must_not_give=wrong, **more))
        return self

    def say(self, text: str, outcome: str = "answer", figures: Any = (), **more: Any) -> Talk:
        figures = list(figures) if isinstance(figures, (list, tuple)) else [figures]
        return self._add("say", text=text, outcomes=outcome.split(" or "), figures=figures, **more)

    def again(self, text: str, outcome: str = "answer", figures: Any = (), **more: Any) -> Talk:
        """In a new session."""
        self.number += 1
        return self.say(text, outcome, figures, **more)

    def other(self, user: str, today: str, text: str, outcome: str = "answer", figures: Any = (), **more: Any) -> Talk:
        self.user, self.today = user, today
        return self.again(text, outcome, figures, **more)

    def confirm(self) -> Talk:
        return self._add("confirm")

    def month(self, today: str, **more: Any) -> Talk:
        self.today = today
        return self._add("month", **more)

    def wordings(self, group: str, texts: dict[str, str] | list[tuple[str, str]], outcome: str = "answer", figures: Any = (), **more: Any) -> Talk:
        """Each wording in its own session: (language of the reply, text)."""
        for language, text in texts:
            (self.say if not self.case.turns else self.again)(text, outcome, figures, group=group, language=language, **more)
        return self
