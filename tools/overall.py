"""Calculate the report score from an SCFE full single_rgb summary using Python 3.11."""
import argparse
import json
from math import isfinite
from pathlib import Path
from statistics import mean

DATASETS = ("kitti2015", "nuscenes", "scannet", "scannetpp", "ycb", "graspnet")


def clip(value):
    return min(1.0, max(0.0, value))


def score(metrics):
    delta, absrel, miou, ssim, lpips = (
        metrics[k] for k in ("delta1", "abs_rel", "miou", "ssim", "lpips")
    )
    if not all(map(isfinite, (delta, absrel, miou, ssim, lpips))):
        raise ValueError("Non-finite metric")
    if not (0 <= delta <= 1 and 0 <= miou <= 1 and absrel >= 0):
        raise ValueError("Expected nonnegative AbsRel and fractional delta1 and mIoU")
    geometry = (clip(delta) + 1 / (1 + absrel)) / 2
    appearance = (clip(ssim) + clip(1 - lpips)) / 2
    return 50 * geometry + 25 * miou + 25 * appearance


def evaluate(report):
    datasets = report["datasets"]
    if (report["profile"] != "single_rgb" or not report["full"] or report["failures"]
            or not report["expected"] == report["scored"] == 120
            or set(datasets) != set(DATASETS)
            or any(row["scored"] != 20 for row in datasets.values())):
        raise ValueError("Expected a complete single_rgb --full summary with six datasets of 20 cases each")
    return {k: score(datasets[k]["metrics"]) for k in DATASETS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    folders = (here.parent / "data/reference", here, here.parent / "02_Results")
    candidates = [folder / "summary-single_rgb.json" for folder in folders]
    default = next((p for p in candidates if p.is_file()), candidates[0])
    parser.add_argument("summary", nargs="?", type=Path, default=default)
    args = parser.parse_args()
    try:
        scores = evaluate(json.loads(args.summary.read_text(encoding="utf-8")))
    except (KeyError, TypeError, OSError, ValueError) as exc:
        parser.error(f"Cannot score {args.summary}: {exc}")
    for name, value in scores.items():
        print(f"{name:12} {value:6.2f}")
    print(f"Overall {mean(scores.values()):.2f} / 100")
