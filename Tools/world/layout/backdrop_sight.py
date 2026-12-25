"""backdrop_sight.py - what of the far town can be seen, from how near and which sides: rays from every place the player can walk to, through the town as it lies in Art/World.

Run:  /home/user/bpyvenv/bin/python Tools/world/layout/backdrop_sight.py          (about a minute; needs the FBX files of the town, with the far chunks as they are now)
Writes layout/backdrop_sight.json, which backdrop_kit.plan() reads: {"houses": {id: [[nearest m from the walk routes, from the streets, from anywhere] for the front, the right side, the back,
the left side]}}, 999 = never; a house that is not listed is seen from nowhere. After a change of heights or places in the far town: build it, run this, build it again.
Also prints how much of the horizon is open (a look out of the town), so that lower houses do not uncover the end of the world."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lab"))
import scene  # noqa: E402

LEAVES = ("Streets_Wires", "Nature_Weeds", "Light_", "Streets_Mark", "Cafe_Props", "Nature_MoundTrees")      # see-through or tiny
FAR = 999.0


def inside(poly, x, y):
    a, b = poly, np.roll(poly, -1, 0); c = (a[:, 1] > y) != (b[:, 1] > y); d = np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1])
    return bool(((x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / d + a[:, 0]) & c).sum() % 2)


def along(line, step):
    out = []
    for a, b in zip(line[:-1], line[1:]):
        a, b = np.array(a[:2], float), np.array(b[:2], float); n = max(1, int(np.hypot(*(b - a)) / step)); out += [a + (b - a) * k / n for k in range(n)]
    return out


def main():
    T = scene.Town(); L = T.layout; parts, B = [], []
    for n in T.chunks:
        if not n.startswith(LEAVES):
            s = T.load(T.world + "/" + n + ".fbx"); parts.append(s.take(np.arange(len(s)))); B.append(s.bld)
    soup = scene.Soup.join(parts); bld = np.concatenate(B); A = np.zeros(max(1, len(soup.mats)), scene.MAT); A["alpha"] = -1; A["albedo"] = 0.3; tr = scene.Tracer(soup, A, np.zeros(1, np.uint8), 3)
    P = soup.v["p"].reshape(-1, 3, 3).astype(np.float64); N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    ids, c, h, co, si = T.rects; nb = len(ids); face = np.array([T.by_id[i]["facing"] for i in ids]); poly = np.array(next(b for b in L["boundaries"] if b["id"] == "bnd_core")["polyline"])

    def free(p):
        d = p - c; x = np.abs(d[:, 0] * co + d[:, 1] * si) - h[:, 0]; y = np.abs(-d[:, 0] * si + d[:, 1] * co) - h[:, 1]; return not ((x < 0.2) & (y < 0.2)).any()
    streets = [q for r in L["roads"] for q in along(r["polyline"], 4) if inside(poly, q[0], q[1]) and free(q[:2])]
    route = along(L["walk_route"], 3) + along(L["walk_route_2"], 3)
    grid = [np.array([x, z]) for x in np.arange(-60, 398, 6.0) for z in np.arange(-86, 150, 6.0) if inside(poly, x, z) and free(np.array([x, z]))]
    az = np.radians(np.arange(0, 360, 0.5)); el = np.radians(np.arange(-3, 42, 0.5)); AZ, EL = np.meshgrid(az, el); D = np.stack([np.sin(AZ) * np.cos(EL), np.sin(EL), np.cos(AZ) * np.cos(EL)], -1).reshape(-1, 3).astype(np.float32)

    def look(points):
        near = np.full((nb, 4), FAR); low = []
        for p in points:
            o = np.tile(np.array([p[0], 1.6, p[1]], np.float32), (len(D), 1)); t, pr, _ = tr.hits(o, D, 2000.0); m = t >= 0; b = np.where(m, bld[np.maximum(pr, 0)], -1); k = np.nonzero(b >= 0)[0]
            n = N[pr[k]] * np.where(np.einsum("ij,ij->i", N[pr[k]], D[k]) > 0, -1.0, 1.0)[:, None]; up = np.abs(n[:, 1]) < 0.5; k, n = k[up], n[up]        # walls: which side of the house
            side = np.array([0, 3, 2, 1])[np.round(((np.degrees(np.arctan2(n[:, 0], n[:, 2])) - face[b[k]]) % 360) / 90).astype(int) % 4]
            w = np.zeros((nb, 4), int); np.add.at(w, (b[k], side), 1); mn = np.full((nb, 4), FAR); np.minimum.at(mn, (b[k], side), t[k]); near = np.where(w >= 3, np.minimum(near, mn), near)
            sky = (~m).reshape(EL.shape); low.append(np.where(sky.any(0), np.degrees(el)[np.argmax(sky, 0)], 42.0))
        return near, np.array(low)
    r, t_, g = look(route), look(streets), look(grid); out = {}
    for i, x in enumerate(ids):
        b = T.by_id[x]
        if b["zone"] == "core" or b["type"] in ("G", "canopy", "cafe"):
            continue
        t = np.minimum(r[0][i], t_[0][i]); a = np.minimum(t, g[0][i])
        if a.min() < FAR:
            out[x] = [[round(float(v[q])) for v in (r[0][i], t, a)] for q in range(4)]
    with open(os.path.join(HERE, "backdrop_sight.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "written by backdrop_sight.py: front, right, back, left: [nearest metres from the walk routes, from the streets, from anywhere]", "houses": dict(sorted(out.items()))}, f, ensure_ascii=False, separators=(",", ":")); f.write("\n")
    for name, q in (("walk routes", 0), ("streets", 1), ("anywhere", 2)):
        v = np.array([min(w[q] for w in e) for e in out.values()]); print(name, {k: int((v < k).sum()) for k in (30, 45, 60, 100, 150, 900)}, "of", len(out))
    for name, q in (("walk routes", r[1]), ("anywhere", g[1])):
        print("skyline seen from the", name, "in degrees: p1 p5 p25 p50 p95", np.percentile(q, (1, 5, 25, 50, 95)).round(1), "open below 1.5 degrees: %.2f %%" % (100 * (q < 1.5).mean()))


if __name__ == "__main__":
    main()
