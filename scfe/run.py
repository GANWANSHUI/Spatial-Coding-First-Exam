"""Build a scene, then render only the benchmark target."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

from .cameras import resolve
from .examples import EXAMPLES, source_scene

PACKAGE = Path(__file__).resolve().parent
PROFILES = ("single_rgb", "single_calibrated", "mv3_narrow", "mv3_wide")


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def executable_path(executable):
    found = shutil.which(executable)
    if found is None:
        raise FileNotFoundError(f"Blender executable not found: {executable}. Set --blender or BLENDER.")
    return Path(found).resolve()


def sandbox(work, executable, command):
    if shutil.which("bwrap") is None:
        raise FileNotFoundError("Online generation requires Bubblewrap (bwrap) on Linux.")
    mounts = []
    for directory in ("/usr", "/lib", "/lib64", "/bin"):
        if Path(directory).exists():
            mounts.extend(["--ro-bind", directory, directory])
    args = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
            "--setenv", "HOME", "/tmp", "--setenv", "LANG", "C.UTF-8",
            *mounts, "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--ro-bind", str(executable.parent), "/opt/blender",
            "--bind", str(work), "/work", "--chdir", "/work"]
    for name in ("input", "bridge.py", "build_scene.py", "export.py", "job.json"):
        if (work / name).exists():
            args.extend(["--ro-bind", str(work / name), "/work/" + name])
    return args + ["/opt/blender/" + executable.name, *command]


def sandbox_backend():
    backend = os.environ.get("SCFE_SANDBOX", "bubblewrap")
    if backend not in ("bubblewrap", "chroot"):
        raise ValueError(f"Unknown SCFE_SANDBOX: {backend}")
    return backend


def check_sandbox(work, executable):
    if sandbox_backend() == "chroot":
        from . import local_sandbox
        # Use an empty workspace: callers may keep other jobs in work.
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as log:
            trial = local_sandbox.run(Path(tmp), executable_path(executable), ["--version"], log, timeout=30)
            if trial.returncode:
                log.seek(0)
                raise OSError("Isolated Blender probe failed: " + log.read().decode(errors="replace")[-3000:])
        return
    command = sandbox(work, executable_path(executable), ["--version"])
    trial = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if trial.returncode:
        raise OSError("Cannot start isolated Blender: " + trial.stderr.strip())


def blender(work, script, args, executable, isolated=False):
    executable = executable_path(executable)
    script_root = Path("/work") if isolated else work
    flags = ["-b", "-noaudio", "-t", "2", "--disable-autoexec", "--python-exit-code", "1",
             "--python", str(script_root / script), *args]
    with (work / "blender.log").open("a") as log:
        if isolated and sandbox_backend() == "chroot":
            from . import local_sandbox
            result = local_sandbox.run(work, executable, flags, log)
        else:
            command = sandbox(work, executable, flags) if isolated else [str(executable), *flags]
            result = subprocess.run(command, cwd=work, stdout=log, stderr=subprocess.STDOUT, timeout=900)
    if isolated:
        for entry in work.rglob("*"):
            info = entry.lstat()
            if not (stat.S_ISDIR(info.st_mode) or
                    (stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
                raise ValueError("Build produced an unsupported filesystem entry.")
    if result.returncode and isolated and "bwrap:" in (work / "blender.log").read_text(errors="replace")[-3000:]:
        raise OSError("Bubblewrap could not start. Check the host's user namespace support.")
    if result.returncode:
        raise RuntimeError((work / "blender.log").read_text(errors="replace")[-3000:])


def build(work, task, code, executable, isolated=False):
    (work / "input").mkdir()
    write(work / "input/task.json", task)
    (work / "build_scene.py").write_text(code)
    shutil.copyfile(PACKAGE / "bridge.py", work / "bridge.py")
    blender(work, "build_scene.py", [], executable, isolated)
    if not (work / "build_complete.json").is_file():
        raise ValueError("Build did not call bridge.finish().")


def export(work, example, executable, isolated=False):
    grid = read(example.parent / "camera_grid.json")
    profile = example.name
    scene = source_scene(example.parent)
    root = Path("/work") if isolated else work
    job = dict(grid, scene_id=scene, profile=profile,
               contract_id=f"{scene}/{profile}", scene_blend=str(root / "scene.blend"),
               output=str(root / "prediction"),
               camera_policy="model_estimate" if profile == "single_rgb" else "input_calibration")
    job["render_camera"] = resolve(job, work)
    write(work / "job.json", job)
    shutil.copyfile(PACKAGE / "blender.py", work / "export.py")
    blender(work, "export.py", ["--", "job.json"], executable, isolated)


def run(example, destination, executable, generate=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise ValueError(f"Output already exists: {destination}. Choose a new --out.")
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        work = Path(scratch).resolve() / "build"
        work.mkdir()
        task = read(example / "task.json")
        if generate:
            work = generate(work, task)
        else:
            build(work, task, (example / "build_scene.py").read_text(), executable)
        export(work, example, executable, isolated=bool(generate))
        # Keep the program and its actual previews alongside the three evaluation maps.
        for name in ("job.json", "export.py", "bridge.py"):
            (work / name).unlink(missing_ok=True)
        os.rename(work, destination)
    print(destination / "prediction", flush=True)
