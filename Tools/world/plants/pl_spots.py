"""pl_spots.py - where the loose weeds of the town stand (families G and W; Design/AssetQuality/plants/ROUND1.md).

The old scatter code (blender/nature_ground._build_weeds, nature_verge._build, nature_border.add) runs unchanged, with the same random numbers and the same site test, but its products are written down
instead of exported: so every plant keeps the place it has today (gates, walkways, doors, lamps, cars, rails were cleared there). Nothing here builds a mesh.

  import pl_spots as SP
  for s in SP.herb_spots(lay): ...        point plants of family W  (about 40 % of all; SP.grass_spots(lay) = the rest, family G)
  for r in SP.climber_runs(lay): ...      kudzu, morning glory, ivy: a stretch along a fence or wall
  for s in SP.shrub_spots(lay): ...       aoki and yatsude behind block walls (they live in Nature_WeedsVerge today)
  x, y = SP.clear(x, y)                   the limits the old code put on every vertex: gauge of the trains, road beside the board fence
  z, what = SP.ground(x, y, z0)           height and class of the ground (raster of 5 cm around the spots; what: SOIL GRAVEL ASPHALT PAVING LID KERB WALL OTHER, None = not known)

Spot: x, y (east, north, metres = Blender axes), z (ground), h (height the old plant had), away (unit vector away from the wall, fence or kerb, or None), kind (what stood there: KINDS), tall (a clump of
1 m and more), group (railway lots walls yard_walls kerb edge edge_joint poles, told by the place | belt verge_lots tufts feet shrubs, told by the old code), chunk (Nature_Weeds, Nature_WeedsVerge, Nature_WeedsLow: the mesh it lived in),
planes [(nx, ny, d)] = x * nx + y * ny >= d for every vertex (one side of a fence), free = metres to the next wall in 8 directions (east first, counter-clockwise; 0.5 = nothing within half a metre),
stems [(dx, dy, h)] of tall clumps, id = number that never changes, rng() = random.Random of this spot.

The result is kept in spots/weed_spots.npz (committed): it does not depend on what other people do to the street meshes later. After a change of layout or streets:
  /home/user/bpyvenv/bin/python Tools/world/plants/pl_spots.py --rebuild      (about two minutes; prints what moved)
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "blender"))
import numpy as np  # noqa: E402

CACHE = os.path.join(HERE, "spots", "weed_spots.npz")
VERSION = 1
KINDS = ("crab", "foxtail", "fleabane", "mugwort", "dokudami", "rosette", "moss", "dry", "grass", "weeds", "horse", "gold", "susuki", "aoki", "yatsude", "kudzu", "glory", "ivy")
WEED_KIND = KINDS[:8]                                     # the eight cells of IW_Nature_WeedAtlas in their order
HERBS = {"fleabane", "mugwort", "dokudami", "rosette", "horse", "gold"}
MINERAL = {"moss"}                                        # moss in the joints: family E has the ground, G lays it again as a low card
HERB_SHARE = 0.40
SOIL, GRAVEL, ASPHALT, PAVING, LID, KERB, WALL, OTHER = range(8)
CELL = 0.05
_all = None
_ras = None


class Spot:
    __slots__ = ("id", "x", "y", "z", "h", "away", "kind", "tall", "group", "chunk", "planes", "free", "stems", "size")

    def __init__(self, **k):
        for n in self.__slots__:
            setattr(self, n, k.get(n))

    def rng(self, what=""):
        return random.Random("plants:spot:%d:%s" % (self.id, what))

    def __repr__(self):
        return "Spot(%d %s h %.2f at %.2f %.2f %.2f %s)" % (self.id, self.kind, self.h, self.x, self.y, self.z, self.group)


class Run:
    """A climber along a fence or over a wall: a, b (2D ends), top (height it reaches, over `ground`), kind, side (unit vector to the side it started from), depth (inner, outer)."""
    __slots__ = ("id", "a", "b", "top", "kind", "side", "ground", "inner", "outer", "group")

    def __init__(self, **k):
        for n in self.__slots__:
            setattr(self, n, k.get(n))

    def rng(self, what=""):
        return random.Random("plants:run:%d:%s" % (self.id, what))


# ---------------------------------------------------------------- recording

def record(lay):
    """Runs the old code with recorders. Returns (spots, runs, site)."""
    import nature_ground as NG
    import nature_lib as NL
    import nature_trees as NT
    import nature_verge as NV
    import nature_border as NB
    import wlib
    spots, runs, mains, placed, stems = [], [], [], [], []
    group = ["?"]
    old = {}

    def patch(mod, name, f):
        old[(mod, name)] = getattr(mod, name)
        setattr(mod, name, f)
        return old[(mod, name)]

    class Rec(NL.MB):                                            # the first builder of a pass is its real one (the second of nature_verge the low belt); scratch builders come later
        def to_object(self, *a, **k):
            return None

        def extend(self, o):
            raise AssertionError("not used by the scatter code")
    made = []

    def new_mb():
        m = Rec()
        made.append(m)
        return m
    patch(NL, "MB", new_mb)
    patch(wlib, "export_fbx", lambda *a, **k: "")
    patch(wlib, "split_wide", lambda o, *a, **k: o)

    def cell_of(m, f0):
        u = [q[0] for q in m.uvs[f0]]
        v = [q[1] for q in m.uvs[f0]]
        return WEED_KIND[int((min(u) + max(u)) * 2) + (0 if min(v) + max(v) > 1.0 else 4)]

    def chunk_of(m):
        for name, x in mains:
            if x is m:
                return name
        return None

    def put(m, v0, x, y, z, h, away, kind, tall=False, **k):
        name = chunk_of(m)
        if name is None:
            return
        if away is not None:
            n = math.hypot(away[0], away[1])
            away = (away[0] / n, away[1] / n) if n > 1e-6 else None
        spots.append([Spot(x=x, y=y, z=z, h=h, away=away, kind=kind, tall=tall, group=group[0], chunk=name, planes=[], stems=[], **k), m, v0])

    def placed_(mb, p, z, h, away=None):
        r = o_placed(mb, p, z, h, away)
        placed.append(r)
        return r
    o_placed = patch(NG, "_placed", placed_)

    def register():
        """names the builders of the running pass"""
        for name, k in ((("Nature_Weeds", 0),) if phase[0] == "weeds" else (("Nature_WeedsVerge", 0), ("Nature_WeedsLow", 1))):
            if len(made) > k and chunk_of(made[k]) is None:
                mains.append((name, made[k]))
    phase = ["weeds"]

    def clump(mb, rng, p, h, z=0.0, away=None, **kw):
        register()
        n0, f0, v0 = len(placed), len(mb.faces), len(mb.co)
        o_clump(mb, rng, p, h, z=z, away=away, **kw)
        m, q, zz = placed[n0]
        if m is mb:
            put(m, v0, q[0], q[1], zz, h, away, cell_of(m, f0))
    o_clump = patch(NG, "weed_clump", clump)

    def flat(mb, rng, p, z, w, l, cell, along=None):
        register()
        n0, v0 = len(placed), len(mb.co)
        o_flat(mb, rng, p, z, w, l, cell, along)
        m, q, zz = placed[n0]
        if m is mb:
            put(m, v0, q[0], q[1], zz, 0.03, along, WEED_KIND[cell], size=(w, l))
    o_flat = patch(NG, "ground_card", flat)

    def tuft(mb, rng, pos, h, w, rect, n=2, **kw):
        register()
        v0 = len(mb.co)
        o_tuft(mb, rng, pos, h, w, rect, n=n, **kw)
        put(mb, v0, pos[0], pos[1], pos[2], h, None, "grass" if rect == NL.QUAD[NL.PLANT_GRASS] else "weeds")
    o_tuft = patch(NL, "tuft", tuft)

    def vgrass(mb, rng, p, h, out=None, **kw):
        register()
        n0, f0, v0 = len(placed), len(mb.faces), len(mb.co)
        o_vgrass(mb, rng, p, h, out=out, **kw)
        m, q, zz = placed[n0]
        if m is mb:
            put(m, v0, q[0], q[1], zz, h, out, cell_of(m, f0))
    o_vgrass = patch(NV, "grass", vgrass)

    def tall(mb, rng, p, kind, h):
        register()
        n0, v0 = len(placed), len(mb.co)
        stems.clear()
        o_tall(mb, rng, p, kind, h)
        m, q, zz = placed[n0]
        if m is mb:
            put(m, v0, q[0], q[1], zz, h, None, kind, tall=True)
            spots[-1][0].stems = [(round(s[0] - q[0], 3), round(s[1] - q[1], 3), round(s[2], 3)) for s in stems]
    o_tall = patch(NV, "tall", tall)

    def plant(mb, rng, p, h, *a, **k):
        stems.append((p[0], p[1], h))
        return o_plant(mb, rng, p, h, *a, **k)
    o_plant = patch(NT, "ground_plant", plant)

    def behind(mb, v0, R, side, t):
        o_behind(mb, v0, R, side, t)
        s = 1.0 if t >= NV.FENCE_T else -1.0                     # outside or inside of the fence
        lim = NV.FENCE_T + 0.06 * s
        n = (R.n.x * side * s, R.n.y * side * s)
        d = s * lim + (R.a.x * n[0] + R.a.y * n[1])
        for sp, m, v in spots:
            if m is mb and v >= v0:
                sp.planes.append((n[0], n[1], d))
                if sp.away is None:
                    sp.away = n
    o_behind = patch(NV, "behind", behind)

    def kudzu(mb, rng, R, side, s0, length, top, inner, outer):
        register()
        o_kudzu(mb, rng, R, side, s0, length, top, inner, outer)
        t0 = side * NV.FENCE_T
        runs.append(Run(a=R.xy(s0 - length / 2, t0), b=R.xy(s0 + length / 2, t0), top=top, kind="kudzu", side=(-R.n.x * side, -R.n.y * side), ground=0.0, inner=inner, outer=outer, group="railway"))
    o_kudzu = patch(NV, "kudzu", kudzu)

    def climb(mb, rng, a, b, top, kind, ground, both=True):
        o_climb(mb, rng, a, b, top, kind, ground, both)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
        runs.append(Run(a=tuple(a), b=tuple(b), top=top, kind=kind, side=(-n[0], -n[1]), ground=ground, inner=0.36, outer=0.13, group="fence"))
    o_climb = patch(NB, "climb", climb)

    def ivy(mb, rng, p, d, back, h):
        n = o_ivy(mb, rng, p, d, back, h)
        if n:
            runs.append(Run(a=(p.x - d.x * 0.6, p.y - d.y * 0.6), b=(p.x + d.x * 0.6, p.y + d.y * 0.6), top=h, kind="ivy", side=(-back.x, -back.y), ground=0.0, inner=0.0, outer=0.3, group="coping"))
        return n
    o_ivy = patch(NB, "ivy", ivy)

    def shrub(mb, rng, q, z, d, H, kind):
        v0 = len(mb.co)
        o_shrub(mb, rng, q, z, d, H, kind)
        group[0], g = "shrubs", group[0]
        put(mb, v0, q[0], q[1], z, H, (-d.y, d.x), {NL.W_AOKI: "aoki", NL.W_YATSUDE: "yatsude"}[kind], tall=True)
        group[0] = g
    o_shrub = patch(NB, "shrub", shrub)

    def grouped(mod, name, g):
        f0 = getattr(mod, name)

        def f(*a, **k):
            g0, group[0] = group[0], g
            try:
                return f0(*a, **k)
            finally:
                group[0] = g0
        patch(mod, name, f)
    for name, g in (("belt", "belt"), ("lots", "verge_lots")):
        grouped(NV, name, g)
    for name, g in (("tufts", "tufts"), ("feet", "feet")):
        grouped(NB, name, g)
    site = None
    try:
        site = NG.Site(lay)
        made.clear()
        # --- Nature_Weeds: the groups are the comments 1) to 5) of _build_weeds; told apart by the call that made them
        NG._SITE, NG._SINK = site, None
        marks = []
        o_walk = patch(NG, "walk", lambda pl, step, rng: _marked(pl, step, rng))

        def _marked(pl, step, rng):
            marks.append(len(spots))
            return o_walk(pl, step, rng)
        NG._build_weeds(lay, NL.Mound(lay))
        first = len(spots)
        _name_groups(lay, [s for s, _, _ in spots[:first]])
        # --- Nature_WeedsVerge, Nature_WeedsLow
        made.clear()
        phase[0] = "verge"
        site.stats = {}
        NG._SITE, NG._SINK = site, None
        try:
            NV._build(lay)
        except TypeError:                                        # after everything is placed: the empty export
            raise
    finally:
        NG._SITE = NG._SINK = None
        for (mod, name), f in old.items():
            setattr(mod, name, f)
    out = [s for s, _, _ in spots]
    for i, s in enumerate(out):
        s.id = i
    for i, r in enumerate(runs):
        r.id = i
    cards = {name: np.array(m.co) for name, m in mains}
    return out, runs, site, cards


def _name_groups(lay, spots):
    """Groups of Nature_Weeds by place (the old code does not say which rule put a clump down)."""
    import nature_lib as NL
    rail = lay["railway"]["polyline"]
    lots = [[tuple(p) for p in l["outline"]] for l in lay["lots"] if l["use"] == "empty_lot"]
    roads = [r for r in lay["roads"] if r.get("zone", "core") == "core"]
    for s in spots:
        p = (s.x, s.y)
        pole = min(math.hypot(p[0] - q["pos"][0], p[1] - q["pos"][1]) for q in lay["poles"])
        if NL.poly_dist(p, rail) < 6.4:
            s.group = "railway"
        elif any(NL.inside(p, o) or NL.poly_dist(p, o + [o[0]]) < 0.4 for o in lots):
            s.group = "lots"
        elif pole < 0.36:
            s.group = "poles"
        else:
            d, r = min((NL.poly_dist(p, r["polyline"]) - r["width"] / 2, i) for i, r in enumerate(roads))
            wall = min(NL.poly_dist(p, w["polyline"]) for w in lay["walls"])
            side = roads[r]
            paved = side.get("sidewalk_left") or side.get("sidewalk_right")
            s.group = "walls" if wall < 0.3 else "kerb" if paved and -0.1 < d < 0.05 else "edge_joint" if d < 0.05 else "edge" if d < 0.6 else "yard_walls"


CLASS = (("IW_Gutter", LID), ("IW_Kerb_Joint", LID), ("IW_Manhole", LID), ("IW_Kerb", KERB), ("IW_Lot_Dirt", SOIL), ("IW_Lot_Gravel", GRAVEL), ("IW_Ground_Base", SOIL), ("IW_Nature_Gravel", GRAVEL),
         ("IW_Nature_Pad", PAVING), ("IW_Nature_Stone", PAVING), ("IW_Nature_Concrete", PAVING), ("IW_Nature_", SOIL), ("IW_Asphalt", ASPHALT), ("IW_Road", ASPHALT), ("IW_Paving", PAVING), ("IW_Sidewalk", PAVING),
         ("IW_Tile", PAVING), ("IW_Ballast", GRAVEL), ("IW_Rail", OTHER), ("IW_Concrete", PAVING), ("IW_Block", WALL), ("IW_Wall", WALL), ("IW_Bldg_Base", WALL), ("IW_Bldg", WALL))


def classify(name):
    for k, c in CLASS:
        if name.startswith(k):
            return c
    return OTHER


def _free(site, s, far=0.5):
    out = []
    for k in range(8):
        a = k * math.pi / 4
        d = (math.cos(a), math.sin(a))
        t = [site._first((s.x, s.y, s.z + z), d, far)[0] for z in (0.06, 0.20)]
        out.append(round(min([far] + [q for q in t if q is not None]), 3))
    return out


def _raster(site, spots, reach=0.45):
    """Ground height and material around every spot, 5 cm pixels: keys (ix, iy), z in mm, class."""
    import nature_ground as NG
    done, names = {}, {}
    n = int(math.ceil(reach / CELL))
    for s in spots:
        cx, cy = int(math.floor(s.x / CELL)), int(math.floor(s.y / CELL))
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                key = (cx + i, cy + j)
                if i * i + j * j > n * n or key in done:
                    continue
                best = (None, "")
                p = ((key[0] + 0.5) * CELL, (key[1] + 0.5) * CELL)
                down = NG.Vector((0, 0, -1))
                for T, mats in site.over(p):
                    o = NG.Vector((p[0], p[1], s.z + 0.45))
                    loc, nor, idx, d = T.ray_cast(o, down, 1.05)
                    while loc is not None and (nor.z <= 0.3 or mats[idx].startswith(NG.BARS)):
                        loc, nor, idx, d = T.ray_cast(loc + down * 1e-4, down, 1.05 - (o.z - loc.z))
                    if loc is not None and (best[0] is None or loc.z > best[0]):
                        best = (loc.z, mats[idx])
                done[key] = best
                names[best[1]] = names.get(best[1], 0) + 1
    keys = sorted(k for k, v in done.items() if v[0] is not None)
    return np.array(keys, np.int32), np.array([round(done[k][0] * 1000) for k in keys], np.int16), np.array([classify(done[k][1]) for k in keys], np.uint8), names


# ---------------------------------------------------------------- cache

def _pack(spots, runs):
    rows = []
    for s in spots:
        d = {k: getattr(s, k) for k in ("x", "y", "z", "h", "kind", "tall", "group", "chunk", "free")}
        for k in ("x", "y", "z", "h"):
            d[k] = round(float(d[k]), 4)
        d["away"] = None if s.away is None else [round(float(q), 4) for q in s.away]
        if s.planes:
            d["planes"] = [[round(float(q), 4) for q in p] for p in s.planes]
        if s.stems:
            d["stems"] = s.stems
        if s.size:
            d["size"] = [round(float(q), 3) for q in s.size]
        rows.append(d)
    rr = [{k: ([round(float(q), 4) for q in getattr(r, k)] if k in ("a", "b", "side") else getattr(r, k) if k in ("kind", "group") else round(float(getattr(r, k)), 4))
           for k in ("a", "b", "top", "kind", "side", "ground", "inner", "outer", "group")} for r in runs]
    return json.dumps({"version": VERSION, "spots": rows, "runs": rr}, separators=(",", ":"))


def _load():
    global _all, _ras
    if _all is None:
        z = np.load(CACHE)
        d = json.loads(z["meta"].tobytes().decode("utf-8"))
        assert d["version"] == VERSION, "spots/weed_spots.npz is from another version: --rebuild"
        S = []
        for i, r in enumerate(d["spots"]):
            s = Spot(id=i, **r)
            s.away = tuple(s.away) if s.away else None
            s.planes, s.stems = s.planes or [], s.stems or []
            S.append(s)
        R = [Run(id=i, **{k: tuple(v) if isinstance(v, list) else v for k, v in r.items()}) for i, r in enumerate(d["runs"])]
        _all = (S, R)
        _ras = {(int(a), int(b)): (int(h) / 1000.0, int(c)) for (a, b), h, c in zip(z["keys"], z["mm"], z["what"])}
    return _all


# ---------------------------------------------------------------- what the families use

def spots(lay=None):
    """All point plants, in the order the old code put them down."""
    return _load()[0]


def _share(lay=None):
    """ids that are herbs: those whose old cell was one, then further ones by a hash that comes in patches of about 1.5 m, until HERB_SHARE is reached; never moss, susuki, plain tufts on the ballast."""
    S = [s for s in spots(lay) if s.kind not in MINERAL and s.kind not in ("aoki", "yatsude")]
    own = [s for s in S if s.kind in HERBS]
    want = int(HERB_SHARE * len(S))
    ids = {s.id for s in own}
    if len(own) < want:
        rest = [s for s in S if s.id not in ids and s.kind not in ("susuki",)]
        rest.sort(key=lambda s: (random.Random("patch:%d:%d" % (math.floor(s.x / 1.5), math.floor(s.y / 1.5))).random(), s.id))
        ids |= {s.id for s in rest[:want - len(own)]}
    return ids


def herb_spots(lay=None):
    ids = _share(lay)
    return [s for s in spots(lay) if s.id in ids]


def grass_spots(lay=None):
    ids = _share(lay)
    return [s for s in spots(lay) if s.id not in ids and s.kind not in ("aoki", "yatsude")]


def shrub_spots(lay=None):
    return [s for s in spots(lay) if s.kind in ("aoki", "yatsude")]


def climber_runs(lay=None):
    return _load()[1]


def reach(s, az, far=0.5):
    """Free metres round a spot in the direction az (radians, east = 0, counter-clockwise), between the 8 measured ones the smaller neighbour counts half more. 0.5 = nothing in the way."""
    f = s.free or [far] * 8
    k = (az / (math.pi / 4)) % 8
    i, t = int(k) % 8, k - int(k)
    a, b = f[i], f[(i + 1) % 8]
    return min(far, a * (1 - t) + b * t, 1.45 * min(a, b))


def ground(x, y, z0=0.0):
    """(height, class) of the ground at a place, or (z0, None) where the raster knows nothing (more than 0.45 m from every spot)."""
    _load()
    r = _ras.get((int(math.floor(x / CELL)), int(math.floor(y / CELL))))
    return r if r is not None else (z0, None)


_rail = None


def clear(x, y, lay=None):
    """Nothing inside the structure gauge of the trains (3.95 m from the middle of the tracks) nor over the road beside the board fence (as nature_verge._build does it)."""
    global _rail
    if _rail is None:
        import wlib
        import nature_verge as NV
        lay = lay or wlib.load_layout()
        R = NV.Rail(lay)
        _rail = (R, R.st(lay["railway"]["fence"][0]["polyline"][0])[0], R.st(lay["railway"]["fence"][1]["polyline"][1])[0], NV.GAUGE_T, NV.ROAD_T)
    R, a0, b0, gauge, road = _rail
    s, t = R.st((x, y))
    if abs(t) > 12 or not 290 < s < 530:
        return x, y
    lim = min(max(abs(t), gauge), road if t < 0 and a0 - 1 < s < b0 + 1 else 99)
    return R.xy(s, math.copysign(lim, t)) if abs(lim - abs(t)) > 1e-4 else (x, y)


def rebuild():
    import wlib
    lay = wlib.load_layout()
    S, R, site, cards = record(lay)
    for s in S:
        s.free = _free(site, s)
    keys, mm, what, names = _raster(site, [s for s in S if s.kind not in ("aoki", "yatsude")])
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, meta=np.frombuffer(_pack(S, R).encode("utf-8"), np.uint8), keys=keys, mm=mm, what=what)
    return S, R, cards, names


def compare(cards):
    """The vertices of the old cards against the committed FBX files: 0 = every plant stands where it stands in the game."""
    import bpy
    import wlib
    from scipy.spatial import cKDTree
    out = {}
    for fbx in ("Nature_Weeds", "Nature_WeedsVerge"):
        wlib.reset_scene()
        bpy.ops.import_scene.fbx(filepath=os.path.join(wlib.WORLD_DIR, fbx + ".fbx"))
        have = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in bpy.data.objects if o.type == "MESH"])
        want = np.concatenate([c for n, c in cards.items() if (n == "Nature_Weeds") == (fbx == "Nature_Weeds")])
        d = cKDTree(have).query(want)[0]
        e = cKDTree(want).query(have)[0]
        out[fbx] = (len(want), len(have), int((d > 0.005).sum()), int((e > 0.005).sum()), round(float(d.max()), 3))
    wlib.reset_scene()
    return out


if __name__ == "__main__":
    if "--rebuild" in sys.argv:
        S, R, cards, names = rebuild()
        print("ground materials", sorted(names.items(), key=lambda q: -q[1]))
        if "--compare" in sys.argv:
            print("vertices recorded / in the game, not found there, not found here, furthest:", compare(cards))
    from collections import Counter
    S = spots()
    print(len(S), "spots", Counter(s.kind for s in S).most_common())
    print(Counter((s.chunk, s.group) for s in S).most_common())
    print("herbs", len(herb_spots()), Counter(s.kind for s in herb_spots()).most_common())
    print("grass", len(grass_spots()), Counter(s.kind for s in grass_spots()).most_common())
    print("runs", Counter(r.kind for r in climber_runs()), "shrubs", len(shrub_spots()))
