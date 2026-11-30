#!/usr/bin/env python3
"""Recompute two small teaching examples before plotting or writing."""

import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
from statistics import linear_regression


def forecast_tables():
    counts = (40, 42, 44, 46, 48, 50, 52, 54, 56, 58, 60, 44)
    observations = dict(enumerate(counts, 1))
    slope = linear_regression(range(1, 8), counts[:7]).slope
    forecast = {"development": [], "final": []}
    for target in range(9, 13):
        origin = target - 1
        # Week j's count is released during week j+1, before that week's decision.
        latest = max(week for week in observations if week + 1 <= origin)
        baseline = observations[latest]
        record = {
            "id": f"Week {target}", "cutoff_week": origin, "latest_available_week": latest,
            "observed": observations[target], "baseline": baseline,
            "candidate": baseline + (target - latest) * slope,
        }
        forecast["development" if target <= 10 else "final"].append(record)
    pairs = [
        {"id": row["id"], "baseline": abs(row["baseline"] - row["observed"]),
         "candidate": abs(row["candidate"] - row["observed"])}
        for row in forecast["final"]
    ]
    return forecast, pairs


def location_tables():
    demands = {"A": 40, "B": 35, "C": 25}
    sites = {"X": ("A", "B"), "Y": ("B", "C")}
    scores_without_c = {
        site: sum(demands[zone] for zone in area if zone != "C") for site, area in sites.items()
    }
    coverage = {site: sum(demands[zone] for zone in area) for site, area in sites.items()}
    weights = [Fraction(tenths, 10) for tenths in (6, 9, 12, 16, 19, 22, 25)]
    scores = [
        {"parameter": float(weight), "option": site,
         "value": float(scores_without_c[site] + weight * (coverage[site] - scores_without_c[site]))}
        for weight in weights for site in sites
    ]
    switch = Fraction(scores_without_c["X"] - scores_without_c["Y"], demands["C"])
    policy = {
        "unweighted_coverage": coverage,
        "feasible_when_c_is_mandatory": [site for site, area in sites.items() if "C" in area],
        "exact_switch_weight": str(switch),
    }
    return scores, policy


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    directory = parser.parse_args().output_dir
    directory.mkdir(parents=True, exist_ok=True)
    predictions, pairs = forecast_tables()
    scores, policy = location_tables()
    write_csv(directory / "forecast-development.csv", predictions["development"])
    write_csv(directory / "forecast-final.csv", predictions["final"])
    write_csv(directory / "paired-errors.csv", pairs)
    write_csv(directory / "decision.csv", scores)
    (directory / "policy.json").write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
