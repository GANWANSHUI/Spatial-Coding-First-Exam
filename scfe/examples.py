"""Resolve scene-prefixed example directories and original dataset IDs."""
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def source_scene(example):
    return example.name.split("__", 1)[-1]


def add_scene_argument(parser):
    names = sorted(path.name for path in EXAMPLES.iterdir() if path.is_dir())
    aliases = {source_scene(Path(name)): name for name in names}
    parser.add_argument("--scene", choices=names, default="tabletop__graspnet_scene_0136",
                        type=lambda value: aliases.get(value, value))
