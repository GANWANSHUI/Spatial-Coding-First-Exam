"""Check the report calculation independently of rendering and learned metrics."""
from statistics import mean
from unittest.mock import patch
import unittest

from tools.overall import DATASETS, evaluate


class OverallTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "profile": "single_rgb", "full": True, "failures": {},
            "expected": 120, "scored": 120,
            "datasets": {
                name: {"scored": 20, "metrics": {
                    "delta1": 1, "abs_rel": i % 2, "miou": 0.5, "ssim": 0.75, "lpips": 0.25
                }} for i, name in enumerate(DATASETS)
            },
        }

    def test_transform_before_averaging(self):
        scores = evaluate(self.report)
        self.assertEqual(list(scores.values()), [81.25, 68.75] * 3)
        self.assertAlmostEqual(mean(scores.values()), 75.0)

    def test_incomplete_or_wrong_profile(self):
        for changes in ({"full": False}, {"profile": "mv3_wide"}, {"scored": 119},
                        {"failures": {"missing": "no prediction"}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                evaluate({**self.report, **changes})
        self.report["datasets"]["ycb"]["scored"] = 19
        with self.assertRaises(ValueError):
            evaluate(self.report)

    def test_invalid_metrics(self):
        metrics = self.report["datasets"]["kitti2015"]["metrics"]
        for key, value in (("miou", 68.34), ("delta1", 92.95), ("abs_rel", -0.1),
                           ("lpips", float("nan"))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                with patch.dict(metrics, {key: value}):
                    evaluate(self.report)
