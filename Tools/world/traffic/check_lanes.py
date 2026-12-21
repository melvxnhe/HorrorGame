#!/usr/bin/env python3
"""check_lanes.py - every vehicle path of the lane graph is drivable (Living Iwatsuki M0, Design/TownLife/PLAN.md).

Sweeps a vehicle footprint along every lane and connector of Assets/Iwatsuki/Layout/iwatsuki_lanes.json, every 0.5 m:
  car    1.9 x 4.7 m box (a 5-number compact; vans 2.5 x 6.0 m with --van) on car lanes and connectors;
  kei    1.48 x 3.4 m box (a kei car: the legal maximum) on the paths the generator marks box "kei" (the narrow
         residential lanes and the turns into them: kei cars, scooters and bikes only there, TL-5);
  bike   0.7 x 1.9 m box on bike lanes and connectors.
Checks:
  clear    the box hits nothing that blocks walking in check_walkable.py's obstacle raster (buildings, walls, props, blocking
           plants, utility poles, lamp posts) except the props a vehicle passes by design: the level-crossing barrier arms
           (they lift) and the road-works props and works vans of a works site (props with a "site"), until the
           road-works layout for traffic is decided (TL-4);
  surface  the box's corners stay on a road: within half the road width + 0.3 m of some road centre line, or inside a
           junction's 14 m disc (cars swing over the corner kerbs a little in a narrow-lane turn);
  radius   car paths: min turning radius >= 4.5 m (a compact's minimum turning circle is about 4.5-5.4 m kerb to kerb,
           so a path radius of 4.5 m at walking pace is the tightest believable turn); kei paths >= 3.5 m (a kei car's rear-axle path at full lock).
Prints PASS / FAIL with the offending lane / connector ids and obstacle ids; exit 1 on FAIL.

  python3 Tools/world/traffic/check_lanes.py [--lanes X.json] [--layout Y.json] [--png out.png]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "layout"))
from check_walkable import build_shapes, RES  # noqa: E402
import geom  # noqa: E402

LANES = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_lanes.json")
LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
STEP = 0.5
BOX = {"car": (1.9, 4.7), "van": (2.5, 6.0), "kei": (1.48, 3.4), "bike": (0.7, 1.9)}
RADIUS = {"car": 4.5, "van": 4.5, "kei": 3.5}
ROUND_RADIUS = 3.2       # a turn-round at full lock (FR-50): a kei car's outer front wheel at 4.5 m puts its middle at about 3.3 m (less 0.1: points rounded to 1 cm)
PASS_BY = ("Prop_CrossingBarrier",)
WORKS = ("Prop_RoadworksBarrier", "Prop_Cone", "Prop_RoadworksSign", "Prop_BlueSheet")
JUNCTION_R = 14.0
SURFACE_SLACK = 0.3


def box_points(c, t, w, l):
    """Sample points (every RES) covering a w x l box centred at c, long axis along unit t."""
    n = np.array([-t[1], t[0]])
    us = np.arange(-l / 2, l / 2 + 1e-6, RES)
    vs = np.arange(-w / 2, w / 2 + 1e-6, RES)
    U, V = np.meshgrid(us, vs)
    return c + np.outer(U.ravel(), t) + np.outer(V.ravel(), n)


def corners(c, t, w, l):
    n = np.array([-t[1], t[0]])
    return np.array([c + t * sl * l / 2 + n * sw * w / 2 for sl in (-1, 1) for sw in (-1, 1)])


def min_radius(pts):
    P = geom.Poly(pts)
    q = np.array([P.at(s)[0] for s in np.arange(0, P.length + 1e-6, 0.5)])
    best = 1e9
    for a, b, c in zip(q[:-2], q[1:-1], q[2:]):
        area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if area2 > 1e-6:
            best = min(best, np.linalg.norm(b - a) * np.linalg.norm(c - b) * np.linalg.norm(a - c) / (2 * area2))
    return best


def dist_to_polyline(P, line):
    A, B = line[:-1], line[1:]
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-12)
    t = np.clip(((P[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None], 0, 1)
    C = A[None] + t[..., None] * AB[None]
    return np.linalg.norm(P[:, None, :] - C, axis=2).min(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lanes", default=LANES)
    ap.add_argument("--layout", default=LAYOUT)
    ap.add_argument("--van", action="store_true", help="sweep the 2.5 x 6.0 m van box on car paths")
    ap.add_argument("--png")
    a = ap.parse_args()
    L = json.load(open(a.layout, encoding="utf-8"))
    G = json.load(open(a.lanes, encoding="utf-8"))
    S = build_shapes(L)
    items = S.items
    props = {p["id"]: p for p in L["props"]}

    waived = set()
    for i, (oid, kind, _) in enumerate(items):
        if kind in PASS_BY or kind in WORKS or (oid in props and props[oid].get("site")):
            waived.add(i + 1)

    roads = [(np.asarray(r["polyline"], float), r["width"] / 2 + SURFACE_SLACK) for r in L["roads"]]
    jpos = np.array([j["pos"] for j in L["junctions"]], float)

    paths = [("lane", l["id"], l.get("box", l["cls"]), np.asarray(l["pts"], float)) for l in G["lanes"]]
    paths += [("conn", c["id"], c.get("box", c["cls"]), np.asarray(c["pts"], float)) for c in G["connectors"]]
    rounds = {c["id"] for c in G["connectors"] if c.get("turn") == "round"}
    fails, hits_png = [], []
    n_samples = 0
    for typ, pid, cls, pts in paths:
        w, l = BOX["van" if (cls == "car" and a.van) else cls]
        lim = RADIUS.get("van" if (cls == "car" and a.van) else cls)
        P = geom.Poly(pts)
        hit_ids, off = set(), 0
        for s in np.arange(0, P.length + 1e-6, STEP):
            c, t = P.at(s)
            n_samples += 1
            occ = S.at(box_points(c, t, w, l))
            bad = set(int(x) for x in occ[occ > 0]) - waived
            if bad:
                hit_ids |= bad
                hits_png.append(c)
            cs = corners(c, t, w, l)
            on = np.zeros(4, bool)
            for line, hw in roads:
                on |= dist_to_polyline(cs, line) <= hw
            if len(jpos):
                on |= np.linalg.norm(cs[:, None, :] - jpos[None], axis=2).min(1) <= JUNCTION_R
            if not on.all():
                off += 1
                hits_png.append(c)
        if hit_ids:
            fails.append("clear %s %s (%s): %s" % (typ, pid, cls, ", ".join(sorted(items[i - 1][0] for i in hit_ids))))
        if off:
            fails.append("surface %s %s (%s): %d stations leave the road" % (typ, pid, cls, off))
        if typ == "conn" and pid in rounds:
            lim = ROUND_RADIUS
        if lim:
            r = min_radius(pts)
            if r < lim:
                fails.append("radius %s %s (%s): %.2f m < %.1f" % (typ, pid, cls, r, lim))
    print("CHECK_LANES paths=%d samples=%d waived_props=%d box=%s" % (len(paths), n_samples, len(waived),
                                                                       "van" if a.van else "car"))
    for f in fails:
        print("FAIL", f)
    if a.png:
        from PIL import Image, ImageDraw
        img = (S.occ > 0).astype(np.uint8) * 90
        im = Image.fromarray(img[::-1]).convert("RGB")
        dr = ImageDraw.Draw(im)

        def tp(p):
            return ((p[0] - S.x0) / RES, S.H - (p[1] - S.z0) / RES)
        for typ, pid, cls, pts in paths:
            dr.line([tp(p) for p in pts], fill=(120, 220, 120) if cls == "bike" else (90, 170, 255), width=3)
        for c in hits_png:
            q = tp(c)
            dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=(255, 40, 40), width=2)
        im = im.resize((im.width // 3, im.height // 3))
        im.save(a.png)
    print("PASS" if not fails else "FAIL %d" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
