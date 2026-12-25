"""wall_stains.py - what water, steel, cracks and painters leave on a wall in ONE place (owner: buildings F2; called by walls.flush_walls, F2 4.2 and 4.3). Decals of Bldg_WStain in CTX.dec.

The shader Iwatsuki/House Wall draws what lies evenly on a wall: clouds, algae, splashes, bleaching. Here is what has a cause at a known place: rain that leaves a window sill at its two ends,
the lip of a flat roof, a hood, a bracket; a crack that starts at the corner of an opening; a patch where something was taken down. Every stain begins at its cause and ends at the next thing
below it (opening, roof, end of the wall), and where no rain comes there is none.
Others ask for a stain with CTX.notes.setdefault("stains", []).append((F, a, z, width, what)): F facade, a middle of the cause, z its lower edge, what = a key of WHAT."""
import random

from .core import CTX, FILL, M, T, dot, frect, own_rng, rect_uv, seed_of
from .wall_looks import RENDER, STAIN, TONES
from . import wall_build
from .wall_build import smooth

M("IW_Bldg_WStain_WallMarks", (1, 1, 1), T("WStain"), None, 0.08, transparent=1.0, extra={"shader": "Iwatsuki/WallMark"}, note="stains with a cause: runs, cracks, patches (bldg/wall_stains.py); tint and strength in the vertex colours")

DUST, SOOT, RUST, GREASE, LIME, MOSS = (50, 46, 39), (34, 32, 30), (118, 66, 36), (40, 31, 21), (206, 203, 194), (62, 66, 38)
# what a foreign part may ask for: (colour, strength 0..1, length in metres of a run at age 1, needs rain)
WHAT = {"water": (DUST, 0.55, 0.9, True), "hood": (SOOT, 0.45, 0.6, False), "soot": (SOOT, 0.70, 0.6, False), "grease": (GREASE, 0.80, 0.9, False), "bracket": (RUST, 0.75, 0.6, True), "rust": (RUST, 0.85, 0.8, True),
        "overflow": (LIME, 0.60, 1.2, False), "lime": (LIME, 0.65, 0.8, False), "drain": (MOSS, 0.60, 0.4, False)}


class Sheet:
    """The stains of one facade F: cuts them at what lies below, keeps them inside the wall."""

    def __init__(self, F, walls, covers, tone):
        self.F, self.walls, self.covers, self.n = F, walls, covers, 0; c = TONES[tone][1][2] if tone else (170, 168, 160); self.wall = c; self.dark = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] < 95
        self.holes = [(h[0] + u, h[1] + u, h[2], h[3]) for w, u in walls for h in w.holes]; self.low = min(w.z0 for w, _ in walls)

    def put(self, cell, a0, a1, z0, z1, colour, strength, d, flip=(False, False), cut=True):
        """Cell of the picture on [a0, a1] x [z0, z1]; cut: it begins at z1 and ends at the first thing below."""
        if strength < 0.05 or a0 < 0.01 or a1 > self.F.L - 0.01:
            return False
        x, y, w, h = STAIN[cell][:4]; u0, v0, u1, v1 = (x + 1.5) / 1024, 1 - (y + h - 1.5) / 1024, (x + w - 1.5) / 1024, 1 - (y + 1.5) / 1024; low = max(z0, self.low + 0.004)
        if cut:
            low = max([low] + [q[3] + 0.03 for q in self.holes if q[0] < a1 and q[1] > a0 and q[3] < z1 - 0.02] + [q[2] for q in self.covers if q[0] < a1 and q[1] > a0 and q[2] < z1 - 0.05 and q[4] > 0.2])
        elif any(q[0] - 0.02 < a1 and q[1] + 0.02 > a0 and q[2] - 0.02 < z1 and q[3] + 0.02 > z0 for q in self.holes) or z0 < low - 1e-6:
            return False
        if z1 - low < 0.06:
            return False
        v0 = v1 - (v1 - v0) * (z1 - low) / (z1 - z0); f = (u1, v0, u0, v1) if flip[0] else (u0, v0, u1, v1); f = (f[0], f[3], f[2], f[1]) if flip[1] else f
        m = CTX.dec; self.n = (self.n + 1) % 4; frect(m, self.F, a0, a1, low, z1, d + 0.0012 * self.n, "IW_Bldg_WStain_WallMarks", rect_uv(f)); m.C[len(m.F) - 1] = [tuple(c / 255.0 for c in colour) + (min(1.0, strength),)] * 4; FILL["wall_stains"] = FILL.get("wall_stains", 0) + 1
        return True

    def run(self, r, a, z, width, length, colour, strength, d=0.009):
        """One run under a point: a picture of a run, or of a veil when the cause is wide."""
        if self.dark and colour in (DUST, SOOT):          # dirt is lighter than a black wall
            colour, strength = (142, 138, 128), strength * 0.55
        cell = "veil%d" % r.randrange(2) if width > 0.45 else "run%d" % r.randrange(5); w = width * (1.12 if width > 0.45 else 1.0)
        return self.put(cell, a - w / 2, a + w / 2, z - length, z, colour, strength, d, (r.random() < 0.5, False))


def _strength(climate, F, cov, a, z, side, age):
    """0 new or dry ... 1 the full rain of many years; a wall painted ten years ago has its first runs."""
    return climate.at(F, cov, a, z, side)[0] * smooth(0.04, 0.72, age)


def hang(todo, look, climate, age):
    """All stains of the building in work. todo: its walls with their openings; look: name of a wall look -> (finish, tone)."""
    if CTX.dec is None or not todo:
        return
    faces = {}
    for w in todo:                                          # walls in one plane are one facade
        if w.L > 0.6:
            faces.setdefault((round(w.d[0], 3), round(w.d[1], 3), round(w.a[0] * w.d[1] - w.a[1] * w.d[0], 2)), []).append(w)
    sheets = []
    for lot in faces.values():
        w0 = min(lot, key=lambda w: w.a[0] * w.d[0] + w.a[1] * w.d[1]); F = wall_build.face_of(w0); at = lambda w: (w.a[0] - w0.a[0]) * w0.d[0] + (w.a[1] - w0.a[1]) * w0.d[1]          # noqa: E731,B023
        F.L = max(at(w) + w.L for w in lot); top = max(lot, key=lambda w: w.z1 * w.L); name = next((n for n in TONES if n in str(top.mat)), None); cov = climate.covers(F); side = climate.side(F.n, F.P(F.L / 2, 0))
        s = Sheet(F, [(w, at(w)) for w in lot], cov, top.mat[len("IW_Bldg_W"):] if top.mat[len("IW_Bldg_W"):] in TONES else name); sheets.append((s, side)); r = random.Random(seed_of(CTX.bid, "stains", round(F.o[0], 2), round(F.o[1], 2), round(F.n[0], 2)))
        for w in lot:
            fin = look.get(w.mat, (None, 0))[0]; u0 = at(w)
            if fin:
                _openings(s, w, u0, fin, climate, cov, side, age, r); _top(s, w, u0, lot, climate, cov, side, age, r); _foot(s, w, u0, fin, age, r); _patch(s, w, u0, fin, age, r)
    for F, a, z, width, what in CTX.notes.pop("stains", []):
        colour, strong, length, rain = WHAT.get(what, WHAT["water"]); r = own_rng("asked stain", what, round(a, 2), round(z, 2), round(F.o[0], 2)); best = next(((s, side) for s, side in sheets if dot(s.F.n, F.n) > 0.99 and abs(dot([p - q for p, q in zip(F.o, s.F.o)], F.n)) < 0.03), None)
        if best is None:
            continue
        s, side = best; a += dot([p - q for p, q in zip(F.o, s.F.o)], s.F.r); k = 0.25 + 0.75 * smooth(0.1, 0.8, age)
        if rain:
            k *= _strength(climate, s.F, s.covers, a, z, side, age) ** 0.5
        if what == "drain":
            s.put("veil%d" % r.randrange(2), a - width / 2, a + width / 2, 0.0, 0.45, colour, strong * k, 0.0115, (r.random() < 0.5, True), cut=False)
        elif k > 0.12:
            s.run(r, a, z, max(0.12, width), length * (0.45 + 0.55 * k) * r.uniform(0.7, 1.2), colour, strong * k, 0.0115)


def _openings(s, w, u0, fin, climate, cov, side, age, r):
    for h in w.holes:
        a0, a1, z0, z1 = h[0] + u0, h[1] + u0, h[2], h[3]; q = [r.random() for _ in range(9)]
        if a1 - a0 < 0.3 or z0 < 0.55 or z1 - z0 < 0.25:
            continue
        k = _strength(climate, s.F, cov, (a0 + a1) / 2, z0 - 0.08, side, age)
        for i, (a, sg) in enumerate(((a0, 1), (a1, -1))):          # water leaves a sill at its ends
            if q[i] < 0.35 + 0.6 * k and k > 0.10:
                wd = 0.11 + 0.10 * q[2 + i]; s.run(r, a + sg * (0.01 + 0.03 * q[4 + i]), z0 - 0.045, wd, (0.30 + 0.75 * q[6 + i]) * (0.6 + 0.75 * k), DUST, (0.60 + 0.55 * k) * (0.7 + 0.5 * q[4 + i]))
        if q[8] < 0.55 * k and a1 - a0 > 0.6:
            s.run(r, (a0 + a1) / 2, z0 - 0.045, (a1 - a0) * 0.9, 0.35 + 0.4 * q[3], DUST, 0.18 + 0.38 * k, 0.0075)
        # cracks of the coat start at the corners of openings (F2 4.3), the older the wall the more; one in three was filled
        crack = {"Lysin": 0.42, "Stucco": 0.36, "Plaster": 0.42, "Roller": 0.22, "Blob": 0.22, "Concrete": 0.25}.get(fin, 0.0) * smooth(0.22, 0.80, age); e = r.random(); size = r.uniform(0.7, 1.25); right, up, fill = r.random() < 0.5, r.random() < 0.45, r.random() < 0.34
        if e < crack:
            cw, ch = STAIN["crack0"][4] * size, STAIN["crack0"][5] * size; x = a1 - 0.004 if right else a0 + 0.004 - cw; zc = z1 - 0.01 if up else z0 + 0.01 - ch; lum = 0.92 if r.random() < 0.6 else 1.08
            box = (x + (0.012 if right else -0.012), zc + (0.012 if up else -0.012)); s.put("fill0" if fill else "crack%d" % r.randrange(3), box[0], box[0] + cw, box[1], box[1] + ch, tuple(min(255, c * lum) for c in s.wall) if fill else DUST, 0.80 if fill else 0.62 + 0.35 * age, 0.0055, (not right, up), cut=False)


def _top(s, w, u0, lot, climate, cov, side, age, r):
    """Below the lip of a flat roof or a parapet: the longest runs of the town, at its joints."""
    if any(o is not w and o.z0 > w.z1 - 0.3 for o in lot) or w.z1 < 2.6 or w.L < 1.5:
        return
    a = r.uniform(0.2, 1.2)
    while a < w.L - 0.15:
        k = _strength(climate, s.F, cov, u0 + a, w.z1 - 0.15, side, age)
        if k > 0.15 and r.random() < 0.40 + 0.5 * k:
            wide = r.random() < 0.3; s.run(r, u0 + a, w.z1 - 0.01, r.uniform(0.5, 1.2) if wide else r.uniform(0.12, 0.26), (r.uniform(0.5, 1.1) if wide else r.uniform(0.5, 2.0)) * (0.7 + 0.9 * k), DUST, (0.42 if wide else 0.85) * (0.5 + 0.7 * k), 0.0075 if wide else 0.009)
        a += r.uniform(0.7, 2.6)


def _foot(s, w, u0, fin, age, r):
    """Zinc sheet rusts from its cut edge at the ground."""
    if fin != "Corrugated" or w.z0 > 0.9 or age < 0.42:
        return
    a = 0.0
    while a < w.L - 0.3:
        n = min(1.6, w.L - a)
        if r.random() < 0.35 + 0.6 * age:
            z = w.z0 + (0.03 if w.z0 > 0.05 else 0.0); s.put("foot%d" % r.randrange(2), u0 + a + 0.012, u0 + a + n - 0.012, z, z + r.uniform(0.16, 0.34) * (0.5 + 0.7 * age), RUST, 0.35 + 0.5 * age, 0.0055, (r.random() < 0.5, False), cut=False)
        a += n


def _patch(s, w, u0, fin, age, r):
    """A field painted later, a little off in colour: where an air conditioner, a sign, a pipe was."""
    q = [r.random() for _ in range(8)]
    if fin not in RENDER or q[0] > 0.06 + 0.22 * smooth(0.25, 0.8, age) or w.L < 2.5:
        return
    bw, bh = 0.45 + 0.9 * q[1], 0.35 + 0.9 * q[2]; f = 0.90 if q[3] < 0.55 else 1.07; c = tuple(max(0, min(255, v * (f + 0.03 * (q[4] - 0.5)))) for v in s.wall)
    for t in (q[5], (q[5] + 0.33) % 1, (q[5] + 0.66) % 1):
        a = u0 + 0.4 + t * max(0.0, w.L - 0.8 - bw); z = max(w.z0 + 0.3, min(w.z1 - bh - 0.3, 0.7 + 3.4 * q[6]))
        if s.put("patch%d" % (q[7] < 0.5), a, a + bw, z, z + bh, c, 0.85, 0.004, (q[1] < 0.5, q[2] < 0.5), cut=False):
            return
