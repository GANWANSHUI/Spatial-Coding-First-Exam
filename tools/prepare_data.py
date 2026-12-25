"""Prepare one example from an official dataset or a frozen benchmark package."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scfe.examples import EXAMPLES, add_scene_argument, source_scene


def load(path):
    return json.loads(path.read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    add_scene_argument(p)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--source", type=Path, help="Official dataset directory or GraspNet test_similar.zip")
    src.add_argument("--benchmark", type=Path, help="Prepared benchmark120_v1 data root")
    p.add_argument("--out", type=Path, default=Path("local-data"))
    args = p.parse_args()
    example = EXAMPLES / args.scene
    scene_id = source_scene(example)
    gt = load(example / "evaluation.json")
    meta = load(example / "source.json")
    index = next(r for r in map(json.loads, (ROOT / "data/index.jsonl").read_text().splitlines())
                 if r["source_scene"] == scene_id)
    paths = [v["rgb"] for v in index["views"]]
    def dest(rel):
        path = args.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    if args.benchmark:
        keys = ["depth", "semantic", "depth_valid", "semantic_valid"]
        if "rgb_valid" in gt:
            keys.append("rgb_valid")
        for rel in paths + [gt[k] for k in keys]:
            shutil.copyfile(args.benchmark / rel, dest(rel))
    elif scene_id == "07ff1c45bb":
        video = cv2.VideoCapture(str(args.source / meta["video"]))
        for frame, rel in zip(meta["frames"], paths):
            video.set(cv2.CAP_PROP_POS_FRAMES, frame["number"])
            ok, image = video.read()
            if not ok:
                raise ValueError(f"Cannot read frame {frame['number']} of {meta['video']}")
            k = np.array(frame["K"])
            image = cv2.undistort(image, k, np.array(frame["distortion"]), None, k)
            image = cv2.resize(image, (960, 720), interpolation=cv2.INTER_AREA)
            if not cv2.imwrite(str(dest(rel)), image, [cv2.IMWRITE_JPEG_QUALITY, 95]):
                raise OSError(f"Cannot write {rel}")
        video.release()
    elif scene_id == "scene-0560":
        for source, rel in zip(meta["source_files"], paths):
            shutil.copyfile(args.source / source, dest(rel))
    else:
        archive = ZipFile(args.source) if args.source.is_file() else None
        def data(name):
            return archive.read(name) if archive else (args.source / name).read_bytes()
        try:
            for name, rel in zip(meta["source_files"], paths):
                dest(rel).write_bytes(data(name))
            depth = np.array(Image.open(BytesIO(data(meta["depth"]))), dtype=np.float32) / 1000
            np.save(dest(gt["depth"]), depth)
            Image.fromarray((depth > 0).astype("uint8") * 255).save(dest(gt["depth_valid"]))
            original = np.array(Image.open(BytesIO(data(meta["label"]))))
            labels = np.full(original.shape, 255, dtype=np.uint8)
            for source_id, class_id in meta["class_map"].items():
                labels[original == int(source_id)] = class_id
            Image.fromarray(labels).save(dest(gt["semantic"]))
            Image.fromarray((labels != 255).astype("uint8") * 255).save(dest(gt["semantic_valid"]))
        finally:
            if archive:
                archive.close()
    print(f"Prepared {args.scene} in {args.out}")
    if args.source and scene_id != "graspnet_scene_0136":
        print("RGB observations ready. Scoring this scene also requires the frozen benchmark annotations.")


if __name__ == "__main__":
    main()
