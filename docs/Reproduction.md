# Reproduction checks

Run these commands from a clean checkout with Python 3.11. The tests use local fixtures and simulated model responses. They do not require a model account.

## Check the published numbers

```bash
python3.11 tools/overall.py
```

The [reference summary](../data/reference/summary-single_rgb.json) covers GPT-6.3 Astra [Max] on 120 uncalibrated single-image targets. Pass another full summary as a positional argument to score your own run.

| Geometry · 50% | Semantics · 25% | Appearance · 25% |
| :---: | :---: | :---: |
| AbsRel ↓ **0.0824**<br>δ₁ ↑ **92.95%** | mIoU ↑ **68.34%** | SSIM ↑ **0.5473**<br>LPIPS ↓ **0.2617** |

The [Overall formula](https://arxiv.org/pdf/2612.39846#page=16) combines the three components within each dataset, then averages the six scores with equal weight. The calculation uses unrounded values. On the six-dataset averages, GPT-6.3 Astra [Max] achieved lower AbsRel and higher δ₁ than all five [dedicated depth models](https://ganwanshui.github.io/Spatial-Coding-First-Exam/#depth).

| Dataset | Overall |
| --- | ---: |
| KITTI 2015 | 75.07 |
| nuScenes | 71.29 |
| ScanNet | 84.45 |
| ScanNet++ | 80.67 |
| YCB-Video | 81.11 |
| GraspNet | 84.46 |
| **Six-dataset mean** | **79.51** |

The [per-scene CSV](../data/reference/per-case-single_rgb.csv) includes three [visible-surface metrics](Tutorial.md#visible-surface-metrics). Their macro averages are `point_m` (1.155 m), `cd_m` (0.373 m) and `coverage_3d` (0.999414 as a fraction). Compute each dataset's mIoU from pooled class counts. Averaging the per-scene mIoUs will generally give a different answer.

## Check the code and one replay

Follow the [installation guide](Tutorial.md#installation). Run the following with Blender 4.5.3 LTS on PATH or set BLENDER to the executable.

```bash
python -m pip check
python -m unittest discover -s tests -v
mkdir -p outputs
DEMO="$(mktemp -d "$PWD/outputs/replay.XXXXXXXX")"
python -m scfe replay --out "$DEMO"
python -m scfe score --out "$DEMO"
```

The GraspNet tabletop scene should give approximately 1.0874 AbsRel, 0.6681 mIoU and 0.5399 SSIM. [Archived replay results](replay-scores-20261211.csv) cover three scenes and four input conditions each. The tests that use SciPy are optional in a base installation. The [chroot integration test](Tutorial.md#local-generation-with-chroot) is opt-in and runs on a supported Linux host.

## Check all stored predictions

Follow the [full scoring setup](Tutorial.md#full-scoring-environment) and [rescoring walkthrough](Tutorial.md#rescore-the-120-predictions) with authorized data access. No live generation is required.

```bash
python "$BENCH_DATA/tools/benchmark120.py" validate --root "$BENCH_DATA"
python tools/verify_results.py "$RUN_DIR"
```

The validator checks the frozen data and metadata hashes. The comparison script checks target IDs, per-scene values, six dataset summaries and the macro scores against the reference files. It only applies to the published GPT-6.3 Astra predictions. The neural metrics can vary slightly with device and library versions.

For new results, record the source revision, dataset index checksum, software versions, camera profile, model, reasoning effort, stopping limits, scoring device and completed scene counts. Keep raw observations, credentials and private usage logs out of public archives.
