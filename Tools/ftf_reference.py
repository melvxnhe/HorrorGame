#!/usr/bin/env python3
"""ftf_reference.py - numpy reference renderer of the "Fears to Fathom"-style look recipe.

A line-by-line port of the route-B recipe code in
  docs/fears-to-fathom-visuals/recreation_code/FtfRecipeCommon.hlsl
  docs/fears-to-fathom-visuals/recreation_code/builtin/FtfRecipeLook.shader
  docs/fears-to-fathom-visuals/recreation_code/builtin/FtfRecipeLook.cs
(report: docs/fears-to-fathom-visuals/README.md, sections 3, 4.1-4.3, 10.5).

Purpose: produce frames with known ground truth so that Tools/look_check.py can be proven to
measure the right things before Unity can make screenshots. It is NOT a replacement for real
captures; it shares the maths of the HLSL/C# files, not their GPU behaviour (half floats,
GPU UNORM rounding tolerances, sampler precision).

Conventions
  * Input: float32 array (H, W, 3), gamma-encoded RGB (the project runs in Gamma colour space,
    so these are the values the shaders see). Values > 1 are allowed (HDR); pass A saturates.
  * Arrays are stored top row first. The shader counts rows from the bottom (v = 0 at the
    bottom); every row-dependent quantity (row snap, jitter parity, tears, grain cell) is
    computed in shader row numbers  row_b = H - 1 - row_top  and mapped back.
  * Output: uint8 (H, W, 3), the 8-bit back buffer.

Chain (FtfRecipeLook.OnRenderImage):
  pass A (row snap + tears + jitter + grain) -> 8-bit point RT (clamp + quantise)
  -> pass B (one-sided 22-tap bleed in transposed YIQ) -> [BlurHole] -> [corner CA] -> [Dream]
  -> gain (+ optional gamma) -> 8-bit back buffer.

Only numpy and Pillow are needed (Pillow only for PNG I/O in the CLI).

CLI:  python3 Tools/ftf_reference.py in.png out.png --state WalkingLit --frame 3
      (in.png is read as 8-bit gamma-encoded RGB, i.e. values / 255)
"""
from __future__ import annotations

import argparse
import math
import sys

import numpy as np

# ----------------------------------------------------------------------------------------------
# Constants copied from FtfRecipeCommon.hlsl (do not edit: they are the recipe).
# HLSL float3x3(...) initialisers are row-major and mul(M, v) is M @ v.
# ----------------------------------------------------------------------------------------------
FTF_RGB2YIQ = np.array([[0.2989, 0.5959, 0.2115],
                        [0.5870, -0.2744, -0.5229],
                        [0.1140, -0.3216, 0.3114]], dtype=np.float64)
FTF_YIQ2RGB = np.array([[1.000196, 1.000073, 0.999989],
                        [0.955984, -0.271989, -1.106017],
                        [0.621137, -0.647014, 1.702974]], dtype=np.float64)
FTF_GRAIN_TINT = np.array([1.000196, 0.955984, 0.621137], dtype=np.float32)
FTF_LUMA_W = np.array([0.15869, 0.48605, 0.33810, 0.15869, 0.01121, -0.06666, -0.07528, -0.04335,
                       -0.00587, 0.01512, 0.01671, 0.00850, 0.00116, -0.00083, 0.00061, 0.00171,
                       0.00077, -0.00116, -0.00222, -0.00173, -0.00051, 0.00030])
FTF_CHROMA_W = np.array([0.10098, 0.09722, 0.09259, 0.08723, 0.08129, 0.07494, 0.06833, 0.06164,
                         0.05500, 0.04855, 0.04239, 0.03661, 0.03128, 0.02645, 0.02211, 0.01829,
                         0.01496, 0.01211, 0.00969, 0.00768, 0.00601, 0.00466])
N_TAPS = 22

# C# FtfRecipeLook.TearProb
TEAR_PROB = (0.88, 0.06, 0.02)

STATES = ("WalkingLit", "WalkingDark", "SeatedLit", "SeatedDarkNoGain", "DrowsyBedLit",
          "DrowsyBedDark", "AwakeBed", "Menu", "Custom")

# FtfRecipeLook.cs field defaults (inspector values before ApplyPreset)
DEFAULTS = dict(
    grain=0.016, noise_lines=240, jitter_px=0.5, tears=True, bleed_px=2.0,
    scale_bleed_with_resolution=False, brightness=1.3, gamma=1.0,
    corner_ca=False, ca_offset=0.005, ca_size=0.8, ca_smooth=0.26,
    blur_hole=False, blur_stride=16.0, blur_radius=0.32, blur_spot=1.48, blur_alpha=1.0,
    blur_inside=0.39,
    dream_warp=False, dream=1.5,
    time=0.0,
    # --- test hooks, NOT part of the recipe (used to build negative controls) ---
    bleed_direction=+1,      # +1 = recipe (taps to the LEFT -> trail to the right); -1 = mirrored
    bleed_symmetric=False,   # taps on both sides with halved weights
    bleed_vertical=False,    # additionally run the bleed along the columns
    jitter_value=None,       # force the per-frame jitter (px) instead of the C# generator
    tear_bands=None,         # force tear bands: list of (r0, len, src_row, active) in shader rows
)


def apply_preset(state: str) -> dict:
    """FtfRecipeLook.ApplyPreset, returned as a parameter dict (Custom = inspector defaults)."""
    p = dict(DEFAULTS)
    if state not in STATES:
        raise ValueError(f"unknown state {state!r}; one of {STATES}")
    if state == "Custom":
        return p
    p.update(grain=0.016, bleed_px=2.0, brightness=1.3, jitter_px=0.5, tears=True, gamma=1.0,
             corner_ca=False, blur_hole=False, dream_warp=False, ca_size=0.8, dream=1.5)
    if state == "WalkingLit":
        p.update(grain=0.020)
    elif state == "WalkingDark":
        p.update(brightness=2.0)
    elif state == "SeatedLit":
        p.update(corner_ca=True)
    elif state == "SeatedDarkNoGain":
        p.update(corner_ca=True, brightness=1.0)
    elif state == "DrowsyBedLit":
        p.update(corner_ca=True, blur_hole=True, dream_warp=True, ca_size=0.658)
    elif state == "DrowsyBedDark":
        p.update(corner_ca=True, blur_hole=True, dream_warp=True, ca_size=0.658, brightness=2.0)
    elif state == "AwakeBed":
        pass
    elif state == "Menu":
        p.update(grain=0.033, bleed_px=2.5, brightness=1.36)
    return p


# ----------------------------------------------------------------------------------------------
# Hashes
# ----------------------------------------------------------------------------------------------
_M32 = 0xFFFFFFFF


def h01(a: int, b: int) -> float:
    """C# FtfRecipeLook.H01 (unchecked int32 maths, uint shifts)."""
    x = ((a * 73856093) ^ (b * 19349663)) & _M32
    x ^= x >> 16
    x = (x * 0x7FEB352D) & _M32
    x ^= x >> 15
    x = (x * 0x846CA68B) & _M32
    x ^= x >> 16
    return float(np.float32((x >> 8) / 16777216.0))


def pcg3d(x: np.ndarray, y: np.ndarray, z: np.ndarray):
    """FtfPcg3d on uint32 arrays (wrapping arithmetic)."""
    with np.errstate(over="ignore"):
        x = x.astype(np.uint32) * np.uint32(1664525) + np.uint32(1013904223)
        y = y.astype(np.uint32) * np.uint32(1664525) + np.uint32(1013904223)
        z = z.astype(np.uint32) * np.uint32(1664525) + np.uint32(1013904223)
        x = x + y * z
        y = y + z * x
        z = z + x * y
        x = x ^ (x >> np.uint32(16))
        y = y ^ (y >> np.uint32(16))
        z = z ^ (z >> np.uint32(16))
        x = x + y * z
        y = y + z * x
        z = z + x * y
    return x, y, z


def hash01(cx: np.ndarray, cy: np.ndarray, frame: int) -> np.ndarray:
    """FtfHash01(uint3(cell, frame))."""
    fz = np.full(np.broadcast(cx, cy).shape, frame & _M32, dtype=np.uint32)
    hx, _, _ = pcg3d(np.broadcast_to(cx, fz.shape), np.broadcast_to(cy, fz.shape), fz)
    return (hx >> np.uint32(8)).astype(np.float32) * np.float32(1.0 / 16777216.0)


# ----------------------------------------------------------------------------------------------
# Samplers. Pixel coordinates: px = u*W - 0.5 (pixel centres at integers), and for the top-row-
# first array py = (1 - v)*H - 0.5. Clamp addressing everywhere (as the C# pins it).
# ----------------------------------------------------------------------------------------------
def _bilinear(img: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    H, W = img.shape[:2]
    px = np.asarray(px, dtype=np.float32)
    py = np.asarray(py, dtype=np.float32)
    x0 = np.floor(px)
    y0 = np.floor(py)
    fx = (px - x0)[..., None]
    fy = (py - y0)[..., None]
    x0i = x0.astype(np.int64)
    y0i = y0.astype(np.int64)
    x0c = np.clip(x0i, 0, W - 1)
    x1c = np.clip(x0i + 1, 0, W - 1)
    y0c = np.clip(y0i, 0, H - 1)
    y1c = np.clip(y0i + 1, 0, H - 1)
    a = img[y0c, x0c]
    b = img[y0c, x1c]
    c = img[y1c, x0c]
    d = img[y1c, x1c]
    top = a + (b - a) * fx
    bot = c + (d - c) * fx
    return (top + (bot - top) * fy).astype(np.float32)


def _sample_uv(img: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    H, W = img.shape[:2]
    return _bilinear(img, u * W - 0.5, (1.0 - v) * H - 0.5)


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _uv_grid(H: int, W: int):
    u = ((np.arange(W, dtype=np.float32) + 0.5) / W)[None, :]
    v = ((H - 1 - np.arange(H, dtype=np.float32) + 0.5) / H)[:, None]  # top row -> v near 1
    return np.broadcast_to(u, (H, W)), np.broadcast_to(v, (H, W))


# ----------------------------------------------------------------------------------------------
# C# per-frame generators
# ----------------------------------------------------------------------------------------------
def tear_bands(frame: int, h: int, tears: bool = True):
    """FtfRecipeLook.SetTears -> list of 3 (r0, len, srcRow, active) in shader rows (from bottom)."""
    out = []
    for j in range(3):
        t = (0, 0, 0, 0)
        if tears and h01(frame, 7919 * (j + 1)) < TEAR_PROB[j]:
            ln = 5 + int(h01(frame, 31 + j) * 4.0)
            r0 = int(h01(frame, 57 + j) * (h - ln))
            drop = int(h01(frame, 97 + j) * 5.0)
            t = (r0, ln, max(r0 - drop, 0), 1)
        out.append(t)
    return out


def jitter_value(frame: int, jitter_px: float) -> float:
    return jitter_px * math.sin(6.2831853 * h01(frame, 1))


# ----------------------------------------------------------------------------------------------
# Passes
# ----------------------------------------------------------------------------------------------
def pass_a(src: np.ndarray, frame: int, grain: float, noise_lines: float, jit: float, bands) -> np.ndarray:
    """VHS-A: row snap (2-row bilinear average), tears, alternate-row jitter, grain; returns the
    8-bit point-filtered RT content as float in [0,1] (already quantised)."""
    H, W = src.shape[:2]
    row_b = (H - 1 - np.arange(H)).astype(np.float32)              # shader row of each array row
    row = row_b.copy()
    for (r0, ln, z, act) in bands:                                  # FtfTearRow, sequential
        if act > 0.5:
            m = (row >= r0) & (row < r0 + ln)
            row[m] = z
    v = (row + 1.0) / np.float32(H)                                 # (row+1)/H
    odd = np.fmod(row, 2.0) > 0.5
    u0 = (np.arange(W, dtype=np.float32) + 0.5) / np.float32(W)
    u = np.broadcast_to(u0[None, :], (H, W)).copy()
    u[odd, :] += np.float32(jit / W)
    vv = np.broadcast_to(v[:, None], (H, W))
    c = _sample_uv(src, u, vv)
    c = np.clip(c, 0.0, 1.0)                                       # saturate (HDR -> [0,1])
    if grain != 0.0:
        nl = np.float32(min(noise_lines, H))
        nx = nl * np.float32(W) / np.float32(H)
        cx = np.maximum(np.floor(u * nx), 0.0).astype(np.uint32)
        cy = np.maximum(np.floor(vv * nl), 0.0).astype(np.uint32)
        h = hash01(cx, cy, frame)
        g = np.float32(grain) * h * h * h
        c = c + g[..., None] * FTF_GRAIN_TINT[None, None, :]
    # written to an 8-bit UNORM point-filtered RT: clamp + round to nearest
    return (np.floor(np.clip(c, 0.0, 1.0) * 255.0 + 0.5) / 255.0).astype(np.float32)


def bleed_pass(img: np.ndarray, bleed_px: float, direction: int = +1, symmetric: bool = False,
               axis: int = 1) -> np.ndarray:
    """VHS-B: 22 point-sampled taps, tap k at (k+0.5)*bleed px to the LEFT of the output pixel
    (direction=+1, the recipe). axis=1 runs along rows (recipe); axis=0 along columns (test hook,
    'left' = towards the top row). Output is NOT clamped (float RT)."""
    if axis == 0:
        return np.ascontiguousarray(
            bleed_pass(np.ascontiguousarray(img.transpose(1, 0, 2)), bleed_px, direction,
                       symmetric, 1).transpose(1, 0, 2))
    H, W = img.shape[:2]
    yiq = img.astype(np.float32) @ FTF_RGB2YIQ.T.astype(np.float32)   # per pixel: M @ rgb
    acc = np.zeros_like(yiq)
    dirs = [(direction, 1.0)] if not symmetric else [(+1, 0.5), (-1, 0.5)]
    # Output pixel x (centre x+0.5) reads texel floor(x + 0.5 - d*(k+0.5)*bleed), clamped. For
    # integer x that is x + o_k with a constant integer o_k, so each tap is a shifted slice of an
    # edge-padded copy (identical to the per-pixel gather, much faster).
    offs = [(d, s, k, int(np.floor(0.5 - d * (k + 0.5) * bleed_px)))
            for d, s in dirs for k in range(N_TAPS)]
    pad = max(abs(o) for *_, o in offs) + 1
    padded = np.pad(yiq, ((0, 0), (pad, pad), (0, 0)), mode="edge")
    for d, scale, k, o in offs:
        w = np.array([FTF_LUMA_W[k], FTF_CHROMA_W[k], FTF_CHROMA_W[k]], dtype=np.float32) * scale
        acc += padded[:, pad + o:pad + o + W, :] * w
    return (acc @ FTF_YIQ2RGB.T.astype(np.float32)).astype(np.float32)


def blur_hole_pass(img, stride, radius, spot, alpha, inside):
    H, W = img.shape[:2]
    acc = np.zeros_like(img)
    s = int(round(stride))
    pad = 2 * s
    padded = np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            acc += padded[pad - dy * s:pad - dy * s + H, pad + dx * s:pad + dx * s + W]
    blur = acc / 25.0
    u, v = _uv_grid(H, W)
    ln = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    t = _smoothstep(0.0, 1.0, np.clip((ln - radius) / (spot * 0.15), 0.0, 1.0))[..., None]
    ins = img + (blur - img) * inside
    return (ins + (blur - ins) * (t * alpha)).astype(np.float32)


def corner_ca_pass(img, offset, size, smooth):
    H, W = img.shape[:2]
    u, v = _uv_grid(H, W)
    r = _sample_uv(img, u + offset, v)[..., 0]
    b = _sample_uv(img, u, v + offset)[..., 2]
    s = np.stack([r, img[..., 1], b], axis=-1)
    ln = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    m = (1.0 - _smoothstep(0.0, 1.0, (size - ln) / smooth))[..., None]
    return (img + (s - img) * m).astype(np.float32)


def dream_pass(img, dream, time):
    H, W = img.shape[:2]
    u, v = _uv_grid(H, W)
    pu = (u + math.sin(0.75 * time)) * dream * 0.15
    pv = (v + math.cos(0.75 * time)) * dream * 0.15
    off = _sample_uv(img, pu, pv)[..., 0] * dream * 0.05
    return _sample_uv(img, u + off, v)


def gain_pass(img, brightness, gamma):
    c = np.clip(img * brightness, 0.0, 1.0)
    if gamma != 1.0:
        c = np.power(c, 1.0 / max(gamma, 0.001))
    return np.floor(c * 255.0 + 0.5).astype(np.uint8)            # 8-bit back buffer


def render(img: np.ndarray, state: str = "WalkingLit", frame: int = 0, **overrides) -> np.ndarray:
    """Run the whole recipe chain on a float RGB image (H, W, 3); returns uint8 (H, W, 3).

    overrides: any key of DEFAULTS (e.g. grain=0, noise_lines=480, bleed_px=2.5, brightness=2.0,
    tears=False, jitter_px=0, bleed_direction=-1, bleed_symmetric=True, bleed_vertical=True).
    """
    p = apply_preset(state)
    for k, val in overrides.items():
        if k not in p:
            raise KeyError(f"unknown override {k!r}")
        p[k] = val
    src = np.asarray(img, dtype=np.float32)
    if src.ndim != 3 or src.shape[2] < 3:
        raise ValueError("expected (H, W, 3) float image")
    src = src[..., :3]
    H, W = src.shape[:2]
    bands = p["tear_bands"] if p["tear_bands"] is not None else tear_bands(frame, H, p["tears"])
    jit = p["jitter_value"] if p["jitter_value"] is not None else jitter_value(frame, p["jitter_px"])
    bleed = p["bleed_px"] * H / 1080.0 if p["scale_bleed_with_resolution"] else p["bleed_px"]

    a = pass_a(src, frame, p["grain"], p["noise_lines"], jit, bands)
    cur = bleed_pass(a, bleed, p["bleed_direction"], p["bleed_symmetric"], axis=1)
    if p["bleed_vertical"]:
        cur = bleed_pass(cur, bleed, p["bleed_direction"], p["bleed_symmetric"], axis=0)
    if p["blur_hole"]:
        cur = blur_hole_pass(cur, p["blur_stride"], p["blur_radius"], p["blur_spot"],
                             p["blur_alpha"], p["blur_inside"])
    if p["corner_ca"]:
        cur = corner_ca_pass(cur, p["ca_offset"], p["ca_size"], p["ca_smooth"])
    if p["dream_warp"]:
        cur = dream_pass(cur, p["dream"], p["time"])
    return gain_pass(cur, p["brightness"], p["gamma"])


# ----------------------------------------------------------------------------------------------
# I/O + CLI
# ----------------------------------------------------------------------------------------------
def load_png_float(path: str) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def save_png(path: str, img_u8: np.ndarray) -> None:
    from PIL import Image
    Image.fromarray(np.asarray(img_u8, dtype=np.uint8), "RGB").save(path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render an image through the FtF look recipe (numpy reference).")
    ap.add_argument("input", help="input PNG (8-bit, read as gamma-encoded values /255)")
    ap.add_argument("output", help="output PNG")
    ap.add_argument("--state", default="WalkingLit", choices=STATES)
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="override a parameter, e.g. --set grain=0 --set bleed_px=2.5 (repeatable)")
    a = ap.parse_args(argv)
    ov = {}
    for kv in a.set:
        k, _, val = kv.partition("=")
        k = k.strip()
        if k not in DEFAULTS:
            ap.error(f"unknown parameter {k}")
        d = DEFAULTS[k]
        if isinstance(d, bool):
            ov[k] = val.strip().lower() in ("1", "true", "yes", "on")
        elif isinstance(d, int):
            ov[k] = int(val)
        else:
            ov[k] = float(val)
    out = render(load_png_float(a.input), a.state, a.frame, **ov)
    save_png(a.output, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
