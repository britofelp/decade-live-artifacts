"""Loads cases and keys, and checks them against case.schema.json with a small validator (standard library only)."""

from __future__ import annotations

import glob
import json
import os
import re
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
Json = dict[str, Any]
TYPES: dict[str, Any] = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
}


def read(*path: str) -> Any:
    with open(os.path.join(HERE, *path), encoding="utf-8") as handle:
        return json.load(handle)


def violations(value: Any, schema: Json, where: str = "case") -> list[str]:
    """The part of JSON Schema that case.schema.json uses."""
    kind = schema.get("type")
    if kind and (
        not isinstance(value, TYPES[kind]) or (kind == "integer" and isinstance(value, bool))
    ):
        return ["%s: must be %s" % (where, kind)]
    bad = []
    if "enum" in schema and value not in schema["enum"]:
        bad.append("%s: %r is not one of %s" % (where, value, schema["enum"]))
    if "pattern" in schema and not re.search(schema["pattern"], value):
        bad.append("%s: %r does not match %s" % (where, value, schema["pattern"]))
    if isinstance(value, dict):
        known = schema.get("properties", {})
        bad += [
            "%s: %s is missing" % (where, name)
            for name in schema.get("required", [])
            if name not in value
        ]
        if schema.get("additionalProperties", True) is False:
            bad += ["%s: %s is not allowed" % (where, name) for name in value if name not in known]
        for name, inner in value.items():
            if name in known:
                bad += violations(inner, known[name], where + "." + name)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            bad.append(where + ": too short")
        for number, inner in enumerate(value):
            bad += violations(inner, schema.get("items", {}), "%s[%d]" % (where, number))
    return bad


def order_problems(case: Json) -> list[str]:
    """What a schema cannot say: steps go forward in time, and checks point at steps that exist."""
    steps = [s["id"] for s in case["steps"]]
    cuts = [s["cut"] for s in case["steps"]]
    bad = [] if cuts == sorted(cuts) else ["steps go back in time"]
    if len(steps) != len(set(steps)):
        bad.append("two steps share an id")
    if (
        case["steps"][0]["do"] != "first_run"
        or sum(s["do"] == "first_run" for s in case["steps"]) != 1
    ):
        bad.append("exactly one first_run, and first")
    for step in case["steps"]:
        if (step["do"] == "request") != ("text" in step):
            bad.append(step["id"] + ": a request has a text, and only a request")
    for check in case["expect"]:
        named = [check["at"], check.get("versus", steps[0]), check.get("judge_at", steps[0])]
        for step_id in [*named, *check.get("effects", {})]:
            if step_id not in steps:
                bad.append("no step " + step_id)
    return bad


def load_case(path: str) -> Json:
    case: Json = read(path)
    bad = violations(case, read("case.schema.json")) or order_problems(case)
    if bad:
        raise ValueError("%s: %s" % (path, "; ".join(bad[:5])))
    return case


def load_all() -> list[Json]:
    names = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HERE, "cases", "*.json")))
    return [load_case(os.path.join("cases", name)) for name in names]


def load_key(user: str) -> Json | None:
    """The row-level key of an invented user. The provided users have none: nobody knows their categories."""
    return None if user[0] == "u" else read("keys", user + ".json")
