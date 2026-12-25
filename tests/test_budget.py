"""No live model calls. Check the stopping rules and durable usage logs."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from scfe.generate import session
from scfe.run import EXAMPLES, read, run


class GenerationBudgetTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.example = EXAMPLES / "tabletop__graspnet_scene_0136/single_rgb"
        self.output = self.folder / "case/single_rgb"
        self.args = SimpleNamespace(data=EXAMPLES.parent / "data/samples", transport="codex",
                                    max_rounds=None, max_consecutive_failures=2,
                                    model="test", blender="blender")
        sandbox = patch("scfe.generate.check_sandbox")
        sandbox.start()
        self.addCleanup(sandbox.stop)

    def events(self):
        path, = (self.output.parent / "usage").glob("*.jsonl")
        return [json.loads(line) for line in path.read_text().splitlines()]

    def test_no_valid_scene_preserves_usage(self):
        with patch("scfe.generate.subscription.request", return_value=("invalid", {"output_tokens": 4})) as call:
            with self.assertRaisesRegex(RuntimeError, "consecutive_failures"):
                run(self.example, self.output, "blender", session(self.args, self.output))
        self.assertFalse(self.output.exists())
        self.assertEqual(call.call_count, 2)
        self.assertEqual(sum(r["usage"]["output_tokens"] for r in self.events() if "usage" in r), 8)
        self.assertEqual(self.events()[-1]["reason"], "consecutive_failures")

    def test_interruption_preserves_earlier_turn(self):
        with patch("scfe.generate.subscription.request", side_effect=[("invalid", None), KeyboardInterrupt()]):
            with self.assertRaises(KeyboardInterrupt):
                run(self.example, self.output, "blender", session(self.args, self.output))
        self.assertEqual(self.events()[-1]["round"], 1)
        self.assertIsNone(self.events()[-1]["usage"])
        self.assertNotIn("invalid", json.dumps(self.events()))

    def test_reset_on_success_and_use_last_valid_build(self):
        def make(work, *args, **kwargs):
            (work / "checks").mkdir()
            Image.new("RGB", (8, 8)).save(work / "checks/view_0.png")
        replies = [("invalid", None), ('{"code":"test"}', None), ("invalid", None), ("invalid", None)]
        with patch("scfe.generate.subscription.request", side_effect=replies), patch("scfe.generate.build", make):
            last = session(self.args, self.output)(self.folder, read(self.example / "task.json"))
        self.assertEqual(last.name, "round-2")
        self.assertEqual(self.events()[-1]["rounds"], 4)
        self.assertEqual(read(last / "generation.json")["stop"], "consecutive_failures")

    def test_unbounded_session_still_stops_on_empty_endpoint_reply(self):
        self.args.max_consecutive_failures = 0
        self.args.transport = "http"
        self.args.base_url = "https://endpoint.invalid"
        with patch("scfe.generate.requests.post") as send:
            send.return_value.status_code = 200
            send.return_value.json.return_value = {"choices": []}
            with self.assertRaisesRegex(OSError, "no usable choices"):
                run(self.example, self.output, "blender", session(self.args, self.output))
        send.assert_called_once()
        self.assertEqual(self.events()[-1]["reason"], "transport_error")

    def test_explicit_turn_limit(self):
        self.args.max_rounds = 3
        self.args.max_consecutive_failures = 0
        with patch("scfe.generate.subscription.request", return_value=("invalid", None)) as call:
            with self.assertRaisesRegex(RuntimeError, "max_rounds"):
                run(self.example, self.output, "blender", session(self.args, self.output))
        self.assertEqual(call.call_count, 3)
