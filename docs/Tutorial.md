# Evaluation tutorial

Run these commands from the repository root in Bash. Choose a starting point based on the files you have.

- **Saved programs** · [Render an example](#example-scenes) or [compare camera setups](#compare-observation-conditions).
- **A new model** · [Try one scene](#generate-a-new-reconstruction), [run all 120 scenes](#run-a-120-scene-evaluation) or [use Codex](#test-gpt-63-astra-max-with-a-chatgpt-subscription).
- **Saved predictions** · [Reproduce the paper](#rescore-the-120-predictions) or [score third-party outputs](#score-existing-predictions).

## Installation

Use Python 3.11. Skip this step if you have already activated the environment from the [quick start](../README.md#quick-start).

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For replay and generation, install [Blender 4.5.3 LTS](https://download.blender.org/release/Blender4.5/) and set `BLENDER` to its executable if it is outside your `PATH`. Batch commands use Linux file locking. Scoring saved predictions works without Blender.

| Scoring mode | Adds | Dependencies |
| --- | --- | --- |
| Default | Depth, semantic IoU, PSNR and SSIM | Base installation |
| `--geometry` | 3D Point Error, Chamfer distance and coverage | `python -m pip install "scipy>=1.10,<2"` |
| `--full` | All metrics, including LPIPS and CLIP-I | [Full scoring environment](#full-scoring-environment) |

## Example scenes

The repository includes **12 saved GPT-6 Astra [High] programs** across three scenes and four input conditions. The gallery shows the `single_rgb` replays. Select a scene to inspect its code or an image to open it at full size.

| Scene | Input&nbsp;RGB | RGB&nbsp;render | Depth&nbsp;map | Semantics |
| :--- | :---: | :---: | :---: | :---: |
| [Driving](../examples/driving__scene-0560/single_rgb/build_scene.py)<br>nuScenes | <a href="../data/samples/inputs/nuscenes/scene-0560/rgb/0.jpg"><img src="../data/samples/inputs/nuscenes/scene-0560/rgb/0.jpg" width="185" alt="Driving input photograph"></a> | <a href="driving-replay.webp"><img src="driving-replay.webp" width="185" alt="Driving RGB reconstruction"></a> | <a href="driving-depth.webp"><img src="driving-depth.webp" width="185" alt="Driving rendered depth"></a> | <a href="driving-semantic.webp"><img src="driving-semantic.webp" width="185" alt="Driving semantic labels"></a> |
| [Room](../examples/room__07ff1c45bb/single_rgb/build_scene.py)<br>ScanNet++ | [Request data access](https://scannetpp.mlsg.cit.tum.de/scannetpp/) | <a href="room-replay.webp"><img src="room-replay.webp" width="185" alt="Room RGB reconstruction"></a> | <a href="room-depth.webp"><img src="room-depth.webp" width="185" alt="Room rendered depth"></a> | <a href="room-semantic.webp"><img src="room-semantic.webp" width="185" alt="Room semantic labels"></a> |
| [Tabletop](../examples/tabletop__graspnet_scene_0136/single_rgb/build_scene.py)<br>GraspNet | <a href="../data/samples/inputs/graspnet/graspnet_scene_0136/rgb/0.png"><img src="../data/samples/inputs/graspnet/graspnet_scene_0136/rgb/0.png" width="185" alt="Tabletop input photograph"></a> | <a href="tabletop-replay.webp"><img src="tabletop-replay.webp" width="185" alt="Tabletop RGB reconstruction"></a> | <a href="tabletop-depth.webp"><img src="tabletop-depth.webp" width="185" alt="Tabletop rendered depth"></a> | <a href="tabletop-semantic.webp"><img src="tabletop-semantic.webp" width="185" alt="Tabletop semantic labels"></a> |

All three scenes support offline replay. The driving and tabletop examples include the observations and scoring targets. To generate a new room reconstruction or score the replay, [prepare the licensed ScanNet++ data](Datasets.md#included-examples). [All 12 replay scores](replay-scores-20261211.csv)

### Inspect a replay

If you have already run the [offline example](../README.md#render-a-scene-offline), inspect the existing output. Otherwise, run the default tabletop example.

```bash
python -m scfe replay
python -m scfe score
```

Open `outputs/graspnet_scene_0136/single_rgb/` to inspect the result.

| File | What to look for |
| --- | --- |
| `scene.blend` | Open the 3D scene in Blender and inspect the bowl's size and position. |
| `prediction/rgb.png` | Compare the target view with the input photograph in the gallery. |
| `prediction/depth_m.npy` | Read optical-axis depth in metres. |
| `prediction/semantic.png` | Inspect the integer class IDs for each pixel. |
| `metrics.json` | Compare the scores with the [saved reference](../examples/tabletop__graspnet_scene_0136/single_rgb/reference.json). |

For a fresh replay, pass the same new `--out` directory to both commands.

## Compare observation conditions

| Profile | Input visible to the model | Camera used for the target render |
| --- | --- | --- |
| `single_rgb` | One target RGB, dimensions, coordinate frame, metric units and complete class vocabulary | Model estimate saved by the accepted program |
| `single_calibrated` | Same target and public task, with numeric intrinsics | Supplied calibration |
| `mv3_narrow` | Target and two narrow-baseline views with intrinsics and metric relative poses | Supplied target calibration |
| `mv3_wide` | Target and two wide-baseline views with intrinsics and metric relative poses | Supplied target calibration |

```bash
python -m scfe replay --scene tabletop__graspnet_scene_0136 --profile ablation
```

This runs the three calibrated conditions. With the quick start you now have all four. Compare the size and placement of the red bowl in their target renders. The three calibrated runs use the same generation setup in the paper. The earlier uncalibrated experiment is a reference and differs in its model interface and execution settings.

Use `--scene driving__scene-0560` for the parked SUV in nuScenes or `--scene room__07ff1c45bb` for the conference table in ScanNet++. The last valid program and per-scene reference metrics are under `examples/<scene>/<profile>/`. Each replay builds the scene, renders the input-view previews and exports the three target maps. Blender uses 8 CPU samples for previews and 32 for the final RGB. To repeat a run, select a new output root with `--out`.

## Score the tabletop example

After the default and calibrated replays, score all four conditions.

```bash
python -m scfe score
python -m scfe score --profile ablation
```

Each command prints one row per condition and writes `metrics.json` beside each scene program. The default score includes depth metrics, semantic mIoU, PSNR and SSIM. The table shows the archived tabletop values.

| Profile | AbsRel ↓ | δ₁ ↑ | mIoU ↑ |
| --- | ---: | ---: | ---: |
| Single RGB | 1.0874 | 0.0003 | 0.6681 |
| Calibrated single | 0.9858 | 0.0021 | 0.6818 |
| Narrow three-view | 0.4345 | 0.4786 | 0.6336 |
| Wide three-view | 0.0609 | 0.9853 | 0.7748 |

The scores describe this target. The paper reports averages over six datasets with equal dataset weight and pools class confusion counts within each dataset. In a fresh Blender 4.5.3 replay of all 12 programs, AbsRel, δ₁ and mIoU matched the archived values. The largest absolute differences were 0.00009 for SSIM, 0.00031 for LPIPS, 0.00278 for CLIP-I and 0.00077 dB for PSNR. These observations describe one environment.

For surface errors without neural network weights, install SciPy with `python -m pip install "scipy>=1.10,<2"` and run `python -m scfe score --geometry`. See [visible-surface metrics](#visible-surface-metrics).

### Full scoring environment

Install the base requirements first. The following CPU setup matches the reference PyTorch versions. For CUDA, install compatible builds of torch 2.7.0 and torchvision 0.22.0 for your device before installing the full requirements.

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.0 torchvision==0.22.0
python -m pip install -r requirements-full.txt
python -m pip check
```

The `--full` option includes 3D metrics, LPIPS and CLIP-I. If you replayed the three calibrated tabletop programs, you can score them together.

```bash
python -m scfe score --profile ablation --full --device cpu
```

The first full run requires the pretrained AlexNet and OpenAI CLIP ViT-L/14@336px weights, downloaded by their libraries if missing. LPIPS uses AlexNet v0.1. Use `--device cuda` on a compatible GPU. For offline weights set `SCFE_WEIGHTS` to a folder containing `torch_home/hub/checkpoints/alexnet-owt-7be5be79.pth` and `clip/ViT-L-14-336px.pt`.

## Generate a new reconstruction

Complete the [base installation](#installation) and use a Linux machine with Bubblewrap (`bwrap`), enabled unprivileged user namespaces, and the unpacked official Blender distribution. Generated code runs in a separate network and filesystem namespace. Only the build workspace is writable. The driving and tabletop inputs are included. For the room, follow the [dataset instructions](Datasets.md). Use a Chat Completions endpoint that accepts image inputs and returns text. Replace the model ID and endpoint below. Live requests may incur charges.

```bash
# Set SCFE_API_KEY in your shell if your endpoint requires a bearer token.
python -m scfe generate --scene tabletop__graspnet_scene_0136 --profile single_rgb \
  --out outputs/quick-start \
  --base-url http://localhost:8000/v1 --model YOUR_VISION_MODEL --max-rounds 8
python -m scfe score --scene tabletop__graspnet_scene_0136 --profile single_rgb \
  --out outputs/quick-start
```

The model receives a rendered preview or build error after each attempt. It can finish early by returning `{"done": true}` after a valid build. This trial stops after eight turns or three consecutive invalid revisions. At either limit, the runner exports the last successful build if one exists. For the three calibrated inputs use `--profile ablation`. Live runs depend on your model, provider and stopping choice. Recorded programs reproduce the paper examples without depending on access to the original model service.

## Run a 120-scene evaluation

The main evaluation uses one uncalibrated image per scene (`single_rgb`). Choose [HTTP](#evaluate-via-http) or [Codex](#test-gpt-63-astra-max-with-a-chatgpt-subscription) for generation. If you already have predictions, skip to [scoring](#score-existing-predictions).

### Evaluate via HTTP

1. Check your endpoint with the [one-scene trial](#generate-a-new-reconstruction) and install the [full scoring dependencies](#full-scoring-environment).
2. [Download and check the dataset](Datasets.md#configure-the-full-benchmark). Keep `BENCH_DATA` set in the same shell.
3. Set the model, endpoint and a fresh output directory. Set `SCFE_API_KEY` in your shell if required.

**The full evaluation has no turn limit.** The model decides when to finish each scene. Monitor token costs because revisions can continue indefinitely. The command below disables the CLI's three-failure guard. See [stopping rules and resuming](#model-generation-and-resuming).

```bash
export MODEL=your-model-id
export BASE_URL=https://your-endpoint.example/v1
export RUN_DIR=outputs/my-model

python -m scfe.benchmark generate --data "$BENCH_DATA" --out "$RUN_DIR" \
  --profile single_rgb --model "$MODEL" --base-url "$BASE_URL" \
  --workers 2 --max-consecutive-failures 0
```

Once generation finishes, score the predictions and compute Overall from the new summary.

```bash
python -m scfe.benchmark score --data "$BENCH_DATA" --out "$RUN_DIR" \
  --profile single_rgb --full
python tools/overall.py "$RUN_DIR/summary-single_rgb.json"
```

Expect 120 scored scenes, 20 per dataset and no failures. See [scoring outputs](#score-existing-predictions) for the CSV and JSON files. The [Overall formula](Reproduction.md#check-the-published-numbers) applies to complete `single_rgb` runs.

### Model generation and resuming

Use the same Linux, Blender, Bubblewrap and endpoint setup as for [generating one reconstruction](#generate-a-new-reconstruction). The runner sends selected RGB images, task context and class names to the model. Calibrated profiles also supply intrinsics and relative poses. Depth, masks and semantic targets stay on the evaluation side.

**Standard evaluation uses model-controlled stopping.** Omit `--max-rounds` and pass `--max-consecutive-failures 0`. After a successful build, the VLM can inspect the previews and return `{"done": true}` to finish the scene. Monitor usage because repeated revisions can continue indefinitely. For a bounded trial, use `--max-rounds 8` instead and keep the results in a separate output directory.

`--workers 2` runs up to two independent scene sessions concurrently. Adjust it to your endpoint quota and the number of Blender renders your host can sustain.

If you omit `--max-consecutive-failures`, the CLI stops after three successive invalid revisions. A successful preview resets this counter. At either limit the runner exports the last valid build. Without one, the scene fails. Rate-limit waits occur inside a model turn. A turn budget does not cap token costs or wall time.

Transport failures are handled separately from model revisions. HTTP 429, 502, 503 and 504 responses and Codex rate limits with an explicit wait allow at most two retries per turn. HTTP retries honor numeric Retry-After values up to 300 seconds. Other retry instructions stop the batch. Timeouts, empty replies, refusals, truncation and malformed response envelopes stop the batch for inspection. A timeout can still be billed.

Press Ctrl+C to stop scheduling scenes, cancel retry waits and prevent further model turns. Allow in-flight requests and renders to return before restarting.

Each attempt writes `<scene>/usage/<profile>-<attempt>.jsonl` outside the temporary Blender workspace. Each returned turn records its duration and provider usage, or null when the provider omits usage. Logs survive interruptions and failed builds. A successful build also records the log filename and stopping reason in `generation.json`. Keep these files private when sharing results.

Reissue the same generation command after interruption. It decodes all three maps, checks their dimensions and metadata, skips valid predictions and retries missing scenes. A scene publishes its output after rendering completes. A damaged folder is reported and preserved. Inspect it and move it aside before retrying. Failed validation or rescoring clears the stale metrics.json. Use a new `--out` when changing models, endpoints or round limits. The profile-specific generation record stores these settings. To resume runs created before the failure guard was introduced, set `--max-consecutive-failures 0` to retain the original policy.

### Run the calibrated profiles

Reuse the variables from the [HTTP run](#evaluate-via-http). The three additional profiles generate 360 more predictions and can incur additional charges.

```bash
for profile in single_calibrated mv3_narrow mv3_wide; do
  python -m scfe.benchmark generate --data "$BENCH_DATA" --out "$RUN_DIR" \
    --profile "$profile" --model "$MODEL" --base-url "$BASE_URL" --workers 2 --max-consecutive-failures 0 || break
  python -m scfe.benchmark score --data "$BENCH_DATA" --out "$RUN_DIR" \
    --profile "$profile" || break
done
```

### Verify the published score

For a [quick arithmetic check](Reproduction.md#check-the-published-numbers), run this with Python 3.11. It uses the bundled metrics and needs only the standard library.

```bash
python3.11 tools/overall.py
```

Expect six dataset scores and **Overall 79.51 / 100**. This checks the arithmetic on the published metrics. To evaluate the images again, follow the next section.

### Rescore the 120 predictions

Install the [full requirements](#full-scoring-environment) and obtain [dataset access](Datasets.md#dataset-access). Once authorized, download these two ZIPs individually from [Google Drive](https://drive.google.com/drive/folders/1MGjYLJ2O5zMn9bbh4WlFNugTtOCVM_9s?usp=sharing) into the same directory, for example `~/Downloads`.

- `01_Dataset/benchmark120_v1.zip`
- `03_Reconstructions/gpt-6.3-astra-max-single_rgb-predictions.zip`

Run from the repository root in Bash. The first full evaluation may download [AlexNet and CLIP weights](#full-scoring-environment). This path requires neither Blender nor a model account. Keep the original ZIPs and use a fresh working directory because scoring writes metrics alongside the predictions.

```bash
export DOWNLOADS="$HOME/Downloads"
mkdir -p local-data
export WORKSPACE="$(mktemp -d "$PWD/local-data/rescore.XXXXXXXX")"
unzip -q "$DOWNLOADS/benchmark120_v1.zip" -d "$WORKSPACE"
unzip -q "$DOWNLOADS/gpt-6.3-astra-max-single_rgb-predictions.zip" -d "$WORKSPACE"
export BENCH_DATA="$WORKSPACE/benchmark120_v1"
export RUN_DIR="$WORKSPACE/gpt-6.3-astra-max-single_rgb"
python -m scfe.benchmark check --data "$BENCH_DATA" --profile single_rgb
python -m scfe.benchmark score --data "$BENCH_DATA" --out "$RUN_DIR" \
  --profile single_rgb --full --device cpu
python tools/overall.py "$RUN_DIR/summary-single_rgb.json"
python tools/verify_results.py "$RUN_DIR"
```

Expect **120/120 scored**, 20 per dataset, no failures and **79.51 / 100** at the reported precision. Small numerical differences in LPIPS and CLIP-I can occur across environments. Keep `--full` for the report score. Compare the new CSV with `data/reference/per-case-single_rgb.csv` using the `case` column. Generating new programs is a separate experiment and can produce different results.

### Score existing predictions

Complete the [installation](#installation), [set `BENCH_DATA`](Datasets.md#configure-the-full-benchmark) and set `RUN_DIR` to the parent directory of your case folders. Scoring reads the following layout. For an external model, use the `case` names from `data/index.jsonl`, for example `kitti2015__000003`. Record the original source ID as a string in `prediction.json`, for example `{"scene_id": "000003", "profile": "single_rgb"}`.

```text
RUN_DIR/<case>/<profile>/prediction/
  rgb.png          # target camera, native RGB resolution
  depth_m.npy      # optical-axis depth in metres, native depth resolution
  semantic.png     # integer class IDs on the semantic target grid
  prediction.json  # source scene ID, profile and render_camera.K_depth for 3D metrics
```

Optional metadata must agree with the target. Use the original string frame ID for `target_frame_id` and `camera_z_metres` for `depth_kind`. If supplied, `render_camera.source` must be `model_estimate` for `single_rgb` and `input_calibration` otherwise. Calibrated intrinsics must match the provided grids. Omitting the estimated depth intrinsics leaves 3D distances unavailable.

Run `python -m scfe.benchmark score --data "$BENCH_DATA" --out "$RUN_DIR"` to compute depth, semantic IoU, PSNR and SSIM with the frozen masks. To include LPIPS and CLIP-I, install the [full scoring dependencies](#full-scoring-environment). The following command uses the CPU. Set `--device cuda` to use a compatible GPU.

```bash
python -m scfe.benchmark score --data "$BENCH_DATA" --out "$RUN_DIR" \
  --profile single_rgb --full --device cpu
```

Each successful scene gets a `metrics.json` next to its `prediction/` directory and a row in `per-case-<profile>.csv`. The latest score for a profile is written to `summary-<profile>.json` with `expected`, `scored`, `failures`, per-dataset metrics and `overall`. Semantic IoU pools class counts within each dataset. Depth and appearance metrics average across scenes within each dataset. The `overall` field contains equally weighted metric averages across datasets when all 120 scenes succeed. For the paper score, run `python tools/overall.py "$RUN_DIR/summary-single_rgb.json"` after full single-image scoring. A partial run reports the failed scene IDs and exits with a nonzero status. Correct those inputs or predictions and rerun scoring.

### Visible-surface metrics

Both `--geometry` and `--full` evaluate the visible surfaces. For external predictions include the actual intrinsics used to render depth. This example illustrates the schema only. Replace the entries with the matrix for your native depth grid.

```json
{
  "scene_id": "000003",
  "profile": "single_rgb",
  "render_camera": {"K_depth": [[720, 0, 610], [0, 720, 173], [0, 0, 1]]}
}
```

- `point_m` is the mean Euclidean distance in metres between corresponding back-projected points. Each map uses its own intrinsics at integer pixel centres with no alignment.
- `cd_m` averages the two directional nearest-neighbour means in metres. We sample the same pixels in both point sets, up to 8,192 without replacement, resetting NumPy's generator to seed 2026 for each scene.
- `coverage_3d` is the fraction of valid reference pixels with positive finite predicted depth. Both distance metrics use this shared set.
- Missing predicted intrinsics or zero shared pixels yield null distances. `geometry_scored` counts scenes with both distances. A missing distance leaves its dataset and macro means null. The standard score is still available when all required metrics are present.

These distances depend on scene scale and do not contribute to Overall. See [Appendix A.4](https://arxiv.org/pdf/2612.39846#page=18).

## Test GPT-6.3 Astra Max with a ChatGPT subscription

Use this path for fresh generation if your account has access to the requested model and reasoning effort. The reported run used six workers and the [local chroot backend](#local-generation-with-chroot). The example below starts with two workers and Bubblewrap.

Start in a fresh checkout on Linux. Follow the [installation steps](#installation) for Python and Blender 4.5.3. Use the [full scoring environment](#full-scoring-environment) for scoring the generated results.

Install Bubblewrap and the Codex CLI (the adapter was developed with CLI 0.172.0). Choose a host that permits user and network namespaces. Log in using ChatGPT on the generation host. Run the following preflight from the repository root in Bash.

```bash
export BLENDER=/path/to/blender-4.5.3-linux-x64/blender
export BENCH_DATA=/path/to/benchmark120_v1
export RUN_DIR=outputs/gpt-6.3-astra-max-single-rgb
codex login status                 # expect “Logged in using ChatGPT”
python -m unittest discover -s tests -v
python -m scfe.benchmark check --data "$BENCH_DATA"
python - <<'PY'
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from scfe.run import check_sandbox
with TemporaryDirectory() as work:
    check_sandbox(Path(work), os.environ["BLENDER"])
print("Isolated Blender started successfully")
PY
```

If the last step reports `No permissions to create new namespace`, move the generation run to a Linux host that permits Bubblewrap. You can run offline replay and scoring on the original machine. The data check and unit tests do not send inference requests.

**Get one live result.** The tabletop observations and scoring targets ship with the clone. Each turn receives the public task, ordered input images, and previous build feedback. It returns a Blender program or a completion message. The runner builds the program, returns its previews, and exports the last successful build. The model estimates its own camera for `single_rgb`.

```bash
model=(--transport codex --model gpt-6.3-astra --reasoning-effort max)
demo=(--scene tabletop__graspnet_scene_0136 --out outputs/astra-max-demo)
python -m scfe generate "${demo[@]}" "${model[@]}" --max-rounds 8
python -m scfe score "${demo[@]}" --full
```

Open `outputs/astra-max-demo/graspnet_scene_0136/single_rgb/`. Compare `prediction/rgb.png` with the first view in the task, open `scene.blend` to inspect geometry, and read `metrics.json` for scores. The `generation.json` file records the requested model and reasoning effort, round timings, available token counts and stopping reason. Codex turn completion provides usage when available. The model name and effort in this file describe client request settings. To exercise calibrated single-view and both three-view generation paths on the same object, repeat both demo commands with `--profile ablation`.

**Produce the full single-image result.** Use a separate output root for the batch. **The generation command disables the turn limit and consecutive-failure guard.** The model chooses when to stop and may use many tokens. For an initial trial, replace `--max-consecutive-failures 0` with `--max-rounds 8`. A fixed `--max-rounds` budget defines a different experiment.

```bash
mkdir -p "$RUN_DIR"
set -eo pipefail
python -m scfe.benchmark generate --data "$BENCH_DATA" --out "$RUN_DIR" \
  --profile single_rgb "${model[@]}" --workers 2 --max-consecutive-failures 0 2>&1 | tee -a "$RUN_DIR/generate.log"
# After generation succeeds
python -m scfe.benchmark score --data "$BENCH_DATA" --out "$RUN_DIR" \
  --profile single_rgb --full 2>&1 | tee -a "$RUN_DIR/score.log"
```

Repeat the generation command after an interruption. Completed scene predictions are skipped. An interrupted scene restarts from its initial image. Codex rate limits with a relative delay in seconds or minutes allow up to two retries. On other subscription errors, read the log, resolve the reported cause and resume with the same settings. A different model, effort, transport or round budget needs its own output root.

The acceptance target is `expected=120`, `scored=120`, an empty `failures` object and 20 scenes in each of six datasets. Read `per-case-single_rgb.csv` for the individual scores and `summary-single_rgb.json` for per-dataset metrics and equally weighted overall metrics. The `overall` object contains separate metrics, including AbsRel, δ₁, mIoU, PSNR, SSIM, LPIPS and CLIP-I. If scenes are missing, the score command writes coverage and failure details, leaves `overall` null and exits nonzero. Rerun scoring on stored predictions to reproduce the table without generation.

**Check the saved examples independently.** These commands exercise the archived Astra High programs across all four profiles. Supply the frozen data package for room scoring. Use a fresh directory for each new replay.

```bash
for scene in tabletop__graspnet_scene_0136 driving__scene-0560 room__07ff1c45bb; do
  for group in single_rgb ablation; do
    python -m scfe replay --scene "$scene" --profile "$group" --out outputs/release-replay || exit 1
    python -m scfe score --scene "$scene" --profile "$group" --out outputs/release-replay \
      --data "$BENCH_DATA" --full || exit 1
  done
done
```

Compare each scene's `metrics.json` with the matching example's `reference.json`. Consult the replay differences earlier in this tutorial when comparing Blender or PyTorch builds. When sharing a result, record the source revision (including working-tree changes), data index hash, Blender/Python/Codex and scoring package versions, profile, model arguments and completion counts alongside the tables.

### Local generation with chroot

For Linux x86-64 with the official Blender archive, the runner also supports a
CPU chroot backend. The runner needs root to set up the filesystem and drop to
UID/GID 65534. It needs libseccomp, ldd, space in local temporary storage for
a private copy of Blender, and the Python binding in the generation environment.
Run these checks on the same host and with the same Python and Blender you will
use for generation.

```bash
export SCFE_SANDBOX=chroot
export BLENDER=/path/to/blender-4.5.3-linux-x64/blender
python -m pip install -r requirements-sandbox.txt
python -m unittest discover -s tests -p test_local_sandbox.py -v
```

The integration test starts isolated Blender, checks the effective user and
groups, checks that host-only marker files are hidden, rejects socket creation,
verifies task inputs are read-only, and renders the tabletop example. Each
build and export gets a disposable root containing the Blender runtime, its
libraries and the current scene workspace. Credentials and evaluation maps stay
in the parent process. A syscall allowlist permits CPU rendering and threads.
The test uses the archived program and makes no model requests.

With that test passing, keep the environment variables set and run the live
tabletop and full batch commands above. Use a fresh output directory when
switching backends, for example `outputs/gpt-6.3-astra-max-single-rgb-local`.
The batch configuration and the scene generation record include the backend.
Leaving `SCFE_SANDBOX` unset selects Bubblewrap. Scoring takes the same
predictions and frozen targets with either generation backend.
