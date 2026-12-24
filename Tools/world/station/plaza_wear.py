#!/usr/bin/env python3
"""plaza_wear.py - the painted wear of the streets and plazas of the two stations for the shader IW/Town (Assets/Iwatsuki/Shaders/IwTown.shader),
the same four channels as the town's own map (Tools/world/textures/town_wear.py), graphics round 7, C7D-2 (DECISIONS FR-672).

  PlazaWear_Iwatsuki.png   1024 x 768, x -32..32, z -94..-46 (6 cm per texel)
  PlazaWear_Higashi.png    1024 x 1024, x -20..72, z -48..80 (9 x 12 cm per texel)
    R tone    1 + _Tone (2 R - 1): wheel tracks, oil strip, brake marks, people's paths, chewing gum, spills, kerb dirt, relaid patches
    G drift   dust and grit: corners no wheel reaches, along kerbs, planters and walls
    B moss    damp feet of walls, planters, trees
    A gloss   polished wheel tracks and paths, oil; where white paint is worn off
The rectangles stand in StationBuilder.Kit.cs (WearRect); outside them the edge texel goes on, so the map is neutral along its edge.
The mean tone of paving and asphalt is 1.00: the views keep their brightness. Deterministic.
Run: /home/user/bpyvenv/bin/python -I Tools/world/station/plaza_wear.py [--preview dir]      (10 s; numpy, scipy, PIL)"""
import argparse
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets/Iwatsuki/Station/Art")


class Map:
    def __init__(self, x0, z0, w, d, nx, nz, seed):
        self.x0, self.z0, self.w, self.d, self.nx, self.nz = x0, z0, w, d, nx, nz
        self.X = (x0 + (np.arange(nx, dtype=np.float32) + 0.5) * w / nx)[None, :].repeat(nz, 0)
        self.Z = (z0 + (np.arange(nz, dtype=np.float32) + 0.5) * d / nz)[:, None].repeat(nx, 1)
        self.t = np.zeros((nz, nx), np.float32)          # tone: relative change of the colour
        self.g, self.b, self.a = self.t.copy(), self.t.copy(), self.t.copy()
        self.r = np.random.default_rng(seed)

    def noise(self, m, seed):
        g = np.random.default_rng(seed); sx, sz = max(1.0, m * self.nx / self.w), max(1.0, m * self.nz / self.d)
        a = g.standard_normal((int(self.nz / sz) + 5, int(self.nx / sx) + 5)).astype(np.float32)
        z = ndi.zoom(a, (sz, sx), order=3, mode="reflect")[int(sz):int(sz) + self.nz, int(sx):int(sx) + self.nx]
        return (z - z.mean()) / z.std()

    def rect(self, x0, x1, z0, z1, soft=0.0):
        d = np.minimum(np.minimum(self.X - x0, x1 - self.X), np.minimum(self.Z - z0, z1 - self.Z))
        return (d >= 0).astype(np.float32) if soft <= 0 else np.clip(d / soft + 0.5, 0, 1)

    def line(self, pts, closed=False):
        """Distance to a polyline."""
        best = np.full(self.X.shape, 1e6, np.float32); p = list(pts) + ([pts[0]] if closed else [])
        for (ax, az), (bx, bz) in zip(p[:-1], p[1:]):
            dx, dz = bx - ax, bz - az; L = dx * dx + dz * dz
            s = np.clip(((self.X - ax) * dx + (self.Z - az) * dz) / max(L, 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(self.X - ax - s * dx, self.Z - az - s * dz))
        return best

    # ---- what happens on asphalt
    def lane(self, pts, mask, k=1.0, closed=False):
        """Wheel tracks 0.8 m to both sides of a lane's middle: a little lighter and polished; the strip between them has oil."""
        d = self.line(pts, closed) + 0.09 * self.noise(5.0, 11); worn = 0.75 + 0.25 * np.clip(self.noise(3.0, 12), -1, 1)
        tr = np.exp(-((d - 0.80) / 0.27) ** 2) * worn * mask * k; oil = np.exp(-(d / 0.24) ** 2) * worn * mask * k
        self.t += 0.10 * tr - 0.13 * oil; self.a = np.maximum(self.a, 0.55 * tr + 0.10 * oil); self.g -= 0.25 * tr

    def drops(self, x, z, sx, sz, n, mask, size=(0.05, 0.16), dark=0.30, gloss=0.5):
        """Oil under a standing engine: many drops, one big soaked patch."""
        for _ in range(n):
            q = self.r.uniform(*size); px, pz = x + self.r.normal(0, sx), z + self.r.normal(0, sz)
            f = np.exp(-(((self.X - px) / q) ** 2 + ((self.Z - pz) / (q * self.r.uniform(0.7, 1.3))) ** 2) ** 1.5) * mask
            self.t -= dark * f; self.a = np.maximum(self.a, gloss * f)
        f = np.exp(-(((self.X - x) / (sx * 1.3)) ** 2 + ((self.Z - z) / (sz * 1.3)) ** 2)) * np.clip(0.6 + 0.5 * self.noise(0.35, 31), 0, 1) * mask
        self.t -= dark * 0.55 * f; self.a = np.maximum(self.a, gloss * 0.5 * f)

    def patch(self, x0, x1, z0, z1, v, mask, seam=True):
        """A piece that was relaid: another age, a dark seam round it."""
        self.t += v * self.rect(x0, x1, z0, z1, 0.05) * mask
        if seam:
            d = np.abs(np.maximum(np.maximum(x0 - self.X, self.X - x1), np.maximum(z0 - self.Z, self.Z - z1))); self.t -= 0.20 * np.exp(-(d / 0.05) ** 2) * mask

    def kerb(self, pts, mask, closed=False, w=0.35, k=1.0):
        """Foot of a kerb or a wall: dark, gritty, damp in places."""
        d = self.line(pts, closed); n = self.noise(1.6, 41); e = np.exp(-(d / w) ** 1.3) * mask * k
        self.t -= 0.16 * e * np.clip(1 + 0.4 * n, 0.3, 1.6); self.g += e * np.clip(0.42 + 0.30 * n, 0, 0.9); self.b += e * np.clip(0.30 + 0.32 * self.noise(2.3, 42), 0, 0.8)

    def corner(self, x, z, r, mask, k=1.0):
        """Where no wheel and no foot goes: grit and leaves lie there."""
        d = np.hypot(self.X - x, self.Z - z); f = np.clip(1.15 - d / r + 0.22 * self.noise(0.8, 43), 0, 1) * mask * k; self.g += 0.80 * f; self.t -= 0.05 * f

    # ---- what happens on paving
    def path(self, pts, w, mask, k=1.0):
        """Where people walk: a little lighter and polished."""
        d = self.line(pts); f = np.exp(-(d / w) ** 2) * mask * k; self.t += 0.055 * f; self.a = np.maximum(self.a, 0.26 * f); self.g -= 0.3 * f; self.b -= 0.3 * f

    def gum(self, x, z, sx, sz, n, mask):
        """Chewing gum, trodden flat: grey-black dots of 3 to 5 cm, thick where people wait."""
        for _ in range(n):
            px, pz = x + self.r.normal(0, sx), z + self.r.normal(0, sz); i, k = int((px - self.x0) * self.nx / self.w), int((pz - self.z0) * self.nz / self.d)
            if 1 <= i < self.nx - 1 and 1 <= k < self.nz - 1 and mask[k, i] > 0.5: self.t[k, i] -= self.r.uniform(0.18, 0.42)

    def spill(self, x, z, r, mask, dark=0.16):
        """A drink that ran out: a dark blot with a longer tail."""
        ang = self.r.uniform(0, 6.283); dx, dz = self.X - x, self.Z - z; u = dx * np.cos(ang) + dz * np.sin(ang); v = -dx * np.sin(ang) + dz * np.cos(ang)
        d = np.hypot(np.where(u > 0, u / 2.6, u), v) / r; f = np.clip((1.0 - d + 0.20 * self.noise(0.30, 51)) * 4, 0, 1) * mask; self.t -= dark * f

    def tree(self, x, z, r, mask):
        """Under a crown: honeydew and droppings darken the stones, leaves drift against the kerb of the pit, moss on the damp side."""
        d = np.hypot(self.X - x, self.Z - z); f = np.clip(1.1 - d / r + 0.18 * self.noise(0.5, 61), 0, 1) * mask; self.t -= 0.10 * f
        self.g += 0.62 * np.exp(-((d - 0.75) / 0.35) ** 2) * np.clip(0.8 + 0.4 * self.noise(0.7, 62), 0, 1) * mask; self.b += 0.42 * np.exp(-(d / 1.0) ** 2) * mask

    def box(self, x0, x1, z0, z1): return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]

    def save(self, name, asphalt, paving, preview=None):
        self.t += 0.035 * self.noise(7.0, 71) + 0.022 * self.noise(2.2, 72)
        for m in (asphalt, paving):                                                       # mean tone 1.00 on both
            if m.sum() > 0: self.t -= m * float((self.t * m).sum() / m.sum())
        ex, ez = 1.6 * self.nx / self.w, 1.6 * self.nz / self.d; iy, ix = np.mgrid[0:self.nz, 0:self.nx]
        edge = np.clip(np.minimum(np.minimum(ix, self.nx - 1 - ix) / ex, np.minimum(iy, self.nz - 1 - iy) / ez) * 1.3 - 0.15, 0, 1)
        q = np.stack([0.5 + 0.5 * np.clip(self.t, -0.62, 0.35) * edge / 1.0, np.clip(self.g, 0, 0.9) * edge, np.clip(self.b, 0, 0.9) * edge, np.clip(self.a, 0, 0.9) * edge], -1)
        im = Image.fromarray((np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8)[::-1], "RGBA")      # row 0 of a picture is its upper edge = the largest z
        im.save(os.path.join(OUT, name + ".png"), optimize=True)
        for n, m in (("asphalt", asphalt), ("paving", paving)):
            print("%s %-8s %5.0f m2, tone %.3f (%.2f to %.2f), drift %.2f, moss %.2f, gloss %.2f" % (name, n, m.sum() * self.w * self.d / self.nx / self.nz, 1 + (self.t * m).sum() / m.sum(),
                  1 + self.t[m > 0.5].min(), 1 + self.t[m > 0.5].max(), *[float((c * m).sum() / m.sum()) for c in (np.clip(self.g, 0, 1), np.clip(self.b, 0, 1), self.a)]))
        if preview: im.convert("RGB").save(os.path.join(preview, name + "_rgb.png")); im.getchannel("A").save(os.path.join(preview, name + "_a.png"))


def rounded(x0, x1, z0, z1, r, n=5):
    p = []
    for cx, cz, a in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for i in range(n + 1): b = np.radians(a + 90 * i / n); p.append((cx + r * np.cos(b), cz + r * np.sin(b)))
    return p


def iwatsuki(preview):
    """RailLayout.PlazaX / PlazaZ and StationBuilder.Plaza.cs: rotary x -20..20, z -71..-55, its two ways to the road (GateW, GateE), island, stops."""
    m = Map(-32, -94, 64, 48, 1024, 768, 7001)
    rot = m.rect(-20, 20, -71, -55); ways = m.rect(-18, -11, -80, -71) + m.rect(11, 18, -80, -71); isl = m.rect(-9, 9, -66, -60); road = m.rect(-40, 40, -89, -80)
    asphalt = np.clip(rot + ways + road, 0, 1) * (1 - isl); paving = np.clip(m.rect(-28, 28, -80, -40) - rot - ways, 0, 1); cross = m.rect(-2.2, 2.2, -66, -60); paving = np.clip(paving + cross, 0, 1); asphalt = asphalt * (1 - cross)
    # lanes: left-hand traffic, so round the island clockwise: in on the west side, out on the east side; the two lanes of the road
    m.lane([(-14.5, -82.5), (-14.5, -61), (-13, -58.4), (-10, -57.4), (10, -57.4), (13, -58.4), (14.5, -61), (14.5, -82.5)], asphalt)
    m.lane(rounded(-14.6, 14.6, -68.6, -57.4, 4.0), asphalt, 0.55, closed=True)
    for z in (-82.3, -86.7): m.lane([(-40, z), (40, z)], asphalt * road, 0.9)
    # engines that stand: the three bus berths, the taxi rank, the kerb where people are picked up; brake marks before the stop line
    for x in (-19.0, -12.0, 9.0): m.drops(x + 5.6, -56.6, 0.5, 0.35, 16, asphalt); m.t -= 0.07 * m.rect(x - 2, x + 3, -57.6, -55.4, 0.8) * asphalt
    for x in (15.6, 18.4): m.drops(x, -56.2, 0.35, 0.25, 14, asphalt)
    m.drops(18.8, -59.2, 0.3, 0.4, 10, asphalt); m.drops(-18.8, -63.4, 0.3, 0.4, 8, asphalt)
    for x in (13.7, 15.3): m.t -= 0.16 * np.exp(-((m.X - x) / 0.11) ** 2) * m.rect(x - 1, x + 1, -79, -75.5, 1.2) * asphalt
    m.patch(-20, -16.4, -69.6, -68.4, -0.12, asphalt); m.patch(5.6, 13.2, -87.6, -86.0, -0.14, asphalt); m.patch(-13.6, -12.4, -80, -71, 0.09, asphalt)
    # grit where no wheel goes; the feet of kerbs, planters, walls
    for x, z in ((-20, -55), (20, -55), (-20, -71), (20, -71), (-9, -66), (9, -66), (-9, -60), (9, -60)): m.corner(x, z, 2.3 if abs(x) > 10 else 1.3, asphalt)
    m.kerb([(-20, -71), (-20, -55), (20, -55), (20, -71)], asphalt, w=0.45); m.kerb([(-11, -71), (11, -71)], asphalt); m.kerb([(-40, -80), (-18, -80), (-18, -71)], asphalt); m.kerb([(-11, -71), (-11, -80), (11, -80), (11, -71)], asphalt); m.kerb([(18, -71), (18, -80), (40, -80)], asphalt)
    m.kerb(m.box(-9, 9, -66, -60), asphalt, True); m.kerb([(-40, -89), (40, -89)], asphalt)
    for p in ((-25, -23, -68, -58), (23, 25, -68, -58), (-23.5, -20.5, -77, -75), (20.5, 23.5, -77, -75)): m.kerb(m.box(*p), paving, True, 0.30)
    m.kerb([(-28, -80), (-28, -47)], paving, w=0.6); m.kerb([(28, -80), (28, -47)], paving, w=0.6); m.kerb([(-28, -47), (-3.4, -47)], paving, w=0.5); m.kerb([(4.7, -47), (28, -47)], paving, w=0.5)
    # people: from the town over the crossing to the stairs, from there to the stops, the taxis, the machines, the bicycles
    mid = (0.6, -49.5)
    m.path([(0.6, -84), (0.6, -47)], 1.5, paving, 1.0)
    for q in ((-17, -52.6), (-10, -52.6), (11, -52.6), (17.5, -52.6), (-6.8, -48.6), (14, -47.4), (22, -47.6)): m.path([mid, q], 1.0, paving, 0.7)
    m.path([(-26.5, -79), (-26.5, -52), (-20, -50.6), mid, (20, -50.6), (26.5, -52), (26.5, -79)], 0.9, paving, 0.5)
    for x in (-17, -10, 11, 17.5): m.gum(x, -53.2, 1.5, 0.6, 45, paving); m.kerb([(x - 2.4, -52.2), (x + 2.4, -52.2)], paving, w=0.16, k=0.6); m.t -= 0.12 * np.exp(-((m.Z + 54.35) / 0.10) ** 2) * m.rect(x - 2.5, x + 2.5, -55, -53, 0.2) * paving      # what drips from the roof's edge
    m.gum(0.6, -49.5, 2.2, 1.8, 90, paving); m.gum(-6.9, -49.2, 0.9, 0.6, 40, paving)
    for x, z, r in ((-6.2, -49.1, 0.30), (-7.6, -49.5, 0.20), (-9.4, -48.7, 0.26), (12.1, -53.3, 0.22), (-16.2, -53.4, 0.25), (3.4, -51.2, 0.20)): m.spill(x, z, r, paving)
    for x, z in ((-5.9, -53.0), (6.2, -53.2)): m.tree(x, z, 2.1, paving)
    m.patch(-14.9, -12.8, -51.4, -49.3, 0.07, paving, False); m.patch(8.2, 11.6, -79.4, -78.2, 0.06, paving, False); m.patch(20.5, 22.0, -53.2, -50.1, -0.06, paving, False)
    m.save("PlazaWear_Iwatsuki", asphalt, paving, preview)


def higashi(preview):
    """StationBuilder.Higashi.cs HCfg: north loop x -11..15, z 50..70 with its way out west, south loop x 6..38, z -44..-17, the car park beside track 2."""
    m = Map(-20, -48, 92, 128, 1024, 1024, 7002)
    nl, na, ni = m.rect(-11, 15, 50, 70), m.rect(-20, -11, 64, 70), m.rect(-4, 8, 56, 64); sl, si = m.rect(6, 38, -44, -17), m.rect(16, 28, -36, -24); cp, bk = m.rect(-16, 0, 11.5, 38), np.clip(m.rect(35, 62, 12, 34) + m.rect(59, 71, -42, -13), 0, 1); st = m.rect(-20, 4, -19, -12)
    asphalt = np.clip(nl + na + sl + cp + bk + st - ni - si, 0, 1); paving = np.clip(m.rect(-17, 33, 40, 76) + m.rect(4, 59, -46, -11) - nl - na - sl, 0, 1) * (1 - bk)
    m.lane(rounded(-7.5, 11.5, 53, 67, 4.0), asphalt * (1 - na), closed=True); m.lane([(-24, 67), (-3, 67)], asphalt, 0.9)
    m.lane(rounded(11, 33, -40, -20.6, 4.5), asphalt, closed=True); m.lane([(-24, -15.5), (4, -15.5)], asphalt * st, 0.8); m.lane([(-8, 12), (-8, 38)], asphalt * cp, 0.8)
    for x, z in ((-10, 58), (-9.8, 53.4), (18, -18.6), (30, -18.6), (-13.2, 16), (-13.2, 30), (-2.6, 24)): m.drops(x, z, 0.35, 0.35, 12, asphalt)
    m.patch(9.0, 11.2, 50, 57.6, -0.12, asphalt); m.patch(24, 31, -43.4, -42.2, -0.13, asphalt); m.patch(-14.6, -10, 20.4, 22, 0.08, asphalt)
    for x, z in ((-11, 50), (15, 50), (15, 70), (6, -44), (38, -44), (6, -17), (38, -17), (-16, 11.5), (0, 11.5), (0, 38), (-16, 38)): m.corner(x, z, 2.4, asphalt)
    m.kerb([(-11, 64), (-11, 50), (15, 50), (15, 70), (-20, 70)], asphalt, w=0.45); m.kerb(m.box(-4, 8, 56, 64), asphalt, True); m.kerb(m.box(6, 38, -44, -17), asphalt, True, 0.45); m.kerb(m.box(16, 28, -36, -24), asphalt, True); m.kerb(m.box(-16, 0, 11.5, 38), asphalt, True, 0.5)
    m.kerb([(-17, 76), (33, 76)], paving, w=0.5); m.kerb([(33, 42), (33, 76)], paving, w=0.6); m.kerb([(-17, 40), (23.6, 40)], paving, w=0.5); m.kerb([(4, -46), (59, -46)], paving, w=0.6); m.kerb([(4, -46), (4, -20)], paving, w=0.6)
    mid = (26.8, 43.6); m.path([(26.8, 40), (26.8, 50), (24.5, 60), (24.5, 74.5)], 1.4, paving)
    for q in ((-13.6, 47), (-13.6, 58), (21, 41.6), (10, 47), (31.5, 60)): m.path([mid, q], 1.0, paving, 0.7)
    m.path([(-15, 73.4), (31, 73.4)], 1.1, paving, 0.8)
    m.path([(52.2, -35), (52.2, -44.6)], 1.4, paving); m.path([(52.2, -38.5), (39.5, -30), (39.5, -20)], 1.0, paving, 0.7); m.path([(52.2, -38), (58, -34)], 1.0, paving, 0.7)
    for x, z, sx, sz, n in ((26.8, 44.5, 1.8, 1.6, 40), (21.6, 41.9, 1.2, 0.6, 20), (-13.2, 57, 0.9, 1.8, 25), (52.2, -38, 1.8, 1.4, 35), (57.4, -37.6, 0.7, 0.9, 15)): m.gum(x, z, sx, sz, n, paving)
    for x, z, r in ((21.3, 42.4, 0.30), (22.6, 42.0, 0.22), (56.4, -37.9, 0.28), (-13.4, 55.4, 0.24), (49.0, -38.4, 0.22)): m.spill(x, z, r, paving)
    m.patch(16.4, 19.4, 44.0, 46.4, 0.07, paving, False); m.patch(44, 46.6, -43.8, -41.6, -0.06, paving, False)
    m.save("PlazaWear_Higashi", asphalt, paving, preview)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--preview"); a = ap.parse_args()
    iwatsuki(a.preview); higashi(a.preview)
