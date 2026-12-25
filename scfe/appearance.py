"""Frozen, real pretrained LPIPS and CLIP-I; no fallback or random weights."""
from __future__ import annotations

import hashlib
import os
from importlib.metadata import version
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

# Optional offline weights; see docs/Tutorial.md.
_CACHE = Path.home() / '.cache'
_DEFAULT = _CACHE / 'scfe'
if not _DEFAULT.exists() and (_CACHE / 'scle').exists():
    _DEFAULT = _CACHE / 'scle'
_WEIGHTS_ROOT = Path(os.environ.get('SCFE_WEIGHTS') or os.environ.get('SCLE_WEIGHTS') or _DEFAULT)
_CLIP_FILE = _WEIGHTS_ROOT / 'clip' / 'ViT-L-14-336px.pt'
_TORCH_HOME = _WEIGHTS_ROOT / 'torch_home'
_ALEXNET_FILE = _TORCH_HOME / 'hub' / 'checkpoints' / 'alexnet-owt-7be5be79.pth'


class Appearance:
    def __init__(self, device='auto', clip_model='ViT-L/14@336px'):
        import torch
        import clip
        import lpips
        if _ALEXNET_FILE.is_file():
            os.environ.setdefault('TORCH_HOME', str(_TORCH_HOME))
        self.torch = torch
        self.device = ('cuda' if torch.cuda.is_available() else 'cpu') if device == 'auto' else device
        self.lpips = lpips.LPIPS(net='alex', version='0.1', verbose=False).eval().to(self.device)
        clip_root = str(_CLIP_FILE.parent) if _CLIP_FILE.is_file() else None
        self.clip, _ = clip.load(clip_model, device=self.device, jit=False, download_root=clip_root)
        self.clip.eval()
        self.size = int(self.clip.visual.input_resolution)
        self.reference_features = {}
        self.metadata = {'lpips': 'alex-v0.1', 'lpips_package': version('lpips'),
                         'clip': clip_model, 'clip_package': version('openai-clip'),
                         'torch': torch.__version__, 'torchvision': version('torchvision'),
                         'weights_root': str(_WEIGHTS_ROOT) if _CLIP_FILE.is_file() or _ALEXNET_FILE.is_file() else None,
                         'clip_preprocessing': 'whole-image aspect-preserving bicubic fit; centered padding RGB=127; CLIP normalization; no crop',
                         'lpips_preprocessing': 'RGB long-edge resolution per scoring protocol; [-1,1]',
                         'clip_score': 'image-image cosine, not text similarity, no softmax or logit scaling'}

    def clip_tensor(self, rgb):
        canvas = Image.new('RGB', (self.size,self.size), (127,127,127))
        fitted = ImageOps.contain(Image.fromarray(rgb), (self.size,self.size), Image.Resampling.BICUBIC)
        canvas.paste(fitted, ((self.size-fitted.width)//2,(self.size-fitted.height)//2))
        x = self.torch.from_numpy(np.array(canvas).copy()).permute(2,0,1).float()/255
        mean = self.torch.tensor([.48145466,.4578275,.40821073])[:,None,None]
        std = self.torch.tensor([.26862954,.26130258,.27577711])[:,None,None]
        return ((x-mean)/std).unsqueeze(0).to(self.device)

    def score(self, gt, pred, valid=None):
        torch = self.torch
        def tensor(x):
            return torch.from_numpy(x.copy()).permute(2,0,1).unsqueeze(0).to(self.device).float()/127.5-1
        key = hashlib.sha256(gt.tobytes()+str(gt.shape).encode()).hexdigest()
        with torch.inference_mode():
            if valid is None:
                lpips = float(self.lpips(tensor(gt), tensor(pred)).item())
            else:
                if valid.shape != gt.shape[:2] or not valid.any():
                    raise ValueError('Invalid LPIPS mask')
                original_spatial = self.lpips.spatial
                try:
                    self.lpips.spatial = True
                    distances = self.lpips(tensor(gt), tensor(pred))[0, 0]
                    mask = torch.as_tensor(valid, device=self.device, dtype=torch.bool)
                    lpips = float(distances[mask].mean().item())
                finally:
                    self.lpips.spatial = original_spatial
            if key not in self.reference_features:
                feat = self.clip.encode_image(self.clip_tensor(gt)).float()
                self.reference_features[key] = feat/feat.norm(dim=-1,keepdim=True)
            feat = self.clip.encode_image(self.clip_tensor(pred)).float()
            feat = feat/feat.norm(dim=-1,keepdim=True)
            similarity = float((self.reference_features[key]*feat).sum().clamp(-1,1).item())
        return {'lpips': lpips, 'clip_i': similarity}
