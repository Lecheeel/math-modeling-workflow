"""Structured outputs and acceptance checks shared by the loop and Codex CLI."""

import re
from urllib.parse import urlsplit


TEXT = {"type": "string"}


def choice(*values):
    return {"type": "string", "enum": values}


def array(items):
    return {"type": "array", "items": items}


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


SOURCE = record(url=TEXT, finding=TEXT, use=choice("adopted", "candidate", "rejected"))
RESEARCH = record(status=choice("searched", "skipped", "unavailable"), note=TEXT, sources=array(SOURCE))
INTAKE = record(
    status=choice("ready", "blocked"),
    summary=TEXT,
    projects=array(record(root=TEXT, statement=TEXT, requirements=TEXT)),
    research=RESEARCH,
)
PLAN = record(
    status=choice("ready", "blocked"),
    summary=TEXT,
    checks=array(record(
        id=TEXT, requirement=TEXT, acceptance=TEXT, stage=choice("development", "final", "reserved"),
    )),
    verification=TEXT,
    research=RESEARCH,
)
SOLUTION_FIELDS = dict(status=choice("candidate", "blocked"), summary=TEXT, artifacts=array(TEXT), research=RESEARCH)
SOLUTION = record(**SOLUTION_FIELDS)
FULL_SOLUTION = record(**SOLUTION_FIELDS, submission=array(TEXT))
CHECK = record(id=TEXT, status=choice("pass", "fail", "unverified"), evidence=TEXT)
ISSUE = record(
    area=choice("scope", "data", "model", "calculation", "validation", "delivery"),
    problem=TEXT,
    next_step=TEXT,
)
AUDIT = dict(
    status=choice("pass", "repair", "blocked"), summary=TEXT, checks=array(CHECK), issues=array(ISSUE),
    research=RESEARCH,
)
REVIEW = record(**AUDIT, comparison=choice("first", "better", "same", "worse"))
FINAL = record(**AUDIT, used_reserved_evidence={"type": "boolean"})


class LoopError(Exception):
    pass


def verify_shape(data, schema, field="result"):
    kind = schema["type"]
    if kind == "object" and isinstance(data, dict) and data.keys() == schema["properties"].keys():
        for key, subschema in schema["properties"].items():
            verify_shape(data[key], subschema, f"{field}.{key}")
    elif kind == "array" and isinstance(data, list):
        for index, value in enumerate(data):
            verify_shape(value, schema["items"], f"{field}[{index}]")
    elif kind == "string" and isinstance(data, str) and data.strip() and data in schema.get("enum", (data,)):
        return
    elif kind == "boolean" and isinstance(data, bool):
        return
    else:
        raise LoopError(f"Invalid structured output at {field}.")


def validate_research(research, policy):
    if research["status"] != "searched" and research["sources"]:
        raise LoopError("Provide new sources only when reporting a search.")
    if policy == "off" and research["status"] == "searched":
        raise LoopError("This run has web search turned off.")
    for source in research["sources"]:
        url = source["url"]
        parts = urlsplit(url)
        if (parts.scheme not in {"http", "https"} or not parts.hostname
                or parts.username is not None or re.search(r"[\s<>]", url)):
            raise LoopError("Research source URLs must be public HTTP or HTTPS links.")


def validate_plan(plan):
    ids = [check["id"] for check in plan["checks"]]
    if len(set(ids)) != len(ids) or not any(check["stage"] == "development" for check in plan["checks"]):
        raise LoopError("The plan needs unique check IDs and at least one development check.")


def passed(audit):
    return {check["id"] for check in audit["checks"] if check["status"] == "pass"}


def validate_audit(audit, plan, *, final, has_incumbent):
    expected = {check["id"] for check in plan["checks"] if final or check["stage"] == "development"}
    actual = [check["id"] for check in audit["checks"]]
    if set(actual) != expected or len(actual) != len(expected):
        raise LoopError("The audit must return exactly one result for each frozen check ID.")
    if not final:
        allowed = {"better", "same", "worse"} if has_incumbent else {"first"}
        if audit["comparison"] not in allowed:
            raise LoopError("The audit's comparison must reflect whether an incumbent exists.")
    if audit["status"] == "pass":
        if passed(audit) != expected or audit["issues"] or audit.get("comparison") == "worse":
            raise LoopError("The audit verdict conflicts with its checks, issues, or comparison.")
    elif not audit["issues"]:
        raise LoopError("An unsuccessful audit must identify an issue and the next step.")


def opened_reserved_evidence(audit, plan):
    reserved = {check["id"] for check in plan["checks"] if check["stage"] == "reserved"}
    return audit["used_reserved_evidence"] or any(
        check["id"] in reserved and check["status"] != "unverified" for check in audit["checks"]
    )
