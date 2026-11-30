"""Check missing glyphs, text clipping and tick collisions on a rendered figure."""

from itertools import combinations
import logging
import warnings

from matplotlib.axis import Tick
from matplotlib.text import Text


class FontMessages(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


def drawn_messages(figure):
    logger = logging.getLogger("matplotlib")
    captured = FontMessages()
    logger.addHandler(captured)
    try:
        with warnings.catch_warnings(record=True) as emitted:
            warnings.simplefilter("always")
            figure.canvas.draw()
    finally:
        logger.removeHandler(captured)
    return dict.fromkeys([*(str(item.message) for item in emitted), *captured.messages])


def visible_label(text):
    return text.get_visible() and text.get_text().strip()


def labels_intersect(first, second, tolerance):
    dx = min(first.x1, second.x1) - max(first.x0, second.x0)
    dy = min(first.y1, second.y1) - max(first.y0, second.y0)
    return dx > tolerance and dy > tolerance


def shown_ticks(axis):
    left, right = sorted(axis.get_view_interval())
    margin = (right - left) * 1e-10
    ticks = axis.get_major_ticks() + axis.get_minor_ticks()
    return [
        label for tick in ticks if left - margin <= tick.get_loc() <= right + margin
        for label in (tick.label1, tick.label2) if visible_label(label)
    ]


def audit_layout(figure, tolerance=1):
    """Render an Agg-backed figure and check its current physical canvas."""
    checks = ("missing glyph", "text outside canvas", "overlapping ticks")
    issues = [
        {"kind": checks[0], "detail": message}
        for message in drawn_messages(figure)
        if "glyph" in message.casefold() and "missing from" in message.casefold()
    ]
    renderer = figure.canvas.get_renderer()
    frame = figure.bbox.padded(tolerance)
    excluded = {label for tick in figure.findobj(Tick) for label in (tick.label1, tick.label2)}
    drawn_ticks = set()
    for number, axes in enumerate(figure.axes, start=1):
        if not axes.get_visible():
            excluded.update(axes.findobj(Text))
            continue
        for axis in (axes.xaxis, axes.yaxis):
            if not axes.axison or not axis.get_visible():
                excluded.update(axis.findobj(Text))
                continue
            labels = {text: text.get_window_extent(renderer) for text in shown_ticks(axis)}
            drawn_ticks.update(labels)
            for first, second in combinations(labels, 2):
                if labels_intersect(labels[first], labels[second], tolerance):
                    detail = f"Axes {number}, {axis.axis_name}: {first.get_text()!r} and {second.get_text()!r}"
                    issues.append({"kind": checks[2], "detail": detail})
                    break
    outside = set()
    for artist in (set(figure.findobj(Text)) - excluded) | drawn_ticks:
        if not visible_label(artist):
            continue
        box = artist.get_window_extent(renderer)
        if not (frame.contains(box.x0, box.y0) and frame.contains(box.x1, box.y1)):
            outside.add(artist.get_text())
    issues.extend({"kind": checks[1], "detail": label} for label in sorted(outside))
    return {
        "status": "fail" if issues else "pass",
        "size_inches": [float(size) for size in figure.get_size_inches()],
        "checks": checks,
        "issues": issues,
    }
