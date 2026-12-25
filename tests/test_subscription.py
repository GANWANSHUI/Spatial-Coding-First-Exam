import json
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from scfe import benchmark, subscription
from scfe.generate import image_part


class SubscriptionTests(unittest.TestCase):
    def test_multiturn_image_order_and_usage(self):
        with TemporaryDirectory() as tmp:
            images = []
            for i in range(3):
                path = Path(tmp) / f"{i}.png"
                Image.new("RGB", (4, 4), (i, 0, 0)).save(path)
                images.append(image_part(path))
            messages = [{"role": "system", "content": "reconstruct"},
                        {"role": "user", "content": images[:2]},
                        {"role": "assistant", "content": '{"code":"first"}'},
                        {"role": "user", "content": images[2:]}]

            def run(cmd, **kwargs):
                self.assertEqual(cmd[cmd.index("--model") + 1], "gpt-6.3-astra")
                self.assertIn('model_reasoning_effort="max"', cmd)
                self.assertIn('forced_login_method="chatgpt"', cmd)
                self.assertEqual(list(kwargs["cwd"].iterdir()), [])
                attached = [cmd[i+1] for i, flag in enumerate(cmd) if flag == "--image"]
                colors = []
                for file in attached:
                    with Image.open(file) as view:
                        colors.append(view.getpixel((0, 0))[0])
                self.assertEqual(colors, [0, 1, 2])
                self.assertNotIn("data:image", kwargs["input"])
                self.assertIn("first", kwargs["input"])
                self.assertIn("[attached image 3]", kwargs["input"])
                Path(cmd[cmd.index("--output-last-message")+1]).write_text('{"done":true}')
                return CompletedProcess(cmd, 0, json.dumps({"type": "turn.completed",
                                                            "usage": {"output_tokens": 5}}), "")

            with patch("scfe.subscription.subprocess.run", side_effect=run):
                answer, usage = subscription.request("gpt-6.3-astra", "max", messages)
            self.assertTrue(json.loads(answer)["done"])
            self.assertEqual(usage["output_tokens"], 5)

    def test_explicit_rate_limit_wait_and_auth_stop(self):
        limited = {"type": "turn.failed", "error": {"message": "Quota reached. Try again in 2 minutes."}}
        denied = {"type": "turn.failed", "error": {"message": "Login required"}}
        attempts = [CompletedProcess([], 1, json.dumps(e), "") for e in (limited, denied)]
        with patch("scfe.subscription.subprocess.run", side_effect=attempts) as invoke, \
                patch("scfe.subscription.time.sleep") as sleep:
            with self.assertRaisesRegex(subscription.SubscriptionError, "Login required"):
                subscription.request("gpt-6.3-astra", "max", [{"role": "system", "content": "test"}])
            sleep.assert_called_once_with(120)
            self.assertEqual(invoke.call_count, 2)

    def test_rate_limit_retries_are_bounded(self):
        event = {"type": "turn.failed", "error": {"message": "Quota reached. Try again in 1 second."}}
        result = CompletedProcess([], 1, json.dumps(event), "")
        with patch("scfe.subscription.subprocess.run", return_value=result) as invoke, \
                patch("scfe.subscription.time.sleep") as sleep, self.assertRaises(subscription.SubscriptionError):
            subscription.request("test", "max", [{"role": "system", "content": "test"}])
        self.assertEqual(invoke.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_unexpected_tool_use_is_rejected(self):
        event = {"type": "item.started", "item": {"type": "command_execution"}}
        with patch("scfe.subscription.subprocess.run", return_value=CompletedProcess([], 0, json.dumps(event), "")):
            with self.assertRaisesRegex(subscription.SubscriptionError, "tool use"):
                subscription.request("gpt-6.3-astra", "max", [{"role": "system", "content": "test"}])

    def test_resume_checks_effort_and_skips_completed_prediction(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            example = root / "dataset__001" / "single_rgb"
            example.mkdir(parents=True)
            (example.parent / "camera_grid.json").write_text('{"rgb_size":[1,1],"depth_size":[1,1]}')
            output = root / "outputs"
            args = SimpleNamespace(command="generate", model="gpt-6.3-astra", transport="codex",
                                   reasoning_effort="max", base_url=None, max_rounds=None, out=output,
                                   profile="single_rgb", blender="blender", workers=1)
            with patch.object(benchmark, "prepare", return_value=[("dataset", example)]), \
                    patch.object(benchmark, "check_sandbox"), patch.object(benchmark, "run") as generate:
                benchmark.execute(args)
                self.assertEqual(generate.call_count, 1)
                pred = output / example.parent.name / example.name / "prediction"
                pred.mkdir(parents=True)
                (pred / "prediction.json").write_text('{"scene_id":"001","profile":"single_rgb"}')
                np.save(pred / "depth_m.npy", np.ones((1, 1), dtype=np.float32))
                Image.new("RGB", (1, 1)).save(pred / "rgb.png")
                Image.new("L", (1, 1)).save(pred / "semantic.png")
                benchmark.execute(args)
                self.assertEqual(generate.call_count, 1)
                record = json.loads((output / "generation-single_rgb.json").read_text())
                other_backend = "bubblewrap" if record.get("sandbox") == "chroot" else "chroot"
                with patch.dict("os.environ", {"SCFE_SANDBOX": other_backend}):
                    with self.assertRaisesRegex(ValueError, "different generation setup"):
                        benchmark.execute(args)
                args.reasoning_effort = "high"
                with self.assertRaisesRegex(ValueError, "different generation setup"):
                    benchmark.execute(args)
