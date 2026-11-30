#!/usr/bin/env python3
"""Recompute two small teaching examples before plotting or writing."""

import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
from statistics import fmean, linear_regression



SITE_DEMAND = {"A": 40, "B": 35, "C": 25}
SITE_COVERAGE = {"X": ("A", "B"), "Y": ("B", "C")}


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
    scores_without_c = {
        site: sum(SITE_DEMAND[zone] for zone in area if zone != "C") for site, area in SITE_COVERAGE.items()
    }
    coverage = {site: sum(SITE_DEMAND[zone] for zone in area) for site, area in SITE_COVERAGE.items()}
    weights = [Fraction(tenths, 10) for tenths in (6, 9, 12, 16, 19, 22, 25)]
    scores = [
        {"parameter": float(weight), "option": site,
         "value": float(scores_without_c[site] + weight * (coverage[site] - scores_without_c[site]))}
        for weight in weights for site in SITE_COVERAGE
    ]
    switch = Fraction(scores_without_c["X"] - scores_without_c["Y"], SITE_DEMAND["C"])
    policy = {
        "unweighted_coverage": coverage,
        "feasible_when_c_is_mandatory": [row["site"] for row in site_checks() if row["feasible"]],
        "exact_switch_weight": str(switch),
    }
    return scores, policy



def site_checks():
    required = {"C"}
    checks = []
    for site, area in SITE_COVERAGE.items():
        missing = sorted(required.difference(area))
        checks.append({
            "scenario": "require-C", "site": site, "covered_demand": sum(SITE_DEMAND[zone] for zone in area),
            "missing_required": ", ".join(missing), "feasible": not missing,
        })
    return checks


def paper_numbers(pairs, policy):
    metrics = {
        "baseline_mae": fmean(row["baseline"] for row in pairs),
        "trend_mae": fmean(row["candidate"] for row in pairs),
        "unweighted_X": policy["unweighted_coverage"]["X"],
        "unweighted_Y": policy["unweighted_coverage"]["Y"],
        "switch_weight": float(Fraction(policy["exact_switch_weight"])),
    }
    return [{"metric": metric, "value": value} for metric, value in metrics.items()]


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
    write_csv(directory / "site-feasibility.csv", site_checks())
    write_csv(directory / "paper-numbers.csv", paper_numbers(pairs, policy))
    (directory / "policy.json").write_text(json.dumps(policy, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
