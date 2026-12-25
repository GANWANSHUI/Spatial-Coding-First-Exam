"""Regression tests for observation selection and the model feedback boundary."""
import base64
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from scfe.generate import session
from scfe.run import EXAMPLES, PROFILES, read


class ProtocolTests(unittest.TestCase):
    def test_frozen_selection(self):
        rows = [json.loads(line) for line in
                (EXAMPLES.parent / "data/index.jsonl").read_text().splitlines()]
        self.assertEqual(len({r["case"] for r in rows}), 120)
        self.assertEqual(sorted(Counter(r["dataset"] for r in rows).values()), [20] * 6)
        for row in rows:
            self.assertEqual(len(row["views"]), 5)
            for profile in PROFILES:
                indices = row["profiles"][profile]
                self.assertEqual(indices[0], 0)
                self.assertEqual(len(set(indices)), 3 if profile.startswith("mv3") else 1)
                paths = [row["views"][i]["rgb"] for i in indices]
                sample = EXAMPLES / f'{row["domain"]}__{row["source_scene"]}' / profile / "task.json"
                if sample.exists():
                    views = read(sample)["views"]
                    self.assertEqual(paths, [v["rgb"] for v in views])
                    for v in views:
                        self.assertEqual("K_rgb" in v, profile != "single_rgb")
                        self.assertEqual("T_target_from_camera" in v, profile != "single_rgb")

    @patch.dict(os.environ, {"NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
    def test_revision_and_stop(self):
        requests = []
        replies = [{"code": "first program"}, {"code": "second program"}, {"done": True}]

        class Endpoint(BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                content = json.dumps(replies[len(requests) - 1])
                body = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        def fixture_builder(work, task, code, executable, isolated):
            self.assertTrue(isolated)
            self.assertNotIn("rgb", task["views"][0])
            self.assertNotIn("K_rgb", task["views"][0])
            (work / "checks").mkdir()
            color = "red" if code == "first program" else "blue"
            Image.new("RGB", (8, 8), color).save(work / "checks/view_0.png")

        with TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Endpoint) as server:
            root = Path(tmp)
            task = read(EXAMPLES / "driving__scene-0560/single_rgb/task.json")
            rgb = root / task["views"][0]["rgb"]
            rgb.parent.mkdir(parents=True)
            Image.new("RGB", (8, 8), "green").save(rgb)
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                args = SimpleNamespace(data=root, model="test", blender="blender", max_rounds=3,
                                       base_url=f"http://127.0.0.1:{server.server_port}/v1")
                with patch("scfe.generate.check_sandbox"), patch("scfe.generate.build", side_effect=fixture_builder):
                    last = session(args)(root, task)
                self.assertEqual(last.name, "round-2")
                self.assertEqual(len(requests), 3)
                messages = requests[-1]["messages"]
                urls = [part["image_url"]["url"] for msg in messages if msg["role"] == "user"
                        for part in msg["content"] if part["type"] == "image_url"]
                self.assertEqual(len(set(urls)), 3)
                for url in urls:
                    self.assertTrue(base64.b64decode(url.split(",")[1]).startswith(b"\x89PNG"))
                self.assertNotIn("ground_truth", json.dumps(messages))
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
