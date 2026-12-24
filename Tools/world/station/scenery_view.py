#!/usr/bin/env python3
"""scenery_view.py - what a passenger sees of the scenery strips, without Unity (graphics round 3, critic 2): the layers of scenery.json at their real distances,
moved by the metres ridden times their parallax (SceneryStrip.cs), the sky of the platforms behind them, the pane, and the look filter (Tools/ftf_reference.py).

    python3 Tools/world/station/scenery_view.py --out DIR [--tod evening|night] [--side l|r] [--ride 0,150,300] [--dir DIR of the pictures] [--cutout] [--z near,mid,far]
    python3 Tools/world/station/scenery_view.py --check                  joints, repeats and light of the pictures (exit 1 on a fault)

--frame <capture.png>: a picture of the car (RailCapture, seat_eye) whose panes are filled with the view."""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "Tools"), os.path.join(ROOT, "Tools", "world", "sky")]
SCENERY = os.path.join(ROOT, "Assets", "Iwatsuki", "Station", "Scenery")
Z = {"near_l": 9.0, "near_r": 6.5, "mid_l": 28.0, "mid_r": 26.0, "far_l": 42.0, "far_r": 40.0}       # CarriageBuilder.Cruise.cs
CRUISE = open(os.path.join(ROOT, "Assets", "Game", "Editor", "Rail", "CarriageBuilder.Cruise.cs"), encoding="utf-8").read()
EMISSION = {t: float(re.search(r"SceneryEmission%s = (?:Color\.white|new Color\(([\d.]+)f)" % t.capitalize(), CRUISE).group(1) or 1) for t in ("evening", "night")}      # what the train shows them with
PANE = {"evening": (0.81, 0.020), "night": (0.47, 0.030)}        # what the glass lets through and what it adds (CruiseGlass*, Mirror*, StandardShader's 4 %)
SKY_EXPOSURE = {"evening": 0.65, "night": 0.55}            # IwWorldConfig.SkyDuskExposure, SkyNightExposure
LINE_BEARING = 47.0


class Strips:
    def __init__(self, folder, tod):
        self.cfg = json.load(open(os.path.join(folder, "scenery.json"))); self.tod = tod; self.img = {}
        for l in self.cfg["layers"]:
            files = [t[tod] for t in l["tiles"]] if l.get("tiles") else [l[tod]]
            pics = [np.asarray(Image.open(os.path.join(folder, f)).convert("RGBA"), dtype=np.float32) / 255 for f in files if os.path.exists(os.path.join(folder, f))]
            if len(pics) == len(files): self.img[l["id"]] = (l, np.concatenate(pics, 1))
        g = self.cfg["ground"]; self.ground = (g, np.asarray(Image.open(os.path.join(folder, g[tod])).convert("RGB"), dtype=np.float32) / 255)
        import make_skies as S
        keep = "/tmp/scenery_view_%s.npy" % tod                 # painting it takes a minute
        if not os.path.exists(keep) or os.path.getmtime(keep) < os.path.getmtime(S.__file__): np.save(keep, (S.dusk() if tod == "evening" else S.night()).astype(np.float32))
        self.sky = np.load(keep)


def bilinear(a, x, y):
    h, w = a.shape[:2]; x = x - 0.5; y = np.clip(y - 0.5, 0, h - 1.001); i = np.floor(x).astype(int); j = np.floor(y).astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]; i0, i1 = i % w, (i + 1) % w
    return (a[j, i0] * (1 - fx) + a[j, i1] * fx) * (1 - fy) + (a[j + 1, i0] * (1 - fx) + a[j + 1, i1] * fx) * fy


def scene(s, ride, pos=(0.0, 2.30, 1.02), yaw=180.0, pitch=-2.0, fov=60.0, w=960, h=540, cutout=False, z=None, parallax=None, ss=2):
    """The view without the car and the filter: float RGB, gamma values as the camera has them. ride = metres travelled towards +x."""
    z = dict(Z, **(z or {})); W, H = w * ss, h * ss; p, y = math.radians(-pitch), math.radians(yaw)
    F = np.array([math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)]); R = np.array([math.cos(y), 0, -math.sin(y)]); U = np.cross(F, R); t = math.tan(math.radians(fov / 2))
    d = F + (((np.arange(W) + .5) / W * 2 - 1) * t * w / h)[None, :, None] * R + ((1 - (np.arange(H) + .5) / H * 2) * t)[:, None, None] * U
    n = d / np.linalg.norm(d, axis=2, keepdims=True)
    az = np.arctan2(n[..., 0], n[..., 2]) / (2 * np.pi) + (LINE_BEARING - 90) / 360 + .5; el = .5 - np.arcsin(n[..., 1]) / np.pi
    k = s.sky; c = k[np.clip((el * k.shape[0]).astype(int), 0, k.shape[0] - 1), (az * k.shape[1]).astype(int) % k.shape[1]].astype(np.float32) * SKY_EXPOSURE[s.tod]
    side = -1 if d[H // 2, W // 2, 2] < 0 else 1; lr = "l" if side > 0 else "r"; ok = d[..., 2] * side > 1e-3; em = EMISSION[s.tod]; dz = np.where(ok, d[..., 2], side * 1e-3)
    def strip(name, dist, par):
        nonlocal c
        if name not in s.img: return
        l, a = s.img[name]; q = (side * dist - pos[2]) / dz; x = pos[0] + d[..., 0] * q; hh = pos[1] + d[..., 1] * q; ppm = a.shape[0] / l["heightM"]
        px = bilinear(a, side * (x + ride * par) * ppm, (l["y0"] + l["heightM"] - hh) * ppm); on = ok & (hh > l["y0"]) & (hh < l["y0"] + l["heightM"]) & (hh > s.cfg["groundY"])
        al = px[..., 3] * on
        if cutout: al = (al > 0.5).astype(np.float32)
        c = c * (1 - al[..., None]) + px[..., :3] * em * al[..., None]
    def ground(z_far):
        nonlocal c
        g, a = s.ground; q = (s.cfg["groundY"] - pos[1]) / np.where(d[..., 1] < -1e-4, d[..., 1], -1e-4); gz = (pos[2] + d[..., 2] * q) * side; x = pos[0] + d[..., 0] * q
        for b in g["bands"]:
            if not b["name"].endswith("_" + lr): continue
            on = (d[..., 1] < -1e-4) & (gz >= (0 if b["name"].startswith("near") else b["z0"])) & (gz < min(b["z1"], z_far)) & (np.abs(x) < 280)
            v = b["row0"] + .5 + np.clip((gz - b["z0"]) / (b["z1"] - b["z0"]), 0, 1) * (b["rows"] - 1); far = np.clip(q / 45, 0, 1)[..., None]
            px = bilinear(a, (x + ride) * a.shape[1] / g["metresPerTile"], v); px = px * (1 - far) + a[b["row0"]:b["row0"] + b["rows"]].mean((0, 1)) * far; c = np.where(on[..., None], px * em, c)
    par = parallax or next((l.get("parallax", 0.5) for l in s.cfg["layers"] if l["id"] == "far"), 0.5)
    strip("far", z["far_" + lr], par); ground(z["mid_" + lr] + 60); strip("mid", z["mid_" + lr], 1.0); ground(z["mid_" + lr]); strip("near_" + lr, z["near_" + lr], 1.0); ground(z["near_" + lr])
    return c.reshape(h, ss, w, ss, 3).mean((1, 3))


def finish(c, tod, frame=None):
    """Pane, filter, and the car around it."""
    import ftf_reference as F
    k, add = PANE[tod]; out = F.render((c * k + add).astype(np.float32), "WalkingLit" if tod == "evening" else "WalkingDark", 1000)
    if frame is None: return out
    f = np.asarray(Image.open(frame).convert("RGB")).copy(); H, W = f.shape[:2]; m = np.zeros((H, W), bool)
    for x0, x1 in ((187, 474), (495, 782)): m[168 * H // 540:340 * H // 540, x0 * W // 960:x1 * W // 960] = True
    m[:, 537 * W // 960:549 * W // 960] = False; m &= ~((f.sum(2) > 200) & (np.arange(H)[:, None] < 184 * H // 540))
    f[m] = out[m]; return f


def check(folder):
    bad = 0
    def say(name, ok, text):
        nonlocal bad
        bad += not ok; print("%s %s: %s" % ("PASS" if ok else "FAIL", name, text))
    for tod in ("evening", "night"):
        s = Strips(folder, tod); say(tod + ": every layer is there", len(s.img) == 4, ", ".join("%s %d px" % (k, v[1].shape[1]) for k, v in s.img.items()))
        for name, (l, a) in s.img.items():
            v = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]]); dx = np.abs(np.roll(v, -1, 1) - v).mean((0, 2)); w = l["widthPx"] if v.shape[1] >= l["widthPx"] else v.shape[1]
            cuts = [dx[k * w - 1] for k in range(1, v.shape[1] // w + 1)]; q = np.quantile(dx, 0.995)
            say("%s %s: no joint stands out" % (tod, name), max(cuts) <= q, "largest step at a cut %.4f, 99.5 %% of all steps below %.4f" % (max(cuts), q))
            edge = max(a[0, :, 3].max(), 0); say("%s %s: nothing is cut off at the top" % (tod, name), edge < 0.05, "alpha of the top row at most %.2f" % edge)
            lum = (a[..., :3] @ np.float32([.299, .587, .114])) * EMISSION[tod] * 255; on = a[..., 3] > 0.5; say("%s %s: dark, with small lights" % (tod, name), lum[on].mean() < (45 if tod == "evening" else 24) and lum.max() > 90, "mean %.1f, highest %.0f, %.2f %% above 90" % (lum[on].mean(), lum.max(), 100 * (lum[on] > 90).mean()))
    return bad


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=SCENERY); ap.add_argument("--out"); ap.add_argument("--tod", default="evening"); ap.add_argument("--side", default="r"); ap.add_argument("--ride", default="0,80,160,240")
    ap.add_argument("--cutout", action="store_true"); ap.add_argument("--frame"); ap.add_argument("--check", action="store_true"); ap.add_argument("--raw", action="store_true"); ap.add_argument("--parallax", type=float); ap.add_argument("--mid", type=float, help="distance of the middle layer")
    ap.add_argument("--cam", help="x,y,z,yaw,pitch (default: the seat opposite)"); ap.add_argument("--cols", type=int, default=2); a = ap.parse_args()
    if a.check: return 1 if check(a.dir) else 0
    s = Strips(a.dir, a.tod); pics = []
    cam = [float(v) for v in a.cam.split(",")] if a.cam else [0, 2.30, 1.02, 180, -2]
    if a.side == "l": cam[2] *= -1; cam[3] = 180 - cam[3]
    for r in a.ride.split(","):
        c = scene(s, float(r), cam[:3], cam[3], cam[4], cutout=a.cutout, z={"mid_l": a.mid, "mid_r": a.mid} if a.mid else None, parallax=a.parallax)
        pics.append(np.clip(c * 255 * (1.3 if a.tod == "evening" else 2.0), 0, 255).astype(np.uint8) if a.raw else finish(c, a.tod, a.frame))
    n = a.cols; rows = [np.hstack(pics[i:i + n] + [np.zeros_like(pics[0])] * (n - len(pics[i:i + n]))) for i in range(0, len(pics), n)]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True); Image.fromarray(np.vstack(rows)).save(a.out, quality=88); print("wrote", a.out)


if __name__ == "__main__":
    sys.exit(main())
