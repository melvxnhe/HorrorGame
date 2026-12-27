"""earth_foot.py - soil against the foot of everything that stands (family EARTH, round 2 of the plants update; pl_earth.films calls feet()). No bpy.

A layer that lies flat ends before the wall: one saw the foot of the footing, a black slit beside it and the soil with a scalloped rim in front (claims C1 and R1 of the first disprove
round). So where a wall, a house or a pole leaves the ground, its own faces are cut 2 cm over the ground (cut()), joined to runs (runs()), and a fillet is laid along them: from the ground
over the crack up the wall, highest at the wall, 1 to 5 cm, ragged at both rims because IW/Earth ends it at its own crumbs. Damp and shade: moss. On paving, before shops and doors: a
thin broken line of dust, a hand wide at most."""
import math
import os

import numpy as np

import bench_gl as B
import earth_town as T

SKIP = ("decal", "wire", "cable", "leaves", "leaf", "foliage", "canopy", "marking", "weed", "trees", "detail", "backdrop")
NOT = ("IW_Contact_Shadow", "IW_Window", "IW_Glass", "IW_Cafe_Glass", "IW_Bldg_Glass")
OVER = 0.020                                                  # the cut lies so far over the ground


def cut(t, world=None):
    """-> arrays p, q (n x 2), out (n x 2, to the free side), top (height at which the face ends): faces that stand on the ground, cut 1 to 3 cm over it"""
    d = world or os.path.join(B.REPO, B.WORLD_DIR)
    s = B.Source()
    P, Q, N, H = [], [], [], []
    for f in sorted(os.listdir(d)):
        if not f.endswith(".fbx") or not f.startswith(T.THINGS) or "Backdrop" in f or f.startswith("Nature_Mound"):
            continue
        for m in B.load_fbx(s, os.path.relpath(os.path.join(d, f), B.REPO)):
            if any(k in m.name.lower() for k in SKIP) or m.lo[1] > 0.4:
                continue
            use = np.zeros(len(m.i) // 3, bool)
            for mat, first, n in m.parts:
                if not mat.startswith(NOT):
                    use[first // 3:(first + n) // 3] = True
            v = m.v["pos"][m.i].reshape(-1, 3, 3).astype(float)
            v = v[use & (v[..., 1].min(1) < 0.36) & (v[..., 1].max(1) > -0.08)]
            if not len(v):
                continue
            n = -np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            L = np.linalg.norm(n, axis=1)
            ok = (L > 1e-9) & (np.abs(n[:, 1]) < 0.35 * L)
            v, n = v[ok], n[ok]
            n = n[:, [0, 2]] / np.maximum(np.hypot(n[:, 0], n[:, 2]), 1e-9)[:, None]
            lo, hi = v[..., 1].min(1), v[..., 1].max(1)
            for y in np.arange(-0.07, 0.36, 0.02):
                k = (lo < y) & (hi > y)
                if not k.any():
                    continue
                a, b = v[k], np.roll(v[k], -1, 1)
                hit = (a[..., 1] - y) * (b[..., 1] - y) < 0
                two = hit.sum(1) == 2
                a, b, hit = a[two], b[two], hit[two]
                w = (y - a[..., 1]) / np.where(hit, b[..., 1] - a[..., 1], 1)
                c = (a + (b - a) * w[..., None])[hit][:, [0, 2]].reshape(-1, 2, 2)
                nn, tt = n[k][two], hi[k][two]
                # in pieces of a quarter metre, each asked for the ground before it
                r = np.maximum(1, np.ceil(np.hypot(*(c[:, 1] - c[:, 0]).T) / 0.25)).astype(int)
                i = np.repeat(np.arange(len(c)), r)
                u = np.arange(len(i)) - np.repeat(np.cumsum(r) - r, r)
                p = c[i, 0] + (c[i, 1] - c[i, 0]) * (u / r[i])[:, None]
                q = c[i, 0] + (c[i, 1] - c[i, 0]) * ((u + 1) / r[i])[:, None]
                g = np.max([height(t, *((p + q) / 2 + nn[i] * e).T) for e in (0.05, 0.11)], 0)
                x = (p + q) / 2 + nn[i] * 0.10
                j0, i0 = T.at(*x.T)
                ok = (np.abs(y - OVER - g) <= 0.0101) & ~t.house[j0, i0] & t.core[j0, i0]
                P.append(p[ok]); Q.append(q[ok]); N.append(nn[i][ok]); H.append(tt[i][ok])
    return tuple(np.concatenate(a) for a in (P, Q, N, H))


def height(t, x, y):
    j, i = T.at(x, y)
    return np.nan_to_num(t.h[j, i], nan=-9.0)


def runs(p, q, n, top):
    """pieces of one line and one side joined: [(a, b, out, top)], a to b runs with the free side on its left"""
    ang = np.arctan2(n[:, 1], n[:, 0])
    ang = np.round(ang / math.radians(1.0)).astype(int) % 360
    out = []
    for a in np.unique(ang):
        k = np.flatnonzero(ang == a)
        nn = n[k].mean(0)
        nn /= np.hypot(*nn)
        d = np.array((nn[1], -nn[0]))                                          # the free side lies to the left of d
        off = (p[k] + q[k]) @ nn / 2
        o = np.argsort(off)
        lines = np.split(o, np.flatnonzero(np.diff(off[o]) > 0.006) + 1)
        for ln in lines:
            i = k[ln]
            s0, s1 = np.minimum(p[i] @ d, q[i] @ d), np.maximum(p[i] @ d, q[i] @ d)
            o1 = np.argsort(s0)
            w = off[ln].max()
            cur = None
            for j in o1:
                if cur is not None and s0[j] <= cur[1] + 0.045:
                    cur[1] = max(cur[1], s1[j])
                    cur[2] = max(cur[2], top[i[j]])
                else:
                    if cur is not None:
                        out.append(cur)
                    cur = [s0[j], s1[j], top[i[j]], d, nn, w]
            out.append(cur)
    return [(d * s0 + nn * w, d * s1 + nn * w, nn, h) for s0, s1, h, d, nn, w in out if s1 - s0 > 0.03]


def _ends(rs):
    """what each end of a run meets: 0 nothing, 1 a corner that stands out, -1 a corner that goes in"""
    from scipy.spatial import cKDTree
    pts = np.array([e for r in rs for e in (r[0], r[1])])
    tree = cKDTree(pts)
    out = np.zeros(len(pts), int)
    for k, near in enumerate(tree.query_ball_point(pts, 0.03)):
        r = rs[k // 2]
        away = (r[1] - r[0]) * (1 if k % 2 else -1)
        away = away / np.hypot(*away)
        for j in near:
            if j // 2 == k // 2:
                continue
            c = float(rs[j // 2][2] @ away)                                    # the other side looks away from this run: the corner stands out
            if abs(c) > 0.3 and abs(float(rs[j // 2][2] @ r[2])) < 0.8:
                out[k] = 1 if c > 0 else -1
                break
    return out.reshape(-1, 2)


def feet(t, out, damp, mat, veil, fb, ramp, origin, stats=None):
    """damp: function (x, y) -> 0..1. out: pl_earth.Sheets. veil: cover -> alpha"""
    walk = T.far(T.half(t.route), 2)
    rs = runs(*cut(t))
    ends = _ends(rs)
    total = 0
    metres = 0.0
    for (a, b, n, top), end in zip(rs, ends):
        L = float(np.hypot(*(b - a)))
        mj, mi = T.at(*((a + b) / 2 + n * 0.1))
        ways = min(float(walk[T.at(*c)[0] // 2, T.at(*c)[1] // 2]) for c in (a, (a + b) / 2, b))
        if ways > 34:
            continue
        step = 0.22 if ways < 8 else 0.45 if ways < 17 else 1.1
        m = max(1, int(round(L / step)))
        s = np.linspace(0, L, m + 1)
        d = (b - a) / L
        p = a[None] + d[None] * s[:, None]
        x, y = p.T
        # the ground before the wall, every 4 cm
        ds = np.arange(0.03, 0.40, 0.04)
        h = np.stack([height(t, x + n[0] * e, y + n[1] * e) for e in ds], 1)
        g = h[:, :4].max(1)                                                    # the ground the wall seems to stand on
        if g.min() < -0.5:
            continue
        lies = h > g[:, None] - 0.017
        gap = np.where(lies[:, 0], 0.0, ds[lies.argmax(1)])                    # a crack beside the wall
        first = lies.argmax(1)
        ends_at = np.array([next((ds[k] - 0.02 for k in range(f, len(ds)) if not abs(h[r, k] - g[r]) < 0.022), 0.40) for r, f in enumerate(first)])     # to where the ground stays level
        j, i = T.at(x + n[0] * np.maximum(gap + 0.04, 0.08), y + n[1] * np.maximum(gap + 0.04, 0.08))
        kind, swept = t.kind[j, i], t.swept[j, i]
        firm = np.isin(kind, (T.ROAD, T.PAVE, T.LID, T.STONE))
        door = t.door[j, i]
        n1, n2, n3 = fb(x, y, 0.42, 301, 2), fb(x, y, 1.9, 302), fb(x, y, 6.0, 303)
        wet = damp(x + n[0] * 0.1, y + n[1] * 0.1)
        wide = np.where(firm, 0.035 + 0.055 * n1, 0.07 + 0.17 * n1 ** 1.3 * (0.5 + n2))
        rise = np.where(firm, 0.006 + 0.010 * n1, 0.010 + 0.034 * n1 * (0.45 + n2))
        full = np.where(firm, 1.15 - 1.5 * (1 - ramp(0.38, 0.60, n1 * 0.55 + n2 * 0.45)), 1.25)
        full = np.where(n3 < 0.33, full - 0.35, full) - np.where(swept == 2, 0.55, np.where(swept == 1, 0.3, 0)) - 2.5 * door
        if full.max() < 0.12:
            continue
        r1 = np.maximum(0.42 * wide, gap + 0.025)
        wide = np.maximum(wide, r1 + 0.045)
        wide = np.minimum(wide, np.maximum(ends_at, r1 + 0.02))
        ho = np.array([height(t, xx + n[0] * w, yy + n[1] * w) for xx, yy, w in zip(x, y, wide)])
        ho = np.where(ho > g - 0.022, ho, g - 0.004)
        have = max(0.0, top - float(np.median(g)))                              # a footing often ends 3 cm over the ground: the soil leans on it
        up = 1.7 * rise + 0.012
        lean = np.clip(up - have, 0, 0.022)
        up = np.minimum(up, have + 0.003)
        corner = np.minimum(g + 0.006 + 0.75 * rise, g + np.maximum(have - 0.002, 0.006))
        zero = np.zeros_like(x)
        e = 0.004
        rows = [(wide, ho + 0.004, zero - 0.30, (0.10, 0.995)), (r1, g + 0.006 + 0.22 * rise, full, (0.22, 0.975)), (zero + e, corner, full - 0.05, (0.60, 0.80)), (e - lean, g + up, np.minimum(full, 1) - 1.55, (0.80, 0.60))]
        if step > 1:
            rows = [rows[0], rows[2], rows[3]]
        co, nor, col = [], [], []
        moss = np.clip(ramp(0.30, 0.60, wet + 0.5 * (n2 - 0.5)) * (0.45 + 0.8 * n1), 0, 1) * np.where(firm | (swept > 0), 0.35, 1.0)
        grow = ((s < 1e-6) & (end[0] == 0)) | ((s > L - 1e-6) & (end[1] == 0))
        for k, (dist, z, c, (out_n, up_n)) in enumerate(rows):
            along = np.zeros_like(x)                                            # the mitre at a corner
            along[0], along[-1] = -end[0] * dist[0], end[1] * dist[-1]
            if L < 0.3 and (end < 0).any():
                along = np.clip(along, -0.45 * L, 0.45 * L)
            co.append(np.stack([x + n[0] * dist + d[0] * along, y + n[1] * dist + d[1] * along, z], -1))
            nor.append(np.stack([np.full_like(x, n[0] * out_n), np.full_like(x, n[1] * out_n), np.full_like(x, up_n)], -1))
            c = np.where(grow, np.minimum(c, -0.1), c) + 0.22 * (fb(x + 3.3 * k, y, 0.16, 304, 2) - 0.5) * (k in (0, 3))
            dust = np.where(firm, 0.55, 0.25 * (1 - moss))
            col.append(np.stack([1 - moss, 1 - np.clip(0.35 * wet + 0.18 * (k > 0), 0, 0.8), 1 - dust, veil(c)], -1))
        r, w = len(rows), m + 1
        co, nor, col = (np.concatenate(q) for q in (co, nor, col))
        i, j = np.meshgrid(np.arange(r - 1), np.arange(m), indexing="ij")
        a0 = (i * w + j).ravel()
        tri = np.concatenate([np.stack([a0, a0 + 1, a0 + w + 1], -1), np.stack([a0, a0 + w + 1, a0 + w], -1)])        # a to b has the free side on its left: up is to the eye
        v = co[tri]
        cr = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        face = cr @ np.array((n[0], n[1], 1.0))
        tri[face < 0] = tri[face < 0][:, [0, 2, 1]]
        keep = col[tri, 3].max(1) > veil(0.02)
        keep &= np.linalg.norm(cr, axis=1) > 1e-7
        if not keep.any():
            continue
        c0 = co[:, :2].mean(0)
        out.add(mat, (int((c0[0] - origin[0]) // 60), int((c0[1] - origin[1]) // 60)), co, tri[keep], nor, np.clip(col, 0, 1), "foot", L * float(wide.mean()))
        total += int(keep.sum())
        metres += L
    if stats is not None:
        stats.update(tris=total, metres=round(metres), runs=len(rs))
    return total


if __name__ == "__main__":
    import time
    t0 = time.time()
    t = T.town()
    c = cut(t)
    print("cut: %d pieces, %.0f s" % (len(c[0]), time.time() - t0))
    r = runs(*c)
    e = _ends(r)
    print("runs: %d, %.0f m, ends free %d out %d in %d, %.0f s" % (len(r), sum(np.hypot(*(b - a)) for a, b, _, _ in r), (e == 0).sum(), (e == 1).sum(), (e == -1).sum(), time.time() - t0))
