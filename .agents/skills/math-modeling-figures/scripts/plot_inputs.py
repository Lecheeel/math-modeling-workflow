"""Read a result CSV and compute the values represented by each plot."""

import csv
from hashlib import sha256
import io
from math import isfinite
from statistics import fmean


def read_rows(path, key, fields):
    content = path.read_bytes()
    rows = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    headers = rows.fieldnames or []
    if not {key, *fields}.issubset(headers) or len(set(headers)) != len(headers):
        raise ValueError(f"Expected distinct CSV columns including {', '.join((key, *fields))}.")
    data = []
    for row in rows:
        if None in row or any(row[field] is None for field in (key, *fields)):
            raise ValueError(f"Incomplete or extra fields on CSV line {rows.line_num}.")
        label = row[key].strip()
        if not label:
            raise ValueError(f"Empty {key} on CSV line {rows.line_num}.")
        data.append({
            key: label,
            **{field: number(row[field], field, rows.line_num) for field in fields},
        })
    if not data:
        raise ValueError("The CSV contains no data rows.")
    return data, sha256(content).hexdigest()


def number(value, field, line):
    try:
        value = float(value)
    except ValueError as exc:
        raise ValueError(f"Expected a number in {field} on CSV line {line}.") from exc
    if not isfinite(value):
        raise ValueError(f"Expected a finite number in {field} on CSV line {line}.")
    return value


def match_ids(rows):
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Use one row per matched observation with a distinct id.")


def paired(rows):
    match_ids(rows)
    for row in rows:
        row["difference"] = row["candidate"] - row["baseline"]
    differences = [row["difference"] for row in rows]
    return {
        "n": len(rows),
        "difference": "candidate - baseline",
        "mean_difference": fmean(differences),
        "below_zero": sum(value < 0 for value in differences),
        "at_zero": sum(value == 0 for value in differences),
        "above_zero": sum(value > 0 for value in differences),
    }


def forecast(rows, threshold):
    match_ids(rows)
    summary = {"n": len(rows), "residual": "prediction - observed"}
    if threshold is not None:
        summary["alert_if_at_least"] = threshold
        summary["observed_alerts"] = sum(row["observed"] >= threshold for row in rows)
        summary["observed_non_alerts"] = len(rows) - summary["observed_alerts"]
    for method in ("baseline", "candidate"):
        residual = f"{method}_residual"
        for row in rows:
            row[residual] = row[method] - row["observed"]
        result = {"mae": fmean(abs(row[residual]) for row in rows)}
        if threshold is not None:
            result["misses"] = sum(row[method] < threshold <= row["observed"] for row in rows)
            result["false_alarms"] = sum(row["observed"] < threshold <= row[method] for row in rows)
        summary[method] = result
    return summary


def decision(rows, direction):
    scores = {}
    for row in rows:
        point = scores.setdefault(row["parameter"], {})
        if row["option"] in point:
            raise ValueError("Use one row per parameter and option.")
        point[row["option"]] = row["value"]

    grid = sorted(scores)
    option_set = scores[grid[0]].keys()
    options = sorted(option_set)
    if len(grid) < 2 or len(options) < 2 or any(scores[x].keys() != option_set for x in grid):
        raise ValueError("Use at least two parameter values and the same two or more feasible options at each one.")
    best_score = max if direction == "max" else min
    winners = {}
    for x in grid:
        best = best_score(scores[x].values())
        winners[x] = [option for option in options if scores[x][option] == best]
    for row in rows:
        row["best_on_grid"] = row["option"] in winners[row["parameter"]]
    return {
        "direction": direction,
        "options": options,
        "ties_on_grid": [x for x in grid if len(winners[x]) > 1],
        "disjoint_winner_brackets": [
            [left, right]
            for left, right in zip(grid, grid[1:])
            if set(winners[left]).isdisjoint(winners[right])
        ],
    }
