import importlib.util
from pathlib import Path
import sys
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / ".agents/skills/math-modeling-figures/scripts"
sys.path.insert(0, str(SCRIPTS))
HAS_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


@unittest.skipUnless(HAS_MATPLOTLIB, "Matplotlib is optional for this skill")
class FigureLayoutTests(unittest.TestCase):
    def fresh_figure(self):
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        figure = Figure(figsize=(4.5, 2.5), dpi=100)
        FigureCanvasAgg(figure)
        return figure

    def test_offscreen_ticks_do_not_count_as_clipping(self):
        from figure_layout import audit_layout
        from matplotlib.ticker import FixedLocator

        figure = self.fresh_figure()
        axes = figure.subplots()
        axes.set_xlim(0, 1)
        axes.xaxis.set_major_locator(FixedLocator([-25, 0.2, 0.8, 25]))
        axes.set_xlabel("Demand index")
        figure.set_layout_engine("constrained")
        self.assertEqual(audit_layout(figure)["status"], "pass")

    def test_observations_display_labels_and_counts_without_drawing_a_missing_point(self):
        from types import SimpleNamespace

        from matplotlib import pyplot as plt

        from figure_layout import audit_layout
        from plot_inputs import observations
        from plot_views import observations_view

        rows, summary = observations([
            {"group": "A", "value": None}, {"group": "B", "value": 0.0},
        ], "group", "value")
        args = SimpleNamespace(group_label={"A": "Group A"}, value_label="Reading", value="value", unit="Hz")
        figure = observations_view(rows, summary, args)
        self.addCleanup(plt.close, figure)
        axes = figure.axes[0]
        self.assertEqual([label.get_text() for label in axes.get_xticklabels()], ["Group A\n0/1", "B\n1/1"])
        self.assertEqual([label.get_text() for label in axes.texts], ["No measurements"])
        self.assertEqual(len(axes.collections), 1)
        self.assertEqual(axes.collections[0].get_offsets()[0, 1], 0.0)
        self.assertEqual(audit_layout(figure)["status"], "pass")

    def test_layout_defects_are_found_and_clear_after_repair(self):
        from figure_layout import audit_layout

        figure = self.fresh_figure()
        axes = figure.subplots()
        axes.set_xticks([0.48, 0.52], labels=["First scenario", "Second scenario"])
        clipped = figure.text(-0.1, 0.9, "Off page")
        missing = figure.text(0.5, 0.94, "\u0378", fontfamily="DejaVu Sans")
        issues = audit_layout(figure)["issues"]
        self.assertEqual(
            {issue["kind"] for issue in issues},
            {"text outside canvas", "overlapping ticks", "missing glyph"},
        )
        clipped.set_position((0.04, 0.94))
        missing.set_text("Verified")
        axes.set_xticks([0.2, 0.8], labels=["First scenario", "Second scenario"])
        self.assertEqual(audit_layout(figure)["status"], "pass")


if __name__ == "__main__":
    unittest.main()
