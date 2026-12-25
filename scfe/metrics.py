"""Target-view metrics. Distances are metric camera-z; no scale alignment."""
from __future__ import annotations

import cv2
import numpy as np

DEPTH_KEYS = ('abs_rel', 'sq_rel', 'rmse_m', 'rmse_log', 'delta1', 'delta2', 'delta3')
APPEARANCE_KEYS = ('lpips', 'clip_i', 'psnr_db', 'ssim')
METRIC_INFO = {
    'abs_rel': ('Abs Rel', 'down', ''), 'sq_rel': ('Sq Rel', 'down', 'm'),
    'rmse_m': ('RMSE', 'down', 'm'), 'rmse_log': ('RMSE log (ln)', 'down', ''),
    'delta1': ('δ < 1.25', 'up', 'fraction'), 'delta2': ('δ < 1.25²', 'up', 'fraction'),
    'delta3': ('δ < 1.25³', 'up', 'fraction'), 'miou': ('mIoU', 'up', 'fraction'),
    'miou_foreground': ('mIoU foreground', 'up', 'fraction'),
    'lpips': ('LPIPS', 'down', ''), 'clip_i': ('CLIP-I', 'up', 'cosine'),
    'psnr_db': ('PSNR', 'up', 'dB'), 'ssim': ('SSIM', 'up', ''),
    'depth_coverage': ('Depth coverage', 'up', 'fraction'),
}


def depth_metrics(gt, pred, mask, *, epsilon=1e-3, min_depth=0., max_depth=None):
    gt, pred = np.asarray(gt, np.float64), np.asarray(pred, np.float64)
    mask = np.asarray(mask, bool)
    if gt.ndim != 2 or pred.shape != gt.shape or mask.shape != gt.shape:
        raise ValueError('Depth and GT mask must have the same native H×W shape')
    if epsilon <= 0 or not np.isfinite(epsilon):
        raise ValueError('epsilon must be positive and finite')
    valid = mask & np.isfinite(gt) & (gt > max(0., min_depth))
    if max_depth is not None:
        valid &= gt <= max_depth
    if not valid.any():
        raise ValueError('No valid GT depth pixels in the configured interval')
    g, p = gt[valid], pred[valid]
    predicted = np.isfinite(p) & (p > 0)
    # The denominator depends ONLY on GT. Misses do not disappear from scores.
    p = np.where(predicted, np.maximum(p, epsilon), epsilon)
    error, ratio = p - g, np.maximum(p / g, g / p)
    values = dict(abs_rel=np.mean(np.abs(error) / g), sq_rel=np.mean(error**2 / g),
                  rmse_m=np.sqrt(np.mean(error**2)), rmse_log=np.sqrt(np.mean((np.log(p) - np.log(g))**2)),
                  **{f'delta{i}': np.mean(predicted & (ratio < 1.25**i)) for i in (1, 2, 3)})
    return {k: float(v) for k, v in values.items()} | {
        'depth_coverage': float(predicted.mean()), 'gt_valid_pixels': int(valid.sum()),
        'missing_prediction_pixels': int((~predicted).sum()),
        'epsilon_clamped_pixels': int((predicted & (pred[valid] < epsilon)).sum())}


def ray_distance_to_z(distance, K):
    """Convert Euclidean ray length to z at OpenCV integer pixel centres."""
    d = np.asarray(distance)
    y, x = np.indices(d.shape)
    rays = np.stack((x, y, np.ones_like(x)), -1) @ np.linalg.inv(K).T
    return d * rays[..., 2] / np.linalg.norm(rays, axis=-1)


def semantic_counts(gt, pred, valid, class_ids):
    gt, pred, valid = np.asarray(gt), np.asarray(pred), np.asarray(valid, bool)
    if gt.ndim != 2 or pred.shape != gt.shape or valid.shape != gt.shape:
        raise ValueError('Semantic ID maps and mask must share the native H×W grid')
    if pred.dtype.kind not in 'iu':
        raise ValueError('Semantic predictions must contain integer class IDs')
    ids = np.asarray(class_ids)
    if len(set(class_ids)) != len(ids):
        raise ValueError('Duplicate semantic class IDs')
    # One extra prediction column catches void, unknown and invalid IDs as FN.
    g = np.full(gt.shape, -1, np.int32); p = np.full(pred.shape, len(ids), np.int32)
    for i, value in enumerate(ids):
        g[gt == value] = i; p[pred == value] = i
    mask = valid & (g >= 0)
    counts = np.bincount(g[mask] * (len(ids)+1) + p[mask], minlength=len(ids)*(len(ids)+1))
    return counts.reshape(len(ids), len(ids)+1)


def semantic_metrics(counts, class_ids, background_ids=()):
    c = np.asarray(counts, np.int64)
    tp = np.diag(c[:, :len(class_ids)]).astype(float)
    support, predicted = c.sum(1), c[:, :len(class_ids)].sum(0)
    union = support + predicted - tp
    iou = np.divide(tp, union, out=np.zeros_like(tp), where=union > 0)
    present = union > 0
    foreground = present & ~np.isin(class_ids, background_ids)
    return {'miou': float(iou[present].mean()) if present.any() else None,
            'miou_foreground': float(iou[foreground].mean()) if foreground.any() else None,
            'pixel_accuracy': float(tp.sum()/support.sum()) if support.sum() else None,
            'valid_pixels': int(support.sum()), 'unknown_prediction_pixels': int(c[:, -1].sum()),
            'per_class': [{'id': int(v), 'gt_pixels': int(support[i]), 'pred_pixels': int(predicted[i]),
                           'intersection': int(tp[i]), 'union': int(union[i]),
                           'iou': float(iou[i]) if present[i] else None} for i, v in enumerate(class_ids)]}


def resize_rgb(image, long_edge=512):
    im = np.asarray(image)
    if im.dtype != np.uint8 or im.ndim != 3 or im.shape[2] != 3:
        raise ValueError('RGB must be H×W×3 uint8 sRGB')
    h, w = im.shape[:2]; scale = min(1., long_edge/max(h, w))
    size = (max(1, round(w*scale)), max(1, round(h*scale)))
    return cv2.resize(im, size, interpolation=cv2.INTER_AREA) if scale < 1 else im.copy()


def rgb_metrics(gt, pred):
    """PSNR [0,1]; RGB SSIM: Gaussian 11×11 σ=1.5, population covariance."""
    if gt.shape != pred.shape:
        raise ValueError('RGB images must share dimensions; no implicit registration')
    a, b = gt.astype(np.float64)/255, pred.astype(np.float64)/255
    if min(a.shape[:2]) < 11:
        raise ValueError('SSIM needs at least 11 pixels in each dimension')
    mse = float(np.mean((a-b)**2))
    blur = lambda x: cv2.GaussianBlur(x, (11,11), 1.5, borderType=cv2.BORDER_REFLECT)
    u, v = blur(a), blur(b)
    aa, bb, ab = blur(a*a)-u*u, blur(b*b)-v*v, blur(a*b)-u*v
    ssim = ((2*u*v + .01**2)*(2*ab + .03**2))/((u*u+v*v+.01**2)*(aa+bb+.03**2))
    return {'psnr_db': float('inf') if mse == 0 else float(-10*np.log10(mse)),
            'ssim': float(ssim[5:-5,5:-5].mean())}
