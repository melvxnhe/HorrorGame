#!/usr/bin/env python3
"""shell_check.py - compares the modelled station shells (shell_iwatsuki.py, shell_higashi.py) with the contract of phase R: the numbers of RailLayout.cs and the colliders of
the committed station scenes, which the shells do not change.

    /home/user/bpyvenv/bin/python Tools/world/station/shell_check.py [iwatsuki|higashi]       exit 1 when a face stands where it must not

    kept free   gauge of the train (car 2.80 x 4.05 m + 5 cm) and the wires over every track; 0.9 m along every platform edge; the lanes of the gates and all door openings 2.1 m high;
                every stair and escalator between its walls, 2.1 m over the nosings
    walk        from the spawn points a capsule of 0.3 m (0.5 to 1.4 m over the floor, as in RailTests) walks wherever the colliders of the scene let it; no face of the shell may reach
                more than 4 cm into it: a wall that is seen stands where a collider stands (on the plaza 14 cm, for the rain pipes on the wall)
    floors      the floor of the halls lies on 7.50 wherever the walk goes; ceilings are not lower than 10.6, but for the beams over the gates
    names       every object of the FBX has a renderer in the scene (or is emitted by StationBuilder.Shell.cs / .Deck.cs alone), so nothing is modelled and never placed
"""
import os
import re
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shell_kit as K  # noqa: E402
import shell_lab as L  # noqa: E402

OWN = {"StationFront"}                                               # emitted without a batch of before
BAD = []


def layout():
    """The constants of RailLayout.cs: {name: (values)}; those of Higashi with "H." before the name."""
    s = open(os.path.join(K.REPO, "Assets/Game/Runtime/Rail/RailLayout.cs"), encoding="utf-8").read(); out = {}; i = s.index("class Higashi"); depth = 0; j = s.index("{", i)
    for e in range(j, len(s)):
        depth += (s[e] == "{") - (s[e] == "}")
        if depth == 0:
            break
    for part, pre in ((s[:i] + s[e:], ""), (s[i:e], "H.")):
        env = {}
        def val(x):
            x = re.sub(r"(?<=[\d.])f\b", "", x).strip(); x = re.sub(r"RailLayout\.(\w+)(?:\.(x|y))?", lambda m: str(out[m.group(1)][{"x": 0, "y": 1}.get(m.group(2), 0)]), x)
            return float(eval(re.sub(r"\b([A-Z]\w*)(?:\.(x|y))?", lambda m: repr((env.get(m.group(1)) or out[m.group(1)])[{"x": 0, "y": 1}.get(m.group(2), 0)]), x), {"__builtins__": {}}))
        for line in part.split("\n"):
            line = line.split("//")[0]
            for m in re.finditer(r"(\w+) = new Vector[23]\(([^()]*)\)", line):
                try:
                    env[m.group(1)] = tuple(val(q) for q in m.group(2).split(",")); out[pre + m.group(1)] = env[m.group(1)]
                except (KeyError, SyntaxError, TypeError):
                    pass
            if "const float" in line:
                for m in re.finditer(r"(\w+) = ([^,;]+)", line):
                    try:
                        env[m.group(1)] = (val(m.group(2)),); out[pre + m.group(1)] = env[m.group(1)]
                    except (KeyError, SyntaxError, TypeError):
                        pass
            m = re.search(r"float\[\] (\w+) = \{([^}]*)\}", line)
            if m:
                env[m.group(1)] = tuple(val(q) for q in m.group(2).split(",")); out[pre + m.group(1)] = env[m.group(1)]
    return out


def colliders(root, name):
    """Boxes of the scene that are no triggers: (name, matrix, size)."""
    s = open(os.path.join(root, L.SCENES, name + ".unity"), encoding="utf-8").read(); q = re.split(r"^--- !u!(\d+) &(-?\d+)( stripped)?\n", s, flags=re.M); O = {int(q[i + 1]): (int(q[i]), q[i + 3]) for i in range(1, len(q), 4)}
    ref = lambda t, k: int((re.search(k + r": \{fileID: (-?\d+)", t) or [0, 0])[1]); num = lambda t, k: [float(x) for x in re.findall(r"[xyzw]: ([-\d.e]+)", re.search(k + r": \{([^}]*)\}", t)[1])]; tr = {i: t for i, (c, t) in O.items() if c == 4}; of = {ref(t, "m_GameObject"): i for i, t in tr.items()}; W = {}

    def world(i):
        if i not in tr:
            return np.eye(4)
        if i not in W:
            t = tr[i]; x, y, z, w = num(t, "m_LocalRotation"); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(num(t, "m_LocalScale")); M[:3, 3] = num(t, "m_LocalPosition"); W[i] = world(ref(t, "m_Father")) @ M
        return W[i]
    def names(i):
        return [] if i not in tr else [(re.search(r"m_Name: (.*)", O[ref(tr[i], "m_GameObject")][1]) or ["", "?"])[1]] + names(ref(tr[i], "m_Father"))
    out = []
    for c, t in O.values():
        if c == 65 and "m_IsTrigger: 1" not in t and "m_Enabled: 0" not in t:
            g = ref(t, "m_GameObject")
            if any("Train" in n or "Car_" in n for n in names(of[g])):  # the train stands at the origin until it runs
                continue
            M = world(of[g]).copy(); M[:3, 3] = (M @ np.array(num(t, "m_Center") + [1.0]))[:3]; out.append((re.search(r"m_Name: (.*)", O[g][1])[1], M, np.array(num(t, "m_Size"))))
    return out


def faces(B):
    """All triangles of the shell: corners, normals, batch number."""
    T = np.concatenate([np.array(b.p, float).reshape(-1, 3, 3) for b in B]); N = np.concatenate([np.array(b.n, float).reshape(-1, 3, 3)[:, 0] for b in B]); return T, N, np.repeat(np.arange(len(B)), [len(b) for b in B])


def clip(poly, lo, hi):
    """The part of a polygon inside a box (Sutherland-Hodgman); axes with infinite limits are left alone."""
    for a in range(3):
        for sign, lim in ((1, lo[a]), (-1, -hi[a])):
            if not np.isfinite(lim):
                continue
            out = []; n = len(poly)
            for i in range(n):
                p, q = poly[i], poly[(i + 1) % n]; u, v = sign * p[a] - lim, sign * q[a] - lim
                if u >= 0:
                    out.append(p)
                if (u >= 0) != (v >= 0):
                    out.append(p + (q - p) * (u / (u - v)))
            poly = out
            if not poly:
                return poly
    return poly


def inside(T, lo, hi):
    """Numbers of the triangles whose bounding box touches the box."""
    return np.nonzero((T.min(1) < hi).all(1) & (T.max(1) > lo).all(1))[0]


def free(name, T, I, B, lo, hi, quiet=False):
    lo, hi = np.minimum(lo, hi) + 1e-3, np.maximum(lo, hi) - 1e-3; hit = [(k, c) for k in inside(T, lo, hi) for c in [clip(list(T[k]), lo, hi)] if len(c) > 2]
    if hit:
        c = np.concatenate([np.array(q) for _, q in hit]); BAD.append(name); print("  FAIL %-34s %d faces of %s, x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (name, len(hit), sorted({B[I[k]].name for k, _ in hit}), *[f(c[:, a]) for a in range(3) for f in (np.min, np.max)]))
    elif not quiet:
        print("  ok   %-34s x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    return not hit


def flight(name, T, I, B, top, bottom, axis, side, y0, y1, landing, head=2.1):
    """A stair from `top` to `bottom` along axis (0 = x, 2 = z) between side[0] and side[1]: free from 5 cm to `head` over the nosings."""
    from shell_parts import Slope
    d = np.zeros(3); d[axis] = 1 if bottom > top else -1; o = np.zeros(3); o[axis] = top; o[1] = y0; o[2 - axis] = sum(side) / 2; L_ = Slope(o, d, abs(bottom - top), y0 - y1, landing).line(); f = lambda a: float(np.interp(a, [q[0] for q in L_], [q[1] for q in L_])); n = len(BAD); step = 0.25; run = abs(bottom - top); ok = True
    for a in np.arange(0, run - 1e-6, step):
        e = min(run, a + step); base = max(f(a), f(e)), min(f(a), f(e))
        for y0_, y1_, m in ((0.05, 0.70, 0.03), (0.70, 1.0, 0.10), (1.0, head, 0.03)):      # the handrail and its brackets keep to the 10 cm at the wall
            lo, hi = np.zeros(3), np.zeros(3); lo[axis], hi[axis] = top + d[axis] * a, top + d[axis] * e; lo[2 - axis], hi[2 - axis] = side[0] + m, side[1] - m; lo[1], hi[1] = base[0] + y0_, base[1] + y1_
            if hi[1] > lo[1]:
                ok &= free(name, T, I, B, lo, hi, True)
        if len(BAD) > n + 2:
            break
    if ok:
        print("  ok   %-34s %.2f m over the nosings, %.2f m between the walls, run %.1f m" % (name, head, side[1] - side[0], run))


def walk(name, T, I, B, boxes, level, start, area, r=0.3, give=0.04, cell=0.1):
    """Flood fill on one floor against the colliders, then the shell's faces against every place reached."""
    x0, x1, z0, z1 = area; X = np.arange(x0, x1, cell); Z = np.arange(z0, z1, cell); g = np.stack(np.meshgrid(X, Z, indexing="ij"), -1); floor = np.zeros(g.shape[:2], bool); shut = np.zeros_like(floor)
    for n, M, s in boxes:
        R = M[:3, :3] * s; h = np.abs(R).sum(1) / 2; c = M[:3, 3]; lo, hi = c - h, c + h; up = abs(M[1, 1] / np.linalg.norm(M[:3, 1])) > 0.999
        if up and abs(hi[1] - level) < 0.03:
            floor |= (g[..., 0] > lo[0]) & (g[..., 0] < hi[0]) & (g[..., 1] > lo[2]) & (g[..., 1] < hi[2]); continue
        if hi[1] < level + 0.5 or lo[1] > level + 1.4:
            continue
        ax = M[:3, 0] / np.linalg.norm(M[:3, 0]); az = M[:3, 2] / np.linalg.norm(M[:3, 2]); d = g - c[[0, 2]]
        if up:                                                       # a box that stands upright, any yaw: distance to its rectangle
            u, v = np.abs(d @ ax[[0, 2]]) - np.linalg.norm(R[:, 0]) / 2, np.abs(d @ az[[0, 2]]) - np.linalg.norm(R[:, 2]) / 2
        else:
            u, v = np.abs(d[..., 0]) - h[0], np.abs(d[..., 1]) - h[2]
        shut |= np.hypot(u.clip(0), v.clip(0)) < r
    can = floor & ~shut; i, k = int(round((start[0] - x0) / cell)), int(round((start[1] - z0) / cell)); from scipy.ndimage import label
    lab, _ = label(can); near = lab[max(0, i - 12):i + 13, max(0, k - 12):k + 13]; at = lab[i, k] or near.max()      # the start, or a place at most 1.2 m from it
    if not at:
        BAD.append(name); print("  FAIL %-34s the start %s is not free" % (name, start)); return
    G = g[lab == at]; lo, hi = np.array([x0 - 1, level + 0.5, z0 - 1]), np.array([x1 + 1, level + 1.4, z1 + 1]); P, who_ = [], []
    for k_ in inside(T, lo, hi):                                     # the band of the capsule: outlines of the cut faces as points 4 cm apart
        c = clip(list(T[k_]), lo, hi)
        for p, e in zip(c, c[1:] + c[:1]):
            m = int(np.linalg.norm((e - p)[[0, 2]]) / 0.04) + 1; P.append(p + np.linspace(0, 1, m + 1)[:, None] * (e - p)); who_.append(np.full(m + 1, I[k_]))
    P, who_ = np.concatenate(P), np.concatenate(who_); d, j = cKDTree(P[:, [0, 2]]).query(G); bad = d < r - give
    if bad.any():
        w = np.nonzero(bad)[0]; w = w[np.argsort(d[w])]; near = P[j[w]]; who = who_[j[w]]; BAD.append(name); print("  FAIL %-34s %d of %d places, deepest %.0f cm:" % (name, len(w), len(G), 100 * (r - d[w[0]])))
        for b in sorted(set(who.tolist())):
            c = near[who == b]; print("         %-22s x %.2f..%.2f z %.2f..%.2f, for example %s" % (B[b].name, c[:, 0].min(), c[:, 0].max(), c[:, 2].min(), c[:, 2].max(), np.round(c[0], 2)))
    else:
        print("  ok   %-34s %.0f m2 walked, nearest face %.0f cm from the axis of the capsule" % (name, len(G) * cell * cell, 100 * d.min()))
    return G


def halls(name, T, N, G):
    """Under every place of the hall floor lies a face at 7.50 that looks up; over it nothing lower than 2.1 m, and a ceiling everywhere."""
    def over(q, best, pick):                                         # height of the faces q over the places G
        for t in T[q]:
            lo, hi = t[:, [0, 2]].min(0), t[:, [0, 2]].max(0); w = np.nonzero(((G > lo) & (G < hi)).all(1))[0]
            if len(w):
                M = np.array([t[1] - t[0], t[2] - t[0]])[:, [0, 2]].T
                if abs(np.linalg.det(M)) > 1e-9:
                    u = np.linalg.solve(M, (G[w] - t[0, [0, 2]]).T); k = (u[0] > -1e-6) & (u[1] > -1e-6) & (u.sum(0) < 1 + 1e-6); y = t[0, 1] + u[0] * (t[1, 1] - t[0, 1]) + u[1] * (t[2, 1] - t[0, 1]); best[w[k]] = pick(best[w[k]], y[k])
        return best
    G = G + 0.013; hole = over((np.abs(T[:, :, 1] - K.DECK) < 0.004).all(1) & (N[:, 1] > 0.9), np.full(len(G), -99.0), np.maximum) < 0; low = over((T[:, :, 1].min(1) > K.DECK + 0.3) & (N[:, 1] < -0.3), np.full(len(G), 99.0), np.minimum); open_ = low > 50
    if hole.any() or open_.any() or (low < K.DECK + 2.1).any():
        BAD.append(name); h = G[hole] if hole.any() else G[open_] if open_.any() else G[low < K.DECK + 2.1]; print("  FAIL %-34s floor missing at %d, ceiling missing at %d, lower than 2.1 m at %d of the places; x %.1f..%.1f z %.1f..%.1f" % (name, hole.sum(), open_.sum(), (low < K.DECK + 2.1).sum(), h[:, 0].min(), h[:, 0].max(), h[:, 1].min(), h[:, 1].max()))
    else:
        print("  ok   %-34s floor closed, clear height %.2f m, under the lowest beam %.2f m" % (name, np.median(low) - K.DECK, low.min() - K.DECK))


def main():
    root = L.first_checkout(); D = layout(); v = lambda n: D[n] if len(D[n]) > 1 else D[n][0]
    for st in sys.argv[1:] or ["iwatsuki", "higashi"]:
        gen = __import__("shell_" + st); B = [b for b in gen.build() if len(b)]; T, N, I = faces(B); hi = st == "higashi"; H = "H." if hi else ""; print("%s: %d triangles" % (st, len(T))); name = "Higashi_Station_Evening" if hi else "Iwatsuki_Station_Evening"; F = lambda n, lo, h, quiet=False: free(n, T, I, B, np.array(lo, float), np.array(h, float), quiet)
        tracks = [v(H + "Track1Z"), v(H + "Track2Z")] + ([] if hi else [v("Track3Z")]); w, h = v("CarWidth") / 2 + 0.05, v("CarHeight") + 0.05
        for i, z in enumerate(tracks):
            F("train on track %d" % (i + 1), (-300, 0.05, z - w), (300, h, z + w)); F("wires over track %d" % (i + 1), (-300, h, z - 0.35), (300, 6.05, z + 0.35))
        y = v("PlatformTopY"); X = (v(H + "PlatformX0"), v(H + "PlatformX1"))
        for n, a, s in ([("island, south edge", v("H.IslandZ")[0], 1), ("island, north edge", v("H.IslandZ")[1], -1)] if hi else [("platform 1", v("P1Z")[1], -1), ("island, south edge", v("IslandZ")[0], 1), ("island, north edge", v("IslandZ")[1], -1)]):
            F("0.9 m along " + n, (X[0], y + 0.02, a), (X[1], y + 2.9, a + s * 0.9))
        gx = v(H + "GateLineX"); gx = (gx, gx + v("GateLength"))
        for i, (z, g) in enumerate(zip(D[H + "GateLaneZ"], D[H + "GateLaneWidth"])):
            F("gate lane %d" % (i + 1), (gx[0] - 0.3, K.DECK + 0.02, z - g / 2), (gx[1] + 0.3, K.DECK + 2.3, z + g / 2), True)
        print("  ok   %-34s 2.30 m high" % "gate lanes") if not any("gate lane" in q for q in BAD) else None; D7, PT = K.DECK, y
        if hi:
            t = 0.12; flight("stairs to the platform, steps", T, I, B, -2.0, -17.0, 0, (-0.2, 1.8 - 0.08), D7, PT, 1.6); flight("escalator to the platform", T, I, B, -2.0, -17.0, 0, (-1.6, -0.4), D7, PT, 1.6); flight("stairs B", T, I, B, 10.0, 23.0, 0, (-1.2 + t, 1.2 - t), D7, PT, 1.6)
            flight("north stairs", T, I, B, 27.8, 42.0, 2, (24.0, 30.2), D7, 0.0, 1.8); flight("north escalator", T, I, B, 27.8, 42.0, 2, (30.4, 32.0), D7, 0.0, 1.8); flight("south stairs", T, I, B, -20.0, -36.0, 2, (50.0, 54.2), D7, 0.0, 1.8); flight("south escalator", T, I, B, -20.0, -36.0, 2, (54.4, 56.0), D7, 0.0, 1.8)
            for n, a, b in (("lift, hall", (4.06, D7 + 0.13, -0.55), (4.9, D7 + 2.1, 0.55)), ("lift, platform", (1.1, PT + 0.02, -0.55), (1.94, PT + 2.1, 0.55)), ("entrance lamp north", (24.5, 2.96, 42.18), (30.0, 3.32, 42.42)), ("entrance lamp south", (50.5, 2.96, -36.42), (54.0, 3.32, -36.18)), ("mouth of the north stairs", (24.1, 0.05, 41.0), (30.1, 2.9, 44.5)), ("mouth of the south stairs", (50.1, 0.05, -38.5), (54.1, 2.9, -35.0)), ("window of the staff booth", (21.9, D7 + 1.02, 4.1), (22.0 - 0.002, D7 + 2.18, 6.1))):
                F(n, a, b)
            starts = [("walk in the halls", D7, (28.0, 1.5), (-3, 59, -21, 29)), ("walk on the platform", PT, (40.0, 3.0), (-64, 80, -4.6, 4.6)), ("walk on the north plaza", 0.0, (26.4, 47.0), (-30, 36, 11, 77)), ("walk on the south forecourt", 0.0, (51.8, -40.0), (4, 60, -46.5, -11))]
        else:
            t = 0.12; flight("stairs to platform 1", T, I, B, 20.0, 33.0, 0, (-12.6 + t, -9.6 - t), D7, PT, 1.6); flight("stairs to the island", T, I, B, 20.0, 33.0, 0, (1.5 + t, 4.5 - t), D7, PT, 1.6); flight("east stairs", T, I, B, -32.0, -47.0, 2, (-3.0, 3.0), D7, 0.0, 1.8); flight("east escalator", T, I, B, -32.0, -47.0, 2, (3.2, 4.5), D7, 0.0, 1.8); flight("west stairs", T, I, B, 18.0, 33.0, 2, (-3.0, 3.0), D7, 0.0, 1.8)
            for n, a, b in (("entrance lamp", (-1.0, 3.32, -47.42), (1.0, 3.5, -47.18)), ("mouth of the east stairs", (-2.9, 0.05, -48.5), (2.9, 2.9, -46.0)), ("red lamp of the police box", (-13.8, 2.96, -47.5), (-13.4, 3.34, -47.16)), ("window of the staff booth", (4.4, D7 + 1.02, 2.7), (4.498, D7 + 2.18, 4.7)), ("shop front", (-4.48, D7 + 0.05, -23.4), (-4.4, D7 + 2.55, -16.6))):
                F(n, a, b)
            starts = [("walk in the halls", D7, (0.0, -20.0), (-9, 21, -33, 19)), ("walk on platform 1", PT, (-20.0, -9.5), (-70, 70, -13.7, -8.4)), ("walk on the island", PT, (-20.0, 1.0), (-70, 70, -1.4, 7.9)), ("walk on the plaza", 0.0, (0.0, -50.0), (-29, 29, -81, -46.5))]
        C = colliders(root, name)
        for n, lv, s, a in starts:
            G = walk(n, T, I, B, C, lv, s, a, give=0.14 if lv == 0.0 else 0.04)
            if G is not None and lv == D7:
                halls("floor and ceiling of the halls", T, N, G)
        objs = L.load_scene(root, name)[0]; have = {o[0].split("|")[1].replace("Station_", "") for o in objs}; miss = [b.name for b in B if b.name not in have and b.name not in OWN]; print("  %s names: %d objects, without a renderer: %s" % ("FAIL" if miss else "ok  ", len(B), miss or "none")); BAD.extend(miss)
    print("shell_check:", "FAIL " + ", ".join(sorted(set(BAD))) if BAD else "PASS"); return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
