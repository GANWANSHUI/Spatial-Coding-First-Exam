"""Resolve final render calibration without changing the frozen reconstruction."""
import hashlib
import json
from pathlib import Path

import numpy as np

VERSION = 'target-camera-v2'
POLICIES = ('model_estimate', 'input_calibration', 'legacy_gt')


def pinhole(value):
    k = np.asarray(value, dtype=float)
    if (k.shape != (3, 3) or not np.isfinite(k).all() or
            min(k[0, 0], k[1, 1]) <= 0 or
            not np.allclose(k[2], [0, 0, 1], atol=1e-10, rtol=0) or
            abs(k[0, 1]) > 1e-10 or abs(k[1, 0]) > 1e-10):
        raise ValueError('Invalid zero-skew pinhole intrinsics')
    return k


def resolve(job, folder):
    """Reference K fields stay immutable; effective matrices have their own record."""
    policy = job.get('camera_policy', 'legacy_gt')
    if policy not in POLICIES:
        raise ValueError(f'Unknown camera policy: {policy}')
    if policy == 'input_calibration' and job['profile'] == 'single_rgb':
        raise ValueError('single_rgb has no input calibration')
    if policy != 'model_estimate':
        return {'version': VERSION, 'source': policy,
                'K_rgb': pinhole(job['K_rgb']).tolist(),
                'K_depth': pinhole(job['K_depth']).tolist(),
                'depth_grid_mapping': 'native calibrated grid'}
    if job['profile'] != 'single_rgb':
        raise ValueError('Model-estimated calibration requires single_rgb')
    # The fixed 2D mapping below is valid for coincident RGB/depth optical frames.
    if not np.allclose(job['T_target_from_depth_camera'], np.eye(4), atol=1e-8, rtol=0):
        raise ValueError('Estimated intrinsics require aligned RGB/depth optical frames')
    folder = Path(folder)
    estimate_path, preview_path = folder/'camera_estimate.json', folder/'cameras.json'
    estimate = pinhole(json.loads(estimate_path.read_text())['K_rgb'])
    previews = json.loads(preview_path.read_text())
    targets = [c for c in previews if c['index'] == 0]
    if (len(targets) != 1 or targets[0].get('calibration_source') != 'model_estimate' or
            not np.allclose(pinhole(targets[0]['K_rgb']), estimate, atol=1e-8, rtol=0) or
            not np.allclose(targets[0]['T_target_from_camera'], np.eye(4), atol=1e-8, rtol=0)):
        raise ValueError('Estimated calibration disagrees with saved target preview camera')
    mapping = pinhole(job['K_depth']) @ np.linalg.inv(pinhole(job['K_rgb']))
    return {'version': VERSION, 'source': policy, 'K_rgb': estimate.tolist(),
            'K_depth': pinhole(mapping @ estimate).tolist(),
            'depth_grid_mapping': 'K_depth_reference @ inv(K_rgb_reference) @ K_rgb_estimate',
            'rgb_to_depth_pixels': mapping.tolist(),
            'artifacts': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (estimate_path, preview_path)}}
