"""Opt-in integration check using the official Blender archive on a root Linux host."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scfe import run


@unittest.skipUnless(os.environ.get("SCFE_SANDBOX") == "chroot", "requires local Blender chroot")
class LocalSandboxTests(unittest.TestCase):
    def test_isolation_and_render(self):
        executable = os.environ["BLENDER"]
        example = run.EXAMPLES / "tabletop__graspnet_scene_0136/single_rgb"
        with TemporaryDirectory() as tmp:
            private = Path(tmp) / "private"
            private.mkdir()
            markers = [private / name for name in ("evaluation-target", "credential")]
            for marker in markers:
                marker.write_text("host only")
            work = Path(tmp) / "job"
            work.mkdir()
            run.check_sandbox(work, executable)
            probe = """
import errno, os, socket
from pathlib import Path
assert os.getuid() == os.geteuid() == os.getgid() == 65534 and not os.getgroups()
assert not any(Path(x).exists() for x in MARKERS)
assert not Path('/proc/self/root').exists()
for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
    try:
        socket.socket(family)
    except PermissionError:
        pass
    else:
        raise AssertionError('network socket available')
try:
    Path('input/task.json').write_text('changed')
except PermissionError:
    pass
else:
    raise AssertionError('input is writable')
Path('workspace-check').write_text('passed')
"""
            code = probe.replace("MARKERS", repr([str(m) for m in markers]))
            code += "\n" + (example / "build_scene.py").read_text()
            run.build(work, run.read(example / "task.json"), code, executable, isolated=True)
            self.assertEqual((work / "workspace-check").read_text(), "passed")
            self.assertTrue((work / "checks/view_0.png").is_file())
            run.export(work, example, executable, isolated=True)
            for name in ("rgb.png", "semantic.png", "depth_m.npy", "prediction.json"):
                self.assertGreater((work / "prediction" / name).stat().st_size, 0)
            self.assertEqual(json.loads((work / "prediction/prediction.json").read_text())["profile"], "single_rgb")
