#!/usr/bin/env python3
"""Generate observation, paired, forecast or decision figures from a UTF-8 CSV."""

import argparse
import csv
import json
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

from plot_inputs import decision, forecast, observations, paired, read_rows


STYLE = Path(__file__).resolve().parents[1] / "assets" / "paper.mplstyle"


def finite_threshold(value):
    value = float(value)
    if not isfinite(value):
        raise argparse.ArgumentTypeError("Provide a finite cutoff.")
    return value


def group_name(value):
    key, _, label = value.partition("=")
    if not key.strip() or not label.strip():
        raise argparse.ArgumentTypeError("Use CATEGORY=LABEL for each group label.")
    return key.strip(), label.strip()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("input", type=Path, help="UTF-8 CSV of observations or computed results")
    shared.add_argument("--output-dir", type=Path, required=True)
    shared.add_argument("--format", choices=("pdf", "svg", "png"), nargs="+", default=["pdf"], dest="formats")
    shared.add_argument("--unit", default="", help="Quantity unit shown on the axes")
    shared.add_argument("--font", help="Installed Matplotlib font family for labels")
    shared.add_argument("--audit-layout", action="store_true", help="Check text within the fixed export canvas.")
    choices = parser.add_subparsers(dest="kind", required=True)
    for kind, help_text in (
        ("paired", "matched differences"), ("forecast", "prediction and residuals on matched observations"),
    ):
        command = choices.add_parser(kind, parents=[shared], help=help_text)
        command.add_argument("--baseline-label", default="Baseline")
        command.add_argument("--candidate-label", default="Candidate")
        if kind == "forecast":
            command.add_argument("--threshold", type=finite_threshold, help="Alert cutoff with an inclusive >= rule")
    command = choices.add_parser("observations", parents=[shared], help="measured values and coverage by group")
    command.add_argument("--group", required=True, help="Group column in the CSV")
    command.add_argument("--value", required=True, help="Numeric measurement column in the CSV")
    command.add_argument("--value-label", help="Display label for the measurement")
    command.add_argument("--group-label", type=group_name, action="append", default=[], help="Repeatable CATEGORY=LABEL")
    command.add_argument("--missing", action="append", default=[], help="Repeatable marker for missing values")
    command = choices.add_parser("decision", parents=[shared], help="best feasible options across a parameter grid")
    command.add_argument("--direction", choices=("min", "max"), required=True)
    command.add_argument("--parameter-label", default="Parameter")
    command.add_argument("--value-label", default="Objective value")
    return parser, parser.parse_args()


def generate(args):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import font_manager, pyplot as plt
    from matplotlib.transforms import Bbox
    from figure_layout import audit_layout
    from plot_views import decision_view, forecast_view, observations_view, paired_view

    if args.kind == "observations":
        if args.group == args.value:
            raise ValueError("Select different group and measurement columns.")
        missing = {"", *(marker.strip() for marker in args.missing)}
        rows, digest = read_rows(args.input, args.group, (args.value,), missing=missing)
        rows, summary = observations(rows, args.group, args.value)
        group_labels = dict(args.group_label)
        if len(group_labels) != len(args.group_label) or group_labels.keys() - summary["groups"].keys():
            raise ValueError("Use one display label per named group present in the CSV.")
        labels = [group_labels.get(group, group) for group in summary["groups"]]
        if len(set(labels)) != len(labels):
            raise ValueError("Use distinct display labels for the groups.")
        args.group_label = group_labels
        draw = observations_view
    elif args.kind == "decision":
        rows, digest = read_rows(args.input, "option", ("parameter", "value"))
        summary = decision(rows, args.direction)
        draw = decision_view
    elif args.kind == "forecast":
        rows, digest = read_rows(args.input, "id", ("observed", "baseline", "candidate"))
        summary = forecast(rows, args.threshold)
        draw = forecast_view
    else:
        rows, digest = read_rows(args.input, "id", ("baseline", "candidate"))
        summary = paired(rows)
        draw = paired_view

    kind = args.kind
    figures = [f"{kind}.{extension}" for extension in dict.fromkeys(args.formats)]
    results = f"{kind}-values.csv"
    record = f"{kind}.json"
    names = [*figures, results, record]
    source = args.input.resolve()
    if any((args.output_dir / name).resolve() == source for name in names):
        raise ValueError("Choose an output directory that will preserve the input CSV.")
    if args.font:
        font_manager.findfont(args.font, fallback_to_default=False)
    metadata = {
        "input": args.input.as_posix(), "input_sha256": digest, "figures": figures, "computed_values": results,
        "settings": {key: value for key, value in vars(args).items() if key not in ("input", "output_dir", "formats")},
        "summary": summary,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output_dir) as temporary:
        folder = Path(temporary)
        with (folder / results).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        with plt.style.context(str(STYLE)):
            if args.font:
                plt.rcParams["font.family"] = [args.font, "DejaVu Sans"]
            figure = draw(rows, summary, args)
            try:
                bounds = "tight"
                if args.audit_layout:
                    report = audit_layout(figure)
                    if report["issues"]:
                        details = "\n".join(f"{issue['kind']}: {issue['detail']}" for issue in report["issues"])
                        raise ValueError(f"Figure layout check failed.\n{details}")
                    metadata["layout"] = report
                    bounds = Bbox.from_bounds(0, 0, *report["size_inches"])
                for name in figures:
                    figure.savefig(folder / name, bbox_inches=bounds, pad_inches=0.06)
            finally:
                plt.close(figure)
        (folder / record).write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8",
        )
        for name in names:
            (folder / name).replace(args.output_dir / name)
    print(f"Created {', '.join(names)} in {args.output_dir}.")


def main():
    parser, args = parse_args()
    try:
        generate(args)
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
