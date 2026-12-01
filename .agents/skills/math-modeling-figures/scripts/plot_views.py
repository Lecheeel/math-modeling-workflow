"""Draw evidence views with Matplotlib."""

from itertools import cycle

import matplotlib.pyplot as plt
import numpy as np


COLORS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#595959")


def quantity(label, unit):
    return f"{label} ({unit})" if unit else label


def paired_view(rows, summary, args):
    ordered = sorted(rows, key=lambda row: row["difference"])
    positions = list(range(1, len(ordered) + 1))
    fig, ax = plt.subplots(figsize=(5.9, 2.5 + min(len(ordered), 12) * 0.15), layout="constrained")
    mean = summary["mean_difference"]
    zero_label = "Mean difference = 0" if mean == 0 else None
    ax.axvline(0, color="0.35", linewidth=1, label=zero_label)
    if mean != 0:
        ax.axvline(mean, color=COLORS[1], linestyle="--", label=f"Mean difference {mean:+.3g}")
    ax.scatter([row["difference"] for row in ordered], positions, color=COLORS[0], s=27, zorder=3)
    ax.set_xlabel(quantity(f"{args.candidate_label} − {args.baseline_label}", args.unit))
    if len(ordered) <= 12:
        ax.set_yticks(positions, [row["id"] for row in ordered])
        ax.set_ylabel("Matched observations")
    else:
        ax.set_ylabel("Matched observations (sorted)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), borderaxespad=0)
    return fig


def forecast_view(rows, summary, args):
    fig, (parity, errors) = plt.subplots(1, 2, figsize=(7.2, 3.4), layout="constrained")
    observed = [row["observed"] for row in rows]
    values = [row[key] for row in rows for key in ("observed", "baseline", "candidate")]
    low, high = min(values), max(values)
    margin = (high - low) * 0.075 if high > low else (abs(low) * 0.075 or 1)
    bounds = (low - margin, high + margin)
    parity.plot(bounds, bounds, color="0.45", linestyle="--", linewidth=1)
    parity.set(xlim=bounds, ylim=bounds, ylabel=quantity("Predicted", args.unit))
    parity.set_aspect("equal", adjustable="box")
    errors.axhline(0, color="0.45", linestyle="--", linewidth=1)
    errors.set(xlim=bounds, ylabel=quantity("Prediction − observed", args.unit))
    parity.set_title("Observed vs. predicted", loc="left")
    errors.set_title("Residual by observed value", loc="left")
    handles = []
    for method, label, color, marker, size in (
        ("baseline", args.baseline_label, COLORS[0], "o", 38),
        ("candidate", args.candidate_label, COLORS[1], "D", 64),
    ):
        style = {"marker": marker, "s": size, "facecolors": "none", "edgecolors": color,
                 "linewidths": 1.45, "label": label, "zorder": 3}
        parity.scatter(observed, [row[method] for row in rows], **style)
        handles.append(errors.scatter(observed, [row[f"{method}_residual"] for row in rows], **style))
    threshold = summary.get("alert_if_at_least")
    if threshold is not None and bounds[0] <= threshold <= bounds[1]:
        mark = {"color": "0.25", "linestyle": ":", "linewidth": 1}
        parity.axhline(threshold, **mark)
        parity.axvline(threshold, **mark)
        handles.append(errors.axvline(threshold, **mark, label=f"Alert cutoff {threshold:g}"))
    for ax in (parity, errors):
        ax.set_xlabel(quantity("Observed", args.unit))
    fig.legend(handles=handles, loc="outside lower center", ncols=len(handles))
    return fig


def observations_view(rows, summary, args):
    groups = summary["groups"]
    values = {label: [] for label in groups}
    for row in rows:
        if row["value"] is not None:
            values[row["group"]].append(row["value"])

    fig, ax = plt.subplots(figsize=(max(5.9, 0.92 * len(groups)), 3.35), layout="constrained")
    rng = np.random.default_rng(523)
    for position, sample in enumerate(values.values(), start=1):
        if not sample:
            ax.text(position, 0.5, "No measurements", transform=ax.get_xaxis_transform(),
                    ha="center", va="center", color="0.38", fontsize=9)
            continue
        offsets = rng.uniform(-0.16, 0.16, len(sample))
        ax.boxplot(sample, positions=[position], widths=0.45, showfliers=False, manage_ticks=False,
                   boxprops={"color": "0.35"}, whiskerprops={"color": "0.35"},
                   capprops={"color": "0.35"}, medianprops={"color": "0.16"}, zorder=3)
        ax.scatter(position + offsets, sample, s=22, color=COLORS[0], alpha=0.72,
                   edgecolors="white", linewidths=0.35, zorder=4)
    labels = [
        f"{args.group_label.get(group, group)}\n{counts['observed']}/{counts['total']}"
        for group, counts in groups.items()
    ]
    ax.set_xticks(range(1, len(groups) + 1), labels)
    ax.set_xlim(0.5, len(groups) + 0.5)
    ax.set_xlabel("Group (measured / total)")
    ax.set_ylabel(quantity(args.value_label or args.value, args.unit))
    return fig


def decision_view(rows, summary, args):
    fig, ax = plt.subplots(figsize=(5.9, 3.35), layout="constrained")
    choices = {option: [] for option in summary["options"]}
    for row in rows:
        choices[row["option"]].append((row["parameter"], row["value"]))
    markers = cycle(("o", "s", "^", "D", "v", "P"))
    styles = cycle(("-", "--", "-.", ":"))
    for (option, points), marker, line in zip(choices.items(), markers, styles):
        x, y = zip(*sorted(points))
        ax.plot(x, y, marker=marker, markersize=4, linestyle=line, label=option)
    tied_parameters = set(summary["ties_on_grid"])
    if tied_parameters:
        ties = sorted({
            (row["parameter"], row["value"])
            for row in rows
            if row["parameter"] in tied_parameters and row["best_on_grid"]
        })
        x, y = zip(*ties)
        label = f"Best values tied at {x[0]:g}" if len(x) == 1 else "Best values tied on grid"
        ax.scatter(x, y, marker="o", s=105, facecolors="none", edgecolors="0.15", label=label, zorder=4)
    ax.set_xlabel(args.parameter_label)
    ax.set_ylabel(quantity(args.value_label, args.unit))
    ax.legend(loc="best")
    return fig
