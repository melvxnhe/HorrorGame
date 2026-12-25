"""post.py - what happens to the picture after the shaders: PPv2's bloom (intensity 3.26, threshold 1, knee 0.5, diffusion 7: CLAUDE.md "Post stack") and the filter of the game
(Tools/ftf_reference.py, the reference renderer of the look). Pictures are float RGB in Gamma values, top row first. The ambient occlusion of the stack is drawn in gl.py."""
import os
import sys

import numpy as np

from materials import to_gamma, to_lin
from scene import REPO

GAIN = {"day": 1.3, "evening": 1.3, "night": 2.0}; STATE = {"day": "WalkingLit", "evening": "WalkingLit", "night": "WalkingDark"}


def _down(a):
    """Half size with the soft kernel of the 13 taps ([1 3 3 1] / 8 both ways is close to it)."""
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0); n = a.shape[0] // 2; i = np.arange(n) * 2; h = a.shape[0] - 1
        a = np.moveaxis((a[np.maximum(i - 1, 0)] + 3 * a[i] + 3 * a[np.minimum(i + 1, h)] + a[np.minimum(i + 2, h)]) / 8, 0, ax)
    return a


def _up(a, shape, scale):
    """The 3 x 3 tent of PPv2 with taps `scale` texels apart, read bilinearly at the larger size."""
    from scipy.ndimage import map_coordinates
    H, W = shape; h, w = a.shape[:2]; out = np.zeros((H, W, 3), np.float32); y = (np.arange(H) + 0.5) * h / H - 0.5; x = (np.arange(W) + 0.5) * w / W - 0.5

    def lin(b, c, ax):
        n = b.shape[ax]; c = np.clip(c, 0, n - 1); i = np.floor(c).astype(int); f = (c - i).astype(np.float32); s = [1, 1, 1]; s[ax] = -1; return np.take(b, i, ax) * (1 - f.reshape(s)) + np.take(b, np.minimum(i + 1, n - 1), ax) * f.reshape(s)
    rows = sum(k * lin(a, y + d * scale, 0) for k, d in ((0.25, -1), (0.5, 0), (0.25, 1))); out = sum(k * lin(rows, x + d * scale, 1) for k, d in ((0.25, -1), (0.5, 0), (0.25, 1)))
    return out


def bloom(img, intensity=3.26, threshold=1.0, knee=0.5, diffusion=7.0):
    H, W = img.shape[:2]; s = max(W // 2, H // 2); logs = np.log2(s) + min(diffusion, 10) - 10; n = int(np.clip(np.floor(logs), 1, 16)); scale = 0.5 + logs - np.floor(logs)
    k = threshold * knee + 1e-5; br = img.max(2, keepdims=True); rq = np.clip(br - (threshold - k), 0, 2 * k); rq = 0.25 / k * rq * rq; a = img * (np.maximum(rq, br - threshold) / np.maximum(br, 1e-4)); lv = [_down(a.astype(np.float32))]
    if lv[0].max() < 1e-4:
        return img
    for _ in range(n - 1):
        lv.append(_down(lv[-1]))
    b = lv[-1]
    for q in reversed(lv[:-1]):
        b = q + _up(b, q.shape[:2], scale)
    return to_gamma(to_lin(np.minimum(img, 60)) + _up(b, (H, W), scale) * (2 ** (intensity / 10) - 1))


def clean(img, time):
    """The look's gain and nothing else: what a building is judged on."""
    return (np.clip(np.clip(img, 0, 1) * GAIN[time], 0, 1) * 255 + 0.5).astype(np.uint8)


def filtered(img, time, frame=1000):
    """The whole filter: grain, smear, tears, gain."""
    sys.path.insert(0, os.path.join(REPO, "Tools"))
    import ftf_reference
    return ftf_reference.render(img.astype(np.float32), STATE[time], frame)
