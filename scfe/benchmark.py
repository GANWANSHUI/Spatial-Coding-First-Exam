"""Run the frozen 120-scene benchmark with the release generator and scorer."""
import argparse
from collections import defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import ExitStack
import csv
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

import numpy as np

from .examples import EXAMPLES
from .generate import add_model_arguments, session, validate_model_arguments
from .subscription import SubscriptionError
from .metrics import semantic_metrics
from .run import PROFILES, check_sandbox, read, run, sandbox_backend, write
from .score import add_score_arguments, check_dependencies, load_prediction, score_with_counts


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def prepare(args, scratch):
    index = rows(EXAMPLES.parent / "data/index.jsonl")
    samples = rows(args.data / "manifests/samples.jsonl")
    cases = {r["scene_id"]: r for r in samples}
    if len(samples) != len(index) or set(cases) != {r["case"] for r in index}:
        raise ValueError("Package scene IDs differ from the frozen benchmark index.")
    contexts = read(EXAMPLES.parent / "data/dataset_contexts.json")
    renderer = read(EXAMPLES / "tabletop__graspnet_scene_0136/camera_grid.json")["renderer"]
    jobs = []
    for entry in index:
        case = entry["case"]
        sample = cases[case]
        views = sample["views"]
        if ([v["rgb"] for v in views] != [v["rgb"] for v in entry["views"]] or
                [v["source_frame_id"] for v in views] != [v["frame"] for v in entry["views"]] or
                sample["profiles"] != entry["profiles"]):
            raise ValueError(f"{case}: package views or profile differ from the frozen index")
        gt = sample["ground_truth"]
        taxonomy = gt["semantic_variants"][sample["default_semantic"]]["taxonomy"]
        classes = [{"id": c["id"], "name": c["name"]} for c in read(args.data / taxonomy)["classes"]]
        evaluation = {k: gt[k] for k in ("depth", "depth_valid", "rgb", "semantic", "semantic_valid",
                                         "semantic_ignore_ids", "semantic_version")}
        if "rgb_valid.png" in gt["extras"]:
            evaluation["rgb_valid"] = gt["extras"]["rgb_valid.png"]
        files = [v["rgb"] for v in views] + [evaluation[k] for k in
                ("depth", "depth_valid", "semantic", "semantic_valid", "rgb_valid") if k in evaluation]
        for rel in files:
            if not (args.data / rel).is_file():
                raise FileNotFoundError(f"{case}: missing file or broken symlink: {args.data / rel}")
        root = scratch / case
        example = root / args.profile
        example.mkdir(parents=True)
        target = views[0]
        grid = dict(rgb_size=target["image_size"], K_rgb=target["K_rgb"], depth_size=gt["depth_size"],
                    K_depth=gt["depth_K"], T_target_from_depth_camera=gt["depth_T_target_from_camera"],
                    depth_kind=gt["depth_kind"], target_frame_id=target["source_frame_id"], renderer=renderer)
        write(root / "camera_grid.json", grid)
        write(root / "evaluation.json", evaluation)
        public_views = []
        for i, slot in enumerate(entry["profiles"][args.profile]):
            view = views[slot]
            public = dict(index=i, target=i == 0, image_size=view["image_size"], rgb=view["rgb"])
            if args.profile != "single_rgb":
                public.update(K_rgb=view["K_rgb"], T_target_from_camera=view["T_target_from_camera"])
            public_views.append(public)
        write(example / "task.json", dict(dataset_context=contexts[entry["dataset"]], classes=classes,
                                          coordinate_system="OpenCV target camera coordinates; metres",
                                          views=public_views))
        jobs.append((entry["dataset"], example))
    return jobs


def generate_one(example, output, args, stop=None):
    if output.exists():
        try:
            load_prediction(example, output)
        except (OSError, ValueError, TypeError, KeyError, EOFError) as exc:
            (output / "metrics.json").unlink(missing_ok=True)
            raise ValueError(f"Invalid prediction at {output}. Move it aside before retrying. {exc}") from exc
        return "existing"
    run(example, output, args.blender, session(args, output, stop=stop))
    return "generated"


def generate_batch(jobs, args, errors):
    # Keep only one outstanding task per worker. Signal running sessions before
    # the executor waits for them, including on Ctrl+C in the main thread.
    stop = Event()
    remaining = iter(jobs)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        tasks = {}
        try:
            while True:
                while len(tasks) < args.workers:
                    item = next(remaining, None)
                    if item is None:
                        break
                    _, example = item
                    case = example.parent.name
                    output = args.out / case / args.profile
                    tasks[pool.submit(generate_one, example, output, args, stop)] = case
                if not tasks:
                    return
                done, _ = wait(tasks, return_when=FIRST_COMPLETED)
                for future in done:
                    case = tasks.pop(future)
                    try:
                        print(case, future.result(), flush=True)
                    except (SubscriptionError, OSError) as exc:
                        print(f"{case}: batch stopped: {exc}", flush=True)
                        raise
                    except Exception as exc:
                        errors[case] = str(exc)
                        print(case, exc, flush=True)
        finally:
            stop.set()
            for future in tasks:
                future.cancel()


def complete_mean(values):
    # Never report a subset of available surfaces as a full dataset average.
    if any(v is None for v in values):
        return None
    return float(np.mean([float(v) for v in values]))


def aggregate(scored):
    contexts = read(EXAMPLES.parent / "data/dataset_contexts.json")
    result = {}
    for dataset, scores in scored.items():
        metrics, counts, ids = zip(*scores)
        background = contexts.get(dataset, {}).get("background_ids", [])
        pooled = semantic_metrics(np.sum(counts, axis=0), ids[0], background)
        values = {k: complete_mean([m[k] for m in metrics]) for k in metrics[0]
                  if k not in ("gt_valid_pixels", "missing_prediction_pixels", "epsilon_clamped_pixels",
                               "miou", "miou_foreground")}
        values.update(miou=pooled["miou"], miou_foreground=pooled["miou_foreground"])
        result[dataset] = dict(scored=len(scores), metrics=values)
        if "point_m" in values:
            result[dataset]["geometry_scored"] = sum(m["point_m"] is not None for m in metrics)
    return result


def json_numbers(value):
    if isinstance(value, dict):
        return {k: json_numbers(v) for k, v in value.items()}
    return "Infinity" if isinstance(value, float) and np.isposinf(value) else value


def execute(args):
    with TemporaryDirectory() as temp, ExitStack() as stack:
        jobs = prepare(args, Path(temp))
        print(f"{len(jobs)} scenes · 6 datasets · {args.profile}", flush=True)
        if args.command == "check":
            return
        # Each active invocation owns one output/profile pair.
        import fcntl
        args.out.mkdir(parents=True, exist_ok=True)
        lock = stack.enter_context((args.out / f".{args.profile}.lock").open("a"))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        errors = {}
        if args.command == "generate":
            spec = dict(model=args.model, base_url=args.base_url, max_rounds=args.max_rounds,
                        profile=args.profile)
            # A legacy record without this field used unbounded revisions.
            limit = getattr(args, "max_consecutive_failures", 3)
            if limit:
                spec["max_consecutive_failures"] = limit
            if args.transport != "http" or args.reasoning_effort:
                spec.update(transport=args.transport, reasoning_effort=args.reasoning_effort)
            if sandbox_backend() != "bubblewrap":
                spec["sandbox"] = sandbox_backend()
            record = args.out / f"generation-{args.profile}.json"
            if record.exists() and read(record) != spec:
                raise ValueError("This output root contains a different generation setup. Choose another --out.")
            if not record.exists():
                if any((args.out / ex.parent.name / args.profile).exists() for _, ex in jobs):
                    raise ValueError("Existing outputs have no generation record. Choose another --out.")
                write(record.with_suffix(".tmp"), spec)
                record.with_suffix(".tmp").replace(record)
            if any(not (args.out / ex.parent.name / args.profile).exists() for _, ex in jobs):
                check_sandbox(Path(temp), args.blender)
            generate_batch(jobs, args, errors)
        else:
            geometry = args.full or getattr(args, "geometry", False)
            learned = None
            if args.full:
                from .appearance import Appearance
                learned = Appearance(device=args.device)
            for name in ("summary-{}.json", "per-case-{}.csv"):
                (args.out / name.format(args.profile)).unlink(missing_ok=True)
            scored = defaultdict(list)
            case_rows = []
            for dataset, example in jobs:
                case = example.parent.name
                try:
                    result = score_with_counts(example, args.out / case / args.profile, args.data, learned,
                                               geometry=geometry)
                    scored[dataset].append(result)
                    case_rows.append(dict(dataset=dataset, case=case, **result[0]))
                except Exception as exc:
                    errors[case] = str(exc)
                    print(case, exc, flush=True)
            groups = aggregate({k: v for k, v in scored.items() if v})
            overall = None
            if not errors:
                overall = {k: complete_mean([g["metrics"][k] for g in groups.values()])
                           for k in next(iter(groups.values()))["metrics"]}
            report = dict(profile=args.profile, full=args.full, expected=len(jobs), scored=len(jobs)-len(errors),
                          datasets=groups, overall=overall, failures=errors)
            if geometry:
                n = sum(group["geometry_scored"] for group in groups.values())
                report["geometry_scored"] = n
                if n < len(case_rows):
                    print(f"3D distances available for {n}/{len(case_rows)} scored scenes. "
                          "Check render_camera.K_depth and valid depth overlap.")
            table = args.out / f"per-case-{args.profile}.csv"
            with table.with_suffix(".tmp").open("w", newline="") as stream:
                columns = list(case_rows[0]) if case_rows else ["dataset", "case"]
                writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
                writer.writeheader()
                writer.writerows(case_rows)
            table.with_suffix(".tmp").replace(table)
            path = args.out / f"summary-{args.profile}.json"
            write(path.with_suffix(".tmp"), json_numbers(report))
            path.with_suffix(".tmp").replace(path)
            print(f"{report['scored']}/{len(jobs)} scored; {path}")
        if errors:
            raise SystemExit(f"{len(errors)} cases failed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("check", "generate", "score"):
        p = sub.add_parser(cmd)
        p.add_argument("--data", type=Path, required=True)
        p.add_argument("--profile", choices=PROFILES, default="single_rgb")
        if cmd != "check":
            p.add_argument("--out", type=Path, required=True)
        if cmd == "generate":
            add_model_arguments(p)
            p.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
            p.add_argument("--workers", type=int, default=1)
        if cmd == "score":
            add_score_arguments(p)
    args = parser.parse_args()
    if args.command == "generate":
        validate_model_arguments(parser, args)
        if args.workers < 1:
            parser.error("--workers must be positive")
    if args.command == "score":
        check_dependencies(args)
    execute(args)


if __name__ == "__main__":
    main()
