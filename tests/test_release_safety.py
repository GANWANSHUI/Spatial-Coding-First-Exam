"""Offline regressions for stopping, resuming and scoring independent submissions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image
import requests

from scfe import benchmark
from scfe.generate import http_turn
from scfe.run import write
from scfe.score import load_prediction


class BatchTests(unittest.TestCase):
    def test_interrupt_does_not_start_queued_scenes(self):
        started = Event()
        cancelled = Event()

        def job(example, output, args, stop):
            started.set()
            if stop.wait(3):
                cancelled.set()

        def interrupt(*args, **kwargs):
            self.assertTrue(started.wait(3))
            raise KeyboardInterrupt

        jobs = [("test", Path(f"test__{i}/single_rgb")) for i in range(9)]
        args = SimpleNamespace(workers=1, profile="single_rgb", out=Path("mock"))
        with patch.object(benchmark, "generate_one", side_effect=job) as worker, \
                patch.object(benchmark, "wait", side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
            benchmark.generate_batch(jobs, args, {})
        self.assertTrue(cancelled.is_set())
        self.assertEqual(worker.call_count, 1)

    def test_bad_http_responses_are_not_revisions(self):
        for result in ({"error": {"message": "provider error"}}, {"choices": []},
                       {"choices": [{"message": {"content": " "}}]},
                       {"choices": [{"message": {"refusal": "declined", "content": "no"}}]},
                       {"choices": [{"message": {"content": "x"}, "finish_reason": "content_filter"}]},
                       {"choices": [{"message": {"content": "x"}, "finish_reason": "length"}]}):
            response = Mock(status_code=200)
            response.json.return_value = result
            with self.subTest(result=result), patch("requests.post", return_value=response) as post:
                with self.assertRaises(OSError):
                    http_turn("example", {}, {}, Event())
                post.assert_called_once()

    def test_retry_cap_and_cancellation(self):
        limited = Mock(status_code=429, headers={"Retry-After": "2"})
        limited.raise_for_status.side_effect = requests.HTTPError()
        for cancel, calls in ((True, 1), (False, 3)):
            stop = Event()
            with patch.object(stop, "wait", return_value=cancel) as wait, \
                    patch("requests.post", return_value=limited) as post, self.assertRaises(OSError):
                http_turn("example", {}, {}, stop)
            self.assertEqual(post.call_count, calls)
            wait.assert_called_with(2)

    def test_road_and_tabletop_background(self):
        counts = np.array([[0, 0, 1], [0, 1, 0]])
        row = ({"miou": 0.5}, counts, [0, 1])
        groups = benchmark.aggregate({"kitti2015": [row], "ycb": [row]})
        self.assertEqual(groups["kitti2015"]["metrics"]["miou_foreground"], 0.5)
        self.assertEqual(groups["ycb"]["metrics"]["miou_foreground"], 1.0)


class PredictionTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.example = root / "dataset__001/single_rgb"
        self.example.mkdir(parents=True)
        self.output = root / "output"
        self.pred = self.output / "prediction"
        self.pred.mkdir(parents=True)
        matrix = np.eye(3).tolist()
        grid = dict(rgb_size=[3, 2], depth_size=[2, 1], target_frame_id="0128",
                    depth_kind="camera_z_metres", K_rgb=matrix, K_depth=matrix)
        write(self.example.parent / "camera_grid.json", grid)
        self.meta = dict(scene_id="001", profile="single_rgb")
        write(self.pred / "prediction.json", self.meta)
        np.save(self.pred / "depth_m.npy", np.ones((1, 2), dtype=np.float32))
        Image.new("RGB", (3, 2)).save(self.pred / "rgb.png")
        Image.new("L", (3, 2)).save(self.pred / "semantic.png")

    def test_corrupt_prediction_not_skipped(self):
        self.assertEqual(benchmark.generate_one(self.example, self.output, None), "existing")
        (self.pred / "depth_m.npy").write_bytes(b"incomplete")
        stale = self.output / "metrics.json"
        stale.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Invalid prediction"):
            benchmark.generate_one(self.example, self.output, None)
        self.assertFalse(stale.exists())
        self.assertEqual((self.pred / "depth_m.npy").read_bytes(), b"incomplete")

    def test_wrong_dimensions_and_type(self):
        for name, mode, size in [("rgb", "RGB", (2, 3)), ("semantic", "RGB", (3, 2))]:
            path = self.pred / (name + ".png")
            original = path.read_bytes()
            Image.new(mode, size).save(path)
            with self.assertRaises(ValueError):
                load_prediction(self.example, self.output)
            path.write_bytes(original)

    def test_optional_metadata_cannot_contradict_target(self):
        for extra in (dict(target_frame_id="bad"), dict(render_camera={"source": "legacy_gt"}),
                      dict(depth_kind="range"), dict(profile="single_calibrated",
                      render_camera={"K_depth": np.diag([2., 1., 1.]).tolist()})):
            meta = self.meta | extra
            write(self.pred / "prediction.json", meta)
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                load_prediction(self.example.with_name(meta["profile"]), self.output)
