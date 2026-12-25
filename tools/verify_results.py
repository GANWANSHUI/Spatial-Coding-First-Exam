"""Compare a full rescore of the published GPT-6.3 Astra predictions to the release."""
import argparse
import csv
import json
from math import isclose
from pathlib import Path
from statistics import mean

if __package__:
    from .overall import evaluate
else:
    from overall import evaluate

REFERENCE = Path(__file__).resolve().parents[1] / "data/reference"


def load(folder):
    report = json.loads((folder / "summary-single_rgb.json").read_text())
    with (folder / "per-case-single_rgb.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    cases = {row["case"]: row for row in rows}
    if len(rows) != 120 or len(cases) != 120 or report["geometry_scored"] != 120:
        raise ValueError("Expected 120 distinct cases with complete 3D metrics.")
    return cases, report, mean(evaluate(report).values())


def compare(label, expected, actual):
    for key, value in expected.items():
        if key in ("dataset", "case"):
            matches = actual[key] == value
        else:
            tolerance = 5e-4 if key in ("lpips", "clip_i") else 1e-7
            matches = isclose(float(actual[key]), float(value), abs_tol=tolerance, rel_tol=0)
        if not matches:
            raise ValueError(f"{label} {key}: expected {value}, got {actual[key]}")


def verify(folder):
    ref, summary, expected_score = load(REFERENCE)
    cases, report, score = load(folder)
    if ref.keys() != cases.keys():
        raise ValueError("The case IDs differ from the published results.")
    for case in ref:
        compare(case, ref[case], cases[case])
    for name, group in summary["datasets"].items():
        actual = report["datasets"][name]
        if actual["geometry_scored"] != 20:
            raise ValueError(f"Incomplete geometry for {name}")
        compare(name, group["metrics"], actual["metrics"])
    compare("Macro", summary["overall"], report["overall"])
    if round(score, 2) != round(expected_score, 2):
        raise ValueError(f"Overall differs at report precision: {score:.2f}")
    return score


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Output directory of scfe.benchmark score --full")
    args = parser.parse_args()
    try:
        result = verify(args.folder)
    except (KeyError, TypeError, OSError, ValueError) as exc:
        parser.error(f"Cannot verify full results: {exc}")
    print(f"120 cases and six datasets verified. Overall {result:.2f} / 100")
