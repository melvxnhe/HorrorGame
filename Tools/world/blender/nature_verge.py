"""nature_verge.py - the summer weeds of the railway verge and of the empty lots (graphics loop GR-8 / GR-15; FR-195).

  Nature_WeedsVerge.fbx   the belt on both sides of the board fence and of the chain-link fence behind the tracks: crabgrass and foxtail
                          0.2-0.4 m, clumps of horseweed and goldenrod 1.1-1.7 m every 2-5 m, susuki 1.3-1.6 m, kudzu over the fence in five
                          places; in the empty lots tall growth at the back and in the corners and a trodden diagonal path that stays free.

No collider (the builder's name rule "weed"), nothing over the road, nothing inside the structure gauge of the trains, nothing tall within 9 m of
the level crossing. Weeds stand on the real ground of the street chunks (nature_ground.Site). nature_ground.build_weeds keeps its low tufts.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
from mathutils import Vector  # noqa: E402

import nature_border  # noqa: E402
import nature_ground as NG  # noqa: E402
import nature_lib as NL  # noqa: E402
import nature_trees as NT  # noqa: E402

WEED = "IW_Nature_WeedAtlas"
WILD = "IW_Nature_WildAtlas"
FENCE_T = 5.3            # the fences stand 5.3 m from the middle of the two tracks
GAUGE_T = 3.95           # nothing grows nearer to the middle than this (outer track 1.9 + train 1.45 + 0.6 m)
ROAD_T = 5.95            # the road beside the board fence starts here
CROSS_TALL = 9.0
KUDZU = ((-1, 396.0, 5.5), (-1, 433.0, 4.0), (-1, 498.0, 5.0), (1, 352.0, 6.0), (1, 418.0, 6.5))      # side, s, length


def behind(mb, v0, R, side, t):
    """Vertices from v0 on stay on the side of the fence where the clump grows (cards are wider than the clump is deep)."""
    lim = FENCE_T - 0.06 if t < FENCE_T else FENCE_T + 0.06
    for i in range(v0, len(mb.co)):
        s, tt = R.st(mb.co[i][:2])
        a = side * tt
        b = min(a, lim) if t < FENCE_T else max(a, lim)
        if a != b:
            x, y = R.xy(s, side * b)
            mb.co[i] = (x, y, mb.co[i][2])


class Rail:
    """s = metres along the line, t = metres to the left of it (north-west)."""

    def __init__(self, lay):
        a, b = (Vector(p) for p in (lay["railway"]["polyline"][0], lay["railway"]["polyline"][-1]))
        self.a, self.d = a, (b - a).normalized()
        self.n = Vector((-self.d.y, self.d.x))
        self.cross = self.st(lay["railway"]["crossing"]["pos"])[0]

    def st(self, p):
        r = Vector(p) - self.a
        return r.dot(self.d), r.dot(self.n)

    def xy(self, s, t):
        p = self.a + self.d * s + self.n * t
        return (p.x, p.y)


def grass(mb, rng, p, h, out=None, cells=(NL.W_FOXTAIL, NL.W_CRAB, NL.W_FOXTAIL, NL.W_DRY, NL.W_MUGWORT, NL.W_DRY), n=2):      # a third is straw: pale enough to be seen beside the road at night
    """One clump of the belt: n wide upright cards, a little turned out of the row."""
    mb, p, z = NG._placed(mb, p, 0.0, h)
    c = rng.choice(cells)
    y = 1.0 if rng.random() > 0.28 else rng.uniform(0.2, 0.7)
    a0 = rng.uniform(0, math.pi)
    for k in range(n):
        a = a0 + math.pi * k / n + rng.uniform(-0.25, 0.25)
        nn = Vector((math.cos(a), math.sin(a), 0))
        lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
        if out is not None:
            lean += Vector((out[0], out[1], 0)) * 0.2
        up = (Vector((0, 0, 1)) + lean).normalized()
        w, hh = h * rng.uniform(1.0, 1.5), h * rng.uniform(0.85, 1.15)
        r = NL.WEED[c]
        r = (r[2], r[1], r[0], r[3]) if rng.random() < 0.5 else r
        NL.card(mb, (p[0] + rng.uniform(-0.06, 0.06), p[1] + rng.uniform(-0.06, 0.06), z - 0.03), nn, w, hh, r, WEED, anchor=0.0, up_hint=tuple(up),
                ln=tuple((up + nn * 0.3).normalized()), col=[(0.30, 1.0, y)] * 2 + [(0.95, 0.25, y)] * 2)


def tall(mb, rng, p, kind, h):
    """A clump of one tall species. Stems of horseweed and goldenrod stand 15-30 cm apart, susuki is one fountain of blades."""
    mb, p, z = NG._placed(mb, p, 0.0, 0.3)
    if kind == "susuki":
        NT.ground_plant(mb, rng, (p[0], p[1], z), h, NL.W_SUSUKI, n=4, w=h * 0.95, spread=0.10, lean=0.12)
        return
    cell = NL.WILD_GOLD if kind == "gold" else NL.WILD_HORSE
    for k in range(rng.randint(4, 7)):
        q = (p[0] + rng.uniform(-0.38, 0.38), p[1] + rng.uniform(-0.38, 0.38), z)
        NT.ground_plant(mb, rng, q, h * rng.uniform(0.72, 1.05), cell, n=2, w=h * 0.42, spread=0.03, lean=0.10)


def kudzu(mb, rng, R, side, s0, length, top, inner, outer):
    """Kudzu over a fence: leaf sheets laid on a fat skin around the fence (up from the track side, over the top, down on the other side), closed
    in the middle, frayed at both ends, with runners on the ground and two that have found nothing to climb."""
    t0 = side * FENCE_T
    prof = [(-inner - 0.45, 0.10), (-inner, 0.34), (-0.20, top * 0.62), (-0.12, top + 0.02), (0.0, top + 0.13), (0.14, top - 0.05), (0.20, top * 0.62), (outer, 0.22)]
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof, prof[1:])]
    total = sum(segs)
    n = int(length * total * 19.0)
    for k in range(n):
        u = rng.uniform(-1, 1)
        v = rng.random() * total
        fray = 1.0 - 0.7 * max(0.0, abs(u) - 0.6) / 0.4                       # ends: only over the lower part of the track side
        if v > total * fray * (0.88 + 0.12 * math.sin(2.1 * u * length + s0) + 0.10 * math.sin(5.3 * u * length)):
            continue
        i = 0
        while i < len(segs) - 1 and v > segs[i]:
            v -= segs[i]
            i += 1
        f = v / segs[i]
        a, b = prof[i], prof[i + 1]
        x, z = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        nx, nz = -(b[1] - a[1]) / segs[i], (b[0] - a[0]) / segs[i]               # outwards of the profile (first leg: up and to the track)
        bump = 0.07 * math.sin(2.3 * u * length + 5.0 * v)
        x, z = x + nx * (0.03 + bump), z + nz * (0.03 + bump)
        s = s0 + u * length / 2
        q = R.xy(s, t0 + side * x)
        nn = Vector((R.n.x * side * nx, R.n.y * side * nx, nz)) + Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0.0, 0.5)))
        w = rng.uniform(0.40, 0.62)
        deep = min(1.0, max(0.0, z / top))
        NL.card(mb, (q[0], q[1], max(z, 0.08)), tuple(nn.normalized()), w, w * rng.uniform(0.9, 1.15), NL.WILD[NL.W_KUDZU], WILD, roll=rng.uniform(-0.5, 0.5),
                ln=tuple((nn + Vector((0, 0, 0.5))).normalized()),
                col=[(0.45 + 0.35 * deep, 0.8, rng.uniform(0.75, 1.0))] * 2 + [(0.65 + 0.35 * deep, 0.5, rng.uniform(0.75, 1.0))] * 2)
    for k in range(2):                                                           # shoots that stand over the top and hang back
        q = R.xy(s0 + rng.uniform(-0.3, 0.3) * length, t0)
        d = Vector((R.d.x * rng.uniform(-1, 1), R.d.y * rng.uniform(-1, 1), 0))
        NL.card(mb, (q[0], q[1], top + 0.05), (R.n.x, R.n.y, 0.2), 0.26, 0.5, NL.WILD[NL.W_KUDZU], WILD, anchor=0.0, up_hint=tuple((Vector((0, 0, 1)) + d).normalized()),
                ln=(0, 0, 1), col=[(0.9, 0.6, 1.0)] * 2 + [(1.0, 0.0, 0.9)] * 2)


def belt(mb, low, rng, R, s0, s1, side, t_in, t_out, per_m, hmin, hmax, tall_t, keep, tall_step=(2.0, 5.0), out=None):
    """Belt from s0 to s1 between two distances from the track: density comes and goes in patches of 3-8 m."""
    ph = rng.uniform(0, 7)
    s = s0
    while s < s1:
        thick = 0.62 + 0.38 * math.sin(s * 0.9 + ph) * math.sin(s * 0.37 + 2 * ph)
        s += 1.0 / (per_m * max(0.3, thick))
        t = rng.uniform(t_in, t_out)
        f = 1.0 - abs(t - FENCE_T) / max(0.3, abs(t_in - FENCE_T), abs(t_out - FENCE_T))          # highest at the fence
        h = (hmin + (hmax - hmin) * (0.35 + 0.65 * f) * rng.uniform(0.6, 1.1)) * (0.8 + 0.3 * thick)
        p = R.xy(s, side * t)
        if keep(p, h):
            v0 = len(low.co)
            grass(low, rng, p, h, out=out)
            behind(low, v0, R, side, t)
    if tall_t is None:
        return
    v0 = len(mb.co)
    s = s0 + rng.uniform(1.0, 3.0)
    while s < s1 - 0.5:
        if abs(s - R.cross) > CROSS_TALL:
            kind = rng.choices(("horse", "gold", "susuki"), (0.40, 0.33, 0.27))[0]
            p = R.xy(s, side * rng.uniform(*tall_t))
            h = rng.uniform(1.25, 1.9) if kind != "susuki" else rng.uniform(1.3, 1.75)
            if keep(p, 0.3):
                tall(mb, rng, p, kind, h)
                if rng.random() < 0.4:                                          # a colony: the same species again beside it, lower
                    q = R.xy(s + rng.uniform(0.5, 0.9), side * rng.uniform(*tall_t))
                    if keep(q, 0.3):
                        tall(mb, rng, q, kind, h * rng.uniform(0.6, 0.85))
        s += rng.uniform(*tall_step)
    behind(mb, v0, R, side, tall_t[0])


# ---------------------------------------------------------------- empty lots

def lot_path(lot):
    """The short cut people have trodden through an empty lot: corner to corner over the longer diagonal, slightly bent. [(x, y), ...]"""
    p = [Vector(q) for q in lot["outline"]]
    i = 0 if (p[2] - p[0]).length >= (p[3] - p[1]).length else 1
    a, b = p[i], p[i + 2]
    d = (b - a)
    n = Vector((-d.y, d.x)).normalized()
    m = 0.06 * d.length
    return [tuple(a), tuple(a + d * 0.3 + n * m), tuple(a + d * 0.65 - n * m * 0.6), tuple(b)]


def lots(mb, rng, lay, keep):
    """Three heights: high at the side that is farthest from a road, knee-high clumps in patches, the path free."""
    n = 0
    for lot in lay["lots"]:
        if lot["use"] != "empty_lot":
            continue
        poly = [Vector(p) for p in lot["outline"]]
        path = lot_path(lot)
        c = sum(poly, Vector((0, 0))) / len(poly)
        road = lambda p: min(NL.poly_dist(tuple(p), r["polyline"]) - r["width"] / 2 for r in lay["roads"])
        edges = [(poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))]
        edges.sort(key=lambda e: -road((e[0] + e[1]) / 2))
        for k, (a, b) in enumerate(edges[:2]):                                   # the two sides away from the road
            L, d = (b - a).length, (b - a).normalized()
            inw = (c - (a + b) / 2).normalized()
            s = rng.uniform(0.4, 1.0)
            while s < L - 0.4:
                q = a + d * s + inw * rng.uniform(0.35, 1.1)
                if NL.poly_dist(tuple(q), path) > 0.75 and keep(tuple(q), 0.3):
                    kind = rng.choices(("horse", "gold", "susuki"), (0.45, 0.40, 0.15))[0]
                    tall(mb, rng, tuple(q), kind, rng.uniform(0.95, 1.65))
                    n += 1
                s += rng.uniform(0.7, 1.7) if math.sin(0.8 * s + k) > -0.4 else rng.uniform(1.5, 2.6)
        xs, ys = [p.x for p in poly], [p.y for p in poly]
        spots = [(rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)), rng.uniform(1.1, 2.4)) for _ in range(9)]
        area = abs(NL.signed_area([tuple(p) for p in poly]))
        for k in range(int(area * 2.6)):                                         # patches of foxtail, open earth between them
            q = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            g = max(1.0 - math.hypot(q[0] - x, q[1] - y) / r for x, y, r in spots)
            if g < 0 or not NL.inside(q, [tuple(p) for p in poly]) or NL.poly_dist(q, path) < 0.42:
                continue
            h = 0.16 + 0.34 * g * rng.uniform(0.7, 1.2)
            if keep(q, h):
                grass(mb, rng, q, h)
                n += 1
    return n


def build(lay):
    NG._SITE, NG._SINK = NG.Site(lay), None
    try:
        return _build(lay)
    finally:
        NG._SITE = NG._SINK = None


def _build(lay):
    mb = NL.MB()                   # kudzu, tall clumps, lots
    low = NL.MB()                  # the knee-high belt: its own object, casts no shadow (IwWorldConfig.FlatTokens "weedslow"): saves 5,000-8,000
                                   # triangles in the shadow pass, no difference seen in the pictures (FR-199)
    rng = random.Random("nature:verge")
    R = Rail(lay)
    rects = NG.building_rects(lay)

    def keep(p, h):
        return not NG.on_road(p, lay["roads"]) and not NG.in_building(p, rects)
    out_road = tuple(R.n * -1)
    for f in lay["railway"]["fence"]:
        a, b = (R.st(p)[0] for p in f["polyline"])
        belt(mb, low, rng, R, a + 0.3, b - 0.3, -1, 4.25, 5.15, 11.0, 0.22, 0.62, (4.70, 5.05), keep, (1.8, 4.2))                        # behind the boards: seen over them
        belt(mb, low, rng, R, a + 0.2, b - 0.2, -1, 5.37, 5.60, 12.0, 0.18, 0.48, None, keep, out=out_road)                  # the foot of the fence on the road
    nw = [w for w in lay["walls"] if w["id"] == "w_railfence_nw"][0]
    a, b = (R.st(p)[0] for p in nw["polyline"])
    belt(mb, low, rng, R, a + 0.3, b - 0.3, 1, 4.4, 5.2, 7.0, 0.24, 0.70, (4.8, 5.1), keep, (1.4, 3.4))
    belt(mb, low, rng, R, a + 0.3, b - 0.3, 1, 5.4, 6.3, 4.0, 0.20, 0.60, (5.5, 6.1), keep, (2.0, 5.0))
    rail = mb.tris() + low.tris()
    for side, s, length in KUDZU:
        kudzu(mb, rng, R, side, s, length, 1.2 if side < 0 else 1.5, 0.42, 0.30 if side < 0 else 0.5)
    vine = mb.tris() + low.tris() - rail
    n = lots(mb, rng, lay, keep)
    lot = mb.tris() + low.tris() - rail - vine
    edge = nature_border.add(mb, low, lay, keep)                                 # borders in the light of the lamps (FR-342)
    # nothing inside the structure gauge of the trains, nothing over the road beside the board fence
    a0, b0 = R.st(lay["railway"]["fence"][0]["polyline"][0])[0], R.st(lay["railway"]["fence"][1]["polyline"][1])[0]
    moved = 0
    for m in (mb, low):
        for i, c in enumerate(m.co):
            s, t = R.st(c[:2])
            if abs(t) > 12 or not 290 < s < 530:
                continue
            lim = min(max(abs(t), GAUGE_T), ROAD_T if t < 0 and a0 - 1 < s < b0 + 1 else 99)
            if abs(lim - abs(t)) > 1e-4:
                x, y = R.xy(s, math.copysign(lim, t))
                m.co[i] = (x, y, c[2])
                moved += 1
    air = NG._SITE.floating(mb) + NG._SITE.floating(low)
    assert len(air) == 0, "%d weeds stand in the air: %s" % (len(air), air[:20])
    obs = [mb.to_object("Nature_WeedsVerge"), low.to_object("Nature_WeedsLow")]
    wlib.export_fbx(os.path.join(wlib.WORLD_DIR, "Nature_WeedsVerge.fbx"), wlib.split_wide(obs))
    n_all = mb.tris() + low.tris()
    r = {"tris": n_all, "low_belt": low.tris(), "railway": rail, "kudzu": vine, "lots": lot, "lot_clumps": n, "borders": edge, "drawn_in": moved, "site": dict(sorted(NG._SITE.stats.items()))}
    wlib.log("Nature_WeedsVerge", r)
    return r


if __name__ == "__main__":
    build(wlib.load_layout())
