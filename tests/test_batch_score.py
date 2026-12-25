import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from scfe import benchmark


class BatchScoreTests(unittest.TestCase):
    def test_dataset_iou_pooling_and_complete_report(self):
        # Two unequally sized masks per dataset distinguish pooled IoU from a
        # mean of per-scene IoUs. Each dataset still contributes one overall vote.
        jobs = [(str(dataset), Path(str(dataset)) / f"{dataset}__{scene}" / "single_rgb")
                for dataset in range(6) for scene in range(20)]

        def prediction(example, output, data, learned, *, geometry):
            dataset, scene = map(int, example.parent.name.split("__"))
            counts = np.array([[9, 0]] if scene % 2 else [[0, 1]])
            return {"miou": float(scene % 2), "miou_foreground": float(scene % 2),
                    "abs_rel": float(dataset)}, counts, [1]

        with TemporaryDirectory() as tmp:
            args = SimpleNamespace(command="score", profile="single_rgb", full=False,
                                   out=Path(tmp), data=Path(tmp))
            with patch.object(benchmark, "prepare", return_value=jobs), \
                    patch.object(benchmark, "score_with_counts", side_effect=prediction):
                benchmark.execute(args)
            report = json.loads((args.out / "summary-single_rgb.json").read_text())
            self.assertEqual((report["expected"], report["scored"], report["failures"]), (120, 120, {}))
            self.assertEqual([r["scored"] for r in report["datasets"].values()], [20]*6)
            self.assertAlmostEqual(report["overall"]["miou"], 0.9)
            self.assertAlmostEqual(report["overall"]["abs_rel"], 2.5)
            with (args.out / "per-case-single_rgb.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 120)
