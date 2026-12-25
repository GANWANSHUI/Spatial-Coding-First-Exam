"""Evaluate one native-resolution target using its frozen masks."""
import numpy as np
from PIL import Image

from . import rgb_mask
from .cameras import pinhole
from .examples import source_scene
from .metrics import depth_metrics, resize_rgb, rgb_metrics, semantic_counts, semantic_metrics
from .run import read, write


def add_score_arguments(parser):
    parser.add_argument("--geometry", action="store_true", help="Add 3D PE, Chamfer distance and coverage")
    parser.add_argument("--full", action="store_true", help="Add geometry, LPIPS and CLIP-I")
    parser.add_argument("--device", default="auto")


def check_dependencies(args):
    from importlib.util import find_spec
    if args.full or args.geometry:
        required = ["scipy"]
        if args.full:
            required.extend(["lpips", "torch", "torchvision", "clip"])
        missing = [name for name in required if find_spec(name) is None]
        if missing:
            deps = "-r requirements-full.txt" if args.full else "scipy"
            raise SystemExit(f"Missing {', '.join(missing)}. Run python -m pip install {deps}")


def pixels(path, rgb=False):
    with Image.open(path) as image:
        return np.array(image.convert("RGB") if rgb else image)


def score(example, output, data, learned=None, *, geometry=False):
    metrics, _, _ = score_with_counts(example, output, data, learned, geometry=geometry)
    return metrics


def load_prediction(example, output):
    """Decode and validate the same native maps for scoring and batch resume."""
    grid = read(example.parent / "camera_grid.json")
    pred = output / "prediction"
    meta = read(pred / "prediction.json")
    if (meta["scene_id"], meta["profile"]) != (source_scene(example.parent), example.name):
        raise ValueError("Prediction belongs to a different scene or observation profile.")
    for key in ("target_frame_id", "depth_kind"):
        if key in meta and meta[key] != grid[key]:
            raise ValueError(f"Prediction disagrees with the target {key}.")
    camera = meta.get("render_camera")
    if camera is None:
        camera = {}
    calibrated = example.name != "single_rgb"
    policy = "input_calibration" if calibrated else "model_estimate"
    if not isinstance(camera, dict) or camera.get("source", policy) != policy:
        raise ValueError(f"Expected render_camera.source={policy} for {example.name}.")
    for key in ("K_rgb", "K_depth"):
        if camera.get(key) is not None:
            matrix = pinhole(camera[key])
            if calibrated and not np.allclose(matrix, grid[key], rtol=1e-6, atol=1e-6):
                raise ValueError(f"Prediction changed the supplied calibration {key}.")
    if not calibrated and all(camera.get(k) is not None for k in ("K_rgb", "K_depth")):
        mapping = pinhole(grid["K_depth"]) @ np.linalg.inv(pinhole(grid["K_rgb"]))
        if not np.allclose(mapping @ camera["K_rgb"], camera["K_depth"], rtol=1e-6, atol=1e-6):
            raise ValueError("Estimated RGB and depth intrinsics disagree.")
    depth = np.load(pred / "depth_m.npy", allow_pickle=False)
    if (not isinstance(depth, np.ndarray) or depth.dtype.kind not in "fiu"
            or depth.shape != tuple(reversed(grid["depth_size"]))):
        raise ValueError("Expected a numeric depth map on the native depth grid.")
    shape = tuple(reversed(grid["rgb_size"]))
    semantic = pixels(pred / "semantic.png")
    if semantic.shape != shape or semantic.dtype.kind not in "iu":
        raise ValueError("Expected integer semantic IDs on the native RGB grid.")
    with Image.open(pred / "rgb.png") as image:
        if image.size != tuple(grid["rgb_size"]) or image.mode not in ("RGB", "RGBA"):
            raise ValueError("Expected a color image on the native RGB grid.")
        rendered = np.array(image.convert("RGB"))
    return grid, camera, depth, semantic, rendered


def score_with_counts(example, output, data, learned=None, *, geometry=False):
    # Failed or interrupted rescoring must not leave a previous result current.
    (output / "metrics.json").unlink(missing_ok=True)
    gt = read(example.parent / "evaluation.json")
    task = read(example / "task.json")
    grid, camera, estimate, labels, rendered = load_prediction(example, output)
    target = np.load(data / gt["depth"])
    valid_depth = pixels(data / gt["depth_valid"]) > 0
    depth = depth_metrics(target, estimate, valid_depth)
    if geometry or learned is not None:
        from .geometry import surface_metrics
        depth.update(surface_metrics(target, estimate, valid_depth, grid["K_depth"], camera.get("K_depth")))
    ids = [c["id"] for c in task["classes"] if c["id"] not in gt["semantic_ignore_ids"]]
    counts = semantic_counts(pixels(data / gt["semantic"]), labels,
                             pixels(data / gt["semantic_valid"]) > 0, ids)
    reference = pixels(data / gt["rgb"], True)
    if reference.shape != rendered.shape:
        raise ValueError("Reference and prediction must share the target RGB grid.")
    valid = None
    if "rgb_valid" in gt:
        a, b, valid = rgb_mask.prepare(reference, rendered, pixels(data / gt["rgb_valid"]) > 0)
        appearance = rgb_mask.metrics(a, b, valid)
    else:
        a, b = resize_rgb(reference), resize_rgb(rendered)
        appearance = rgb_metrics(a, b)
    if learned:
        appearance.update(learned.score(a, b, valid=valid))
    semantic = semantic_metrics(counts, ids, task["dataset_context"]["background_ids"])
    metrics = depth | appearance | {k: semantic[k] for k in ("miou", "miou_foreground")}
    # A perfect RGB match has infinite PSNR. Represent it explicitly in standard JSON.
    if np.isposinf(metrics["psnr_db"]):
        metrics["psnr_db"] = "Infinity"
    write(output / "metrics.json", metrics)
    return metrics, counts, ids
