#!/usr/bin/env python3
"""town_wear.py - the painted wear of the whole town for the shader IW/Town (Assets/Iwatsuki/Shaders/IwTown.shader), graphics loop
round 1, changes ST-7 / GR-10. Everything is drawn from the layout and the lane graph, so it follows the streets when they change.

  Town_WearMap    4096 x 2048, 0.125 m per texel, world x -90..422, z -95..161 (RECT below = _TownRect of the shader):
                    R tone       factor = 2 R: wheel tracks, oil strip, resurfaced sections, braking zones, dirty edges, plot-to-plot steps
                    G drift      soil and dust: fans from soft ground onto asphalt, gutter silt, bare soil
                    B moss       damp feet of buildings and walls, shaded corners
                    A gloss      polished wheel paths, oil
  Town_PlotMap    1024 x 512, 0.5 m per texel, same rectangle: one constant value per building / boundary wall (nearest one wins):
                    R tone (factor 2 R), G splash dirt, B moss, A rain streaks
  Town_Noise      512 x 512, tileable: R clouds, G blotches, B vertical run-off streaks (u along the wall, v up), A cracks (depth)

The mean of the tone is 1.00 on every kind of surface (measured at the end), so the walk brightness does not move.
Deterministic. Run: nice /home/user/bpyvenv/bin/python Tools/world/textures/town_wear.py [--preview dir]     (about a minute; numpy, scipy, PIL)"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/Iwatsuki/Art/Textures/Town")
X0, Z0, RES, NX, NZ = -90.0, -95.0, 0.125, 4096, 2048
RECT = (X0, Z0, NX * RES, NZ * RES)
L = json.load(open(os.path.join(ROOT, "Assets/Iwatsuki/Layout/iwatsuki_layout.json")))
LANES = json.load(open(os.path.join(ROOT, "Assets/Iwatsuki/Layout/iwatsuki_lanes.json")))
LANE_C = {"r122": (1.75, -2.25), "pref2": (1.75, -1.75), "rail_road": (1.9, -1.9)}       # lane centres of the lane graph (left positive)
PRIO = {"pref2": 6, "r122": 5, "r122_w": 4, "rail_road": 3, "p1_south": 3}
XX = (X0 + (np.arange(NX, dtype=np.float32) + 0.5) * RES)[None, :]
ZZ = (Z0 + (np.arange(NZ, dtype=np.float32) + 0.5) * RES)[:, None]


def rnd(tag):
    return random.Random("town_wear:" + str(tag))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def noise(scale, seed, shape=(NZ, NX), res=RES):
    """Smooth random field with features of about `scale` metres; mean 0, standard deviation 1."""
    g = np.random.default_rng(seed)
    step = max(1.0, scale / res)
    h, w = int(shape[0] / step) + 5, int(shape[1] / step) + 5
    a = g.standard_normal((h, w)).astype(np.float32)
    z = ndi.zoom(a, step, order=3, mode="reflect")
    o = int(step)
    z = z[o:o + shape[0], o:o + shape[1]]
    return (z - z.mean()) / z.std()


def fbm(scale, seed, octaves=3, gain=0.55):
    out = 0
    for k in range(octaves):
        out = out + noise(scale / 2 ** k, seed + 17 * k) * gain ** k
    return out / out.std()


def u01(n):
    """standard-normal-like field -> 0..1, roughly uniform"""
    return 0.5 * (1.0 + np.tanh(n * 0.9))


def px(p):
    return ((p[0] - X0) / RES - 0.5, (p[1] - Z0) / RES - 0.5)


def poly_mask(polys, out=None):
    im = Image.new("L", (NX, NZ), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        if len(p) >= 3:
            d.polygon([px(q) for q in p], fill=1)
    return np.asarray(im, dtype=bool)


def window(pts, pad):
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    i0, i1 = int((min(xs) - pad - X0) / RES), int((max(xs) + pad - X0) / RES) + 1
    j0, j1 = int((min(zs) - pad - Z0) / RES), int((max(zs) + pad - Z0) / RES) + 1
    i0, i1, j0, j1 = max(i0, 0), min(i1, NX), max(j0, 0), min(j1, NZ)
    return (slice(j0, j1), slice(i0, i1)) if i1 > i0 and j1 > j0 else None


class Path:
    """Fields s (length along) and o (signed offset, left positive) of a polyline, in its own window."""

    def __init__(self, pts, reach):
        self.pts = [tuple(p[:2]) for p in pts]
        self.reach = reach
        self.w = window(self.pts, reach + 1)
        self.len = sum(math.dist(a, b) for a, b in zip(self.pts, self.pts[1:]))
        if self.w is None:
            return
        shp = (self.w[0].stop - self.w[0].start, self.w[1].stop - self.w[1].start)
        self.d = np.full(shp, 1e6, np.float32)
        self.s = np.zeros(shp, np.float32)
        self.o = np.zeros(shp, np.float32)
        self.cap = np.zeros(shp, bool)            # beyond an end of the line (the round cap)
        s0 = 0.0
        first, last = self.pts[0], self.pts[-1]
        for a, b in zip(self.pts, self.pts[1:]):
            ln = math.dist(a, b)
            if ln < 1e-6:
                continue
            ww = window([a, b], reach + 1)
            if ww is not None:
                sl = (slice(ww[0].start - self.w[0].start, ww[0].stop - self.w[0].start), slice(ww[1].start - self.w[1].start, ww[1].stop - self.w[1].start))
                x, z = XX[:, ww[1]], ZZ[ww[0], :]
                tx, tz = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
                raw = (x - a[0]) * tx + (z - a[1]) * tz
                t = np.clip(raw, 0, ln)
                dx, dz = x - (a[0] + tx * t), z - (a[1] + tz * t)
                d = np.hypot(dx, dz)
                near = d < self.d[sl]
                self.d[sl] = np.where(near, d, self.d[sl])
                self.s[sl] = np.where(near, s0 + t, self.s[sl])
                self.cap[sl] = np.where(near, ((a == first) & (raw < 0)) | ((b == last) & (raw > ln)), self.cap[sl])
                self.o[sl] = np.where(near, np.where(-tz * dx + tx * dz >= 0, d, -d), self.o[sl])
            s0 += ln


def line_noise(length, scale, tag, amp=1.0):
    """1D noise along a path, as a lookup s -> value"""
    n = int(length / 0.25) + 8
    a = np.random.default_rng(abs(hash_(tag))).standard_normal(int(length / scale) + 6)
    v = np.interp(np.arange(n) * 0.25 / scale, np.arange(len(a)), a)
    v = ndi.gaussian_filter1d(v, scale / 0.25 / 3.0, mode="nearest")
    v = v / (v.std() + 1e-6) * amp
    return lambda s: np.interp(s, np.arange(n) * 0.25, v)


def hash_(s):
    h = 2166136261
    for c in str(s).encode():
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    return h


def blob(field, c, r, val, facing=None, r2=None, soft=0.6, nz=None):
    """max-blend a soft ellipse (r across, r2 along the facing direction) into a field"""
    r2 = r2 or r
    R = max(r, r2) * 1.4
    w = window([c], R)
    if w is None:
        return
    dx, dz = XX[:, w[1]] - c[0], ZZ[w[0], :] - c[1]
    if facing is not None:
        a = math.radians(facing)
        f = (math.sin(a), math.cos(a))
        u, v = dx * f[1] - dz * f[0], dx * f[0] + dz * f[1]
    else:
        u, v = dx, dz
    q = np.sqrt((u / r) ** 2 + (v / r2) ** 2)
    if nz is not None:
        q = q + 0.25 * nz[w]
    k = smooth(1.0, 1.0 - soft, q) * val
    field[w] = np.maximum(field[w], k)


# The station plaza (li_plaza, walk2_009 to walk2_012: "one even grey plane"; FR-573). Everything lies on the grid of the setts of
# streets_world.plaza_floor (0.6 x 0.3 m in running bond, u along the long edge). Places in world metres.
RELAID = (((341.2, -0.9), 4.8, 1.8), ((348.6, 9.6), 3.0, 2.4), ((362.0, 16.4), 2.4, 1.5), ((327.6, 5.4), 3.6, 1.2))       # middle, size along u, across: opened for a pipe
SPILLS = (((339.3, 1.7), 0.75, 0.95, 118, 2.0), ((337.0, 3.6), 0.50, 0.90, 60, 1.1), ((336.4, 1.9), 0.32, 0.90, 118, 0.8), ((343.6, 1.6), 0.45, 0.8, 75, 0.9), ((346.9, -1.9), 0.9, 0.8, 100, 1.7), ((350.3, 5.0), 0.5, 0.8, 145, 1.5),       # middle, half width, strength, heading, half length
          ((361.5, 15.7), 0.50, 0.95, 30, 0.95), ((360.6, 17.3), 0.55, 0.7, 60, 1.1), ((357.9, 14.4), 0.30, 0.8, 90, 0.5),
          ((325.6, 6.6), 0.5, 0.8, 150, 1.2), ((328.6, 2.9), 0.8, 0.7, 130, 1.6))
SWEEPER = ((337.6, 20.6), (340.2, 13.6), (345.4, 6.0), (347.6, -0.6), (343.0, -5.6), (336.2, -5.2))          # the cart of the cleaners turns here every morning: two wheels 1.1 m apart


def plaza_wear(F, moss, gloss, n1, n3):
    """Tone of the plaza sett by sett: worn ones and exchanged ones in clusters, places that were opened and laid again, spills, two wheel marks.
    The mean tone of the plaza stays what it was."""
    lot = next(q for q in L["lots"] if q["id"] == "lot_plaza_p8")
    o = [np.array(q, float) for q in lot["outline"]]
    w = window(lot["outline"], 0.3)
    im = Image.new("L", (w[1].stop - w[1].start, w[0].stop - w[0].start), 0)
    ImageDraw.Draw(im).polygon([(px(q)[0] - w[1].start, px(q)[1] - w[0].start) for q in lot["outline"]], fill=1)
    m = np.asarray(im, bool)
    t, n = (o[1] - o[0]) / np.linalg.norm(o[1] - o[0]), (o[3] - o[0]) / np.linalg.norm(o[3] - o[0])
    dx, dz = XX[:, w[1]] - o[0][0], ZZ[w[0], :] - o[0][1]
    u, v = dx * t[0] + dz * t[1], dx * n[0] + dz * n[1]
    row = np.floor(v / 0.3).astype(int)
    col = np.floor((u + 0.3 * ((row + 1) % 2)) / 0.6).astype(int)
    g = np.random.default_rng(573)
    r1, r2 = g.normal(0, 1, (160, 100)), g.random((160, 100))
    a, b = np.clip(row, 0, 159), np.clip(col, 0, 99)
    # clusters: in some places every third sett is another stone or worn through its skin, between them nearly none
    crowd = smooth(-0.1, 1.5, n3[w] + 0.35 * n1[w])
    k = 0.030 * np.clip(r1[a, b], -2, 2) - 0.25 * (r2[a, b] < 0.34 * crowd) + 0.14 * (r2[a, b] > 1 - 0.16 * crowd)
    shine = np.zeros(m.shape)
    for c, lu, lv in RELAID:
        q = np.array(c) - o[0]
        i0, i1 = np.round((q @ t + np.array([-lu, lu]) / 2) / 0.6)
        j0, j1 = np.round((q @ n + np.array([-lv, lv]) / 2) / 0.3)
        new = (col >= i0) & (col < i1) & (row >= j0) & (row < j1)
        k = np.where(new, 0.115 + 0.055 * np.clip(r1[a, b], -1.5, 1.5), k)
        shine -= 0.25 * new
    wet = np.zeros((NZ, NX), np.float32)
    for c, r, amt, h, r_2 in SPILLS:
        blob(wet, c, r, 0.71 * amt, h, r_2, 0.2, n1)             # a dried spill has an edge and is no shadow at noon (C6C-2, FR-658)
    p = Path(SWEEPER, 1.2)
    wheels = np.exp(-((np.abs(p.o + 0.10 * n3[p.w]) - 0.55) / 0.10) ** 2) * smooth(0.0, 3.0, np.minimum(p.s, p.len - p.s)) * (~p.cap) * (0.45 + 0.55 * u01(n1[p.w]))
    wet[p.w] = np.maximum(wet[p.w], 0.55 * wheels)
    k = k - 0.48 * wet[w]
    old = F[w][m].mean()
    f = F[w] * np.exp(k)
    F[w] = np.where(m, f * old / f[m].mean(), F[w])
    gloss[w] = np.where(m, np.clip(gloss[w] + shine * gloss[w] + 0.35 * wet[w], 0, 1), gloss[w])
    moss[w] = np.where(m, moss[w] * (1 - 0.5 * wet[w]), moss[w])
    print("plaza        tone p5 %.2f  p95 %.2f, mean kept at %.3f" % (np.percentile(F[w][m], 5), np.percentile(F[w][m], 95), F[w][m].mean()))


def main():
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    os.makedirs(OUT, exist_ok=True)
    n03, n1, n3, n9, n25 = noise(0.35, 1), fbm(1.1, 2), fbm(3.2, 3), fbm(9, 4), fbm(26, 5)

    core_roads = [r for r in L["roads"]]
    order = sorted(core_roads, key=lambda r: PRIO.get(r["id"], 2 if r["kind"] == "lane" else 1))
    road = np.zeros((NZ, NX), np.int16)
    pave = np.zeros((NZ, NX), bool)
    T = np.zeros((NZ, NX), np.float32)          # log tone of carriageways and pavements
    age = np.full((NZ, NX), 0.5, np.float32)
    joint = np.zeros((NZ, NX), np.float32)
    mend = np.zeros((NZ, NX), np.float32)       # beside a joint: the asphalt frays there, so that is where cracks show (IW/Town: _Crack)

    # ---- pavements first, carriageways over them (a higher road's carriageway wins)
    paths = {}
    for k, r in enumerate(order):
        hw = r["width"] / 2
        sl, sr = ((r.get(q) or {}).get("width", 0.0) for q in ("sidewalk_left", "sidewalk_right"))
        p = Path(r["polyline"], hw + max(sl, sr) + 0.5)
        if p.w is None:
            continue
        paths[r["id"]] = p
        side = np.where(p.o > 0, sl, sr)
        on = (p.d > hw) & (p.d <= hw + side) & (side > 0)
        pave[p.w] |= on
    for k, r in enumerate(order):
        p = paths.get(r["id"])
        if p is None:
            continue
        hw = r["width"] / 2
        road[p.w] = np.where((p.d <= hw) & p.cap & (road[p.w] == 0), k + 1, road[p.w])      # round ends only fill gaps in a junction
        on = (p.d <= hw) & ~p.cap
        road[p.w] = np.where(on, k + 1, road[p.w])
        pave[p.w] &= ~(p.d <= hw)

        # resurfaced sections: whole width or one lane, 13-38 m long, with a sealed joint; tone steps up to 10 %, never two alike in a row
        rr = rnd("sect:" + r["id"])
        t = np.zeros(p.d.shape, np.float32)
        ag = np.full(p.d.shape, 0.5, np.float32)
        jn = np.zeros(p.d.shape, np.float32)
        md = np.zeros(p.d.shape, np.float32)
        two = r["width"] >= 6.0
        for half in ((-1, 1) if two else (0,)):
            s, last = rr.uniform(-6, 8), 0.0
            cuts = []
            while s < p.len + 1:
                ln = rr.uniform(13, 38)
                while True:
                    v = rr.gauss(0.0, 0.062)
                    if abs(v) < 0.115 and abs(v - last) > 0.035:
                        break
                cuts.append((s, s + ln, v))
                last, s = v, s + ln
            sel = (p.o * half > 0) if half else True
            for a, b, v in cuts:
                skew = 0.05 * p.o
                m = (p.s + skew >= a) & (p.s + skew < b) & sel
                t = np.where(m, v, t)
                ag = np.where(m, np.clip(0.5 + v * 4.5, 0.05, 1), ag)
                jn = np.maximum(jn, smooth(0.13, 0.05, np.abs(p.s + skew - a + 0.02 * n03[p.w])) * sel * rr.uniform(0.5, 1.0))
                md = np.maximum(md, smooth(1.0, 0.2, np.abs(p.s + skew - a)) * sel)
        if two and r["id"] != "r122_w":      # the two lanes were paved one after the other: a joint beside the centre line
            jn = np.maximum(jn, 0.6 * smooth(0.12, 0.04, np.abs(p.o - 0.16 + 0.02 * n03[p.w])))
        T[p.w] = np.where(on, t, T[p.w])
        age[p.w] = np.where(on, ag, age[p.w])
        joint[p.w] = np.where(on, jn, joint[p.w])
        mend[p.w] = np.where(on, md, mend[p.w])

    # ---- wheel tracks from the lane graph (what the traffic of the game drives), other roads: one worn pair in the middle
    track = np.zeros((NZ, NX), np.float32)
    oil = np.zeros((NZ, NX), np.float32)
    brake = np.zeros((NZ, NX), np.float32)
    busy = {"r122": 1.0, "pref2": 0.95, "rail_road": 0.75, "lane_a": 0.6, "bd_east": 0.5}
    drive = [(c["id"], c["pts"], 0.45, True) for c in LANES["connectors"] if c["cls"] == "car"]
    for r in L["roads"]:
        hw = r["width"] / 2
        for o in LANE_C.get(r["id"], (hw / 2 - 0.1, 0.1 - hw / 2) if r["width"] >= 6 else (0.0,)):
            drive.append((r["id"] + ":%.1f" % o, r["polyline"] if o == 0 else offset_line(r["polyline"], o), busy.get(r["id"], 0.55), False))
    for did, pts, amt, turn in drive:
        p = Path(pts, 2.2)
        if p.w is None:
            continue
        wander = line_noise(p.len, 14.0, did + "w", 0.09)(p.s)
        inten = 0.78 + 0.22 * np.clip(line_noise(p.len, 9.0, did + "i")(p.s), -1.5, 1.5)
        if turn:                                  # turning traffic: fades in and out where it leaves the straight tracks
            inten = inten * smooth(0.0, 4.0, np.minimum(p.s, p.len - p.s))
        q = np.abs(p.o - wander) + 9.0 * p.cap
        wt = np.exp(-(np.abs((q - 0.78) / 0.30)) ** 2.6) * inten * amt * (p.d < 2.1)
        ol = np.exp(-(q / 0.33) ** 2) * amt * (0.55 + 0.45 * u01(n3[p.w])) * (p.d < 2.1)
        track[p.w] = np.maximum(track[p.w], wt)
        oil[p.w] = np.maximum(oil[p.w], ol)
    for r in L["roads"]:
        for mk in r.get("markings", []):
            if mk["kind"] != "stop_line":
                continue
            a = math.radians(mk["facing"])
            f = (math.sin(a), math.cos(a))
            c = mk["at"]
            w = window([c], 17)
            if w is None:
                continue
            dx, dz = XX[:, w[1]] - c[0], ZZ[w[0], :] - c[1]
            up, across = -(dx * f[0] + dz * f[1]), dx * f[1] - dz * f[0]
            lane = np.abs(across) < max(mk.get("length", r["width"] / 2) / 2 - 0.1, 1.3)
            brake[w] = np.maximum(brake[w], smooth(15, 1.5, up) * (up > -0.4) * lane)

    on_road = road > 0
    edge = (ndi.distance_transform_edt(on_road) * RES).astype(np.float32)       # to the edge of all carriageways together: a side street's mouth stays open
    nn = 0.5 + 0.5 * u01(n1)
    T += on_road * (0.135 * track * (0.55 + 0.9 * age) - 0.15 * oil * (0.6 + 0.6 * age) - 0.24 * brake * track - 0.20 * brake * oil)
    T += on_road * 0.035 * np.clip(n3, -2, 2) + on_road * 0.030 * np.clip(n9, -2, 2)
    # dirty edge: 0.2-0.7 m, wavy
    reach = 0.18 + 0.55 * u01(n1 + 0.8 * n9)
    dirt_edge = on_road * smooth(reach, 0.0, edge - 0.02)
    T -= 0.25 * dirt_edge
    T += on_road * 0.055 * mend * (0.3 + 0.9 * u01(n1 + 0.6 * n3))
    T -= 0.26 * joint * on_road * u01(1.2 * n1 - 0.5 * n3)          # a seam in stretches, open here and closed there: no ruled line (FR-256)
    gloss = on_road * (0.42 * track * (1 - 0.6 * joint) + 0.5 * oil * brake + 0.12 * oil)

    # ---- pavements: 2-3 m tone blotches, dirt along the back edge
    rim = (ndi.distance_transform_edt(pave) * RES).astype(np.float32)
    T += pave * (0.045 * np.clip(n3, -2, 2) + 0.04 * np.clip(n9, -2, 2) - 0.16 * smooth(0.10 + 0.40 * u01(n1), 0.0, rim) * (0.35 + 0.65 * u01(n9)))
    drift = np.zeros((NZ, NX), np.float32)
    moss = np.zeros((NZ, NX), np.float32)

    # ---- lots: one tone per lot, softer inside
    hard_uses = ("coin_parking", "car_park", "plaza", "parking_pad", "building")
    lot_soft = np.zeros((NZ, NX), bool)
    lot_hard = np.zeros((NZ, NX), bool)
    lots = sorted(L["lots"], key=lambda q: q["use"] in hard_uses)
    free = ~(on_road | pave)
    lot_t = np.zeros((NZ, NX), np.float32)
    for lot in lots:
        if window(lot["outline"], 0) is None:
            continue
        w = window(lot["outline"], 0.5)
        im = Image.new("L", (w[1].stop - w[1].start, w[0].stop - w[0].start), 0)
        ImageDraw.Draw(im).polygon([(px(q)[0] - w[1].start, px(q)[1] - w[0].start) for q in lot["outline"]], fill=1)
        m = np.asarray(im, bool)
        v = rnd("lot:" + lot["id"]).gauss(0, 0.075)
        lot_t[w] = np.where(m, max(-0.15, min(0.15, v)), lot_t[w])
        if lot["use"] in hard_uses:
            lot_hard[w] |= m
            lot_soft[w] &= ~m
        elif lot["use"] != "railway_land":
            lot_soft[w] |= m
    lot_hard &= free
    lot_soft &= free
    T += free * (lot_t + 0.055 * np.clip(n3, -2, 2) + 0.06 * np.clip(n9, -2, 2) + 0.05 * np.clip(n25, -2, 2))

    # ---- cars: oil and tyre marks where they stand, worn aisle in front
    spots = np.zeros((NZ, NX), np.float32)
    for pr in L["props"]:
        c, fc = (pr["pos"][0], pr["pos"][2]), pr.get("facing", 0.0)
        a = math.radians(fc)
        f, r_ = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        R = rnd("spot:" + pr["id"])

        def at(u, v):
            return (c[0] + r_[0] * u + f[0] * v, c[1] + r_[1] * u + f[1] * v)
        if pr["kit"] == "Prop_WheelStop":
            if R.random() < 0.75:
                blob(spots, at(R.uniform(-0.25, 0.25), R.uniform(2.9, 3.6)), R.uniform(0.22, 0.5), R.uniform(0.5, 1.0), fc, R.uniform(0.25, 0.6), 0.7, n1)
            if R.random() < 0.5:
                blob(spots, at(R.uniform(-0.5, 0.5), R.uniform(1.5, 3.8)), R.uniform(0.10, 0.2), R.uniform(0.5, 0.9), fc, None, 0.6, n1)
            for sx in (-0.72, 0.72):
                blob(track, at(sx, 2.4), 0.16, 0.45, fc, 2.6, 0.8)
                blob(spots, at(sx, 0.35), 0.13, 0.55, fc, 0.35, 0.6)
        elif pr["kit"] in ("Prop_KeiCar", "Prop_Minivan"):
            blob(spots, at(R.uniform(-0.3, 0.3), R.uniform(0.9, 1.6)), R.uniform(0.2, 0.4), R.uniform(0.4, 0.8), fc, R.uniform(0.2, 0.45), 0.7, n1)
        elif pr["kit"] in ("Prop_VendingMachine", "Prop_RecycleCage", "Prop_GarbageNet", "Prop_SmokingStand", "Prop_TrashBin", "Prop_TrashBin_B"):
            blob(spots, at(0.0, 0.55), 0.75, 0.55, fc, 0.55, 0.9, n1)
        elif pr["kit"] in ("Prop_ACUnit", "Prop_WaterHeater", "Prop_HoseReel"):
            blob(moss, at(0.0, 0.3), 0.5, 0.75, fc, 0.45, 0.9, n1)
        elif pr["kit"] in ("Prop_Bench", "Prop_Bench_B"):
            blob(spots, at(0.0, 0.45), 0.95, 0.35, fc, 0.4, 0.9, n1)
    for q in L["poles"]:
        blob(spots, q["pos"][:2], 0.55, 0.5, None, None, 0.9, n1)
    T -= 0.36 * spots
    gloss += 0.55 * spots * (lot_hard | on_road)
    T += lot_hard * 0.10 * track

    del spots, brake, oil, age, joint, mend, dirt_edge, lot_t, n03
    # ---- buildings and walls: damp foot, moss, drip line
    bmask = poly_mask([footprint(b) for b in L["buildings"]])
    wim = Image.new("L", (NX, NZ), 0)
    wd = ImageDraw.Draw(wim)
    for wl in L["walls"]:
        if wl["kind"] in ("block", "block_fence", "low_stone"):
            wd.line([px(q) for q in wl["polyline"]], fill=1, width=2)
    rw = (L.get("mound") or {}).get("retaining_wall")
    if rw and rw.get("polyline"):
        wd.line([px(q) for q in rw["polyline"]], fill=1, width=3)
    db = (ndi.distance_transform_edt(~bmask) * RES).astype(np.float32)
    dw = (ndi.distance_transform_edt(~np.asarray(wim, bool)) * RES).astype(np.float32)
    foot = np.minimum(db, dw)
    band = smooth(0.12 + 0.55 * u01(n1 + 0.7 * n3), 0.0, foot)
    amt = 0.35 + 0.65 * u01(n9)
    offroad = ~on_road
    T -= 0.26 * band * amt * offroad
    drip = smooth(0.16, 0.0, np.abs(db - 0.62 - 0.05 * n1)) * u01(n3)            # under the eaves
    T -= 0.09 * drip * free
    moss += band * u01(n9 + 0.5 * n3) ** 1.5 * 0.9 * offroad

    # ---- soil and dust: fans from soft ground onto hard ground, silt along kerb-less edges, dry worn soil next to the asphalt
    hard = on_road | pave | lot_hard
    soft = ~(hard | bmask)
    # what lies where, for the generators that place things on borders (streets_edges.py): 0 soil, 1 carriageway, 2 pavement, 3 hard lot, 4 building
    cls = np.where(on_road, 1, np.where(pave, 2, np.where(lot_hard, 3, 0))).astype(np.uint8)
    cls[bmask] = 4
    Image.fromarray((cls * 60)[::-1]).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "town_ground_mask.png"))
    ds = (ndi.distance_transform_edt(~soft) * RES).astype(np.float32)
    fan = 0.08 + 0.95 * u01(n1 + 1.1 * n3) ** 2.4 * (0.35 + 0.9 * u01(n9))
    drift += hard * smooth(fan, 0.0, ds) * 0.95
    drift += on_road * 0.55 * smooth(0.10 + 0.42 * u01(n1 - 0.6 * n3) ** 1.5, 0.0, edge) * u01(n9 + n3)
    dh = (ndi.distance_transform_edt(~hard) * RES).astype(np.float32)
    lip = soft * smooth(0.25 + 0.7 * u01(n1), 0.0, dh)
    drift += soft * (0.55 * smooth(0.45, 1.6, n3 + 0.5 * n1) + 0.6 * lip * u01(n3))
    drift *= 1.0 - 0.75 * np.clip(track, 0, 1)

    del ds, dh, fan, lip, soft, foot, band, drip, db, dw
    # ---- trees: a damp, littered ring under the crown
    for v in L["vegetation"]:
        if v["kind"] in ("street_tree", "crape_myrtle", "cherry", "ginkgo", "broadleaf", "weeping_willow", "pine_niwaki"):
            rad = max(0.8, float(v.get("radius", 1.2))) * 1.05
            w = window([v["pos"][:2]], rad * 1.5)
            if w is None:
                continue
            q = np.hypot(XX[:, w[1]] - v["pos"][0], ZZ[w[0], :] - v["pos"][1]) / rad + 0.13 * n1[w]
            k = smooth(1.05, 0.55, q)
            T[w] -= 0.13 * k * offroad[w]
            moss[w] = np.maximum(moss[w], 0.35 * k * u01(n1[w] + 0.8))
            drift[w] = np.maximum(drift[w], 0.30 * smooth(0.5, 0.0, q))

    # ---- where people walk: lighter, smoother
    walked = np.zeros((NZ, NX), np.float32)
    for key in ("walk_route", "walk_route_2"):
        p = Path(L[key], 2.0)
        walked[p.w] = np.maximum(walked[p.w], np.exp(-((p.o + 0.25 * n3[p.w]) / 0.62) ** 2))
    T += 0.07 * walked * offroad
    gloss += 0.30 * walked * (lot_hard | pave)
    moss *= 1.0 - 0.7 * walked

    # ---- mean tone 1.00 on every kind of surface
    F = np.exp(np.clip(T, -0.65, 0.42))
    names = {"carriageway": on_road, "pavement": pave, "hard lots": lot_hard, "soft ground": free & ~lot_hard & ~bmask}
    core = poly_mask([L["boundaries"][0]["polyline"]])
    for nm, m in names.items():
        k = F[m & core].mean()
        F[m] /= k
        print("%-12s tone mean before %.3f  p5 %.2f  p95 %.2f  drift %.3f  moss %.3f  gloss %.3f" % (
            nm, k, np.percentile(F[m & core], 5), np.percentile(F[m & core], 95), drift[m & core].mean(), moss[m & core].mean(), gloss[m & core].mean()))
    plaza_wear(F, moss, gloss, n1, n3)
    # the outer 6 m fade to neutral (the shader clamps outside the rectangle)
    e = smooth(0.2, 6.0, np.minimum(np.minimum(XX - X0, X0 + NX * RES - XX), np.minimum(ZZ - Z0, Z0 + NZ * RES - ZZ)))
    W = [0.5 + (F * 0.5 - 0.5) * e, drift * e, moss * e, gloss * e]
    save(W, "Town_WearMap.png")

    # ---- one value per building / wall
    plots(bmask)
    wall_noise()
    if prev:
        os.makedirs(prev, exist_ok=True)
        img = [Image.fromarray((np.clip(c[::-1], 0, 1) * 255).astype(np.uint8)) for c in W[:3]]
        Image.merge("RGB", img).save(prev + "/wear_rgb.png")
        img[0].save(prev + "/wear_tone.png")
    print("rect", RECT)


def offset_line(pts, o):
    out = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        ln = math.dist(a, b) or 1.0
        out.append((p[0] - (b[1] - a[1]) / ln * o, p[1] + (b[0] - a[0]) / ln * o))
    return out


def footprint(b):
    """size = (width across the facing, depth), facing = compass heading of the front"""
    if b.get("footprint"):
        return b["footprint"]
    a = math.radians(b["facing"])
    f, r = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
    w, d = b["size"][0] / 2, b["size"][1] / 2
    return [(b["center"][0] + r[0] * u * w + f[0] * v * d, b["center"][1] + r[1] * u * w + f[1] * v * d) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def plots(bmask):
    nx, nz, k = NX // 4, NZ // 4, 4
    im = Image.new("I", (nx, nz), 0)
    d = ImageDraw.Draw(im)
    val = [(0.5, 0.5, 0.3, 0.5)]

    def q(p):
        return ((p[0] - X0) / RES / k - 0.5, (p[1] - Z0) / RES / k - 0.5)
    for b in L["buildings"]:
        R = rnd("plot:" + b["id"])
        old = R.random()
        val.append((0.5 * math.exp(max(-0.12, min(0.09, R.gauss(0.0, 0.055)))), 0.35 + 0.65 * old, 0.15 + 0.75 * R.random() * old, 0.25 + 0.75 * R.random() ** 0.7))
        d.polygon([q(p) for p in footprint(b)], fill=len(val) - 1)
    walls = [w for w in L["walls"] if w["kind"] in ("block", "block_fence", "low_stone")]
    rw = (L.get("mound") or {}).get("retaining_wall")
    if rw and rw.get("polyline"):
        walls.append(dict(rw, id="w_mound"))
    for w in walls:
        R = rnd("plot:" + w["id"])
        old = 0.35 + 0.65 * R.random()
        if w["id"] == "w_mound":
            val.append((0.5, 1.0, 1.0, 1.0))
        else:
            val.append((0.5 * math.exp(max(-0.16, min(0.10, R.gauss(-0.02, 0.07)))), 0.45 + 0.55 * old, 0.25 + 0.75 * old * R.random(), 0.4 + 0.6 * R.random()))
        d.line([q(p) for p in w["polyline"]], fill=len(val) - 1, width=1)
    lab = np.asarray(im)
    idx = ndi.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    lab = lab[idx[0], idx[1]]
    P = np.array(val, np.float32)[lab]
    print("plots: %d values, tone mean %.3f" % (len(val) - 1, np.array(val)[1:, 0].mean() * 2))
    save([P[..., k] for k in range(4)], "Town_PlotMap.png")


def tile_band(n, f0, f1, seed, slope=1.0, squash=1.0):
    """periodic isotropic noise from filtered white noise: wavelengths n/f1 .. n/f0 texels, amplitude ~ f^-slope; squash > 1 stretches
    it along v. Mean 0, deviation 1."""
    w = np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, n)))
    fy, fx = np.fft.fftfreq(n)[:, None] * n * squash, np.fft.rfftfreq(n)[None, :] * n
    f = np.hypot(fx, fy)
    g = np.where(f > 0, np.maximum(f, 1e-3) ** -slope, 0) * np.exp(-(f / f1) ** 4) * (1 - np.exp(-(f / f0) ** 4))
    a = np.fft.irfft2(w * g, (n, n))
    return (a / a.std()).astype(np.float32)


def rank01(a):
    """histogram-flattened 0..1 (mean 0.5), so thresholds in the shader mean area shares"""
    r = np.empty(a.size, np.float32)
    r[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size, dtype=np.float32)
    return r.reshape(a.shape)


def wall_noise():
    n = 512
    clouds = rank01(tile_band(n, 1.6, 40, 11, 1.9))
    blotch = rank01(tile_band(n, 9, 120, 31, 1.35))
    # run-off: narrow bands along u that start at different heights and thin out downwards (v = 0 at the bottom)
    rng = np.random.default_rng(7)
    s = np.zeros((n, n), np.float32)
    v = np.arange(n) / n
    u = np.arange(n)
    for _ in range(46):
        c, w, top, ln, a = rng.uniform(0, n), rng.uniform(3, 17), rng.uniform(0, 1), rng.uniform(0.25, 0.8), rng.uniform(0.3, 1.0)
        dist = np.abs((u - c + n / 2) % n - n / 2)
        down = ((top - v) % 1.0) / ln                      # 0 at the top of the streak, 1 where it ends
        prof = np.where(down < 1, np.clip(1 - down, 0, 1) ** 1.2 * smooth(0, 0.35, down), 0)
        wid = w * (1.0 - 0.45 * np.clip(down, 0, 1))
        s += a * prof[:, None] * np.exp(-(dist[None, :] / wid[:, None]) ** 2)
    s = s * np.clip(0.8 + 0.25 * tile_band(n, 14, 90, 71, 0.8, 9.0), 0, 2)
    s = np.clip(s / np.percentile(s, 98.5), 0, 1)
    save((clouds, blotch, s, cracks(n)), "Town_Noise.png")


def cracks(n):
    """The crack channel of the tile (n texels = 2.7 m, IW/Town): how deep a crack is. Each line walks on with a kink at every stone, forks, thins out
    and breaks off; no closed cells, no even width (FR-256: a net of smooth even lines read as painted)."""
    rng = np.random.default_rng(5)
    S = 3                                                           # drawn three times finer: a line may be thinner than a texel
    N = n * S
    acc = np.zeros((N, N), np.float32)
    step = 0.006 / 2.7 * N                                          # 6 mm

    def walk(x, y, ang, length, deep, level):
        k = max(8, int(length / 0.006))
        bend = ndi.gaussian_filter1d(rng.standard_normal(k + 60), 22)[30:30 + k] * 2.3            # wanders over 10-20 cm
        kink = np.where(rng.random(k) < 0.17, rng.normal(0, 0.75, k), 0)
        gone = ndi.gaussian_filter1d(rng.standard_normal(k + 60), 9)[30:30 + k]
        gone = smooth(-0.9, 0.25, gone / gone.std())                                              # closed for a few centimetres up to 20
        off = 0.0
        for i in range(k):
            off = off * 0.86 + kink[i]                              # a kink swings back, the line keeps its way
            a = ang + bend[i] + off
            x += math.cos(a) * step
            y += math.sin(a) * step
            t = i / k
            d = deep * gone[i] * min(1.0, 6 * t + 0.35) * min(1.0, 3.2 * (1 - t))
            r = 0.9 + 1.7 * d * (0.55 + 0.9 * rng.random())         # half width in fine texels of 1.8 mm
            m, xi, yi = int(r + 1.5), int(round(x)), int(round(y))
            for v in range(yi - m, yi + m + 1):
                for u in range(xi - m, xi + m + 1):
                    acc[v % N, u % N] = max(acc[v % N, u % N], d * min(1.0, max(0.0, r + 0.5 - math.hypot(u - x, v - y))))
            if level < 2 and rng.random() < (0.016 if level == 0 else 0.012):
                walk(x, y, a + rng.choice((-1, 1)) * rng.uniform(0.5, 1.35), rng.uniform(0.10, 0.55) * (1.0 - 0.4 * level), deep * rng.uniform(0.35, 0.8), level + 1)

    for ang, ln, deep in ((0.25, 2.5, 1.0), (1.75, 2.0, 0.9), (2.6, 1.6, 0.75), (0.9, 1.4, 0.7), (2.1, 1.1, 0.6), (1.2, 1.0, 0.6), (0.1, 1.0, 0.5), (2.9, 0.9, 0.5),
                          (1.6, 0.8, 0.45), (0.6, 0.8, 0.45)):
        walk(rng.uniform(0, N), rng.uniform(0, N), ang + rng.normal(0, 0.2), ln * rng.uniform(0.85, 1.15), deep, 0)
    return np.minimum(acc.reshape(n, S, n, S).mean((1, 3)), 0.75)


def save(chans, name):
    """four 2D fields 0..1, row 0 = south / bottom -> RGBA PNG; dithered: no steps in dark, wide gradients"""
    g = np.random.default_rng(1)
    out = []
    for c in chans:
        c = np.clip(c, 0, 1).astype(np.float32) * 255 + g.random(c.shape, np.float32) - 0.5
        out.append(Image.fromarray(np.clip(np.round(c), 0, 255).astype(np.uint8)[::-1]))
    im = Image.merge("RGBA", out)
    im.save(os.path.join(OUT, name), compress_level=6)
    print("wrote", name, im.size)


if __name__ == "__main__":
    main()
