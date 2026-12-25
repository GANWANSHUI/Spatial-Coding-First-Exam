"""Optional invalid-image-region handling, applied only on the scoring host."""
import cv2
import numpy as np
from .metrics import resize_rgb

POLICY = ('native invalid pixels neutralized to RGB127 before area downsampling; '
          'only fully valid downsampled pixels used for PSNR and spatial LPIPS; '
          'SSIM uses only fully valid 11x11 windows; CLIP-I uses neutral-filled images')


def prepare(gt, pred, valid, long_edge=512):
    valid = np.asarray(valid, bool)
    if gt.shape != pred.shape or valid.shape != gt.shape[:2] or not valid.any():
        raise ValueError('RGB validity mask must match native image shape and be nonempty')
    a, b = gt.copy(), pred.copy()
    a[~valid] = 127
    b[~valid] = 127
    a, b = resize_rgb(a, long_edge), resize_rgb(b, long_edge)
    mask = cv2.resize(valid.astype(np.float32), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA) >= 1 - 1e-6
    a[~mask] = 127
    b[~mask] = 127
    return a, b, mask


def metrics(gt, pred, valid):
    if not valid.any():
        raise ValueError('No valid RGB pixels after resampling')
    a, b = gt.astype(np.float64) / 255, pred.astype(np.float64) / 255
    mse = float(np.mean((a[valid] - b[valid]) ** 2))
    blur = lambda x: cv2.GaussianBlur(x, (11, 11), 1.5, borderType=cv2.BORDER_REFLECT)
    u, v = blur(a), blur(b)
    aa, bb, ab = blur(a*a)-u*u, blur(b*b)-v*v, blur(a*b)-u*v
    ssim = ((2*u*v+.01**2)*(2*ab+.03**2))/((u*u+v*v+.01**2)*(aa+bb+.03**2))
    windows = cv2.erode(valid.astype(np.uint8), np.ones((11, 11), np.uint8),
                        borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
    if not windows.any():
        raise ValueError('No fully valid 11x11 SSIM windows')
    return {'psnr_db': float('inf') if mse == 0 else float(-10*np.log10(mse)),
            'ssim': float(ssim[windows].mean())}
