"""wall_build.py - how a wall becomes a mesh (owner: buildings F2; used by walls.py only). Contracts: Design/AssetQuality/buildings/MODULES.md.

emit()      one wall with its openings, its gable, its joints as ONE welded piece: a constrained Delaunay triangulation, no bands. Bands between window heads and sills
            gave every strip its own chart in the lightmap (IwLightmapUv.cs) and with it steps of brightness across the wall.
Climate     what the weather does to a point of a wall: how much rain reaches it (eaves, balconies and hoods are found in the mesh itself), how damp it stays (compass,
            foot of the wall, a neighbour close by), for the vertex colours that Iwatsuki/House Wall reads (research F2 4.1).
"""
import math
import random

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import wlib

from .core import CTX, Fa, newell, own_rng, seed_of
from .wall_looks import FINISH, TONES

SEAL, GAP = 125, TONES["Gap"][0]
NONE = dict(size=(1.0, 1.0), trim=None)         # a wall of a material that is no wall look (louvres, white sheet of a landmark): metres on it, no joints, no weather


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a) if b != a else float(x >= a))); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ the weather on a wall
class Climate:
    """Of the building in work (CTX). mbs: the meshes whose roofs, balconies and hoods keep the rain off."""

    def __init__(self, mbs):
        self.rot = (CTX.xf[0] if CTX.xf else 0.0) + ((CTX.fill or {}).get("extra_rot", 0.0) or 0.0); self.down = []; self.sheds = {}; r = own_rng("wall green")
        self.green = 1.0 if r.random() < 0.28 else 0.45 + 0.3 * r.random()          # algae: one house in four has it (F2 4.2)
        for m in {id(q): q for q in mbs if q is not None}.values():
            for f in m.F:
                p = [m.V[i] for i in f]
                if len(p) >= 3 and max(q[2] for q in p) > 1.9:
                    n = newell(p)
                    if n[2] < -0.6:
                        x, y = [q[0] for q in p], [q[1] for q in p]
                        if (max(x) - min(x)) * (max(y) - min(y)) > 0.02:
                            self.down.append(p)

    def bearing(self, n):
        c, s = math.cos(self.rot), math.sin(self.rot); return math.degrees(math.atan2(n[0] * c - n[1] * s, n[0] * s + n[1] * c)) % 360.0

    def side(self, n, at):
        """(rain, damp) of a side of the house: driving rain and algae come from the north and east here (F2 0.3), and a gap of a metre never dries."""
        k = tuple(round(q, 2) for q in (*n[:2], at[0], at[1]))
        if k not in self.sheds:
            a = math.radians(self.bearing(n)); north, east = math.cos(a), math.sin(a); rain = 0.80 + 0.20 * north + 0.04 * east; damp = 0.20 + 0.40 * max(0.0, north) - 0.10 * max(0.0, -north)
            c, s = math.cos(self.rot), math.sin(self.rot); x, y = at[0] * c - at[1] * s + CTX.xf[1], at[0] * s + at[1] * c + CTX.xf[2]; nx, ny = n[0] * c - n[1] * s, n[0] * s + n[1] * c
            if any(house_at(x + nx * t, y + ny * t) for t in (0.5, 1.1, 1.8)):
                rain *= 0.7; damp += 0.20
            self.sheds[k] = (rain, damp)
        return self.sheds[k]

    def covers(self, F):
        """What sticks out over facade F: [(from, to, height, nearest and farthest distance from the wall)]"""
        out = []
        for p in self.down:
            d = [(q[0] - F.o[0]) * F.n[0] + (q[1] - F.o[1]) * F.n[1] for q in p]
            if min(d) > 1.6 or max(d) < 0.12:
                continue
            a = [(q[0] - F.o[0]) * F.r[0] + (q[1] - F.o[1]) * F.r[1] for q in p]
            if max(a) > 0 and min(a) < F.L:
                out.append((min(a), max(a), min(q[2] for q in p), max(min(d), 0.0), max(d)))
        return out

    @staticmethod
    def depth(covers, a, z):
        """[(height, depth)] of the covers over the point (a, z) of the wall: parts one behind the other and at about one height count as one."""
        c = sorted((q for q in covers if q[0] - 0.01 <= a <= q[1] + 0.01 and q[2] > z + 0.02), key=lambda q: (q[2], q[3])); out = []
        while c:
            z0 = c[0][2]; lot = sorted((q for q in c if q[2] < z0 + 0.45), key=lambda q: q[3]); c = [q for q in c if q[2] >= z0 + 0.45]; k = 0.0
            for q in lot:
                if q[3] <= k + 0.15:
                    k = max(k, q[4])
            if k > 0.15:
                out.append((z0, k))
        return out

    def at(self, F, covers, a, z, side):
        """(rain, damp) of a point."""
        rain = 1.0
        for zs, k in self.depth(covers, a, z):
            rain = min(rain, smooth(1.2 * k, 1.8 * k + 0.3, zs - z) if k < 1.6 else 0.0)
        edge = smooth(0.9, 0.1, min(a, F.L - a)); foot = smooth(1.3, 0.1, z)
        return max(0.0, min(1.0, rain * (0.62 + 0.38 * edge) * side[0])), max(0.0, min(1.0, self.green * (side[1] * (0.62 + 0.55 * foot) + 0.10 * foot + 0.08 * edge)))


LAYOUT, HOUSES = {}, []


def layout():
    if not LAYOUT:
        LAYOUT.update(wlib.load_layout())
    return LAYOUT


def house_at(x, y):
    """Does a house of the layout stand on this place of the world?"""
    if not HOUSES:
        HOUSES.append(None)
        for b in layout()["buildings"]:
            if b.get("zone") == "core" and b["type"] != "canopy":
                t = math.radians(180 - b["facing"]); HOUSES.append((b["center"][0], b["center"][1], math.cos(t), math.sin(t), b["size"][0] / 2, b["size"][1] / 2))
    for h in HOUSES[1:]:
        dx, dy = x - h[0], y - h[1]
        if abs(dx) + abs(dy) < 30 and abs(dx * h[2] + dy * h[3]) < h[4] and abs(-dx * h[3] + dy * h[2]) < h[5]:
            return True
    return False


# ------------------------------------------------------------------------------------------------ age
def house_age():
    """Age of the walls of the building in work, 0 new or repainted ... 1 neglected (F2 table 5, row 12: 50 % new or repainted, 35 % middle, 12 % old, 3 % neglected)."""
    if "wall_age" not in CTX.notes:
        r = own_rng("wall age"); x = r.random(); new, old = {"s40": (0.34, 0.80), "s50": (0.42, 0.84), "h1": (0.48, 0.88), "h10": (0.52, 0.95), "r1": (1.0, 1.0)}.get(CTX.era, (0.45, 0.86))
        CTX.notes["wall_age"] = r.uniform(0.06, 0.24) if x < new else r.uniform(0.30, 0.52) if x < old else r.uniform(0.60, 0.80) if x < old + 0.8 * (1 - old) else r.uniform(0.90, 1.0)
    return CTX.notes["wall_age"]


# ------------------------------------------------------------------------------------------------ the picture on the wall
# How far a wall may be moved along its picture without breaking its pattern (None: anywhere), and what must fit a whole number of times between two corners.
STEP = {"SmallTile": 0.151667, "BrickBoard": 0.2275, "Corrugated": 0.608, "Kakunami": 0.78, "Spandrel": 0.228, "Tile45": 0.1, "Nicho": 0.235, "Alc": 0.6, "Yakisugi": 0.151667, "Concrete": 1.8}
WHOLE = {"Tile45": (0.1, 0.05), "Nicho": (0.235, 0.07), "Kakunami": (0.13, None), "Corrugated": (0.076, None), "Spandrel": (0.228, None), "Yakisugi": (0.151667, None)}


class Lay:
    """u, z of a wall -> metres on its picture."""

    def __init__(self, finish, L, z0, z1, *key):
        r = random.Random(seed_of(CTX.bid, "lay", *key)); p = WHOLE.get(finish, (None, None)); s = STEP.get(finish); h = FINISH.get(finish, NONE)["size"][1]
        self.sx = max(1, round(L / p[0])) * p[0] / L if p[0] and L > 4 * p[0] else 1.0; self.sz = max(1, round((z1 - z0) / p[1])) * p[1] / (z1 - z0) if p[1] and z1 - z0 > 4 * p[1] else 1.0
# near 0: a player keeps these numbers in 16 bits, steps of 8 mm from 8 m on (IwMeshTrim); the shader's _Cell tells one wall from the next, not a large offset
        half = L * self.sx / 2; self.u0 = (r.randint(-3, 3) * max(1, round(0.8 / s)) - round(half / s)) * s if s else r.uniform(-3, 3) - half if finish else 0.0
        self.v0 = (r.randint(-1, 1) - round((z1 - z0) * self.sz / 2 / h)) * h if finish else z0; self.z0 = z0

    def uv(self, u, z):
        return (u * self.sx + self.u0, (z - self.z0) * self.sz + self.v0)


# ------------------------------------------------------------------------------------------------ joints
def joints(w, finish):
    """Upright joints of a wall as places along it: boards of 3.03 m, in line with the edges of openings where there are any (F2 2.3); tiles and concrete every 3 to 4 m."""
    most = {"board": 3.03, "tile": 4.0, "concrete": 0.0}.get(FINISH.get(finish, NONE)["trim"], 0.0)
    if not most or w.L < most * 0.75:
        return []
    out, at, r = [], 0.0, random.Random(seed_of(CTX.bid, "joint", round(w.a[0], 2), round(w.a[1], 2), round(w.z0, 2))); edge = 0.016 if FINISH.get(finish, NONE)["trim"] == "board" else 0.10
    lines = sorted({round(x, 3) for h in w.holes if h[1] - h[0] > 0.45 for x in (h[0] - edge, h[1] + edge) if 0.35 < x < w.L - 0.35})
    clear = lambda x: not any(h[0] - edge * 0.5 < x < h[1] + edge * 0.5 for h in w.holes)          # noqa: E731
    while w.L - at > most:
        near = [x for x in lines if at + 0.9 < x <= at + most and clear(x)]; free = [x for x in (at + most - 0.05 * i for i in range(40)) if clear(x) and x < w.L - 0.30]
        x = near[-1] if near and (w.L - near[-1] > 0.4) else (free[0] if free else at + most)
        if FINISH.get(finish, NONE)["trim"] == "tile" and not near:
            x = at + (w.L - at) / math.ceil((w.L - at) / most)
        out.append(x); at = x
    if out and w.L - out[-1] < 0.35:
        out.pop()
    del r
    return out


def levels(w, finish):
    """Level joints of panels and tiles: one per storey, moved to where it meets the fewest openings."""
    if FINISH.get(finish, NONE)["trim"] not in ("tile", "alc") or w.z1 - w.z0 < 4.0:
        return []
    n = max(2, round((w.z1 - w.z0) / 2.95)); out = []
    for i in range(1, n):
        z = w.z0 + (w.z1 - w.z0) * i / n; best = min((z + d for d in (0, 0.15, -0.15, 0.3, -0.3, 0.45, -0.45, 0.6, -0.6)), key=lambda q: (sum(h[1] - h[0] for h in w.holes if h[2] - 0.04 < q < h[3] + 0.04), abs(q - z)))
        out.append(best)
    return out


# ------------------------------------------------------------------------------------------------ one wall
def face_of(w):
    """The facade of a pending wall."""
    return Fa((w.a[0], w.a[1], 0.0), w.d, (w.d[1], -w.d[0], 0.0), w.L)


def emit(w, finish, tone, climate, age, gable=None, foot=False):
    """Writes a wall into its mesh. gable: (index of the face, [(u, z)] x 3) of a triangle on top of it that is taken in. foot: it stands on the drip strip of the foundation.
    Returns the heights of its corners at its two ends (for the chamfer beside it)."""
    F = face_of(w); lay = Lay(finish, w.L, w.z0, w.z1, round(w.a[0], 2), round(w.a[1], 2), round(w.z0, 2)); w.lay = lay; trim = FINISH.get(finish, NONE)["trim"]; top = max([w.z1] + [z for _, z in gable[1]] if gable else [w.z1])
    P, E = [], []

    def ring(q):
        b = len(P); P.extend(q); E.extend((b + i, b + (i + 1) % len(q)) for i in range(len(q)))

    ring([(0, w.z0), (w.L, w.z0), (w.L, w.z1), (0, w.z1)]); holes = [h for h in w.holes if h[1] - h[0] > 1e-4 and h[3] - h[2] > 1e-4]
    for h in holes:
        ring([(max(0, h[0]), max(w.z0, h[2])), (min(w.L, h[1]), max(w.z0, h[2])), (min(w.L, h[1]), min(w.z1, h[3])), (max(0, h[0]), min(w.z1, h[3]))])
    if gable:
        ring(gable[1])
    seal = []; hw = 0.005 if trim == "board" else 0.006
    for x in joints(w, finish):
        seal.append((x - hw, x + hw, w.z0, top))
    for z in levels(w, finish):
        seal.append((0.0, w.L, z - 0.006, z + 0.006))
    if trim == "board":                                     # the sealant round every window and door
        for h in holes:
            if h[3] - h[2] > 0.3 and h[1] - h[0] > 0.3:
                seal.append((max(0.001, h[0] - 0.009), min(w.L - 0.001, h[1] + 0.009), max(w.z0, h[2] - 0.009), min(w.z1, h[3] + 0.009)))
    gap = [(0.0, w.L, w.z0, w.z0 + 0.026)] if foot and trim in ("board", "metal") else []      # boards end over the drip strip: a dark gap, 14 mm of it to be seen
    for q in seal + gap:
        ring([(q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3])])

    # points inside, only for the weather: where the dry band under a cover ends, near corners, near the ground
    side = climate.side(F.n, F.P(w.L / 2, 0)); cov = climate.covers(F); pts = []
    main = max(climate.depth(cov, w.L / 2, w.z1 - 0.3) or [(w.z1, 0.0)], key=lambda q: q[1]); zs, k = main if main[0] > w.z1 - 0.7 else (w.z1, 0.0)
    rows = [zs - 1.2 * k, zs - 1.5 * k - 0.15, zs - 1.8 * k - 0.3] if k > 0.15 else []; z = (rows[-1] if rows else w.z1) - 1.5
    if w.z0 < 1.0:
        rows.append(max(w.z0 + 0.3, 1.0))
    while z > max(w.z0, 1.0) + 0.7:
        rows.append(z); z -= 1.6
    n = max(1, round((w.L - 0.9) / 2.2)); cols = [0.45 + (w.L - 0.9) * i / n for i in range(n + 1)] if w.L > 1.6 else []
    pts += [(u, z) for u in cols for z in rows]
    for a0, a1, zc, d0, d1 in cov:
        if d1 > 0.28 and a1 - a0 > 0.5 and w.z0 + 0.3 < zc < w.z1 - 0.75 and (a0 > 0.2 or a1 < w.L - 0.2 or zc < zs - 1.2):
            pts += [(u, z) for u in (a0 - 0.22, a0 + 0.06, (a0 + a1) / 2, a1 - 0.06, a1 + 0.22) for z in (zc - 0.02, zc - 1.2 * d1, zc - 1.8 * d1 - 0.3)]
    blocks = holes + seal + gap; kept = []
    for u, z in pts if finish else ():
        if not (0.12 < u < w.L - 0.12 and w.z0 + 0.12 < z < w.z1 - 0.12) or any(h[0] - 0.10 < u < h[1] + 0.10 and h[2] - 0.10 < z < h[3] + 0.10 for h in blocks) or any(abs(u - q[0]) + abs(z - q[1]) < 0.35 for q in kept):
            continue
        kept.append((u, z))
    P += kept

    V, _, T, *_ = delaunay_2d_cdt([Vector(p) for p in P], E, [], 0, 1e-5); V = [(v.x, v.y) for v in V]; num = []
    colour = {}

    def col(i, which):
        if i not in colour:
            colour[i] = climate.at(F, cov, max(0.0, min(w.L, V[i][0])), V[i][1], side)
        r, d = colour[i]; return (r, d, age, {"seal": tone + SEAL, "gap": GAP, "": tone}[which] / 255.0)

    def inside(p, q):
        return q[0] < p[0] < q[1] and q[2] < p[1] < q[3]

    tri = gable[1] if gable else None; reuse = gable[0] if gable else None; mb = w.mb
    for f in T:
        f = list(f); c = (sum(V[i][0] for i in f) / len(f), sum(V[i][1] for i in f) / len(f))
        if not ((0 < c[0] < w.L and w.z0 < c[1] < w.z1) or tri and in_triangle(c, tri)) or any(inside(c, h) for h in holes):
            continue
        a = sum(V[f[i]][0] * V[f[(i + 1) % len(f)]][1] - V[f[(i + 1) % len(f)]][0] * V[f[i]][1] for i in range(len(f)))
        if abs(a) < 1e-9:
            continue
        if a < 0:
            f.reverse()
        which = "gap" if any(inside(c, h) for h in gap) else "seal" if any(inside(c, h) for h in seal) else ""
        pts3 = [F.P(*V[i]) for i in f]; uv = [lay.uv(*V[i]) for i in f]; cc = [col(i, which) for i in f]
        if reuse is not None and len(f) == 3:              # the gable's own face takes the first triangle, so no face has to be removed
            for i, p in zip(mb.F[reuse], pts3):
                mb.V[i] = p
            mb.UV[reuse] = uv; reuse, k = None, reuse
        else:
            mb.poly(pts3, w.mat, uv); k = len(mb.F) - 1
        if finish:
            mb.C[k] = cc
    num = [sorted({round(z, 5) for u, z in V if abs(u - e) < 2e-3 and w.z0 - 1e-4 <= z <= w.z1 + 1e-4}) for e in (0.0, w.L)]
    return num


def in_triangle(p, t):
    s = [(t[(i + 1) % 3][0] - t[i][0]) * (p[1] - t[i][1]) - (t[(i + 1) % 3][1] - t[i][1]) * (p[0] - t[i][0]) for i in range(3)]; return all(q > 0 for q in s) or all(q < 0 for q in s)
