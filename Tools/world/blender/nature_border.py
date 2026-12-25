"""nature_border.py - what grows at the borders of the town where a lamp or the player's way comes near (graphics round 2, P6; FR-342).

Everything goes into Nature_WeedsVerge.fbx (nature_verge.build calls add()): same materials, same cells, no collider.
  tufts     grass, foxtail and mugwort along the borders of soft ground with road, pavement and house walls, in patches; dense in the light of a lamp and
            beside the walk routes, thin elsewhere. The borders come from Tools/world/textures/town_ground_mask.png (town_wear.py), so run
            it after the ground: a tuft stands where the flat border pieces of streets_edges.py meet the asphalt.
  feet      patches of one or two kinds at the foot of walls and fences, both sides.
  climbers  morning glory and kudzu on chain-link fences (CLIMB), closed in the middle, frayed at the ends, runners on the ground.
  shrubs    aoki and yatsude behind the block walls near a lamp: the tops stand 0.1 to 0.4 m over the wall in the light, none before a front door or a
            lit window (FR-556); here and there ivy over the coping.
Nothing on road or pavement (at most a hand over the border), nothing in front of a shop or a front door, nothing at the cafe (its yard is its own).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import nature_ground as NG  # noqa: E402
import nature_lib as NL  # noqa: E402
import nature_trees as NT  # noqa: E402

WILD, GARDEN = "IW_Nature_WildAtlas", "IW_Nature_GardenAtlas"
MASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures", "town_ground_mask.png")
X0, Z0, RES = -90.0, -95.0, 0.125                     # as town_wear.py
SOIL, ROAD, PAVE, LOT, HOUSE = range(5)
LAMP_REACH = {"pole_arm": 10.0, "lantern3": 9.0, "security": 6.5, "port_post": 7.0}
CAFE = "b_cafe_yotaka"
SOFT = ("IW_Nature_", "IW_Ground_Base")                # what a shrub can grow out of; everything else is a pad, a step, a footing, paving
# fences with something on them: wall id, end from which s counts (0 / 1), s, length, how much of the height, plant
CLIMB = (("w_p1_chainlink", 0, 0.3, 4.6, 1.0, "glory"), ("w_p1_chainlink", 0, 10.6, 3.0, 0.45, "kudzu"), ("w_u2_088", 0, 0.4, 3.6, 1.0, "glory"),
         ("w_u2_313", 0, 0.2, 2.2, 1.0, "kudzu"), ("w_u2_208", 0, 0.2, 2.6, 1.0, "glory"), ("w_u2_191", 0, 0.4, 2.8, 0.9, "glory"),
         ("w_u2_132", 1, 0.5, 3.4, 1.0, "kudzu"), ("w_u2_344", 0, 0.2, 2.4, 1.0, "glory"), ("w_u2_251", 0, 0.4, 2.8, 0.9, "kudzu"))


class Light:
    """How near a lamp a place is (1 under it, 0 out of reach), and how near a way the player walks."""

    def __init__(self, lay):
        self.lamps = [(q["pos"][0], q["pos"][2], LAMP_REACH.get(q["kind"], 3.5)) for q in lay["lamps"] if q["pos"][1] < 7.5]
        self.ways = [lay["walk_route"], lay["walk_route_2"]]

    def lamp(self, p):
        return max([0.0] + [1.0 - math.hypot(p[0] - x, p[1] - z) / r for x, z, r in self.lamps])

    def way(self, p, reach=11.0):
        return max(0.0, 1.0 - min(NL.poly_dist(p, w) for w in self.ways) / reach)


def noise(x, z):
    """Slow patches of 1.5-4 m, about 0..1."""
    return 0.5 + 0.25 * (math.sin(1.9 * x + 1.3 * math.sin(0.7 * z)) + math.sin(1.7 * z + 1.1 * math.sin(0.9 * x) + 1.0))


# ---------------------------------------------------------------- tufts along the borders

def borders():
    """Points of soft ground (every 0.125 m) that touch road, pavement or a house: (x, z, normal towards the soft side, hard class)."""
    m = np.round(np.asarray(Image.open(MASK)).astype(float) / 60).astype(int)[::-1]
    soft = (m == SOIL) | (m == LOT)
    out = []
    for hard in (ROAD, PAVE, HOUSE):
        h = m == hard
        touch = soft & ndi.binary_dilation(h)
        gz, gx = np.gradient(ndi.gaussian_filter(h.astype(np.float32), 2.0))
        for iz, ix in zip(*np.nonzero(touch)):
            n = Vector((-gx[iz, ix], -gz[iz, ix]))
            if n.length > 1e-4:
                n.normalize()
                out.append((X0 + (ix + 0.5) * RES, Z0 + (iz + 0.5) * RES, n.x, n.y, hard, int(m[iz, ix])))
    return out


def patch(x, z):
    """As noise(), at half the pace: one long run of weeds, then nothing for ten metres."""
    return noise(0.5 * x + 3.1, 0.5 * z + 1.7)


JOINTS = SOFT + ("IW_Lot_Dirt", "IW_Lot_Gravel")


def joint(x, z, nx, nz, reach=0.62):
    """From a border point towards the soft side, over gutter wall, lid and kerb, to the first place where something can grow: the open joint."""
    if NG._SITE is None:
        return x, z
    for k in range(int(reach / 0.04)):
        q = (x + nx * 0.04 * k, z + nz * 0.04 * k)
        if NG._SITE.under(q, 0.4)[1].startswith(JOINTS):
            return q
    return None


def tufts(low, rng, lay, light, keep):
    """One chance per border pixel. In a patch every 12-20 cm a clump, between patches nothing: a border in rows looks planted. Never on a lid
    (critic of round 3, point 14): the patches stand in the joint behind it."""
    n = 0
    fronts = []
    for b in lay["buildings"]:
        f = math.radians(b["facing"])
        fronts.append((Vector(b["center"]), Vector((math.sin(f), math.cos(f))), b["size"], b["id"] == CAFE, bool(b.get("shop"))))
    spots = borders()
    rng.shuffle(spots)
    taken = set()
    for x, z, nx, nz, hard, cls in spots:
        p = (x, z)
        way = light.way(p)
        if way <= 0.0:
            continue
        lamp = light.lamp(p)
        rate = (0.10 + 0.80 * lamp + 0.28 * way) * (0.45 if cls == LOT else 1.0) * (0.55 if hard == HOUSE else 1.0)
        if patch(x, z) < 0.62 - 0.16 * lamp or rng.random() > rate:
            continue
        cell = (int(x / 0.13), int(z / 0.13))
        if cell in taken:
            continue
        stop = False
        for c, f, size, cafe, shop in fronts:
            r = Vector(p) - c
            if r.length > 14.0:
                continue
            al, dep = abs(r.dot(Vector((f.y, -f.x)))), r.dot(f)
            if cafe and al < size[0] / 2 + 2.5 and -size[1] / 2 - 1.5 < dep < size[1] / 2 + 4.0:
                stop = True
            if dep > size[1] / 2 - 0.5 and dep < size[1] / 2 + (3.0 if shop else 0.9) and al < size[0] / 2 + 0.2:      # doors, shop windows
                stop = True
        if stop:
            continue
        taken.add(cell)
        s = rng.uniform(0.0, 0.16) if hard != HOUSE else rng.uniform(0.05, 0.16)
        q = (x + nx * s, z + nz * s) if hard == HOUSE else joint(x, z, nx, nz)
        if q is None:
            continue
        if hard != HOUSE:                                        # out of the joint itself, a finger wide
            q = (q[0] + nx * 0.25 * s, q[1] + nz * 0.25 * s)
        tall = rng.random() < (0.10 if cls == SOIL else 0.0)
        h = rng.uniform(0.07, 0.17) if cls == LOT else rng.uniform(0.24, 0.42) if tall else rng.uniform(0.09, 0.24)
        if not keep(q, h):
            continue
        cells = (NL.W_CRAB, NL.W_DRY, NL.W_FOXTAIL, NL.W_DOKUDAMI, NL.W_DRY) if h < 0.2 else (NL.W_FOXTAIL, NL.W_CRAB, NL.W_FOXTAIL, NL.W_MUGWORT, NL.W_FLEABANE)
        NV_grass(low, rng, q, h, out=(nx, nz), cells=cells)
        n += 1
    return n


def feet(low, rng, a, b, side, light, keep):
    """The foot of a wall on one side (side = unit normal away from it): patches of 0.5-1.2 m, higher in the middle, bare wall between them."""
    a, b, side = Vector(a), Vector(b), Vector(side)
    L, d, n = (b - a).length, (b - a).normalized(), 0
    s = rng.uniform(0.2, 1.5)
    while s < L - 0.15:
        c = a + d * s
        g, w = light.lamp((c.x, c.y)), light.way((c.x, c.y))
        half = rng.uniform(0.25, 0.65)
        if w > 0 and rng.random() < 0.20 + 0.55 * g + 0.15 * w:
            hm = rng.uniform(0.16, 0.38)
            cells = rng.choice(((NL.W_FOXTAIL, NL.W_CRAB, NL.W_FOXTAIL), (NL.W_DOKUDAMI, NL.W_DOKUDAMI, NL.W_CRAB), (NL.W_MUGWORT, NL.W_CRAB, NL.W_DRY), (NL.W_CRAB, NL.W_DRY, NL.W_FOXTAIL)))
            for k in range(int(half * 2 / 0.13)):
                t = rng.uniform(-1, 1)
                q = c + d * t * half + side * rng.uniform(0.05, 0.05 + 0.13 * (1 - abs(t)))
                h = hm * (1.0 - 0.6 * abs(t)) * rng.uniform(0.7, 1.1)
                if keep((q.x, q.y), h):
                    NV_grass(low, rng, (q.x, q.y), h, out=side, cells=cells)
                    n += 1
        s += half + rng.uniform(0.6, 2.2)
    return n


def NV_grass(*a, **k):
    import nature_verge                                          # it imports this module
    nature_verge.grass(*a, **k)


# ---------------------------------------------------------------- climbers

CARD_CLIMBERS = False                                  # False: climbers on fences and ivy on copings are geometry in Nature_WeedsHerbs (Tools/world/plants/pl_herbs.py climber_parts()); the places and every random number stay as they were


def climb(mb, rng, a, b, top, kind, ground, both=True):
    """Leaves on a fat skin round a fence from a to b: up the near side, over the top, half down the other side; ragged at both ends and along the top."""
    if not CARD_CLIMBERS:
        mb = NL.MB()                                                                 # drawn beside the chunk
    a, b = Vector(a), Vector(b)
    L, d = (b - a).length, (b - a).normalized()
    n = Vector((-d.y, d.x))
    prof = [(-0.36, 0.06), (-0.14, 0.24), (-0.09, top * 0.6), (-0.05, top - 0.02), (0.0, top + 0.07), (0.05, top - 0.04), (0.09, top * 0.55), (0.13, 0.22)]
    segs = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(prof, prof[1:])]
    total = sum(segs)
    glory = kind == "glory"
    rect = NL.GARDEN[NL.G_MGCURTAIN] if glory else NL.WILD[NL.W_KUDZU]
    mat, size = (GARDEN, (0.34, 0.50)) if glory else (WILD, (0.36, 0.56))
    ph = rng.uniform(0, 7)
    count = int(L * total * (17.0 if glory else 16.0))
    for _ in range(count):
        u, v = rng.uniform(-1, 1), rng.random() * total
        reach = 0.94 - 0.85 * max(0.0, abs(u) - 0.35) / 0.65 + 0.17 * math.sin(2.7 * u * L + ph) + 0.10 * math.sin(6.1 * u * L)
        near = v if v < total * 0.5 else total - v                                  # height up either side
        if near > total * 0.5 * reach:
            continue
        i = 0
        while i < len(segs) - 1 and v > segs[i]:
            v -= segs[i]
            i += 1
        f, p, q = v / segs[i], prof[i], prof[i + 1]
        x, z = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
        nx, nz = -(q[1] - p[1]) / segs[i], (q[0] - p[0]) / segs[i]
        c = a + d * (L * 0.5 * (1 + u)) + n * (x + nx * 0.05 * math.sin(3 * u * L + 4 * v))
        nn = Vector((n.x * nx, n.y * nx, nz)) + Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(-0.1, 0.4)))
        w = rng.uniform(*size)
        t = min(1.0, max(0.0, z / top))
        y = 1.0 if rng.random() > 0.10 else rng.uniform(0.3, 0.8)
        NL.card(mb, (c.x, c.y, ground + max(z, 0.10)), tuple(nn.normalized()), w, w * rng.uniform(0.9, 1.1), rect, mat, roll=rng.uniform(-0.6, 0.6),
                ln=tuple((nn + Vector((0, 0, 0.45))).normalized()), col=[(0.45 + 0.35 * t, 0.85, y)] * 2 + [(0.7 + 0.3 * t, 0.6, y)] * 2)
    return count


# ---------------------------------------------------------------- shrubs behind walls

CARD_SHRUBS = False                                    # False: the shrubs are pieces of their own (Tools/world/plants/pl_shrubs.py places()); the places, the ivy and every random number stay as they were
GATE = 0.60                                            # m: this far to both sides the wall has to stand (gates, car pads)


def walled(p, d, side, h, half=GATE):
    """The wall of height h that the plan has at p (2D, direction d, `side` = the side it is looked at from) really stands from half a gate before p to
    half a gate behind it. The wall lines of the plan do not know their openings (nature_lib.front_wall_lines); the built houses do (R4S-2)."""
    if NG._SITE is None:
        return True
    return all(NG._SITE.face(p + d * (half * k / 2), side, z * h) for k in (-2, -1, 0, 1, 2) for z in (0.35, 0.62))


def soft(q, back, r=0.32):
    """Earth under q, and no step, pad or paving within r of it on the garden side (`back`) and to both sides. The plinth of the house may be that near:
    a strip of earth between a wall and a house is where such shrubs stand."""
    if NG._SITE is None:
        return True
    a0 = math.atan2(back[1], back[0])
    ring = [(q[0] + math.cos(a0 + k * math.pi / 4) * r, q[1] + math.sin(a0 + k * math.pi / 4) * r) for k in range(-2, 3)]
    return NG._SITE.under(q)[1].startswith(SOFT) and all(NG._SITE.under(p)[1].startswith(SOFT + ("IW_Bldg_Base",)) for p in ring)


BRIGHT = ("IW_Window_Lit", "IW_Bldg_Door", "IW_Bldg_ShopGlassLit")
FRONT = 8.0                                            # m: so far behind the wall a front door or a lit window keeps its view


def before_light(p, back, z):
    """True if a front door or a lit window lies within FRONT behind p, in the fan of 60 degrees in which somebody on the road sees it past the wall.
    A shrub there takes the warm porch out of the picture: a lit garden wall below, a flat green field above it (C4F-4)."""
    if NG._SITE is None:
        return False
    a0 = math.atan2(back.y, back.x)
    for k in range(-2, 3):
        d = Vector((math.cos(a0 + k * math.pi / 12), math.sin(a0 + k * math.pi / 12)))
        if NG._SITE.sees((p.x + d.x * 0.15, p.y + d.y * 0.15, z), d, FRONT).startswith(BRIGHT):
            return True
    return False


def shrub(mb, rng, q, z, d, H, kind):
    """One shrub: four or five heads of leaves of about 0.9 m near the top (a leaf is 10 to 17 cm long then), two cards on the ground that close it below.
    Cards as high as the shrub had leaves of 40 cm (C4F-4)."""
    for k in range(rng.randint(4, 5)):
        c = rng.uniform(0.78, 1.02)
        o = d * rng.uniform(-0.38, 0.38)
        NT.ground_plant(mb, rng, (q[0] + o.x, q[1] + o.y, z + max(0.0, H * rng.uniform(0.84, 1.0) - c)), c, kind, n=1, w=c, spread=0.05, lean=0.22)
    NT.ground_plant(mb, rng, (q[0], q[1], z), min(1.1, 0.75 * H), kind, n=2, w=0.95, spread=0.08, lean=0.14)


def ivy(mb, rng, p, d, back, h):
    """Ivy over the coping, down the road side: three or four sheets side by side that overlap, two that lie on top. Single leaf cards spread over a metre
    hung on the wall like black rags (C4A-5). Leaf size of the cell at 0.55 m: 4 to 5 cm."""
    if not CARD_CLIMBERS:
        mb = NL.MB()
    s = NG._SITE
    top, on = s.under((p.x + back.x * 0.02, p.y + back.y * 0.02), h + 0.4) if s else (h, "")
    if top is None or abs(top - h) > 0.35 or on.startswith(NG.BARS) or on.startswith(SOFT):          # it lies on a coping, whatever height that has, or it is not there
        return 0
    n = rng.randint(3, 4)
    deep = rng.uniform(0.34, 0.62)
    rect = NL.WILD[NL.W_KUDZU]
    done = 0
    for k in range(n + 2):
        u = (k - (n - 1) / 2) * 0.30 if k < n else rng.uniform(-0.3, 0.3)
        o = p + d * (u + rng.uniform(-0.05, 0.05))
        out = 0.10
        if s:                                                              # the road face of the wall or of its coping, whichever stands out further
            t = [s.reach((o.x - back.x * 0.6, o.y - back.y * 0.6, top - e), back, 0.9) for e in (0.02, 0.20)]
            if None in t:                                                  # the wall ends here
                continue
            out = 0.6 - min(t)
        r = (rect[2], rect[1], rect[0], rect[3]) if rng.random() < 0.5 else rect
        w = rng.uniform(0.46, 0.60)
        if k < n:
            nn = Vector((-back.x, -back.y, 0.10)) + Vector((d.x, d.y, 0)) * rng.uniform(-0.15, 0.15)
            c, H, a = o - back * (out + 0.025 + 0.012 * (k % 2)), deep * rng.uniform(0.7, 1.0) * (1.0 if 0 < k < n - 1 else 0.72), 1.0
            z = top + 0.04
        else:
            nn = Vector((-back.x * 0.25, -back.y * 0.25, 1.0))
            c, H, a = o - back * (out - 0.10), rng.uniform(0.30, 0.38), 0.5
            z = top + 0.035 + 0.01 * (k % 2)
        NL.card(mb, (c.x, c.y, z), tuple(nn.normalized()), w, H, r, WILD, roll=rng.uniform(-0.12, 0.12), anchor=a, up_hint=(0, 0, 1) if k < n else (back.x, back.y, 0.2),
                ln=tuple((nn + Vector((0, 0, 0.45))).normalized()), col=[(0.72, 0.60, 1.0)] * 2 + [(1.0, 0.90, 1.0)] * 2)
        done += 1
    return done


def shrubs(mb, rng, a, b, back, h, light, keep):
    """Broad-leaved shrubs 0.45 m behind a wall (back = direction from the wall into the garden), only where a lamp reaches the wall top; 0.1 to 0.4 m of
    them show over it. None before a front door or a lit window. Every wall has a seed of its own: a change at one leaves the others alone."""
    a, b, back = Vector(a), Vector(b), Vector(back)
    rng = random.Random("nature:shrubs:%.1f:%.1f:%.1f" % (a.x, a.y, b.x))
    L, d, n = (b - a).length, (b - a).normalized(), 0
    s = rng.uniform(0.3, 0.8)
    while s < L - 0.3:
        p = a + d * s
        g = light.lamp((p.x, p.y))
        step = rng.uniform(0.75, 1.5)
        if g > 0.18 and noise(p.x * 0.7, p.y * 0.7) > 0.36:
            q = p + back * rng.uniform(0.40, 0.62)
            if not (keep((q.x, q.y), 0.4) and walled(p, d, -back, h) and soft((q.x, q.y), back)):
                step = 0.3                                                           # a gate, a pad, a step: look again a hand further on
            elif before_light(p, back, h + 0.25):
                NG._SITE.count("skip_front")
            else:
                sink, _, z = NG._placed(mb, (q.x, q.y), 0.0, 0.4)
                kind = NL.W_AOKI if rng.random() < 0.68 else NL.W_YATSUDE
                if not CARD_SHRUBS:
                    sink = NL.MB()                                                   # drawn beside the chunk: only its height goes into PLACES
                v0 = len(sink.co)
                shrub(sink, rng, (q.x, q.y), z, d, h + rng.uniform(0.10, 0.40), kind)
                for i in range(v0, len(sink.co)):                                    # the cards are wider than the bed is deep: nothing through the wall
                    c = Vector(sink.co[i])
                    over = (Vector((c.x, c.y)) - a).dot(-back) - (0.06 if c.z > z + h else -0.15)
                    if over > 0:
                        sink.co[i] = (c.x + back.x * over, c.y + back.y * over, c.z)
                n += 1
                if rng.random() < 0.30:
                    ivy(mb, rng, p, d, back, h)
                PLACES.append((round(q.x, 2), round(q.y, 2), round(max(c[2] for c in sink.co[v0:]), 2)))
        s += step
    return n


PLACES = []                                            # (x, y, top) of every shrub of the last run


def add(mb, low, lay, keep):
    """Everything of this file into the two builders of nature_verge. Returns counts."""
    rng = random.Random("nature:border")
    light = Light(lay)
    walls = {w["id"]: w for w in lay["walls"]}
    t0 = mb.tris() + low.tris()
    r = {"tufts": tufts(low, rng, lay, light, keep)}
    r["tuft_tris"] = mb.tris() + low.tris() - t0
    for wid, end, s, length, share, kind in CLIMB:
        w = walls[wid]
        pl = [Vector(p) for p in w["polyline"]][:2]
        if end:
            pl = pl[::-1]
        d = (pl[1] - pl[0]).normalized()
        length = min(length, (pl[1] - pl[0]).length - s - 0.1)
        a = pl[0] + d * s
        g, _ = NG._SITE.ground(tuple(a + d * length / 2 + Vector((-d.y, d.x)) * 0.25), 0.1) if NG._SITE and NG._SITE.trees else (0.0, False)
        climb(mb, rng, a, a + d * length, w["height"] * share, kind, g or 0.0)
    r["climber_tris"] = mb.tris() + low.tris() - t0 - r["tuft_tris"]
    t1, n = low.tris(), 0
    for w in lay["walls"]:
        if w["kind"] in ("board", "hoarding", "guardrail", "low_stone"):
            continue
        off = 0.0 if w["kind"] in ("chainlink", "steel_fence", "aluminium_fence", "bamboo_fence") else 0.07
        for a, b in zip(w["polyline"], w["polyline"][1:]):
            a, b = Vector(a), Vector(b)
            k = Vector((-(b - a).y, (b - a).x)).normalized()
            n += feet(low, rng, a + k * off, b + k * off, k, light, keep) + feet(low, rng, a - k * off, b - k * off, -k, light, keep)
    for a, b, nrm, kind in NL.front_wall_lines(lay):
        n += feet(low, rng, a, b, nrm, light, keep)
    r["feet"], r["feet_tris"] = n, low.tris() - t1
    t1 = mb.tris()
    n = 0
    PLACES.clear()
    road = lambda p: min(NL.poly_dist(tuple(p), q["polyline"]) - q["width"] / 2 for q in lay["roads"])
    for w in lay["walls"]:
        if w["kind"] not in ("block", "block_fence") or not 0.9 < w["height"] < 1.9:
            continue
        for a, b in zip(w["polyline"], w["polyline"][1:]):
            a, b = Vector(a), Vector(b)
            d = (b - a).normalized()
            m, k = (a + b) / 2, Vector((-d.y, d.x))
            back = k if road(m + k) > road(m - k) else -k                             # the garden side
            n += shrubs(mb, rng, a, b, back, w["height"], light, keep)
    for a, b, nrm, kind in NL.front_wall_lines(lay):
        if kind != "return":
            n += shrubs(mb, rng, a, b, -Vector(nrm), 1.4 if kind == "block" else 1.2, light, keep)
    r["shrubs"], r["shrub_tris"], r["shrub_top"] = n, mb.tris() - t1, max(q[2] for q in PLACES)
    return r
