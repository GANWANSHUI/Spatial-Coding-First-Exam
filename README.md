<h1 align="center">Spatial Coding First&nbsp;Exam</h1>

<p align="center">
  Can a vision-language model reconstruct a scene at the right scale using code?<br>
  <strong>120 real scenes</strong> · 6 datasets · 3 domains
</p>

<p align="center">
  <a href="https://ganwanshui.github.io/Spatial-Coding-First-Exam/"><img width="130" src="docs/badges/project.svg" alt="Project page"></a>&nbsp;<a href="https://arxiv.org/abs/2612.39846"><img width="135" src="docs/badges/report.svg" alt="Technical report on arXiv"></a>
  <a href="docs/Tutorial.md"><img width="112" src="docs/badges/tutorial.svg" alt="Tutorial"></a>&nbsp;<a href="docs/Datasets.md"><img width="118" src="docs/badges/datasets.svg" alt="Datasets"></a>
</p>

<p align="center">
  <a href="docs/paper-figure-1.png"><img src="docs/paper-figure-1.png" width="1040" alt="Spatial Coding First Exam compares 12 VLM configurations across 120 scenes and shows phone placement in simulation and liquid pouring in a wet lab."></a>
</p>

Given one uncalibrated photograph, the model estimates the camera intrinsics and writes a **Blender program** that builds the scene in metres. We render the scene from the original viewpoint to evaluate geometry, semantics and appearance.

## Quick start

Run the commands below from the repository root in Bash.

### Check the published score

Compute the [six dataset scores](docs/Reproduction.md#check-the-published-numbers) from the [bundled metrics](data/reference/summary-single_rgb.json) using only the Python 3.11 standard library.

```bash
python3.11 tools/overall.py
```

The script prints **Overall 79.51 / 100** for GPT-6.3 Astra [Max], the highest score on the [12-configuration leaderboard](https://ganwanshui.github.io/Spatial-Coding-First-Exam/#leaderboard). [View all 120 results](data/reference/per-case-single_rgb.csv).

### Render a scene offline

The [tabletop program](examples/tabletop__graspnet_scene_0136/single_rgb/build_scene.py) runs on CPU with the included GraspNet data. Put [Blender 4.5.3 LTS](https://download.blender.org/release/Blender4.5/) on your `PATH` or set `BLENDER` to its executable. No API key is needed.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m scfe replay
python -m scfe score
```

Open `scene.blend` in the [output folder](docs/Tutorial.md#inspect-a-replay) to inspect the reconstruction. Expect approximately **1.0874 AbsRel**, **0.6681 mIoU** and **0.5399 SSIM**.

## Run the benchmark

| Goal | What you need |
| --- | --- |
| [Explore the 12 saved programs](docs/Tutorial.md#example-scenes) | Blender and the Python packages above |
| [Rescore the 120 published predictions](docs/Tutorial.md#rescore-the-120-predictions) | Dataset, predictions and full scoring dependencies |
| [Test a model on one scene](docs/Tutorial.md#generate-a-new-reconstruction) | A vision endpoint and isolated Blender on Linux |
| [Evaluate a model on all 120 scenes](docs/Tutorial.md#run-a-120-scene-evaluation) | Linux, Blender, dataset and a model via HTTP or [Codex](docs/Tutorial.md#test-gpt-63-astra-max-with-a-chatgpt-subscription) |
| [Score your own predictions](docs/Tutorial.md#score-existing-predictions) | Dataset and rendered RGB, depth and semantic maps |

**Full evaluations have no turn limit.** The model inspects each preview and decides when to stop. Only the trial command caps a scene at 8 turns. Monitor usage during paid runs.

Review the [dataset access terms](docs/Datasets.md#dataset-access) before downloading [data and predictions](https://drive.google.com/drive/folders/1MGjYLJ2O5zMn9bbh4WlFNugTtOCVM_9s?usp=sharing).

## Citation

[arXiv:2612.39846](https://arxiv.org/abs/2612.39846) · [BibTeX](citation.bib) · [Citation metadata](CITATION.cff)

<details>
<summary>Show BibTeX</summary>

```bibtex
@article{gan2026spatialcoding,
  title = {{Spatial Coding First Exam}: Evaluating Native Spatial Coding of {VLMs} in Metric Space},
  author = {Gan, Wanshui and
            Yan, Jinghao and
            Chen, Kaixu and
            Lian, Xinyu and
            Yu, Qiao and
            Liu, Junjie and
            Jiang, Jinlong and
            Xu, Yingxiang and
            Wei, Xueyuan and
            Yang, Yixuan and
            Xu, Xudong and
            Cao, Peizhou and
            Lu, Tao and
            Yin, Linna and
            Lyu, Zhaoyang and
            Xue, Tianfan and
            Zhao, Bin and
            Shen, Chunhua and
            Zhang, Weinan},
  journal = {arXiv preprint arXiv:2612.39846},
  year = {2026},
  url = {https://arxiv.org/abs/2612.39846}
}
```

</details>

## License

The code uses the [Apache 2.0 license](LICENSE). The [bundled samples](data/samples/NOTICE.md) and [source datasets](docs/Datasets.md) have separate terms.
