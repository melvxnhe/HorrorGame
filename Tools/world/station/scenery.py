#!/usr/bin/env python3
"""scenery.py - window scenery of the train ride (Design/Train/CONTRACT.md, "Helper 2"; graphics round 3, critic 2).

    /home/user/bpyvenv/bin/python Tools/world/station/scenery.py [--only near_r,mid] [--tod evening] [--jobs 0:4] [--scale 0.25 --samples 4 --out DIR]
    /home/user/bpyvenv/bin/python Tools/world/station/scenery.py --json            # only scenery.json and the ground
    python3 Tools/world/station/scenery_view.py ...                                # what the passenger sees (frames, strips, checks)

Writes the pictures and scenery.json (the geometry CarriageBuilder needs: metres per tile, height in metres, bottom y, markers). The pictures are renders of the
town's own models (scenery_world.py; no photograph, no other source), lit by the town's own sky, in the evening and at night from the same scenes.

Layers (all loop without a joint: every tile is a window into one long scene; what crosses a cut is drawn in both):
    far         1 x 4096 x 256   the plain 90 to 700 m away: rice, hamlets, blocks of flats, pylons      204.8 m of strip = 1229 m of land (parallax 1/6)
    mid         4 x 4096 x 384   houses, flats, a works, fields, 27 to 80 m away                          153.6 m per tile, loop 614.4 m
    near_l/_r   8 x 4096 x 384   the back yards beside the fence, the block signal / the level crossing   96 m per tile, loop 768 m
    ground      1024 x 512       four bands seen from above: ballast, the other track, weeds, grass       32 m per tile
All but the ground have alpha; there is no sky in them: the skybox of the platforms shows through (scenery.json: far has alpha = true).
The colours are "as lit"; the pictures of the evening are divided by 0.85 here. The train shows both at x 1 (CarriageBuilder.SceneryEmission*), so its dusk is 1.18 times
as bright as the render (FR-694).
Whole set: 44 renders of 1.6 million pixels, about 1.5 to 2 minutes each. Same Blender, same machine type: same pictures (fixed seeds)."""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Station", "Scenery")
sys.path.insert(0, HERE)

GROUND_Y = -0.20            # world y of the ground beside the line (rail top = 0, RailLayout.RailTopY)
EVENING, NIGHT = "evening", "night"
EMISSION = {EVENING: 0.85, NIGHT: 1.0}          # what the pictures are divided by; what they are shown with: CarriageBuilder.SceneryEmission*

# tile, height, y0 = metres of strip; dist = distance of the strip from the car's middle the perspective is made for (CarriageBuilder NearZ*, MidZ*, FarZ*);
# sx = metres of land per metre of strip; look = scene bearing of the picture's depth (0 = +z of the car): where the red of the west stands behind or before it
LAYERS = {
    "far":    dict(w=4096, h=256, tile=204.8, height=12.8, y0=-1.0, dist=41.0, sx=6.0, look=0),
    "mid":    dict(w=4096, h=384, tile=153.6, height=14.4, y0=-1.0, dist=27.0, tiles=4, look=220),
    "near_l": dict(w=4096, h=384, tile=96.0, height=9.0, y0=-0.5, dist=9.0, tiles=8, look=0),
    "near_r": dict(w=4096, h=384, tile=96.0, height=9.0, y0=-0.5, dist=6.5, tiles=8, look=180),
}
CROSSING_X, SIGNAL_X = 336.0, 576.0             # near_r: the level crossing; near_l: the block signal (scenery_world.line_near)
MARGIN = 32                                     # px rendered beyond a cut and thrown away: the denoiser and the edge colours meet across it
GROUND = dict(w=1024, h=512, tile=32.0)
# ground bands: (first row, rows, z from, z to) for the rows of the ground texture (row 0 = top = v 1)
GROUND_BANDS = {"near_l": (0, 128, 1.6, 12.0), "far_l": (128, 128, 12.0, 44.0), "near_r": (256, 128, 1.6, 12.0), "far_r": (384, 128, 12.0, 44.0)}
OTHER_TRACK_Z = 3.8                             # the other track of the double line, on the +z (L) side


# ----------------------------------------------------------------------------------------------------- pictures

def srgb(v):
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def dilate(rgb, a):
    """Where nothing stands, the colour of the nearest edge (no dark rim under bilinear filtering and in the smaller mips)."""
    from scipy import ndimage
    solid = a > 0.02
    if solid.all() or not solid.any():
        return rgb
    i = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    return rgb[i[0], i[1]]


def grade(a, tod, gain=1.0):
    """Linear premultiplied render -> 8-bit straight alpha, as the strip's emission wants it."""
    al = np.clip(a[..., 3], 0, 1)
    rgb = srgb(np.clip(a[..., :3] / np.maximum(al, 1e-3)[..., None], 0, None) * gain) / EMISSION[tod]
    rgb = dilate(np.clip(rgb, 0, 1), al)
    return Image.fromarray((np.dstack([rgb, al]) * 255 + 0.5).astype(np.uint8), "RGBA")


# A lamp on a pole before a white wall: seen from 300 m the whole wall is one pale sheet, a paper bag in the row of dark houses (C7F-4). The walls keep their light round the
# lamp and lose it with the distance: file -> (x0, x1, y0, y1 of the wall, x, y of the lamp in pixels, reach in pixels, share that is left far away)
PALE = {"scenery_far_night.png": ((177.5, 207.5, 160, 204.5, 204, 171, 8.0, 0.26), (216.5, 244, 168, 204.5, 206, 171, 16.0, 0.34), (372.5, 399.5, 158, 201, 377, 170, 8.0, 0.32),
                                   (141.5, 170, 166, 203, 151, 171, 8.0, 0.36), (548, 593, 160, 205, 570.5, 171, 9.0, 0.34), (1384.5, 1415, 155, 207, 1383, 170, 8.0, 0.36))}      # the second three: C8T-3


def tame(im, name):
    """The walls of PALE (whole pictures only; once per render, a second time would darken them again)."""
    if name not in PALE or im.size[0] != 4096: return im
    a = np.asarray(im).astype(np.float32); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32); lum = a[..., :3] @ np.float32([.299, .587, .114])
    for x0, x1, y0, y1, lx, ly, reach, left in PALE[name]:
        inside = np.clip(np.minimum.reduce([x - x0 + 1, x1 - x, y - y0 + 1, y1 - y]), 0, 1); d = np.hypot(x - lx, (y - ly) * 0.8)
        k = np.maximum(left + (1 - left) * np.exp(-(d / reach) ** 2), np.clip((lum - 185) / 40, 0, 1) * (d < reach * 0.9))      # the lamp itself stays
        k = np.maximum(k, np.minimum(14 / np.maximum(lum, 1), 1))                               # nothing gets darker than the ground and the neighbours, so no frame round the wall
        a[..., :3] *= (1 - inside * (1 - k))[..., None]
    return Image.fromarray((a + 0.5).astype(np.uint8), "RGBA")


# How much of the true light the strips show: (evening, night). The evening's sky light is right as it is; at night a camera sees less than the painted sky gives
EXPOSURE = {"far": (0.85, 1.6), "mid": (1.6, 2.2), "near_l": (1.6, 2.2), "near_r": (1.6, 2.2)}         # evening, night


def tile_name(layer, k, tod, phase=0):
    return "scenery_%s_%d%s_%s.png" % (layer, k, "b" if phase else "", tod)


def marker_tile(layer):
    return int({"near_r": CROSSING_X, "near_l": SIGNAL_X}[layer] // LAYERS[layer]["tile"])


def jobs():
    """(layer, tile, phase, time of day, file name) of every render."""
    for tod in (EVENING, NIGHT):
        for lay in ("mid", "near_r", "near_l"):
            for k in range(LAYERS[lay]["tiles"]):
                yield lay, k, 0, tod, tile_name(lay, k, tod)
                if lay == "near_r" and k == marker_tile(lay):
                    yield lay, k, 1, tod, tile_name(lay, k, tod, 1)
        yield "far", 0, 0, tod, "scenery_far_%s.png" % tod


def render(job, samples, scale, tmp, share=1.0, n=1):
    """n pictures side by side, from the one of `job` on: one scene, one render. Returns a list."""
    import bpy
    import scenery_world as W
    lay, k, phase, tod, _ = job
    sp = LAYERS[lay]; w, h = int(sp["w"] * scale), int(sp["h"] * scale); m = 0 if lay == "far" else int(MARGIN * scale)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    W.setup(samples, int((n * w + 2 * m) * share), int(h * share))
    models = W.Models(tod == NIGHT)
    loop, sx = sp["tile"] * sp.get("tiles", 1) * sp.get("sx", 1.0), sp.get("sx", 1.0)
    st = W.Stage(models, loop, k * sp["tile"] * sx, (k + n) * sp["tile"] * sx, 12 if sx == 1 else 60, tod)
    W.line_mid(st) if lay == "mid" else W.line_far(st) if lay == "far" else W.line_near(st, lay[-1], phase)
    st.S.build()
    W.set_world(tod, sp["look"]); W.set_camera(sp, k, m * sp["tile"] / w, n)
    a = W.shoot(os.path.join(tmp, "scn_%d.exr" % os.getpid()))
    if models.mats.missing: print("  WARN materials not in the registry:", sorted(models.mats.missing))
    if share != 1.0: a = np.clip(np.dstack([np.asarray(Image.fromarray(a[..., c]).resize((n * w + 2 * m, h), Image.BICUBIC)) for c in range(4)]), 0, None)      # with its margins, so the joints stay right
    return [a[:, m + i * w:m + (i + 1) * w] for i in range(n)]


# ----------------------------------------------------------------------------------------------------- ground

def build_ground(tod, seed=6406):
    """Ground beside the line from above. Nothing here has a place along the track (stripes that run with it, and fine grain), so the short tile cannot be seen to repeat."""
    W, H = GROUND["w"], GROUND["h"]
    r = np.random.RandomState(seed); xs = np.arange(W) * GROUND["tile"] / W
    f = np.abs(np.fft.fftfreq(W) * W)[None, :]
    def noise(n, lo, hi, fy):
        """Tiling along x: a band of lo..hi periods per tile, fy = correlation across (rows)."""
        q = np.fft.ifft(np.fft.fft(r.randn(n, W), axis=1) * ((f >= lo) & (f < hi)), axis=1).real
        if fy > 1: q = np.apply_along_axis(lambda c: np.convolve(np.pad(c, fy, mode="reflect"), np.ones(fy) / fy, "same")[fy:-fy], 0, q)
        return q / q.std()
    # colours in daylight; the light is that of a flat piece of ground in the renders (FLAT, measured in the mid layer)
    ballast, weeds, dirt, concrete, sleeper, rust = (np.array(c, float) for c in ((0.36, 0.33, 0.30), (0.20, 0.24, 0.12), (0.33, 0.29, 0.23), (0.50, 0.49, 0.46), (0.40, 0.38, 0.35), (0.30, 0.20, 0.13)))
    img = np.zeros((H, W, 3))
    for name, (r0, n, z0, z1) in GROUND_BANDS.items():
        z = z0 + (np.arange(n) + 0.5) / n * (z1 - z0); left = name.endswith("_l"); near = name.startswith("near")
        fine, mid = noise(n, 60, 512, 1), noise(n, 10, 60, 3 if near else 2)
        edge = z[:, None] + 0.12 * mid                                              # every border wanders
        k = lambda a, b: np.clip((edge - a) / (b - a), 0, 1)[..., None]
        c = np.tile(ballast * 0.92 + rust * 0.08, (n, W, 1))
        end = 5.6 if left else 2.9
        c = c + (weeds - c) * k(end - 0.25, end + 0.35); c = c + (dirt * 0.8 - c) * k(9.5, 12.0) * 0.55
        c *= (1 + 0.20 * fine * (1 if near else 0.6) + 0.12 * mid)[..., None]
        if near:
            t0 = 5.25 if left else 2.75                                             # cable trough with its lids
            m = (np.abs(z - t0 - 0.2) < 0.21)[:, None] & np.ones((1, W), bool); lid = np.mod(xs, 1.0)[None, :] < 0.03
            c = np.where(m[..., None], (concrete * (1 + 0.05 * fine)[..., None]) * np.where(lid, 0.45, 0.9)[..., None], c)
            if left:                                                                # sleepers of the other track, 53 per tile
                s = (np.abs(z - OTHER_TRACK_Z) < 1.05)[:, None] & (np.mod(xs, 32.0 / 53) < 0.24)[None, :]
                c = np.where(s[..., None], sleeper * (1 + 0.08 * fine)[..., None], c)
        img[r0:r0 + n] = np.clip(c, 0, 1)
    lin = np.where(img <= 0.04045, img / 12.92, ((img + 0.055) / 1.055) ** 2.4) * np.array(FLAT[tod])
    return Image.fromarray((np.clip(srgb(lin) / EMISSION[tod], 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


FLAT = {EVENING: (0.042, 0.028, 0.025), NIGHT: (0.0026, 0.0028, 0.0035)}         # linear light on level ground under the open sky (irradiance / pi)


# ----------------------------------------------------------------------------------------------------- scenery.json

def write_json(out):
    meta = {"note": "written by Tools/world/station/scenery.py; read by CarriageBuilder (Assets/Game/Editor/Rail)", "groundY": GROUND_Y, "layers": []}
    marks = {"near_l": ("signal", SIGNAL_X), "near_r": ("crossing", CROSSING_X)}
    for k, s in LAYERS.items():
        d = {"id": k, "widthPx": s["w"], "heightPx": s["h"], "metresPerTile": s["tile"], "heightM": s["height"], "y0": s["y0"], "alpha": True,
             "groundRow": round((s["y0"] + s["height"] - GROUND_Y) * s["w"] / s["tile"], 2), "madeForZ": s["dist"], "parallax": round(1 / s.get("sx", 1.0), 5), "markers": []}
        if "tiles" in s:
            d["tiles"] = [{"evening": tile_name(k, i, EVENING), "night": tile_name(k, i, NIGHT)} for i in range(s["tiles"])]
        else:
            d["evening"], d["night"] = "scenery_%s_evening.png" % k, "scenery_%s_night.png" % k
        if k in marks:
            name, x = marks[k]
            d["markers"].append({"name": name, "tile": int(x // s["tile"]), "u": round(x % s["tile"] / s["tile"], 6)})
        if k == "near_r":                                   # the second picture of the flashing lamps
            t = d["tiles"][marker_tile(k)]
            t["eveningB"], t["nightB"] = tile_name(k, marker_tile(k), EVENING, 1), tile_name(k, marker_tile(k), NIGHT, 1)
        meta["layers"].append(d)
    meta["ground"] = {"id": "ground", "evening": "scenery_ground_evening.png", "night": "scenery_ground_night.png",
                      "widthPx": GROUND["w"], "heightPx": GROUND["h"], "metresPerTile": GROUND["tile"],
                      "bands": [{"name": n, "row0": b[0], "rows": b[1], "z0": b[2], "z1": b[3]} for n, b in sorted(GROUND_BANDS.items())], "otherTrackZ": OTHER_TRACK_Z}
    with open(os.path.join(out, "scenery.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, sort_keys=True); f.write("\n")
    for tod in (EVENING, NIGHT):
        build_ground(tod).save(os.path.join(out, "scenery_ground_%s.png" % tod), optimize=True)
    print("wrote scenery.json and the ground")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--only", help="layers (far, mid, near_l, near_r) or file names, comma-separated")
    ap.add_argument("--tod", choices=(EVENING, NIGHT))
    ap.add_argument("--samples", type=int, default=6, help="per pixel; denoised, so 5 or 6 are enough"); ap.add_argument("--scale", type=float, default=1.0, help="0.25 = a quick look")
    ap.add_argument("--render", type=float, default=1.0, help="0.7 = render at 70 %% of the size and enlarge: half the time")
    ap.add_argument("--group", type=int, default=4, help="pictures of a loop rendered in one go: reading the models takes longer than the light")
    ap.add_argument("--json", action="store_true"); ap.add_argument("--keep", action="store_true", help="also keep the linear renders (.npy, 16 bit) beside the pictures")
    ap.add_argument("--missing", action="store_true", help="only pictures that are not there yet")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    write_json(a.out)
    if a.json: return
    only = a.only.split(",") if a.only else None
    todo = [j for j in jobs() if not ((only and j[0] not in only and j[4] not in only) or (a.tod and j[3] != a.tod) or (a.missing and os.path.exists(os.path.join(a.out, j[4]))))]
    todo.sort(key=lambda j: (j[3] == NIGHT, j[2]))              # the second picture of the crossing after the long rows
    while todo:
        run = [todo.pop(0)]
        while todo and len(run) < a.group and todo[0][0] == run[0][0] and todo[0][1] == run[-1][1] + 1 and todo[0][2:4] == run[0][2:4]: run.append(todo.pop(0))
        for (lay, k, phase, tod, fn), px in zip(run, render(run[0], a.samples, a.scale, "/tmp", a.render, len(run))):
            path = os.path.join(a.out, fn)
            if a.keep: np.save(path[:-4] + ".npy", px.astype(np.float16))
            im = tame(grade(px, tod, EXPOSURE[lay][tod == NIGHT]), fn); im.save(path, optimize=True)
            print("wrote", fn, im.size, flush=True)


if __name__ == "__main__":
    main()
