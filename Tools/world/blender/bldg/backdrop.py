"""backdrop.py - the far town: every house round the walkable quarter and across the railway, from one material (IW_Bldg_FacadeTown, shader Iwatsuki/Far Town) and one picture
(backdrop_cells.py). What a house is (storeys, form, roof, wall, tones, ring) is decided for the whole town at once in backdrop_kit.plan(); this module builds it: volumes with roofs
that join, openings by floor and compass, balconies, eaves, and in the vertex colour the paint, the lamp behind each window and the light of the street lamps.
Numbers: Design/AssetQuality/buildings/research/F6_F9_F11_blocks_stations_far.md (F9). Contracts: MODULES.md."""
import math
import random

import backdrop_cells as cells
import backdrop_kit

from .core import CTX, Corner, M, T, Fa, seed_of
from .signs import SIGNS, sign_quad, text_board

TOWN = "IW_Bldg_FacadeTown"
for _n in ("", "_Night"):
    M(TOWN + _n, (1, 1, 1), T("FacadeTown"), None, 0.14, emission=(0.025, 0.025, 0.025), emissionTex=T("FacadeTown", "Emission"), finish=None,
      note="every house of the far town: walls, roofs, openings; paint and lamps in the vertex colour" + (" (night state)" if _n else ""),
      extra={"shader": "Iwatsuki/Far Town", "props": {"_Night": 1 if _n else 0, "_LampGain": 30, "_StreetGain": 7, "_GlassGloss": 0.9, "_Mottle": 0.10, "_Streak": 0.14, "_MirrorFront": 0.13, "_MirrorEdge": 0.6,
                                                       "_MirrorPower": 3, "_Across": 12, "_TownNoise": "Assets/Iwatsuki/Art/Textures/Town/Town_Noise.png"}})

PLAN = {}       # backdrop_kit.plan(): what every house of the far town is
FRAMES = (((0.93, 0.93, 0.91), 0.30), ((0.70, 0.71, 0.71), 0.30), ((0.36, 0.29, 0.23), 0.22), ((0.13, 0.13, 0.13), 0.10), ((0.84, 0.80, 0.70), 0.08))      # white, plain aluminium, bronze, black, ivory
DOORS = ((0.30, 0.20, 0.14), (0.42, 0.29, 0.19), (0.20, 0.17, 0.15), (0.55, 0.42, 0.29), (0.44, 0.45, 0.46), (0.23, 0.28, 0.30), (0.34, 0.16, 0.13))
SHEET = ((0.62, 0.63, 0.63), (0.72, 0.70, 0.64), (0.46, 0.44, 0.40), (0.50, 0.56, 0.60), (0.66, 0.68, 0.66))                       # shutters, sheet metal
TRIM = ((0.90, 0.89, 0.86), (0.82, 0.80, 0.74), (0.50, 0.44, 0.37), (0.36, 0.33, 0.30), (0.62, 0.63, 0.63), (0.30, 0.30, 0.31))   # fascia, gutters, balcony caps
SOFFIT = (0.80, 0.79, 0.75)
HUES = ((0, 0.34), (1, 0.22), (2, 0.05), (3, 0.22), (4, 0.07), (5, 0.05), (6, 0.03), (7, 0.02))      # Hue() of the shader: 6 of 10 warm, a quarter neutral, a tenth cool
STEPS = ((0, 0.14), (1, 0.36), (2, 0.34), (3, 0.16))                                                 # strength 0.16 / 0.36 / 0.76 / 1.36
_pick = backdrop_kit.pick
_count = backdrop_kit.count


def _mul(c, k):
    return tuple(min(1.0, max(0.0, x * k)) for x in c)


class _House:
    """The house in work: its meshes, paints, the facades and the openings that wait for their lamps."""

    def __init__(s, mb, b, e):
        s.mb, s.kit, s.b, s.e = mb, CTX.kit, b, e; s.r = random.Random(seed_of(b["id"], "v6 build")); r = s.r; s.W, s.D = b["size"]; s.ring = e["ring"]
        s.fine = s.ring == 0; s.wallc, s.roofc = e["tone"], e["roof_tone"]; s.frame = _pick(r, FRAMES if e["fam"] != "dark" else FRAMES[1:4]); s.trim = r.choice(TRIM)
        s.door, s.sheet = r.choice(DOORS), r.choice(SHEET); s.cell = e["wall"]; s.open, s.decks = [], {}; s.recess = e["kind"] == "flats" or e["wall"] in ("tile", "concrete") or r.random() < 0.12
        s.bear = [(e["facing"] + q) % 360 for q in (0, -90, 180, 90)]; s.lamp = None; s.two = None
        if r.random() < 0.24 and e["seen"] & 1:
            s.lamp = r.uniform(0.1, 0.9) * s.W                       # a street lamp stands before this front
        if e["kind"] in ("house", "shophouse") and s.cell in ("render", "lap", "block") and r.random() < 0.30:       # another material on the ground floor
            t = r.choice((0.80, 0.88, 1.08)); s.two = (r.choice(("render", "lap", "block", "tile")), _mul(s.wallc, t) if r.random() < 0.6 else backdrop_kit.WALL_TONES["mid"][r.randrange(7)])

    # -------------------------------------------------------------------------------------------- polygons
    def face(s, pts, cell, uvs, paint, a=0.0, mb=None):
        """Polygon with ready uv; a: one alpha for all corners or one per corner."""
        al = a if isinstance(a, (list, tuple)) else [a] * len(pts); (mb or s.mb).poly(pts, TOWN, [Corner(q, (*paint, x)) for q, x in zip(uvs, al)])

    def plain(s, pts, paint, a=0.0, mb=None):
        u0, v0, u1, v1 = cells.uv(cells.PLAIN, 8); s.face(pts, None, [((u0 + u1) / 2, (v0 + v1) / 2)] * len(pts), paint, a, mb)

    def strip(s, F, L, R, cell, paint, top, uo, k, vo=0.0, glow=None, d=0.0):
        """Upright piece of a wall between two rows of points on its left and right edge [(a, z)], bottom to top: no point of a neighbour lies inside an edge."""
        u0, v0, du, dv, wm, hm = cells.metres(cell); vz = min(1.0, (hm - 0.02) / max(top, 0.01))

        def c(q):
            return F.P(q[0], q[1], d), (u0 + (uo + q[0] * k) * du, v0 + min(hm, (q[1] - vo) * vz) * dv), glow(q) if glow else 0.0
        i = j = 0
        while i < len(L) - 1 or j < len(R) - 1:
            left = j == len(R) - 1 or (i < len(L) - 1 and L[i + 1][1] - L[i][1] <= R[j + 1][1] - R[j][1] and L[i + 1][1] <= R[j + 1][1] + 1e-6)
            tri = [L[i], R[j], L[i + 1]] if left else [L[i], R[j], R[j + 1]]
            if i < len(L) - 1 and j < len(R) - 1 and abs(L[i][1] - R[j][1]) < 1e-6 and abs(L[i + 1][1] - R[j + 1][1]) < 1e-6:
                tri = [L[i], R[j], R[j + 1], L[i + 1]]; i += 1; j += 1
            elif left: i += 1
            else: j += 1
            q = [c(p) for p in tri]; s.face([x[0] for x in q], None, [x[1] for x in q], paint, [x[2] for x in q])

    def box(s, F, a0, a1, z0, z1, d0, d1, paint, faces="flrtb", cell=None, mb=None, a=0.0):
        """Box on a facade, faces: front, left, right, top, bottom, k = back. cell: picture of an opening on the front."""
        P = F.P; q = {"f": [P(a0, z0, d1), P(a1, z0, d1), P(a1, z1, d1), P(a0, z1, d1)], "l": [P(a0, z0, d0), P(a0, z0, d1), P(a0, z1, d1), P(a0, z1, d0)], "r": [P(a1, z0, d1), P(a1, z0, d0), P(a1, z1, d0), P(a1, z1, d1)],
                      "t": [P(a0, z1, d1), P(a1, z1, d1), P(a1, z1, d0), P(a0, z1, d0)], "b": [P(a0, z0, d0), P(a1, z0, d0), P(a1, z0, d1), P(a0, z0, d1)], "k": [P(a1, z0, d0), P(a0, z0, d0), P(a0, z1, d0), P(a1, z1, d0)]}
        for f in faces:
            if cell and f == "f":
                u0, v0, u1, v1 = cells.uv(cell); s.face(q[f], None, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], paint, a, mb)
            else:
                s.plain(q[f], paint if f != "b" else _mul(paint, 0.9), 0.0, mb)

    def roof(s, pts, cell, e0, paint=None, a0=None):
        """Roof plane: u along the eave (e0 = direction), v up the slope, cut where the picture ends."""
        from .core import cross, dot, newell, norm
        n = newell(pts); e = norm(e0); up = norm(cross(n, e)); U = [dot(p, e) for p in pts]; V = [dot(p, up) for p in pts]; u0, v0, du, dv, wm, hm = cells.metres(cell); mu, mv = min(U), min(V); paint = paint or s.roofc
        uo = s.r.uniform(0, max(0.0, wm - (max(U) - mu))); todo = [[(u - mu, v - mv, p) for u, v, p in zip(U, V, pts)]]

        def cut(poly, k, lim):
            lo, hi = [], []
            for x, y in zip(poly, poly[1:] + poly[:1]):
                (lo if x[k] <= lim else hi).append(x)
                if (x[k] - lim) * (y[k] - lim) < 0:
                    t = (lim - x[k]) / (y[k] - x[k]); m = (x[0] + (y[0] - x[0]) * t, x[1] + (y[1] - x[1]) * t, tuple(p + (q - p) * t for p, q in zip(x[2], y[2]))); lo.append(m); hi.append(m)
            return [q for q in (lo, hi) if len(q) > 2]
        for k, m in ((0, wm), (1, hm)):
            for g in range(1, 4):
                todo = [q for p in todo for q in (cut(p, k, g * m) if max(x[k] for x in p) > g * m + 0.05 else [p])]
        for p in todo:
            ku, kv = math.floor(min(x[0] for x in p) / wm + 0.02) * wm, math.floor(min(x[1] for x in p) / hm + 0.02) * hm
            s.face([x[2] for x in p], None, [(u0 + min(wm, max(0.0, x[0] - ku + (uo if ku == 0 else 0))) * du, v0 + min(hm, max(0.0, x[1] - kv)) * dv) for x in p], paint)

    # -------------------------------------------------------------------------------------------- openings
    def draw(s, kind):
        """Next variant of an opening: every house has its own order, so none comes twice before all were there."""
        d = s.decks.get(kind)
        if not d:
            n = cells.OPENINGS[kind][2]; d = s.decks[kind] = random.Random(seed_of(s.e["set"], kind, s.b["id"])).sample(range(n), n)
        return f"{kind}{d.pop()}"

    def lv(s, i):
        """How much of side i is built (backdrop_kit.LEVELS): 0 near ... 3 outline, 4 never seen."""
        return s.e["lev"][i] if i < 4 else s.ring

    def seen(s, i):
        return s.lv(i) < 4

    def wall(s, F, i, z0, z1, floor, holes, uo, cell, paint, a0=0.0, a1=None):
        """One storey of a facade; holes [(a0, a1, z0, z1)] are left open (only where the frames sit back in the wall)."""
        a1 = F.L if a1 is None else a1; k = min(1.0, 15.4 / F.L); name = f"{cell}_{'g' if floor == 0 else 'u'}"; h = z1 - z0
        glow = None
        if s.lamp is not None and i == 0 and s.lv(0) < 3 and z0 < 6:
            glow = lambda q: min(116.0, 120.0 * (1 + ((q[0] - s.lamp) ** 2 + (q[1] - 3.4) ** 2 * 0.8) / 7.0) ** -1.1) / 255.0
        L = [(a0, z0), (a0, z1)]; hs = sorted(q for q in holes if q[0] > a0 and q[1] < a1)
        if glow and not hs and F.L > 5 and a0 == 0.0:                       # a corner in the middle for the pool of light
            m = min(max(s.lamp, 1.5), F.L - 1.5); s.strip(F, L, [(m, z0), (m, z1)], name, paint, h, uo, k, z0, glow); L = [(m, z0), (m, z1)]
        for w0, w1, y0, y1 in hs:
            s.strip(F, L, [(w0, z0), (w0, y0), (w0, y1), (w0, z1)] if y0 > z0 + 0.02 else [(w0, z0), (w0, y1), (w0, z1)], name, paint, h, uo, k, z0, glow)
            if y0 > z0 + 0.02:
                s.strip(F, [(w0, z0), (w0, y0)], [(w1, z0), (w1, y0)], name, paint, h, uo, k, z0, glow)
            s.strip(F, [(w0, y1), (w0, z1)], [(w1, y1), (w1, z1)], name, paint, h, uo, k, z0, glow)
            L = [(w1, z0), (w1, y0), (w1, y1), (w1, z1)] if y0 > z0 + 0.02 else [(w1, z0), (w1, y1), (w1, z1)]
        s.strip(F, L, [(a1, z0), (a1, z1)], name, paint, h, uo, k, z0, glow)

    def opening(s, F, i, cell, a0, a1, z0, z1, room, paint=None, d=None, extra=True):
        """Notes an opening; emit() puts it on the wall once the lamps are given out. room: what lies behind it (living, sleeping, bath, stairs, entry, corridor, shop, office, none)."""
        s.open.append({"F": F, "i": i, "cell": cell, "a": (a0, a1), "z": (z0, z1), "room": room, "paint": paint or s.frame, "d": d, "code": None, "extra": extra})

    def lamps(s):
        """Which rooms have light on a summer evening at 18:40 and at 22:00: in most homes one or two windows, few at night."""
        size = lambda o: (o["a"][1] - o["a"][0]) * (o["z"][1] - o["z"][0]); kept = []
        for o in sorted(s.open, key=size, reverse=True):              # no window behind a door: the bigger opening stays
            if any(q["i"] == o["i"] and abs((q["d"] or 0) - (o["d"] or 0)) < 0.05 and q["F"].P(0, 0, 0) == o["F"].P(0, 0, 0) and min(q["a"][1], o["a"][1]) > max(q["a"][0], o["a"][0]) and min(q["z"][1], o["z"][1]) > max(q["z"][0], o["z"][0]) for q in kept): _count("openings left out")
            else: kept.append(o)
        ids = {id(o) for o in kept}; s.open = [o for o in s.open if id(o) in ids]
        r, by = s.r, {}; F = next((o["F"] for o in s.open if o["i"] == 0 and o["z"][0] < 2.6), None)
        if s.lamp is not None and s.lv(0) < 2 and F:                 # where the pool of light on the front comes from: a small tube lamp on the wall
            a = min(max(s.lamp, 0.6), F.L - 0.6); s.opening(F, 0, "bath0", a - 0.24, a + 0.24, 3.02, 3.13, "lamp", None, 0.16); s.box(F, a - 0.28, a + 0.28, 3.13, 3.19, 0.0, 0.18, (0.62, 0.63, 0.62), "flrtb")
        for o in s.open:
            by.setdefault(o["room"], []).append(o); o["ev"] = o["nt"] = False
        k = s.e["kind"]
        if k in ("house", "shophouse"):
            if r.random() < 0.80:
                want = [("living", 0.62), ("bath", 0.16), ("sleeping", 0.30), ("stairs", 0.10), ("entry", 0.30)]
                for q, p in want:
                    L = by.get(q, [])
                    if L and r.random() < p:
                        for o in r.sample(L, min(len(L), 1 if r.random() < 0.66 else 2)): o["ev"] = True
            if r.random() < 0.42:
                L = by.get(_pick(r, (("sleeping", 0.5), ("living", 0.25), ("bath", 0.15), ("stairs", 0.1))), [])
                if L: r.choice(L)["nt"] = True
            for o in by.get("shop", []):
                o["ev"] = r.random() < 0.4
            q = random.Random(seed_of(s.b["id"], "v6 lamps"))         # a side that people see is not dark in every second house
            for i in range(4):
                L = [o for o in s.open if o["i"] == i and o["room"] in ("living", "sleeping", "bath", "stairs")]
                if L and s.seen(i) and s.lv(i) < 3 and not any(o["ev"] for o in s.open if o["i"] == i) and q.random() < 0.62: q.choice(L)["ev"] = True
        elif k == "flats":
            for o in s.open:
                o["ev"], o["nt"] = (True, True) if o["room"] == "corridor" else (r.random() < {"entry": 0.0, "bath": 0.16}.get(o["room"], 0.42), r.random() < {"entry": 0.0, "bath": 0.08}.get(o["room"], 0.17))
        else:
            on = [r.random() < 0.5 for _ in range(6)]
            for o in s.open:
                f = min(5, int(o["z"][0] / 3.0)); o["ev"] = on[f] and r.random() < (0.75 if o["room"] in ("office", "shop") else 0.2); o["nt"] = r.random() < 0.05
        hue = {}
        for o in s.open:
            q = o["room"] if k in ("house", "shophouse") else (o["room"], round(o["a"][0]), round(o["z"][0])); q = "office" if k == "office" else q; hue.setdefault(q, (_pick(r, HUES), _pick(r, STEPS)))
            if o["room"] in ("shop", "office", "corridor"):
                hue[q] = (_pick(r, ((3, 0.6), (4, 0.4))), 2 if o["room"] == "corridor" else _pick(r, ((1, 0.5), (2, 0.5))))
            if o["room"] == "lamp": o["ev"] = o["nt"] = True; hue[q] = (3, 2)
            lit = o["ev"] or o["nt"]; num = hue[q][0] + 8 * hue[q][1] if lit else r.randrange(32); o["code"] = (128 + 32 * (o["ev"] + 2 * o["nt"]) + num) / 255.0
            if o["cell"][:3] in ("sas", "wid", "flo", "sma", "bat", "sli", "cas", "off", "sho"):
                _count("far windows"); _count("lit in the evening", o["ev"]); _count("lit at night", o["nt"])

    def holes(s, F, z0, z1):
        return [(*o["a"], *o["z"]) for o in s.open if o["F"] is F and o["d"] is None and s.lv(o["i"]) == 0 and s.recess and o["z"][0] >= z0 - 0.01 and o["z"][1] <= z1 + 0.01]

    def emit(s):
        for o in s.open:
            F, (a0, a1), (z0, z1), c = o["F"], o["a"], o["z"], o["paint"]; u0, v0, u1, v1 = cells.uv(o["cell"]); uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; q = lambda d: [F.P(a0, z0, d), F.P(a1, z0, d), F.P(a1, z1, d), F.P(a0, z1, d)]
            if s.lv(o["i"]) > 0 or o["d"] is not None:
                s.face(q(o["d"] if o["d"] is not None else 0.03), None, uv, c, o["code"]); continue
            if s.recess:                                             # back in the wall: head, jambs, sill
                d = -0.07; s.face(q(d), None, uv, c, o["code"]); w = _mul(s.wallc, 0.84)
                for A in ([F.P(a0, z0, 0), F.P(a0, z0, d), F.P(a0, z1, d), F.P(a0, z1, 0)], [F.P(a1, z0, d), F.P(a1, z0, 0), F.P(a1, z1, 0), F.P(a1, z1, d)], [F.P(a0, z1, d), F.P(a1, z1, d), F.P(a1, z1, 0), F.P(a0, z1, 0)]):
                    s.plain(A, w)
                if z0 > 0.3:
                    s.box(F, a0 - 0.02, a1 + 0.02, z0 - 0.045, z0 + 0.002, d, 0.045, _mul(c, 0.9), "ft" if z0 < 1.6 else "f")       # its top only where one looks down on it
                else:
                    s.plain([F.P(a0, z0, 0), F.P(a1, z0, 0), F.P(a1, z0, d), F.P(a0, z0, d)], _mul(s.wallc, 0.8))
            else:                                                    # aluminium frame before the boards, as most wooden houses have it
                s.face(q(0.035), None, uv, c, o["code"]); s.box(F, a0, a1, z0, z1, 0.0, 0.035, _mul(c, 0.8), "lr" + ("b" if z0 > 1.6 else "t" if z1 < 1.8 else ""))

    # -------------------------------------------------------------------------------------------- roofs
    def pitched(s, x0, x1, y0, y1, zt, kind, slope, along, over, front_only=None, verge=None):
        """Gable, hip or irimoya roof on the walls x0..x1, y0..y1 with their top at zt. along: ridge along "x" or "y"; over: overhang by side (front, right, back, left).
        Returns the height of the ridge. The gable walls are part of it."""
        t = 0.17 if s.ring < 2 else 0.14; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; tile = "roof_" + s.e["tile"]; over = [max(o, 0.04) for o in over]       # the board never lies in the plane of the wall
        if along == "x":
            lx, ly, R, o = (x1 - x0) / 2, (y1 - y0) / 2, lambda p: (cx + p[0], cy + p[1], p[2]), over; idx = (0, 1, 2, 3)
        else:
            lx, ly, R, o = (y1 - y0) / 2, (x1 - x0) / 2, lambda p: (cx - p[1], cy + p[0], p[2]), (over[1], over[2], over[3], over[0]); idx = (1, 2, 3, 0)
        zr = zt + slope * ly; of, or_, ob, ol = o; e = (1, 0, 0) if along == "x" else (0, 1, 0); f = (0, 1, 0) if along == "x" else (-1, 0, 0); m = lambda v: tuple(-q for q in v); low = zt - slope * max(of, ob) - t
        fascia = s.trim; sof = _mul(SOFFIT, 0.95)

        lv = [s.lv(i) for i in idx]                                  # what is seen of the front, the right side, the back and the left side of this roof

        def edge(p, q, k=0):                                         # board under the edge of the roof on side k
            if lv[k] > 3: return
            s.plain([R((p[0], p[1], p[2] - t)), R((q[0], q[1], q[2] - t)), R(q), R(p)], fascia)
        if kind == "gable":
            if of == 0 or ob == 0: pass
            zf, zb = zt - slope * of, zt - slope * ob; A, B, C, Dd = (-lx - ol, -ly - of, zf), (lx + or_, -ly - of, zf), (lx + or_, 0, zr), (-lx - ol, 0, zr); E_, G = (lx + or_, ly + ob, zb), (-lx - ol, ly + ob, zb)
            s.roof([R(p) for p in (A, B, C, Dd)], tile, e); s.roof([R(p) for p in (E_, G, Dd, C)], tile, m(e)); edge(A, B, 0); edge(E_, G, 2); edge(B, C, 1); edge(C, E_, 1); edge(G, Dd, 3); edge(Dd, A, 3)
            for sx, ov, k in ((1, or_, idx[1]), (-1, ol, idx[3])):   # gable wall, underside of the verge
                g = [(sx * lx, -ly * sx, zt), (sx * lx, ly * sx, zt), (sx * lx, 0, zr)]; u0, v0, du, dv, wm, hm = cells.metres(f"{s.cell}_u"); uo = s.r.uniform(0, max(0.0, wm - 2 * ly)); h = min(1.0, (hm - 0.05) / (zr - zt))
                s.face([R(p) for p in g], None, [(u0 + (uo + min(wm, (p[1] * sx + ly))) * du, v0 + (p[2] - zt) * h * dv) for p in g], s.wallc)
                if s.lv(k) < 2 and ov > 0.06:
                    x_, y_ = sx * (lx + ov), sx * lx
                    for q0, q1 in (((-ly - of, zf), (0, zr)), ((0, zr), (ly + ob, zb))):
                        P4 = [(y_, q0[0], q0[1] - t), (x_, q0[0], q0[1] - t), (x_, q1[0], q1[1] - t), (y_, q1[0], q1[1] - t)]; s.plain([R(p) for p in (P4[::-1] if sx > 0 else P4)], sof)
                if s.lv(k) < 2 and zr - zt > 0.9:
                    c = R((sx * (lx + 0.02), 0, zt + 0.55 * (zr - zt))); n = (sx, 0) if along == "x" else (0, sx); F = Fa((c[0] - 0.16 * -n[1], c[1] - 0.16 * n[0], c[2] - 0.16), (-n[1], n[0], 0), (n[0], n[1], 0), 0.32)
                    s.box(F, 0, 0.32, 0, 0.32, 0, 0.03, (0.6, 0.6, 0.58), "f", s.draw("vent"))
            ends = (-lx - ol, lx + or_); hips = []
        else:
            z_ = lambda q: zt - slope * q; o_ = min(of, or_, ob, ol); zo = z_(o_); xo0, xo1, yo0, yo1 = -lx - o_, lx + o_, -ly - o_, ly + o_; g = (0.0 if kind == "hip" else 0.42 * ly)          # g: half width of the small gable of an irimoya
            rl = max(0.02, lx - ly) if kind == "hip" else lx - ly + g + 0.0; rl = max(0.02, rl); hh = zt + slope * (ly - g); A, B, C, Dd = (xo0, yo0, zo), (xo1, yo0, zo), (xo1, yo1, zo), (xo0, yo1, zo)
            if kind == "hip":
                s.roof([R(p) for p in (A, B, (rl, 0, zr), (-rl, 0, zr))], tile, e); s.roof([R(p) for p in (C, Dd, (-rl, 0, zr), (rl, 0, zr))], tile, m(e)); s.roof([R(p) for p in (B, C, (rl, 0, zr))], tile, f); s.roof([R(p) for p in (Dd, A, (-rl, 0, zr))], tile, m(f))
            else:
                v = 0.30; a_, b_ = (rl, -g, hh), (rl, g, hh)
                for k in (1, -1):
                    s.roof([R(p) for p in ((k * xo0, k * yo0, zo), (k * xo1, k * yo0, zo), (k * rl, -k * g, hh), (k * (rl + v), -k * g, hh), (k * (rl + v), 0, zr), (-k * (rl + v), 0, zr), (-k * (rl + v), -k * g, hh), (-k * rl, -k * g, hh))], tile, e if k > 0 else m(e))
                    s.roof([R(p) for p in ((k * xo1, k * yo0, zo), (k * xo1, k * yo1, zo), (k * rl, k * g, hh), (k * rl, -k * g, hh))], tile, f if k > 0 else m(f))
                    s.plain([R(p) for p in ((k * rl, -k * g, hh), (k * rl, k * g, hh), (k * rl, 0, zr - 0.02))], _mul(s.wallc, 0.9)); edge((k * (rl + v), -k * g, hh), (k * (rl + v), 0, zr), 1 if k > 0 else 3); edge((k * (rl + v), 0, zr), (k * (rl + v), k * g, hh), 1 if k > 0 else 3)
                rl += v
            for k, (p, q) in enumerate(((A, B), (B, C), (C, Dd), (Dd, A))):
                edge(p, q, k)
            ends = (-rl, rl); hips = [(A, (-rl, 0, zr) if kind == "hip" else (-rl + 0.3, -g, hh)), (B, (rl, 0, zr) if kind == "hip" else (rl - 0.3, -g, hh)), (C, (rl, 0, zr) if kind == "hip" else (rl - 0.3, g, hh)), (Dd, (-rl, 0, zr) if kind == "hip" else (-rl + 0.3, g, hh))]; of = ob = or_ = ol = o_; zf = zb = zo
        # soffit: flat from the foot of the board to the wall
        q = [((-lx, -ly), (lx, -ly), of, zf, (0, -1), 0), ((lx, ly), (-lx, ly), ob, zb, (0, 1), 2)] + ([((lx, -ly), (lx, ly), or_, zo, (1, 0), 1), ((-lx, ly), (-lx, -ly), ol, zo, (-1, 0), 3)] if kind != "gable" else [])
        for p0, p1, ov, z, (nx, ny), k_ in q:
            if ov < 0.06 or lv[k_] > 1:
                continue
            w0 = ol if kind != "gable" else 0.0; dx, dy = (p1[0] - p0[0]), (p1[1] - p0[1]); n_ = math.hypot(dx, dy); dx, dy = dx / n_ * w0, dy / n_ * w0; z -= t
            s.plain([R((p0[0], p0[1], z)), R((p1[0], p1[1], z)), R((p1[0] + nx * ov + dx, p1[1] + ny * ov + dy, z)), R((p0[0] + nx * ov - dx, p0[1] + ny * ov - dy, z))], sof)
            if lv[k_] < 2:                                           # gutter before the board, a box of 90 mm
                a, b_ = (p0[0] + nx * ov - dx, p0[1] + ny * ov - dy), (p1[0] + nx * ov + dx, p1[1] + ny * ov + dy); zz = z + t - 0.02; k = 0.10; g_ = _mul(s.trim, 0.86) if s.trim[0] > 0.6 else _mul(s.trim, 1.25)
                P = lambda p, d, h: R((p[0] + nx * d, p[1] + ny * d, zz + h))
                s.plain([P(a, k, -0.09), P(b_, k, -0.09), P(b_, k, 0.0), P(a, k, 0.0)], g_); 
                if lv[k_] < 1: s.plain([P(a, 0, -0.09), P(b_, 0, -0.09), P(b_, k, -0.09), P(a, k, -0.09)], _mul(g_, 0.7))
        if s.ring == 0 or s.ring == 1 and s.e["tile"] == "kawara":   # ridge and hips
            big = s.e["tile"] == "kawara"; w, h = (0.15, 0.20) if big else (0.10, 0.05); rc = _mul(s.roofc, 0.92)
            a, b_ = ends[0], ends[1]
            for k in (-1, 1):
                if lv[1 - k] > 1 and min(lv[1], lv[3]) > 1: continue
                s.plain([R((k * a, k * -w, zr - w * slope)), R((k * b_, k * -w, zr - w * slope)), R((k * b_, k * -w * 0.55, zr + h)), R((k * a, k * -w * 0.55, zr + h))][::1], rc)
            if big:
                for k, x in [(k, x) for k, x in ((1, b_), (-1, a)) if lv[2 - k] < 4]:
                    s.plain([R((x, k * -w, zr - 0.12)), R((x, k * w, zr - 0.12)), R((x, k * w * 0.55, zr + h)), R((x, k * -w * 0.55, zr + h))], _mul(rc, 0.85))
            if big and s.fine:
                for p, q_ in hips:
                    ux, uy = (1, -1) if (q_[0] - p[0]) * (q_[1] - p[1]) > 0 else (1, 1); k = 0.09 / math.sqrt(2); h2 = 0.10 if big else 0.04; c0, c1 = (p[0], p[1], p[2] + h2), (q_[0], q_[1], q_[2] + h2)
                    for sg in (1, -1):
                        a0, a1 = (p[0] + sg * ux * k, p[1] + sg * uy * k, p[2]), (q_[0] + sg * ux * k, q_[1] + sg * uy * k, q_[2]); P4 = [R(a0), R(a1), R(c1), R(c0)]
                        from .core import newell
                        s.plain(P4 if newell(P4)[2] > 0 else P4[::-1], rc)
        return zr

    def skirt(s, O, U, zt, slope, over):
        """Lower roof round an upper storey: O = walls of the ground floor (x0, x1, y0, y1), U = walls above; planes on every side that steps back, mitred at the corners.
        Returns the heights at the upper wall by side."""
        (x0, x1, y0, y1), (a0, a1, b0, b1) = O, U; d = [b0 - y0, x1 - a1, y1 - b1, a0 - x0]; t = 0.16; tile = "roof_" + s.e["tile"]; W, D = x1 - x0, y1 - y0; out = [zt] * 4
        fr = [Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), W), Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), D), Fa((x1, y1, 0), (-1, 0, 0), (0, 1, 0), W), Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), D)]
        for i, F in enumerate(fr):
            di, dl, dr = d[i], d[i - 1], d[(i + 1) % 4]
            if di < 0.3:
                continue
            o = over[i]; L = F.L; z = lambda dd: zt - slope * dd             # dd: distance out of the wall (negative = inwards)
            left = [(-o, o), (max(di, dl), -max(di, dl))] + ([(dl, -di)] if dl > di + 0.01 else []) if dl >= 0.3 else [(-0.18, o), (-0.18, -di)]
            right = [(L + o, o), (L - max(di, dr), -max(di, dr))] + ([(L - dr, -di)] if dr > di + 0.01 else []) if dr >= 0.3 else [(L + 0.18, o), (L + 0.18, -di)]
            pts = [left[0]] + right + left[:0:-1]; s.roof([F.P(a, z(dd), dd) for a, dd in pts], tile, F.r); out[i] = zt + slope * di; aL, aR = left[0][0], right[0][0]; zo = z(o)
            if s.seen(i): s.plain([F.P(aL, zo - t, o), F.P(aR, zo - t, o), F.P(aR, zo, o), F.P(aL, zo, o)], s.trim)
            for a, dd, on in ((aL, dl, 1), (aR, dr, -1)):                    # end of the board where the wall above is flush
                if dd < 0.3 and s.seen((i - on) % 4):
                    P4 = [F.P(a, zo - t, o), F.P(a, zo, o), F.P(a, zt + slope * di, -di), F.P(a, zt + slope * di - t, -di)]; s.plain(P4 if on > 0 else P4[::-1], s.trim)
            if s.lv(i) < 2:
                s.plain([F.P(0, zo - t, 0), F.P(L, zo - t, 0), F.P(aR, zo - t, o), F.P(aL, zo - t, o)], SOFFIT)
            if s.lv(i) < 2:
                g = _mul(s.trim, 0.86) if s.trim[0] > 0.6 else _mul(s.trim, 1.25); s.plain([F.P(aL, zo - 0.11, o + 0.1), F.P(aR, zo - 0.11, o + 0.1), F.P(aR, zo - 0.02, o + 0.1), F.P(aL, zo - 0.02, o + 0.1)], g)
            if s.lv(i) < 1:
                s.plain([F.P(aL, zo - 0.11, o), F.P(aR, zo - 0.11, o), F.P(aR, zo - 0.11, o + 0.1), F.P(aL, zo - 0.11, o + 0.1)], _mul(g, 0.7))
                s.box(fr[i], max(0, dl), L - max(0, dr), out[i] - 0.02, out[i] + 0.07, -di, -di + 0.09, _mul(s.roofc, 0.9), "ft")      # flashing at the wall above
        return out

    def flat(s, x0, x1, y0, y1, zt, ph, coping=None):
        """Flat roof behind a parapet that rises ph above it; the walls end at zt. Its top and its inner side are never seen: all places one walks to lie lower."""
        c = coping or s.trim; o = 0.04; cap = 0.09; z = zt - ph
        for i, F in enumerate(_sides(x0 - o, x1 + o, y0 - o, y1 + o)):
            if s.lv(i) < 4: s.plain([F.P(0, zt - cap), F.P(F.L, zt - cap), F.P(F.L, zt + 0.02), F.P(0, zt + 0.02)], c)
        s.roof([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "roof_flat", (1, 0, 0), ROOF_FLAT if s.e["roof"] != "flat" else s.roofc)
        return z

    def shed(s, x0, x1, y0, y1, zt, slope, hi, over):
        """Single slope that rises towards side hi (0 front, 1 right, 2 back, 3 left); the walls below it are filled up."""
        t = 0.17 if s.ring < 2 else 0.14; W, D = x1 - x0, y1 - y0; fr = _sides(x0, x1, y0, y1); F = fr[(hi + 2) % 4]; L, run = F.L, (D if hi in (0, 2) else W); z = lambda d: zt - slope * d; rise = slope * run; ol, oh, e0, e1 = over[(hi + 2) % 4], min(0.35, over[hi]), over[(hi + 1) % 4] * 0.6, over[(hi + 3) % 4] * 0.6
        q = lambda a, d, k=0.0: F.P(a, z(d) - k, d); A, B, C, G = (-e0, ol), (L + e1, ol), (L + e1, -run - oh), (-e0, -run - oh); s.roof([q(*A), q(*B), q(*C), q(*G)], "roof_seam", F.r)
        for p0, p1 in ((A, B), (B, C), (C, G), (G, A)):
            s.plain([q(*p0, t), q(*p1, t), q(*p1), q(*p0)], s.trim)
        s.plain([q(*A, t), q(*G, t), q(*C, t), q(*B, t)], _mul(SOFFIT, 0.95)); u0, v0, du, dv, wm, hm = cells.metres(f"{s.cell}_u"); k = min(1.0, wm / max(run, L)); kv = min(1.0, (hm - 0.05) / rise)
        H = fr[hi]; s.face([H.P(0, zt), H.P(H.L, zt), H.P(H.L, zt + rise - t * 0.5), H.P(0, zt + rise - t * 0.5)], None, [(u0, v0), (u0 + H.L * k * du, v0), (u0 + H.L * k * du, v0 + rise * kv * dv), (u0, v0 + rise * kv * dv)], s.wallc)
        for j, up in (((hi + 1) % 4, 0), ((hi + 3) % 4, 1)):
            G_ = fr[j]; tip = G_.L if up else 0.0; pts = [(0, zt), (G_.L, zt), (tip, zt + rise)]; s.face([G_.P(a, h) for a, h in pts], None, [(u0 + a * k * du, v0 + (h - zt) * kv * dv) for a, h in pts], s.wallc)
        return zt + rise


ROOF_FLAT = (0.70, 0.72, 0.72)


def _sides(x0, x1, y0, y1):
    return [Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0), Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0), Fa((x1, y1, 0), (-1, 0, 0), (0, 1, 0), x1 - x0), Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0)]


# =============================================================================================== openings of a dwelling
def _row(s, F, i, items, z, a0=0.0, a1=None, seed=None):
    """Spreads openings [(cell kind, height of the sill above the floor, room, scale)] over a facade from a0 to a1 with uneven gaps; what does not fit is left out."""
    r = s.r; a1 = F.L if a1 is None else a1; items = list(items); size = lambda q: (cells.OPENINGS[q[0]][0] * q[3], cells.OPENINGS[q[0]][1] * (q[3] if q[3] > 0.9 else 1.0))
    while items and sum(size(q)[0] for q in items) + 0.45 * (len(items) - 1) + 0.7 > a1 - a0:
        items.pop(min(range(len(items)), key=lambda k: (items[k][2] in ("entry", "living"), -k)))
    if not items:
        return []
    free = a1 - a0 - 0.7 - 0.45 * (len(items) - 1) - sum(size(q)[0] for q in items); w = [r.uniform(0.15, 1.0) for _ in range(len(items) + 1)]; t = sum(w); x = a0 + 0.35 + free * w[0] / t; out = []
    for q, g in zip(items, w[1:]):
        ww, hh = size(q); paint = s.door if q[0] in ("entry", "lattice", "door") else s.sheet if q[0] in ("shut", "shutf", "garage") else None; out.append((x, x + ww, z + q[1], z + q[1] + hh, q)); s.opening(F, i, s.draw(q[0]), x, x + ww, z + q[1], z + q[1] + hh, q[2], paint); x += ww + 0.45 + free * g / t
    return out


def _items(s, i, floor, top):
    """What a side of a house has on one storey, by compass and street: (cell kind, sill, room, scale)."""
    r = s.r; b = s.bear[i]; south, north = math.cos(math.radians(b - 180)) > 0.62, math.cos(math.radians(b)) > 0.62; old = s.e["tile"] == "kawara" or s.e["wall"] == "board"; L = []; sc = lambda: r.choice((1.0, 1.0, 0.86, 0.74)); shut = r.random() < 0.10
    if floor == 0:
        if i == 0:
            L.append((("lattice" if r.random() < 0.6 else "entry") if old else "entry", 0.0, "entry", 1.0))
        if south:
            L += [("shutf" if shut else r.choice(("floor", "floor", "floor4")), 0.12, "living", 1.0)] + ([(r.choice(("floor", "sash", "wide")), 0.12, "living", 1.0)] if r.random() < 0.6 else [])
            L = [(k, 0.95 if k in ("sash", "wide") else z, q, c) for k, z, q, c in L]
        elif north:
            L += [("small", 1.15, "bath", 1.0), ("bath", 1.45, "bath", 1.0)][:r.choice((1, 2, 2))] + ([(r.choice(("sash", "small")), 1.05, "living", sc())] if r.random() < 0.7 else [])
        else:
            L += [(r.choice(("sash", "sash", "wide", "floor", "case")), 0.95, "living", sc())] * (r.random() < 0.85) + [(r.choice(("small", "bath", "slit")), 1.2, "bath", 1.0)] * (r.random() < 0.65)
            L = [(k, 0.12 if k == "floor" else 0.72 if k == "case" else z, q, 1.0 if k == "floor" else c) for k, z, q, c in L]
    else:
        if south:
            L += [("shutf" if shut else r.choice(("floor", "floor", "floor4")), 0.10, "sleeping", 1.0)] + [("sash", 0.85, "sleeping", sc())] * (r.random() < 0.75)
        elif north:
            L += [("sash", 0.95, "sleeping", sc())] * (r.random() < 0.6) + [(r.choice(("small", "bath", "slit")), 1.1, "stairs", 1.0)] * (r.random() < 0.8)
        else:
            L += [("shut" if shut else r.choice(("sash", "sash", "case", "wide")), 0.85, "sleeping", sc())] * (r.random() < (0.95 if i == 0 else 0.75)) + [(r.choice(("sash", "small", "case", "slit")), 0.95, "sleeping", 1.0)] * (r.random() < (0.6 if i == 0 else 0.35))
            L = [(k, 0.70 if k == "case" else z, q, c) for k, z, q, c in L]
    r.shuffle(L); return L


def _balcony(s, F, a0, a1, z, d, solid=None):
    """Balcony before an upper floor: slab, front and ends from one of the pictures or as a wall, cap, posts are left to the shade."""
    r = s.r; h = 1.08; cell = solid if solid is not None else r.choice(("front0", "front1", "front2", "front3", "bars0", "wall", "wall")); capc = _mul(s.trim, 1.0); s.box(F, a0, a1, z - 0.18, z, 0.0, d, _mul(SOFFIT, 0.95), ("" if cell == "wall" else "f") + ("b" if s.ring < 2 else "") + ("lr" if cell != "wall" and s.ring < 1 else ""))
    if z < 1.4 and s.ring < 2:                                       # of a balcony higher up one sees neither the floor nor the inside
        s.plain([F.P(a0, z, d), F.P(a1, z, d), F.P(a1, z, 0), F.P(a0, z, 0)], (0.55, 0.55, 0.54))
    if cell == "wall":
        u0, v0, du, dv, wm, hm = cells.metres(f"{s.cell}_u"); k = min(1.0, wm / (a1 - a0 + 2 * d)); z0, z1 = z - 0.18, z + h
        for P0, P1, x in ((F.P(a0, 0, d), F.P(a1, 0, d), d), (F.P(a0, 0, 0), F.P(a0, 0, d), 0.0), (F.P(a1, 0, d), F.P(a1, 0, 0), d + a1 - a0)):
            l = math.dist(P0, P1); s.face([(P0[0], P0[1], z0), (P1[0], P1[1], z0), (P1[0], P1[1], z1), (P0[0], P0[1], z1)], None, [(u0 + x * k * du, v0), (u0 + (x + l) * k * du, v0), (u0 + (x + l) * k * du, v0 + (z1 - z0) * dv), (u0 + x * k * du, v0 + (z1 - z0) * dv)], s.wallc)
    else:
        n = max(1, round((a1 - a0) / 1.6)); u0, v0, u1, v1 = cells.uv(cell); p = s.frame if s.frame[0] > 0.3 else s.trim
        for k in range(n):
            q0, q1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n; s.face([F.P(q0, z, d), F.P(q1, z, d), F.P(q1, z + h, d), F.P(q0, z + h, d)], None, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], p)
        um = u0 + (u1 - u0) * 0.5
        for a, on in ((a0, 1), (a1, -1)) if s.ring < 3 else ():
            P4 = [F.P(a, z, 0), F.P(a, z, d), F.P(a, z + h, d), F.P(a, z + h, 0)]; uv = [(u0, v0), (um, v0), (um, v1), (u0, v1)]; s.face(P4 if on > 0 else P4[::-1], None, uv if on > 0 else uv[::-1], p)
    if s.ring == 0:                                                  # cap, pole for the washing, some washing
        s.box(F, a0 - 0.02, a1 + 0.02, z + h - 0.01, z + h + 0.05, 0.0, d + 0.02, capc, "flr")
        if s.kit is not None and r.random() < 0.7:
            zl, dl = z + 1.72, d - 0.28; backdrop_kit.rod(s.kit, F.P(a0 + 0.1, zl, dl), F.P(a1 - 0.1, zl, dl), 0.035, backdrop_kit.ALU); a = a0 + r.uniform(0.3, 0.9)
            while a < a1 - 0.8 and r.random() < 0.72:
                w = r.uniform(0.32, 0.7); hh = r.uniform(0.45, 0.95); c = r.choice(((0.88, 0.88, 0.87), (0.88, 0.88, 0.87), (0.55, 0.63, 0.74), (0.74, 0.72, 0.66), (0.42, 0.44, 0.50), (0.78, 0.62, 0.60)))
                for q in ([F.P(a, zl - hh, dl), F.P(a + w, zl - hh, dl), F.P(a + w, zl, dl), F.P(a, zl, dl)], [F.P(a + w, zl - hh, dl), F.P(a, zl - hh, dl), F.P(a, zl, dl), F.P(a + w, zl, dl)]):
                    s.plain(q, c, 0.0, s.kit)
                a += w + r.uniform(0.05, 0.4)
    _count("far balconies")


def _hood(s, F, a0, a1, z, d=0.45):
    """Small roof over a window or a door."""
    c = s.trim if s.r.random() < 0.6 else _mul(s.roofc, 0.95); P = F.P; b, t = z, z + 0.16
    s.plain([P(a0, b + 0.05, d), P(a1, b + 0.05, d), P(a1, t, 0), P(a0, t, 0)], c); s.plain([P(a0, b, d), P(a1, b, d), P(a1, b + 0.05, d), P(a0, b + 0.05, d)], _mul(c, 0.9)); s.plain([P(a0, b, 0), P(a1, b, 0), P(a1, b, d), P(a0, b, d)], _mul(SOFFIT, 0.9))
    if s.ring > 0:
        return
    s.plain([P(a0, b, 0), P(a0, b, d), P(a0, b + 0.05, d), P(a0, t, 0)], _mul(c, 0.9)); s.plain([P(a1, b, d), P(a1, b, 0), P(a1, t, 0), P(a1, b + 0.05, d)], _mul(c, 0.9))


def _ac(s, F, a, z, d=0.12, up=None):
    """Outdoor unit on the ground or on brackets, its pipes behind a cover up to the hole in the wall."""
    s.box(F, a, a + 0.80, z, z + 0.62, d, d + 0.30, (0.74, 0.73, 0.68), "flrt" + ("b" if z > 1.2 else ""), s.draw("ac"))
    if up and up > z + 0.8:
        s.box(F, a + 0.84, a + 0.92, z + 0.2, up, 0.0, 0.06, _mul(s.wallc, 0.92), "flr")


def _dwelling_parts(s, fr, floors, rows, balc):
    """Small things of a near house: hoods, shutter boxes, meters, vents, air conditioners, downpipes, the step and the porch of the door."""
    r = s.r; hood = r.random() < 0.55; store = r.random() < 0.35
    for (i, k), row in rows.items():
        F = fr[(i, k)]; lv = s.lv(0 if i == 4 else i)
        for a0, a1, z0, z1, q in row:
            wide = a1 - a0 > 1.2
            if lv > 1 or (lv == 1 and (k or q[2] != "entry" and not hood)):
                continue
            if q[2] == "entry":
                s.box(F, a0 - 0.25, a1 + 0.25, 0.0, 0.16, 0.0, 0.85, (0.56, 0.55, 0.52), "ft" + ("lr" if lv == 0 else ""))
                if (i, k) not in balc:
                    _hood(s, F, a0 - 0.3, a1 + 0.3, min(z1 + 0.18, floors[k][1] - 0.35), r.uniform(0.7, 1.0))
                if lv == 0:
                    s.box(F, a1 + 0.12, a1 + 0.24, 1.75, 1.95, 0.0, 0.10, (0.85, 0.82, 0.72), "flrtb")          # lamp by the door (off: the house front has no light of its own)
            elif wide and q[0] in ("floor", "floor4", "shutf", "sash", "wide", "shut") and store and not s.recess and lv == 0:
                w = min(0.92, (a1 - a0) * 0.55); a = a1 + 0.03 if a1 + w + 0.15 < F.L and not any(p[0] < a1 + w + 0.1 and p[1] > a1 + 0.05 for p in row) else a0 - w - 0.03
                if a > 0.05 and not any(p[0] < a + w and p[1] > a for p in row):
                    s.box(F, a, a + w, z0 - 0.02, z1 + 0.04, 0.0, 0.13, _mul(s.sheet, 1.0), "flrt", "shut0" if z1 - z0 < 1.6 else "shutf0")
            elif wide and k == 0 and hood and z1 + 0.35 < floors[k][1]:
                _hood(s, F, a0 - 0.12, a1 + 0.12, z1 + 0.05, 0.40)
            elif wide and q[0] in ("floor", "floor4", "shutf") and lv == 0:
                s.box(F, a0 - 0.03, a1 + 0.03, z1, z1 + 0.20, 0.0, 0.14, _mul(s.frame, 0.95), "flrb")                 # box of the roll-up shutter
            if q[2] == "bath" and lv == 0 and a1 + 0.5 < F.L:
                s.box(F, a1 + 0.1, a1 + 0.34, z1 - 0.1, z1 + 0.14, 0.0, 0.07, (0.7, 0.7, 0.68), "flrt", s.draw("vent"))
    seen = [i for i in range(4) if s.lv(i) == 0]
    if s.fine and seen:
        i = r.choice(seen); F = fr.get((i, 0))
        row = [q for q in rows.get((i, 0), [])]
        if F and F.L > 3:
            for _ in range(6):
                a = r.uniform(0.3, F.L - 1.4)
                if not any(q[0] < a + 1.0 and q[1] > a - 0.1 and q[2] < 1.0 for q in row):
                    _ac(s, F, a, 0.06, 0.12, r.choice((2.2, floors[-1][0] + 1.9 if len(floors) > 1 else 2.2))); break
        j = r.choice(seen); F = fr.get((j, 0)); row = rows.get((j, 0), [])
        if F:
            for _ in range(5):
                a = r.uniform(0.2, F.L - 0.7)
                if not any(q[0] < a + 0.55 and q[1] > a - 0.1 for q in row):
                    s.box(F, a, a + 0.42, 1.25, 1.87, 0.0, 0.12, (0.62, 0.61, 0.56), "flrt", s.draw("meter")); break


def _pipes(s, F, i, z1):
    """Downpipe at one corner of a seen side."""
    if s.seen(i) and F.L > 2.5:
        a = 0.14 if s.r.random() < 0.5 else F.L - 0.21; c = _mul(s.trim, 0.9); s.box(F, a, a + 0.07, 0.1, z1, 0.02, 0.09, c, "flr")


# =============================================================================================== the forms
def _dwelling(s):
    """House of one to three storeys: one block, a smaller upper floor behind a lower roof, or two wings."""
    e, r = s.e, s.r; W, D = s.W, s.D; st = e["storeys"]; gaps = e["gaps"]; form, kind = (e["form"], e["roof"]) if s.ring < 4 else ("full", {"irimoya": "hip", "shed": "gable"}.get(e["roof"], e["roof"])); h0 = r.uniform(0.42, 0.55) + 2.62; hu = r.uniform(2.62, 2.80); near = s.ring == 0
    ins = [r.choice((0.0, 0.0, 0.3, 0.6)) if g < 1.0 else 0.0 for g in gaps]; x0, x1, y0, y1 = -W / 2 + ins[3], W / 2 - ins[1], -D / 2 + ins[0], D / 2 - ins[2]
    over = [max(0.12, min(r.choice((0.45, 0.5, 0.55, 0.6)), (g + q) * 0.46)) for g, q in zip(gaps, ins)]; slope = math.tan(math.radians(r.uniform(21, 28) if e["tile"] == "kawara" else r.uniform(17, 31))); slope = min(slope, 0.5)
    shop = e["kind"] == "shophouse"; floors = [(0.0, h0 + (0.25 if shop else 0.0))]
    for k in range(1, st):
        floors.append((floors[-1][1], floors[-1][1] + hu))
    G = (x0, x1, y0, y1); U = G; wx, wy = x1 - x0, y1 - y0; lower = None; wing = None
    if form == "steps" and st > 1:                                   # upper floor smaller: steps back on two or three sides
        want = [0.0] * 4; order = [0, 2, 1, 3]; r.shuffle(order)
        for i in order[:r.choice((2, 2, 3))]:
            want[i] = r.choice((0.91, 1.36, 1.82, 1.82, 2.73))
        for a, b, L in ((0, 2, wy), (1, 3, wx)):
            while L - want[a] - want[b] < max(3.9, 0.5 * L) and want[a] + want[b] > 0:
                q = a if want[a] >= want[b] else b; want[q] = 0.0 if want[q] < 1.0 else want[q] - 0.91
        want = [0.0 if q < 0.6 else q for q in want]; U = (x0 + want[3], x1 - want[1], y0 + want[0], y1 - want[2]); lower = want if any(want) else None
    if form == "cross" and min(wx, wy) > 5.5:                         # main block behind, a wing with its own gable before it
        w = r.uniform(0.40, 0.58) * wx; left = r.random() < 0.5; dep = r.uniform(0.9, 1.9); wing = (x0, x0 + w) if left else (x1 - w, x1); G = (x0, x1, y0 + dep, y1); U = G
    ztop = floors[-1][1]; fr, rows, balc = {}, {}, {}; F0, FU = _sides(*G), _sides(*U)
    for k in range(st):
        for i in range(4):
            fr[(i, k)] = (F0 if k == 0 else FU)[i]
    if wing:                                                         # the front of the wing takes the place of a piece of the front
        Fw = _sides(wing[0], wing[1], y0, y0 + dep + 0.01)
    # openings
    for (i, k), F in list(fr.items()):
        if not s.seen(i):
            continue
        a0, a1 = 0.0, None
        if wing and i == 0:
            a0, a1 = (wing[1] - x0, None) if wing[0] == x0 else (0.0, wing[0] - x0)
        items = _items(s, i, k, st)
        if shop and k == 0 and i == 0 and not wing:
            n = max(1, int((F.L - 0.8) / 2.9)); w = min(3.0, (F.L - 0.6) / n); L = []
            for q in range(n):
                kind_ = "shop" if r.random() < 0.55 else "garage"; a = (F.L - n * w) / 2 + q * w; s.opening(F, i, s.draw(kind_), a + 0.06, a + w - 0.06, 0.05, 2.45, "shop", s.frame if kind_ == "shop" else s.sheet); L.append((a, a + w, 0.05, 2.45, (kind_, 0, "shop", 1)))
            rows[(i, k)] = L; continue
        if s.lv(i) == 3:
            items = [q for q in items if q[0] not in ("bath", "small", "slit")][:2]
        if wing and i == 0:
            cut = 1 if len(items) > 1 else 0; it2 = items[:1] if not cut else items[:-1]; rows[(i, k)] = _row(s, F, i, items[-1:] if cut else [], floors[k][0], a0, a1); rows[(4, k)] = _row(s, Fw[0], i, it2, floors[k][0]); fr[(4, k)] = Fw[0]
        else:
            rows[(i, k)] = _row(s, F, i, items, floors[k][0], a0, a1)
    # balcony: on the upper floor before its door
    if st > 1 and s.ring < 3:
        for (i, k), row in list(rows.items()):
            j = 0 if i == 4 else i; d_ = [q for q in row if q[4][0] in ("floor", "floor4", "shutf")]
            if k == 0 or not d_ or (lower and lower[j] >= 0.6 and k == 1) or s.lv(j) > 2:
                continue
            F = fr[(i, k)]; dd = min(1.15, gaps[j] + ins[j] - 0.35)
            if wing and i == 0:
                dd = min(dd, dep) if dep > 0.8 else dd
            if dd < 0.55:
                continue
            q = r.choice(d_); lo, hi = max(0.05, q[0] - r.uniform(0.2, 1.4)), min(F.L - 0.05, q[1] + r.uniform(0.2, 1.6))
            if r.random() < 0.3 and not (wing and i == 0): lo, hi = 0.0, F.L
            if wing and i == 0:
                a0, a1 = (wing[1] - x0, F.L) if wing[0] == x0 else (0.0, wing[0] - x0); lo, hi = max(lo, a0 + 0.02), min(hi, a1 - 0.02)
            z = floors[k][0] + 0.04; balc[(i, k - 1)] = 1; _balcony(s, F, lo, hi, z, dd)
    s.lamps()
    # walls
    uo = [r.uniform(0, max(0.0, 15.4 - F.L)) for F in F0]
    for k in range(st):
        z0, z1 = floors[k]; c, p = s.two if s.two and k == 0 else (s.cell, s.wallc)
        for i in range(4):
            F = fr[(i, k)]
            if s.lv(i) == 3 and not wing and not lower and st > 1:   # from 130 m on: one piece over all storeys
                if k == 0: s.wall(F, i, 0.0, ztop, 1, [], uo[i], s.cell, s.wallc)
                continue
            if not s.seen(i) and not (wing and i == 0) and not (lower and k == 0):      # never seen: one piece from the ground (or the lower roof) to the top
                if k == (1 if lower else 0): s.wall(F, i, z0, ztop, 1, [], uo[i], s.cell, s.wallc)
                continue
            a0, a1 = 0.0, None
            if wing and i == 0:
                a0, a1 = (wing[1] - x0, None) if wing[0] == x0 else (0.0, wing[0] - x0)
            s.wall(F, i, z0, z1, k, s.holes(F, z0, z1), uo[i], c, p, a0, a1)
            if near and k and s.lv(i) == 0 and not (lower and lower[i] >= 0.3 and k == 1) and not (wing and i == 0):
                s.box(F, 0, F.L, z0 - 0.06, z0 + 0.05, 0.0, 0.025, _mul(s.trim if r.random() < 0.3 else p, 0.95), "fb")          # line between the storeys
        if wing:
            Fw[0].L = wing[1] - wing[0]; s.wall(Fw[0], 0, z0, z1, k, s.holes(Fw[0], z0, z1), uo[0] * 0.5, c, p)
            for i in (1, 3):
                s.wall(Fw[i], i, z0, z1, k, [], uo[i], c, p)
    s.emit()
    # roofs
    ux, uy = U[1] - U[0], U[3] - U[2]; along = "x" if (ux >= uy * (0.92 + 0.3 * r.random()) if not wing else True) else "y"
    if lower:
        zz = s.skirt(G, U, floors[0][1], slope * 0.92, over)
    ou = over if not lower else [max(o, min(0.55, q)) if q > 0.5 else o for o, q in zip(over, lower)]
    if kind == "shed":
        hi = r.choice((0, 2) if uy < ux else (1, 3)); zr = s.shed(*U, ztop, min(slope, 0.26), hi, ou)
    elif kind == "flat":
        zr = ztop + 0.42; F_ = _sides(*U)
        for i in range(4):
            s.wall(F_[i], 9, ztop, zr, 1, [], uo[i], s.cell, s.wallc)
        s.flat(*U, zr, 0.35)
    else:
        if min(ux, uy) > 9:
            slope = min(slope, 0.36)
        zr = s.pitched(*U, ztop, "gable" if kind == "gable" else kind, slope, along, ou)
        if wing:
            w2 = (wing[1] - wing[0]) / 2; zw = ztop + slope * w2; hy = (U[3] - U[2]) / 2; back = min(U[2] + hy, U[2] + w2) if zw < zr else U[2] + hy
            o = min(ou[0], 0.5); cx = (wing[0] + wing[1]) / 2; tile = "roof_" + e["tile"]; yf = y0 - o; ys = min(0.4, over[0]); ze = ztop - slope * ys; q0, q1 = wing[0] - ys, wing[1] + ys; yb = U[2] - ys * 1.0
            s.roof([(q1, yf, ze), (q1, yb, ze), (cx, back, zw), (cx, yf, zw)], tile, (0, 1, 0)); s.roof([(q0, yb, ze), (q0, yf, ze), (cx, yf, zw), (cx, back, zw)], tile, (0, -1, 0)); t = 0.17
            for p, q in (((q0, yf, ze), (cx, yf, zw)), ((cx, yf, zw), (q1, yf, ze)), ((q1, yf, ze), (q1, yb, ze)), ((q0, yb, ze), (q0, yf, ze))):
                s.plain([(p[0], p[1], p[2] - t), (q[0], q[1], q[2] - t), q, p], s.trim)
            g = [(wing[0], y0, ztop), (wing[1], y0, ztop), (cx, y0, zw)]; u0, v0, du, dv, wm, hm = cells.metres(f"{s.cell}_u"); s.face(g, None, [(u0 + (p[0] - wing[0]) * du, v0 + (p[2] - ztop) * dv) for p in g], s.wallc)
            for p, q in (((q0, ze), (cx, zw)), ((cx, zw), (q1, ze))):
                s.plain([(p[0], y0, p[1] - t), (q[0], y0, q[1] - t), (q[0], yf, q[1] - t), (p[0], yf, p[1] - t)], SOFFIT)
            for a, b in ((q0, wing[0]), (wing[1], q1)):
                s.plain([(a, yb, ze - t), (b, yb, ze - t), (b, yf, ze - t), (a, yf, ze - t)], SOFFIT)
    if s.ring < 2:
        _dwelling_parts(s, fr, floors, rows, balc)
        for i in range(4):
            if r.random() < 0.6 and s.lv(i) == 0 and not (wing and i == 0):
                _pipes(s, F0[i], i, (floors[0][1] if lower and lower[i] >= 0.6 else ztop) - 0.2)
    return U, ztop, zr, along


def _block(s):
    """Flats with an open corridor on one side and balconies on the other, or an office over a shop: storeys alike, flat roof or a low gable."""
    e, r = s.e, s.r; W, D = s.W, s.D; st = e["storeys"]; gaps = e["gaps"]; flats = e["kind"] == "flats"; h = r.uniform(2.75, 2.95) if flats else r.uniform(3.2, 3.6); x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2; near = s.ring == 0
    long_x = W >= D * 0.8 if flats else True; pair = (0, 2) if long_x else (1, 3); cor = None
    if flats:                                                        # the balconies look south, the doors to the other side
        so = [math.cos(math.radians(s.bear[i] - 180)) for i in pair]; bal = pair[0] if so[0] > so[1] else pair[1]; cor = pair[0] + pair[1] - bal; ins = [0.0] * 4
        for i, d in ((bal, 1.15), (cor, 1.25)):
            ins[i] = max(0.0, d + 0.25 - gaps[i])
        x0, x1, y0, y1 = x0 + ins[3], x1 - ins[1], y0 + ins[0], y1 - ins[2]
    B = (x0, x1, y0, y1); fr = _sides(*B); floors = [(k * h + (0.0 if k == 0 else 0.15), (k + 1) * h + 0.15) for k in range(st)]; uo = [r.uniform(0, max(0.0, 15.4 - F.L)) for F in fr]; ztop = floors[-1][1]
    if flats:
        F = fr[bal]; n = max(2, round(F.L / r.uniform(3.6, 5.6))); w = F.L / n; two = w > 4.6; front = r.choice(("bars0", "front1", "front3", "wall", "wall", "front2", "bars1")); door = r.choice(("floor", "floor", "floor4")) if w > 3.3 else "floor"; lamp_z = 2.35
        for k, (z0, z1) in enumerate(floors):
            z = z0 if k else 0.15
            if s.seen(bal):
                for u in range(n):
                    m = u % 2; dw = cells.OPENINGS[door][0]; a = u * w + (0.35 if not m else w - 0.35 - dw); s.opening(F, bal, s.draw("shutf" if r.random() < 0.05 else door) if door != "floor4" or True else "", a, a + dw, z + 0.08, z + 2.10, "living", None, 0.03)      # flat on the wall: the shade of the balcony makes the depth
                    if two:
                        a = u * w + (w - 0.4 - 1.69 if not m else 0.4); s.opening(F, bal, s.draw("floor" if r.random() < 0.5 else "sash"), a, a + 1.69, z + 0.08 if s.open[-1]["cell"] == "x" else z + 0.85, z + 1.98, "sleeping", None, 0.03)
                if k or r.random() < 0.6:
                    if s.ring < 4:
                        _balcony(s, F, 0.05, F.L - 0.05, z, 1.1, front if s.ring < 3 else "wall")
                    if s.lv(bal) < 2:
                        for u in range(1, n):                        # partitions
                            s.box(F, u * w - 0.03, u * w + 0.03, z, z + 1.85, 0.0, 1.0, (0.78, 0.77, 0.73), "lr")
            G = fr[cor]
            if s.seen(cor):
                for u in range(n):
                    m = u % 2; a = u * w + (0.45 if not m else w - 0.45 - 0.9); s.opening(G, cor, "door%d" % (hash_door(s) % 5), a, a + 0.9, z + 0.02, z + 2.07, "entry", s.door, 0.03); a = u * w + (w - 0.55 - 0.78 if not m else 0.55); s.opening(G, cor, s.draw("small"), a, a + 0.78, z + 1.05, z + 1.97, "bath", None, 0.03)
                    if s.lv(cor) < 3 and k < st:
                        a = u * w + w * 0.5; s.opening(G, cor, "bath0", a - 0.14, a + 0.14, z + 2.25, z + 2.36, "corridor", None, 0.05)        # corridor lamp
                if k:
                    _balcony(s, G, 0.05, G.L - 0.05, z, 1.2, front if front != "wall" else "wall")
            for i in range(4):
                if i not in (bal, cor) and s.seen(i) and r.random() < 0.7:
                    _row(s, fr[i], i, [("small", 1.1, "bath", 1.0)] if r.random() < 0.6 else [("sash", 0.9, "sleeping", 0.86)], z)
        if st > 1 and s.lv(cor) < 3:                    # outside stairs at the end of the corridor
            G = fr[cor]; run = 2.6
            for k in range(1, st):
                z0, z1 = floors[k - 1][0] if k > 1 else 0.0, floors[k][0]; a = G.L - 0.1 if k % 2 else G.L - 0.1 - run; b = a - run if k % 2 else a + run
                for d in (1.25, 2.05):
                    P4 = [G.P(a, z0, d), G.P(b, z1 - 0.25, d), G.P(b, z1, d), G.P(a, z0 + 0.25, d)]; Q = [(p[0], p[1], p[2] + 1.0) for p in P4[::-1]]
                    for f in ([P4, P4[::-1]] if near else [P4 if (b > a) else P4[::-1]]):
                        s.plain(f, (0.60, 0.58, 0.54))
                    if near:
                        backdrop_kit.strip(s.kit or s.mb, G.P(a, z0 + 1.1, d), G.P(b, z1 + 0.9, d), 0.05, backdrop_kit.STEEL)
                n_ = 7 if near else 1
                for q in range(n_):
                    t0, t1 = q / n_, (q + 1) / n_; zz = z0 + (z1 - z0) * t1; A, B_ = a + (b - a) * t0, a + (b - a) * t1; P4 = [G.P(min(A, B_), zz, 2.05), G.P(max(A, B_), zz, 2.05), G.P(max(A, B_), zz, 1.25), G.P(min(A, B_), zz, 1.25)]; s.plain(P4, (0.62, 0.60, 0.56)); s.plain(P4[::-1], (0.45, 0.44, 0.42))
    else:
        kindg = r.choice(("shop", "shop", "garage")); wn = r.choice((("office", 0.9), ("wide", 0.95), ("sash", 0.95)))
        for i in range(4):
            if not s.seen(i):
                continue
            F = fr[i]; n = max(1, int((F.L - 0.6) / (3.0 if i == 0 else 3.4))); w = (F.L - 0.6) / n
            for k, (z0, z1) in enumerate(floors):
                z = z0 if k else 0.12
                for u in range(n):
                    a = 0.3 + u * w
                    if k == 0 and i == 0:
                        c = kindg if r.random() < 0.8 else "garage"; ww = min(2.9, w - 0.25); s.opening(F, i, s.draw(c), a + (w - ww) / 2, a + (w + ww) / 2, 0.06, 2.6, "shop", s.frame if c == "shop" else s.sheet)
                    elif i in (0, 2) or r.random() < 0.55:
                        ww, hh = cells.OPENINGS[wn[0]][:2]; c = (w - ww) / 2; s.opening(F, i, s.draw(wn[0]), a + c, a + c + ww, z + wn[1], z + wn[1] + hh, "office")
    s.lamps()
    for k, (z0, z1) in enumerate(floors):
        for i in range(4):
            if not s.seen(i):
                if k == 0: s.wall(fr[i], i, z0, ztop, 1, [], uo[i], s.cell, s.wallc)
                continue
            s.wall(fr[i], i, z0, z1, k, s.holes(fr[i], z0, z1), uo[i], s.cell, s.wallc)
            if s.lv(i) == 0 and k and i not in (cor,) and s.cell != "concrete":
                s.box(fr[i], 0, fr[i].L, z0 - 0.05, z0 + 0.03, 0.0, 0.02, _mul(s.wallc, 0.9), "fb")
    s.emit(); over = [min(0.55, g * 0.45) for g in gaps]
    if flats:
        over[bal] = max(over[bal], 0.9 if gaps[bal] > 1 else 0.3); over[cor] = max(over[cor], 1.1 if gaps[cor] > 1.2 else 0.3)
    kind = e["roof"]
    if kind == "flat":
        if flats and s.ring < 3:                                     # roof slab over balconies and corridor
            for i, d in ((bal, 1.15), (cor, 1.25)):
                s.box(fr[i], 0, fr[i].L, ztop - 0.12, ztop + 0.08, 0.0, d, _mul(s.wallc, 0.95), "flrb") if s.lv(i) < 4 else None
        ph = 0.55 if flats else 0.9; zr = ztop + ph; F_ = _sides(*B)
        for i in range(4):
            s.wall(F_[i], 9, ztop, zr, 1, [], uo[i], s.cell, s.wallc)
        z = s.flat(*B, zr, ph - 0.05)
        if s.ring < 3:
            _roof_things(s, B, z, st)
        return B, ztop, zr, None
    if kind == "shed":
        return B, ztop, s.shed(*B, ztop, 0.10, r.choice((0, 2)), over), None
    along = "x" if x1 - x0 >= y1 - y0 else "y"; return B, ztop, s.pitched(*B, ztop, kind, 0.22 if flats else 0.30, along, over), along


def hash_door(s):
    """All doors of a block are alike."""
    return seed_of(s.b["id"], "door")


def _roof_things(s, B, z, st):
    """On a flat roof: stair head, water tank, outdoor units, railing."""
    r, e = s.r, s.e; x0, x1, y0, y1 = B; thick = 0.025 if s.fine else 0.045; k = backdrop_kit
    if st >= 3 and min(x1 - x0, y1 - y0) > 6 and r.random() < (0.9 if st > 3 else 0.55):
        w, d, h = r.uniform(2.3, 3.0), r.uniform(2.6, 3.6), r.uniform(2.3, 2.8); a = x0 + 0.5 if r.random() < 0.5 else x1 - 0.5 - w; b = y1 - 0.5 - d; F = _sides(a, a + w, b, b + d); u0 = r.uniform(0, 8)
        for i in range(4):
            s.wall(F[i], 9, z, z + h, 1, [], u0, s.cell, s.wallc)
        s.roof([(a - 0.1, b - 0.1, z + h), (a + w + 0.1, b - 0.1, z + h), (a + w + 0.1, b + d + 0.1, z + h), (a - 0.1, b + d + 0.1, z + h)], "roof_flat", (1, 0, 0)); g = r.choice((0, 1, 3)); s.box(F[g], F[g].L / 2 - 0.42, F[g].L / 2 + 0.42, z + 0.1, z + 2.05, 0, 0.03, s.sheet, "f", "door0")
        for i in range(4):
            q = _sides(a - 0.1, a + w + 0.1, b - 0.1, b + d + 0.1)[i]; s.plain([q.P(0, z + h - 0.12), q.P(q.L, z + h - 0.12), q.P(q.L, z + h), q.P(0, z + h)], _mul(s.trim, 0.9))
    if st >= 3 and r.random() < 0.5 and s.kit is not None:
        q, leg, h = r.uniform(0.72, 0.9), r.uniform(0.7, 1.2), r.uniform(1.3, 1.6); cx, cy = r.uniform(-0.2, 0.2) * (x1 - x0), r.uniform(-0.15, 0.1) * (y1 - y0); c = (0.80, 0.80, 0.77)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.rod(s.kit, (cx + sx * (q - 0.08), cy + sy * (q - 0.08), z), (cx + sx * (q - 0.08), cy + sy * (q - 0.08), z + leg), 0.09, k.STEEL)
        for F in _sides(cx - q, cx + q, cy - q, cy + q):
            s.plain([F.P(0, z + leg), F.P(F.L, z + leg), F.P(F.L, z + leg + h), F.P(0, z + leg + h)], c)
            if s.ring < 2: s.plain([F.P(-0.03, z + leg + h * 0.5, 0.03), F.P(F.L + 0.03, z + leg + h * 0.5, 0.03), F.P(F.L + 0.03, z + leg + h * 0.56, 0.03), F.P(-0.03, z + leg + h * 0.56, 0.03)], _mul(c, 0.75))
        s.plain([(cx - q, cy - q, z + leg + h), (cx + q, cy - q, z + leg + h), (cx + q, cy + q, z + leg + h), (cx - q, cy + q, z + leg + h)], c); s.plain([(cx - q, cy + q, z + leg), (cx + q, cy + q, z + leg), (cx + q, cy - q, z + leg), (cx - q, cy - q, z + leg)], _mul(c, 0.6))
    if s.ring == 0 and r.random() < 0.6:
        F = _sides(*B)[0]
        for q in range(r.choice((1, 2, 3))):
            s.box(F, 0.8 + q * 1.2, 1.6 + q * 1.2, z + 0.25, z + 0.95, -1.1, -0.8, (0.72, 0.71, 0.67), "flrtk", s.draw("ac"))


def build_backdrop(mb, b, rng):
    """One house of the far town (see plan() for what it is, _dwelling and _block for how it is built)."""
    e = PLAN[b["id"]]; s = _House(mb, b, e); n0 = mb.tris(); (B, ztop, zr, along) = _block(s) if e["kind"] in ("flats", "office") else _dwelling(s); r = s.r; k = backdrop_kit
    if e["near"] < 80 and s.kit is not None and r.random() < 0.42:                         # television aerial on the ridge or the parapet
        cx, cy = (B[0] + B[1]) / 2, (B[2] + B[3]) / 2; q = r.uniform(-0.3, 0.3); x, y = (cx + q * (B[1] - B[0]) * 0.6, cy) if along == "x" else (cx, cy + q * (B[3] - B[2]) * 0.6) if along == "y" else (B[0] + 0.3, B[3] - 0.3)
        z = zr if along else zr - 0.3
        if along or e["roof"] == "flat":
            k.aerial(s.kit, x, y, z, e["rot"], r, 0.03 if s.fine else 0.045, guys=s.fine and bool(along))
    sb = SIGNS["by_building"].get(b["id"], {}); key = sb.get("band") or sb.get("roof")
    if key and s.ring < 3:
        half = min(s.W * 0.85, 7.0) / 2; text_board(mb, Fa((0, B[2], 0), (1, 0, 0), (0, -1, 0), s.W / 2), -half, half, 2.72, 3.22, 0.06, key, "IW_Bldg_SignBandLit" if r.random() < 0.5 else "IW_Bldg_SignBand")
    if "vert" in sb and s.ring < 3:
        sign_quad(mb, (B[1] - 0.6, B[2] - 0.05, 4.4), (0, -1, 0), 0.6, 2.4, "IW_Bldg_SignVertLit", SIGNS["vert"][sb["vert"]])
    _count(f"far houses ring {e['ring']}"); _count(f"far triangles ring {e['ring']}", mb.tris() - n0)
