"""Visible-surface errors in metres, following Appendix A.4 of the report."""
import numpy as np

from .cameras import pinhole

MAX_POINTS = 8192
SEED = 2026


def surface_metrics(reference, prediction, mask, reference_k, predicted_k):
    """Compare optical-axis depths using each camera's own pixel intrinsics."""
    g, p = np.asarray(reference), np.asarray(prediction)
    mask = np.asarray(mask, dtype=bool)
    if g.ndim != 2 or g.shape != p.shape or g.shape != mask.shape:
        raise ValueError("Depth maps and mask must use the same native grid.")
    valid = mask & np.isfinite(g) & (g > 0)
    if not valid.any():
        raise ValueError("No valid reference depths.")
    shared = valid & np.isfinite(p) & (p > 0)
    y, x = np.nonzero(shared)
    result = dict(point_m=None, cd_m=None, coverage_3d=float(len(x) / valid.sum()))
    # Older third-party predictions may lack camera metadata. Never borrow
    # reference calibration to score an uncalibrated prediction.
    if predicted_k is None or not len(x):
        return result
    from scipy.spatial import cKDTree

    pixels = np.column_stack((x, y, np.ones(len(x))))
    a = (pixels @ np.linalg.inv(pinhole(reference_k)).T) * g[shared, None]
    b = (pixels @ np.linalg.inv(pinhole(predicted_k)).T) * p[shared, None]
    result["point_m"] = float(np.linalg.norm(a - b, axis=1).mean())
    # Sample identical pixel indices in both clouds, resetting the seed per scene.
    idx = np.random.default_rng(SEED).choice(len(x), min(MAX_POINTS, len(x)), replace=False)
    a, b = a[idx], b[idx]
    result["cd_m"] = float((cKDTree(a).query(b)[0].mean() + cKDTree(b).query(a)[0].mean()) / 2)
    return result
