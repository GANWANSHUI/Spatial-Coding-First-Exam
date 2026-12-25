"""Visible-surface metrics and aggregation with missing camera estimates."""
import csv
from importlib.util import find_spec
import json
from pathlib import Path
import unittest

import numpy as np

from scfe.benchmark import aggregate
from scfe.geometry import surface_metrics
from tools.overall import evaluate


class GeometryTests(unittest.TestCase):
    def test_no_estimate_or_no_overlap(self):
        g = np.ones((1, 2))
        for k, p, coverage in [(None, g, 1), (np.eye(3), g * 0, 0)]:
            with self.subTest(coverage=coverage):
                m = surface_metrics(g, p, g, np.eye(3), k)
                self.assertEqual(m, dict(point_m=None, cd_m=None, coverage_3d=coverage))

    def test_missing_geometry_does_not_bias_summary(self):
        counts = np.array([[2, 0]])
        rows = [(dict(point_m=v, cd_m=v, coverage_3d=1), counts, [1]) for v in (0., None)]
        group = aggregate({"dataset": rows})["dataset"]
        self.assertEqual(group["geometry_scored"], 1)
        self.assertIsNone(group["metrics"]["point_m"])
        self.assertIsNone(group["metrics"]["cd_m"])
        self.assertEqual(group["metrics"]["miou"], 1.)

    @unittest.skipUnless(find_spec("scipy"), "geometry extra")
    def test_camera_shift_and_bidirectional_nearest_neighbors(self):
        # x coordinates [0,1,2] and [-1,0,1] at z=1. The shared mask
        # excludes one missing prediction and a masked reference pixel.
        k = np.eye(3)
        k[0, 2] = 1
        g = np.ones((1, 5))
        m = surface_metrics(g, [[1, 1, 1, np.nan, 1]], [[1, 1, 1, 1, 0]], np.eye(3), k)
        self.assertAlmostEqual(m["point_m"], 1.)
        self.assertAlmostEqual(m["cd_m"], 1 / 3)
        self.assertEqual(m["coverage_3d"], .75)

    @unittest.skipUnless(find_spec("scipy"), "geometry extra")
    def test_sampled_cd_reproducible(self):
        g = np.ones((100, 100))
        k = np.diag([100., 100., 1.])
        args = (g, g * 1.1, g, k, k)
        self.assertEqual(surface_metrics(*args), surface_metrics(*args))

    def test_reference_results(self):
        root = Path(__file__).resolve().parents[1] / "data/reference"
        report = json.loads((root / "summary-single_rgb.json").read_text())
        with (root / "per-case-single_rgb.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len({r["case"] for r in rows}), 120)
        self.assertAlmostEqual(np.mean(list(evaluate(report).values())), 79.51, places=2)
        for key, expected in [("point_m", 1.155160405), ("cd_m", .373390812), ("coverage_3d", .999413711)]:
            self.assertAlmostEqual(report["overall"][key], expected)
            self.assertAlmostEqual(np.mean([float(r[key]) for r in rows]), expected)
