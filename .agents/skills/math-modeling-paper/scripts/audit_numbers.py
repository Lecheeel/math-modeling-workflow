#!/usr/bin/env python3
"""Match named numerical claims in fresh manuscript text to checked CSV rows."""

import argparse
import csv
from decimal import Decimal, DecimalException, ROUND_HALF_UP
from functools import cache
import json
from pathlib import Path
import re


NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"


def normalize(text):
    return " ".join(text.replace("−", "-").split())


def local_file(root, name):
    path = (root / name).resolve()
    if Path(name).is_absolute() or not path.is_relative_to(root):
        raise ValueError(f"Use a project-relative path inside the audit directory: {name}")
    return path


def finite_decimal(value):
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError(f"Expected a finite decimal: {value}")
    return number


def expected_value(rows, check):
    fields, records = rows
    selector = check["where"]
    column = check["column"]
    if not isinstance(selector, dict) or any(not isinstance(value, str) for value in selector.values()):
        raise ValueError("Row selector values must match text in the CSV.")
    if not {column, *selector} <= fields:
        raise ValueError("The source lacks a requested key or value column.")
    candidates = [row for row in records if all(row[key] == value for key, value in selector.items())]
    if len(candidates) != 1:
        raise ValueError(f"Expected one source row, found {len(candidates)}.")
    places = check["decimals"]
    if type(places) is not int or places < 0:
        raise ValueError("decimals must be a nonnegative integer.")
    value = finite_decimal(candidates[0][column])
    scale = finite_decimal(str(check.get("scale", 1)))
    return (value * scale).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def observed_value(text, template):
    phrase = normalize(template)
    if phrase.count("{value}") != 1:
        raise ValueError("The excerpt needs exactly one {value} placeholder.")
    before, after = phrase.split("{value}")
    if not before.strip() and not after.strip():
        raise ValueError("Provide words or symbols that identify the number in the manuscript.")
    # A punctuation anchor must never match a decimal point or a thousands separator.
    token = rf"(?<![0-9.,+-])({NUMBER})(?![0-9]|[.,][0-9]|[eE][+-]?[0-9])"
    pattern = re.escape(before) + token + re.escape(after)
    matches = list(re.finditer(pattern, text))
    if len(matches) != 1:
        raise ValueError(f"Expected one matching manuscript excerpt, found {len(matches)}.")
    return finite_decimal(matches[0][1])


def audit(path):
    root = path.resolve().parent
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    checks = config.get("checks") if isinstance(config, dict) else None
    if not isinstance(checks, list) or not checks:
        raise ValueError("Provide a nonempty checks list.")
    ids = [item.get("id") if isinstance(item, dict) else None for item in checks]
    if any(not isinstance(name, str) or not name.strip() for name in ids) or len(set(ids)) != len(ids):
        raise ValueError("Each check needs a distinct nonempty id.")

    @cache
    def read_csv(filename):
        with local_file(root, filename).open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, strict=True)
            fields = reader.fieldnames or []
            if not fields or len(set(fields)) != len(fields):
                raise ValueError(f"Missing or duplicate CSV columns in {filename}.")
            records = list(reader)
            if any(None in row or None in row.values() for row in records):
                raise ValueError(f"CSV rows do not match the header in {filename}.")
            return set(fields), records

    @cache
    def read_document(filename):
        return normalize(local_file(root, filename).read_text(encoding="utf-8-sig"))

    results = []
    for check in checks:
        result = {key: check.get(key) for key in ("id", "source", "column", "where", "document", "excerpt")}
        try:
            expected = expected_value(read_csv(check["source"]), check)
            result["expected"] = str(expected)
            observed = observed_value(read_document(check["document"]), check["excerpt"])
            result.update(status="pass" if expected == observed else "mismatch", observed=str(observed))
        except (OSError, KeyError, TypeError, ValueError, DecimalException, csv.Error) as exc:
            result.update(status="unverified", reason=str(exc))
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="UTF-8 JSON with CSV targets and manuscript excerpts.")
    args = parser.parse_args()
    try:
        results = audit(args.manifest)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    passed = all(item["status"] == "pass" for item in results)
    print(json.dumps({"status": "pass" if passed else "fail", "checks": results}, indent=2, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
