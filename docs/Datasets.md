# Datasets and target selection

[The frozen index](../data/index.jsonl) has 120 targets, 20 per dataset. Each target has five source views: one target and four candidate auxiliaries, 600 RGB images in total. Each line lists the source scene, ordered frame identifiers, relative RGB paths, and the indices selected by each profile. Read the profile lists to obtain the view order. In particular, temporal order alone does not define a wide baseline.

| Domain | Dataset | Reference depth | Evaluated semantic space |
| --- | --- | --- | --- |
| Driving | [KITTI 2015](https://www.cvlibs.net/datasets/kitti/eval_scene_flow.php?benchmark=stereo) | Official stereo disparity converted to depth | 19 classes |
| Driving | [nuScenes](https://www.nuscenes.org/nuscenes) | Projected single LiDAR sweep | 16 classes |
| Room | [ScanNet](https://github.com/ScanNet/ScanNet) | RGB-D sensor | ScanNet20 |
| Room | [ScanNet++](https://scannetpp.mlsg.cit.tum.de/scannetpp/) | Scan-mesh ray casting | ScanNet20 |
| Tabletop | [YCB-Video](https://github.com/yuxng/YCB_Video_toolbox) | RGB-D sensor | Shared tabletop48 |
| Tabletop | [GraspNet](https://graspnet.net/datasets.html) | RealSense depth | Shared tabletop48 |

## Dataset access

The frozen package contains original observations from six datasets. Review the applicable agreements before obtaining or sharing it. In particular, [ScanNet §4](https://kaldir.vc.in.tum.de/scannet/ScanNet_TOS.pdf) requires recipients to agree to its terms first. [ScanNet++ §4](https://scannetpp.mlsg.cit.tum.de/scannetpp/static/scannetpp-terms-of-use.pdf) requires eligible recipients to agree to and sign its terms before receiving data.

Keep restricted images and annotations in a private data root. Distribute them only through an authorized channel to eligible recipients. The code license covers code only. The [reference tables](../data/reference/) let readers verify the reported scores without the full dataset.

## Included examples

The Git repository includes five RGB observations and the frozen target evaluation files for each of the **GraspNet tabletop** and **nuScenes driving** scenes. Both `score` and `generate` find them automatically in `data/samples/`. Use `--data` to select a different data root. [Sample data credits and licenses](../data/samples/NOTICE.md).

The **ScanNet++ room** program can be replayed immediately. Its original observations and evaluation targets are loaded separately under `local-data/` by authorized users. [ScanNet++ Terms of Use, section 4](https://scannetpp.mlsg.cit.tum.de/scannetpp/static/scannetpp-terms-of-use.pdf).

## Import licensed data or rebuild examples

Replay needs only this repository. Live generation additionally needs the selected RGB observations. Obtain the official data through the project links above and retain each dataset's access terms. These preparation steps are optional for the two bundled scenes.

```bash
python tools/prepare_data.py --scene tabletop__graspnet_scene_0136 --source /path/to/test_similar.zip
python tools/prepare_data.py --scene driving__scene-0560 --source /path/to/nuscenes
python tools/prepare_data.py --scene room__07ff1c45bb --source /path/to/scannetpp/data
```

- **GraspNet** uses the RealSense views of scene 0136. The target is frame 0128, the narrow pair is 0125/0131, and the wide pair is 0077/0166 (see the profile indices for order). Preparation converts the target depth to metres, remaps official object IDs to the shared vocabulary, and builds both validity masks. This supplies everything required for generation and scoring.
- **nuScenes** uses CAM_FRONT samples and sweeps from scene-0560. The preparation script copies the five exact JPEGs listed in [the source record](../examples/driving__scene-0560/source.json).
- **ScanNet++** uses the iPhone RGB video from scene 07ff1c45bb. Preparation selects frames 3370, 3570, 3560, 3540 and 3650, undistorts using the recorded COLMAP calibration and area-resizes to 960 × 720. The output camera matches that pinhole grid.

Driving scoring uses the frozen 2D semantics and masks included in the clone. For room scoring, obtain the frozen annotations for the same target. The room example also uses mesh-rendered depth and an RGB validity mask that excludes invalid border and anonymization pixels. These targets include benchmark-specific annotation and review; raw upstream labels alone do not reproduce them. This repository includes their versions, paths and numerical reference scores. If you have the prepared **benchmark120_v1** package, extract just the three examples:

```bash
for scene in driving__scene-0560 room__07ff1c45bb tabletop__graspnet_scene_0136; do
  python tools/prepare_data.py --scene "$scene" --benchmark /path/to/benchmark120_v1
done
```

The output root defaults to `local-data/`. The `inputs/` tree holds RGB; `evaluation/` holds metre-valued float32 depth arrays, semantic ID PNGs and validity masks. Inspect `examples/<scene>/evaluation.json` for filenames and ignore IDs. After obtaining ScanNet++ access, use the [prepared benchmark package](#configure-the-full-benchmark) for the room evaluation files.

## Coordinate system and scoring

The target optical frame has x right, y down and z forward. A calibrated view includes pixel intrinsics and a 4 × 4 transform from its camera coordinates to the target camera with translation in metres. The uncalibrated task contains no numeric intrinsics or relative pose. Reference cameras in `camera_grid.json` belong to the offline evaluator. For an estimated camera, the renderer uses the model's actual intrinsics on the target RGB grid and transfers that estimate to the depth grid.

Depth is optical-axis z in metres, at native resolution, without scale fitting. Missing predicted depth counts as a miss. Depth and semantic masks follow their source dataset. Tabletop class 0 is valid background and 255 is ignored; nuScenes16 and ScanNet20 ignore class 0. The auxiliary `miou_foreground` excludes only the background IDs listed in [the dataset contexts](../data/dataset_contexts.json). KITTI class 0 is road and remains in both IoUs. Overall uses standard mIoU. Compare metric values within the corresponding label vocabulary. The scorer area-resizes RGB to a maximum long edge of 512 for appearance and honors the target's RGB validity mask where provided.

## Configure the full benchmark

Choose the data root for the operation you want to run.

| Operation | Data to configure |
| --- | --- |
| Replay any of the three saved examples | The programs and camera files in `examples/` are sufficient. |
| Generate or score a bundled driving or tabletop example | The example CLI finds `data/samples/` automatically. |
| Generate or score the room example | Prepare the licensed ScanNet++ observations and scoring annotations under `local-data/` as described above. |
| Run all 120 targets | Mount or copy the complete frozen `benchmark120_v1/` package and pass its root to `scfe.benchmark`. |

Obtain the required access to the six source datasets listed above. Their terms continue to apply to the data in [Google Drive](https://drive.google.com/drive/folders/1MGjYLJ2O5zMn9bbh4WlFNugTtOCVM_9s?usp=sharing). The repository's Apache 2.0 license covers the code.

| Drive folder | Contents |
| --- | --- |
| `01_Dataset` | `benchmark120_v1.zip` and `case_index.csv` linking scene IDs to files |
| `02_Results` | Scene catalog, dataset and per-case tables, summary JSON and archived metrics |
| `03_Reconstructions` | Separate archives for predictions, scene programs and Blender files |
| `04_Reproduce` | Standalone Python score calculator and instructions |

For a new model, authorized users only need `01_Dataset/benchmark120_v1.zip` (307 MiB). For the published GPT-6.3 Astra Max run, see [rescoring instructions](Tutorial.md#rescore-the-120-predictions). To verify individual files, keep their numbered parent folders, download `SHA256SUMS.txt` into the same root and run `sha256sum --check --ignore-missing SHA256SUMS.txt` from that root. Check that each selected file appears with `OK`.

The upstream images alone do not supply the frozen view selections, camera calibration, semantic remappings or validity masks used for scoring. The repository’s `data/index.jsonl` lists the cases and selected frames. [Project page](https://ganwanshui.github.io/Spatial-Coding-First-Exam/)

```text
benchmark120_v1/
├── manifests/samples.jsonl                    # 120 records with views, profiles, cameras and reference paths
├── inputs/<dataset>/<source_scene>/rgb/        # target frame and four candidate views
├── inputs/taxonomies/<dataset>/                # class IDs and names
└── evaluation/<dataset>/<source_scene>/        # depth_m.npy, semantic ID maps and validity masks
```

The tree shows the files read by the batch command. Keep the package’s relative paths and original image extensions. If the package contains symlinks, mount their targets too, or copy it while the source files are accessible using `cp -aL /source/benchmark120_v1 /destination/`.

From the repository root, unpack the ZIP once. If the dataset is already available, skip extraction and point `BENCH_DATA` to the existing directory. The check runs locally without model calls.

```bash
mkdir -p local-data
unzip -q "$HOME/Downloads/benchmark120_v1.zip" -d local-data
export BENCH_DATA="$PWD/local-data/benchmark120_v1"
python -m scfe.benchmark check --data "$BENCH_DATA"
```

The check matches all 120 scene IDs, frame IDs, RGB paths and profile selections against the release index, loads the class tables and checks that the images and evaluation files exist. A successful default check prints `120 scenes · 6 datasets · single_rgb`. On a missing-file error, resolve the displayed path relative to the package root and check any symlink target. For the package’s byte-level validation, run `python "$BENCH_DATA/tools/benchmark120.py" validate --root "$BENCH_DATA"` on a complete distribution.
