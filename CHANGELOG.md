# Changelog

## 2026-12-24

- Stop scheduling work on interruption and cap transient service retries independently of model turns.
- Validate prediction files and camera metadata on resume and scoring. Reject conflicting optional fields.
- Keep KITTI road in foreground mIoU. The auxiliary field for KITTI and its macro average differ from earlier archives. Standard mIoU and Overall are unchanged.
- Use the bundled reference summary by default and link to the GitHub Pages project.

## 2026-12-23

- Added batch evaluation for 120 scenes, four input profiles and resumable generation.
- Added 3D Point Error, symmetric Chamfer distance and valid depth coverage. The Overall formula is unchanged.
- Included reference results and a local score comparison for GPT-6.3 Astra [Max].
- Split base, full scoring and optional chroot dependencies. Added automated tests and citation metadata.
- Added per-attempt usage logs and a configurable guard against successive invalid revisions.
- Updated the README figure and results to match the 12 configurations in the technical report.

### Compatibility

Use `python -m scfe` for examples. The legacy `scle.py` command still works. New Blender exports identify the producer as `scfe_blender`. Existing prediction files remain readable. See the [tutorial](docs/Tutorial.md#model-generation-and-resuming) before resuming an older generation run.
