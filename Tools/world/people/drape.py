"""drape.py - folds: the clothes of a posed figure settle for a moment on the body (people_prepare.py). Own small position-based cloth, numpy only.

It starts from the skinned (posed) clothes and gets its edge lengths from the standing pattern, a little enlarged: where the pose squeezes the cloth
(hip, elbow, belly, behind the knee) it buckles into folds, where it is pulled it lies tight. The body (as oriented points) and the seat planes push it
out; every corner is held softly at its place, so nothing runs away. Deterministic."""
import numpy as np
from scipy.spatial import cKDTree


def subdivide(v_list, f, uv, levels):
    """Simple (flat) subdivision of a quad / polygon mesh; v_list = vertex arrays with the same topology, uv per corner. -> v_list, f, uv, creased edges kept."""
    for _ in range(levels):
        em, nv = {}, len(v_list[0])
        add = [[] for _ in v_list]
        nf, nuv, c = [], [], 0

        def mid(a, b):
            k = (a, b) if a < b else (b, a)
            if k not in em:
                em[k] = nv + len(add[0])
                for s, v in zip(add, v_list):
                    s.append((v[a] + v[b]) / 2)
            return em[k]
        for q in f:
            n = len(q)
            u = uv[c:c + n]
            c += n
            if n == 3:
                m = [mid(q[i], q[(i + 1) % 3]) for i in range(3)]
                mu = [(u[i] + u[(i + 1) % 3]) / 2 for i in range(3)]
                for i in range(3):
                    nf.append((q[i], m[i], m[(i + 2) % 3]))
                    nuv += [u[i], mu[i], mu[(i + 2) % 3]]
                nf.append((m[0], m[1], m[2]))
                nuv += mu
                continue
            ce = nv + len(add[0])
            for s, v in zip(add, v_list):
                s.append(sum(v[i] for i in q) / n)
            cu = sum(u) / n
            m = [mid(q[i], q[(i + 1) % n]) for i in range(n)]
            mu = [(u[i] + u[(i + 1) % n]) / 2 for i in range(n)]
            for i in range(n):
                nf.append((q[i], m[i], ce, m[(i - 1) % n]))
                nuv += [u[i], mu[i], cu, mu[(i - 1) % n]]
        v_list = [np.concatenate([v, np.array(s).reshape(-1, 3)]) for v, s in zip(v_list, add)]
        f, uv = nf, np.array(nuv)
    return v_list, f, uv


def _edges(f):
    e, opp = {}, {}
    for q in f:
        n = len(q)
        for i in range(n):
            a, b = q[i], q[(i + 1) % n]
            e[(min(a, b), max(a, b))] = 1
        if n == 4:                                                 # both diagonals: shear
            for a, b in ((q[0], q[2]), (q[1], q[3])):
                e[(min(a, b), max(a, b))] = 2
        for i in range(n):                                         # neighbours across an edge: bending
            for a, b in ((q[i], q[(i + 1) % n]),):
                opp.setdefault((min(a, b), max(a, b)), []).append(q[(i + 2) % n] if n > 2 else a)
    k = np.array(list(e), int)
    bend = np.array([(v[0], v[1]) for v in opp.values() if len(v) == 2 and v[0] != v[1]], int).reshape(-1, 2)
    return k, np.array([1.0 if e[tuple(x)] == 1 else 0.35 for x in k]), bend


def drape(posed, rest, f, pin, body, planes, loose=1.04, bend=0.06, hold=0.010, gravity=1.0, steps=140, iters=10, gap=0.004, seed=1):
    """posed / rest = vertex arrays, pin = 0..1 per vertex (1 = stays), body = (points, normals) of the skin, planes = [(point, normal, mask per vertex)]. -> vertices"""
    x = posed.copy()
    n = len(x)
    e, st, bd = _edges(f)
    c = rest.mean(0)
    r = (rest - c) * loose + c
    l0 = np.linalg.norm(r[e[:, 0]] - r[e[:, 1]], axis=1)
    lb = np.linalg.norm(r[bd[:, 0]] - r[bd[:, 1]], axis=1)
    i = np.concatenate([e[:, 0], bd[:, 0]])
    j = np.concatenate([e[:, 1], bd[:, 1]])
    l = np.concatenate([l0, lb])
    k = np.concatenate([st, np.full(len(bd), bend)])
    val = np.bincount(i, k, n) + np.bincount(j, k, n) + 1e-6
    free = (1 - pin)[:, None]
    rnd = np.random.RandomState(seed)
    x = x + rnd.normal(0, 0.0006, x.shape) * free
    tree = cKDTree(body[0])
    v = np.zeros_like(x)
    g = np.array([0, 0, -9.81 * gravity]) / 60 ** 2 * 0.25
    for s in range(steps):
        v = v * 0.90 + g
        x0 = x
        x = x + v * free
        if s % 4 == 0:
            _, q = tree.query(x, k=3)
        for it in range(iters):
            d = x[i] - x[j]
            ln = np.linalg.norm(d, axis=1)
            w = (k * (ln - l) / np.maximum(ln, 1e-9) * 0.5)[:, None] * d
            co = np.stack([np.bincount(j, w[:, a], n) - np.bincount(i, w[:, a], n) for a in range(3)], 1)
            x = x + 1.6 * co / val[:, None] * free
            if it % 3 == 2:
                pn = body[1][q].mean(1)
                pn /= np.maximum(np.linalg.norm(pn, axis=1, keepdims=True), 1e-9)
                h = ((x - body[0][q].mean(1)) * pn).sum(1)
                x = x + (np.clip(gap - h, 0, 0.012) * 0.8)[:, None] * pn * free
                for p, m, on in planes:
                    h = (x - p) @ m
                    x = x + (np.clip(-h, 0, 0.01) * on)[:, None] * m * free
        x = x + (posed - x) * (hold + pin[:, None] * 0.5)
        v = np.clip(x - x0, -0.004, 0.004)
    return x
