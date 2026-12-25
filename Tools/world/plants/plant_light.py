#!/usr/bin/env python3
"""Which plants of the town need more than one light: the rule of Assets/Iwatsuki/Editor/IwWorldBuilder.PlantLight.cs on the probes of the last bake, for the bench and the census.

  /home/user/bpyvenv/bin/python Tools/world/plants/plant_light.py [--time evening,night,day] [--list]        5 seconds

The Editor decides anew after every bake; this file changes nothing. Keep numbers and grid the same in both."""
import argparse
import math
import sys

import numpy as np

BIG, UNEVEN, WRONG, LIMIT, LOW = 1.5, 10.0, 6.0, 80, 0.4                                     # BigPlant, UnevenLight, WrongLevel, MaxVolumes, PlantLow
LOW_LIT, TREE_LIT = ("pr_phonebooth", "pr_vendingmachine"), 4.0                              # TreesOverLight


def grid(size):
    """LightGrid"""
    return 4 if size[0] > 2.4 else 2, 8 if size[1] > 3.2 else 4 if size[1] > 1.6 else 2, 4 if size[2] > 2.4 else 2


def box(lo, hi, ground):
    """LightTop: the volume, its lowest points LOW over the ground."""
    n = grid(hi - lo)
    return lo, np.array((hi[0], max(hi[1], lo[1] + (ground + LOW - lo[1]) * 2 * n[1]), hi[2])), n


def points(lo, hi, n, top):
    """LightPoints"""
    out = []
    for y in range(n[1]):
        h = lo[1] + (hi[1] - lo[1]) * (y + 0.5) / n[1]
        if y and h > top:
            break
        out += [(lo[0] + (hi[0] - lo[0]) * (x + 0.5) / n[0], h, lo[2] + (hi[2] - lo[2]) * (z + 0.5) / n[2]) for x in range(n[0]) for z in range(n[2])]
    return np.array(out)


def judge(P, boxes, anchors, grounds, always=()):
    """boxes [(lo, hi)] of level 0, anchors: where one probe value would be read. Returns [{"volume": None or (lo, hi, grid), "anchor", "level", "mean", "spread"}]."""
    import bench_gl as G
    if not len(boxes):
        return []
    level = lambda at: 255 * G.to_gamma(np.maximum(P.at(at)[:, :, 0] @ np.array((0.30, 0.59, 0.11)), 0.0))
    vols = [box(np.asarray(lo, float), np.asarray(hi, float), g) for (lo, hi), g in zip(boxes, grounds)]
    pts = [points(*v, hi[1]) for v, (_, hi) in zip(vols, boxes)]
    ends = np.cumsum([0] + [len(p) for p in pts])
    v, mid = level(np.concatenate(pts)), level(np.array(anchors))
    out = []
    for k, (a, b) in enumerate(zip(ends, ends[1:])):
        q, size = v[a:b], np.max(np.asarray(boxes[k][1]) - np.asarray(boxes[k][0]))
        e = {"volume": None, "anchor": np.asarray(anchors[k], float), "level": float(mid[k]), "mean": float(q.mean()), "spread": float(q.std()), "always": k in always}
        e["wants"] = bool(size >= BIG and e["spread"] >= UNEVEN)
        if not e["wants"] and abs(e["level"] - e["mean"]) >= WRONG:
            e["anchor"] = pts[k][int(np.abs(q - q.mean()).argmin())]
        out.append(e)
    chosen = sorted((k for k, e in enumerate(out) if e["wants"] and not e["always"]), key=lambda k: -out[k]["spread"])[:LIMIT]
    for k in [*chosen, *always]:
        out[k]["volume"] = vols[k]
    return out


def plants(town):
    """[(id, piece, lo, hi, anchor, always)] of every plant that stands in the town of bench_world.py, ground at 0."""
    low = [p["pos"] for p in town.L["props"] if p["id"].startswith(LOW_LIT)]
    out = []
    for pid, name, x, y, z, facing, s, _, _ in town.placed():
        if not name.startswith(("Tree_", "Plant_")) or name not in town.files:
            continue
        m = town.piece(name)[0]
        a = math.radians(facing + 180.0)
        c, q = math.cos(a), math.sin(a)
        r = np.array([(X, Y, Z) for X in (m.lo[0], m.hi[0]) for Y in (m.lo[1], m.hi[1]) for Z in (m.lo[2], m.hi[2])]) * s
        r = np.stack([c * r[:, 0] + q * r[:, 2] + x, r[:, 1] + y, c * r[:, 2] - q * r[:, 0] + z], 1)
        lo, hi = r.min(0), r.max(0)
        mid = (lo + hi) / 2
        mid[1] = max(mid[1], y + 0.45 * s)                                                  # LightAnchor (IwWorldBuilder.PlantLods.cs)
        out.append((pid, name, lo, hi, mid, pid.startswith("v_street_tree") and any(math.hypot(p[0] - x, p[2] - z) < TREE_LIT for p in low)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--time", default="evening,night,day")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    import bench_gl as G
    import bench_world as W
    town = plants(W.Town(G.Source()))
    for tm in a.time.split(","):
        rows = [r for r in town if W.at_time(r[0], tm)]
        e = judge(G.Probes(tm), [(r[2], r[3]) for r in rows], [r[4] for r in rows], [0.0] * len(rows), [k for k, r in enumerate(rows) if r[5]])
        vol = sorted((k for k in range(len(rows)) if e[k]["volume"]), key=lambda k: -e[k]["spread"])
        moved = [k for k in range(len(rows)) if not e[k]["volume"] and (e[k]["anchor"] != rows[k][4]).any()]
        print("%s: %d plants, %d with a volume (%d uneven in all), %d take their light from another point of the plant" % (tm, len(rows), len(vol), sum(q["wants"] for q in e), len(moved)))
        for k in vol if a.list else vol[:8]:
            print("   %-24s %-22s spread %3.0f levels, middle %3.0f, mean %3.0f, points %d x %d x %d" % (rows[k][0], rows[k][1], e[k]["spread"], e[k]["level"], e[k]["mean"], *e[k]["volume"][2]))


if __name__ == "__main__":
    sys.exit(main())
