"""Run a reconstruction, compare observation conditions, or score a prediction."""
import argparse
import os
from pathlib import Path

from .examples import EXAMPLES, add_scene_argument, source_scene
from .run import PROFILES, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("replay", "generate", "score"):
        p = sub.add_parser(name)
        add_scene_argument(p)
        p.add_argument("--profile", choices=(*PROFILES, "ablation"), default="single_rgb")
        p.add_argument("--out", type=Path, default=Path("outputs"))
        if name != "score":
            p.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
        if name != "replay":
            p.add_argument("--data", type=Path, help="Override the default example data root")
        if name == "generate":
            from .generate import add_model_arguments, validate_model_arguments
            add_model_arguments(p)
        if name == "score":
            from .score import add_score_arguments, check_dependencies
            add_score_arguments(p)
    args = parser.parse_args()
    if args.command == "generate":
        validate_model_arguments(parser, args)
    scene_dir = EXAMPLES / args.scene
    scene_id = source_scene(scene_dir)
    if args.command != "replay" and args.data is None:
        args.data = (Path("local-data") if scene_id == "07ff1c45bb"
                     else EXAMPLES.parent / "data" / "samples")
        if not args.data.is_dir():
            parser.error("Prepare the licensed room data first; see docs/Datasets.md or pass --data.")
    profiles = PROFILES[1:] if args.profile == "ablation" else [args.profile]
    learned = None
    if args.command == "score":
        check_dependencies(args)
    if args.command == "score" and args.full:
        from .appearance import Appearance
        learned = Appearance(device=args.device)
    for profile in profiles:
        example = scene_dir / profile
        output = args.out.resolve() / scene_id / profile
        if args.command == "score":
            from .score import score
            metrics = score(example, output, args.data, learned, geometry=args.geometry)
            if "point_m" in metrics:
                if metrics["point_m"] is None:
                    print("3D distances unavailable. Check render_camera.K_depth and valid depth overlap.")
                else:
                    print(f"3D PE {metrics['point_m']:.4f} m  CD {metrics['cd_m']:.4f} m  "
                          f"coverage {metrics['coverage_3d']:.2%}")
            print(f"{profile:18} AbsRel {metrics['abs_rel']:.4f}  mIoU {metrics['miou']:.4f}  SSIM {metrics['ssim']:.4f}")
        else:
            generate = None
            if args.command == "generate":
                from .generate import session
                generate = session(args, output)
            run(example, output, args.blender, generate)


if __name__ == "__main__":
    main()
