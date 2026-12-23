"""body_cut.py - cuts a prepared figure (people.py) into parts with clean edges and closes every cut with a round end of the same cloth, so that no part of
a body is an open tube (arms and legs of the riders; DECISIONS FR-460, FR-461).

A part is a triangle soup: dict P (n,3,3) points, U (n,3,2) uv, N (n,3,3) normals, C (n,3,2) vertex colours 0-1 (open sky, tint), K (n) kind of the part."""
import math

import numpy as np

KEYS = ("P", "U", "N", "C")


def soup(z, hip=(0, 0, 0), keep=None):
    """The figure of the pose file z (people.load) as a soup, its seat point at `hip`. keep = mask over its triangles."""
    t = z["T"].astype(int)
    s = {"P": z["V"].astype(float)[t] + np.array(hip, float), "U": z["U"].astype(float), "N": z["N"] / 127.0, "C": z["C"][t] / 255.0, "K": z["K"].astype(int)}
    return s if keep is None else pick(s, keep)


def pick(s, keep):
    return {k: v[keep] for k, v in s.items()}


def join(*parts):
    return {k: np.concatenate([p[k] for p in parts]) for k in KEYS + ("K",)}


def swing(a, b):
    """The shortest turn that brings direction a to direction b (Quaternion.FromToRotation), as a matrix."""
    a, b = np.array(a, float) / np.linalg.norm(a), np.array(b, float) / np.linalg.norm(b)
    k, c = np.cross(a, b), float(a @ b)
    x = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + x + x @ x / (1 + c)


def turned(s, pivot, a, b):
    """The soup turned about `pivot` so that direction a becomes direction b."""
    r = swing(a, b)
    return dict(s, P=(s["P"] - pivot) @ r.T + pivot, N=s["N"] @ r.T)


def cut(s, at, n):
    """Keeps what lies on the side the normal n points away from; triangles across the plane are split. -> soup, edges of the cut (dict like a soup with two
    corners, in the direction of a lid that closes it, and "G": change of the uv per metre along n on the skin next to it, "I": the triangle it comes from)."""
    n = np.array(n, float) / np.linalg.norm(n)
    d = (s["P"] - np.array(at, float)) @ n
    inside = d <= 0
    c = inside.sum(1)
    out, edges = [pick(s, c == 3)], {k: [] for k in KEYS + ("K", "G", "I")}
    new = {k: [] for k in KEYS + ("K",)}
    for i in np.where((c == 1) | (c == 2))[0]:
        poly, cross = [], {}
        for a in range(3):
            b = (a + 1) % 3
            if inside[i, a]:
                poly.append({k: s[k][i, a] for k in KEYS})
            if inside[i, a] != inside[i, b]:
                t = d[i, a] / (d[i, a] - d[i, b])
                q = {k: s[k][i, a] * (1 - t) + s[k][i, b] * t for k in KEYS}
                q["N"] = q["N"] / max(np.linalg.norm(q["N"]), 1e-9)
                cross["out" if inside[i, a] else "in"] = q
                poly.append(q)
        for a in range(1, len(poly) - 1):
            for k in KEYS:
                new[k].append([poly[0][k], poly[a][k], poly[a + 1][k]])
            new["K"].append(s["K"][i])
        p, u = s["P"][i], s["U"][i]
        e = np.stack([p[1] - p[0], p[2] - p[0]], 1)
        w = np.linalg.lstsq(e, n, rcond=None)[0]                                 # n in the plane of the triangle
        l = np.linalg.norm(e @ w)
        for k in KEYS:
            edges[k].append([cross["in"][k], cross["out"][k]])
        edges["K"].append(s["K"][i])
        edges["I"].append(i)
        edges["G"].append((np.stack([u[1] - u[0], u[2] - u[0]], 1) @ w) / max(l, 1e-6) ** 2 * l if l > 0.05 else np.zeros(2))
    if new["K"]:
        out.append({k: np.array(v, dtype=int if k == "K" else float).reshape((-1,) + s[k].shape[1:]) for k, v in new.items()})
    return join(*out), {k: np.array(v) for k, v in edges.items()}


def _ids(p, tol=2e-5):
    return np.unique(np.round(np.asarray(p, float).reshape(-1, p.shape[-1]) / tol).astype(np.int64), axis=0, return_inverse=True)[1].reshape(p.shape[:-1])


def loops(e):
    """Edges of a cut grouped into connected loops: list of index arrays. An open chain (the skin had a hole there) gets a straight closing edge."""
    ids = _ids(e["P"])
    par = list(range(ids.max() + 1))

    def root(i):
        while par[i] != i:
            i = par[i]
        return i
    for a, b in ids:
        par[root(a)] = root(b)
    r = np.array([root(a) for a in ids[:, 0]])
    res = []
    for g in np.unique(r):
        k = np.where(r == g)[0]
        q = {f: e[f][k] for f in e}
        o, i = np.unique(ids[k, 0], return_counts=True), np.unique(ids[k, 1], return_counts=True)
        out, inn = dict(zip(*o)), dict(zip(*i))
        ends = [j for j in inn if inn[j] > out.get(j, 0)]                          # corners an edge runs into and none leaves
        starts = [j for j in out if out[j] > inn.get(j, 0)]
        while ends and starts:
            a = ends.pop()
            pa = np.where(ids[k, 1] == a)[0][0]
            b = min(starts, key=lambda j: np.linalg.norm(q["P"][np.where(ids[k, 0] == j)[0][0], 0] - q["P"][pa, 1]))
            starts.remove(b)
            pb = np.where(ids[k, 0] == b)[0][0]
            for f in KEYS:
                q[f] = np.concatenate([q[f], np.stack([q[f][pa, 1], q[f][pa, 1] if f == "U" else q[f][pb, 0]])[None]])
            q["K"], q["I"], q["G"] = np.append(q["K"], q["K"][pa]), np.append(q["I"], q["I"][pa]), np.concatenate([q["G"], q["G"][pa][None]])
        res.append(q)
    return res


def middle(q):
    """The middle of a loop, every edge by its length."""
    l = np.linalg.norm(q["P"][:, 1] - q["P"][:, 0], axis=1)
    return (q["P"].mean(1) * l[:, None]).sum(0) / max(l.sum(), 1e-9)


def halves(s, at, n):
    """Two parts of one tube: what lies before the plane at `at` (the side n points away from) and what lies behind it, each with its loop of the cut. Skin that
    crosses the plane beside the tube (fingers that bend back over the wrist) is not cut and goes with the part behind."""
    n = np.array(n, float) / np.linalg.norm(n)
    near = min(loops(cut(s, at, n)[1]), key=lambda x: np.linalg.norm(middle(x) - at))
    i = _ids(near["P"])
    if set(i[:, 0]) != set(i[:, 1]):
        raise SystemExit("body_cut: the cut at %s does not meet a closed tube" % np.round(at, 3))
    c = ((s["P"] - np.array(at, float)) @ n <= 0).sum(1)
    beside = (c > 0) & (c < 3)
    beside[near["I"]] = False
    (a, qa), (b, qb) = (cut(pick(s, ~beside), at, n * sg) for sg in (1, -1))
    ids = _ids(a["P"])
    par = np.arange(ids.max() + 1)                                             # connected pieces before the plane: the tube and what belongs to the fingers
    while True:
        new = par.copy()
        np.minimum.at(new, ids.ravel(), np.repeat(par[ids].min(1), 3))
        if (new == par).all():
            break
        par = new
    piece = par[ids[:, 0]]
    tube = piece == piece[np.argmin(np.linalg.norm(a["P"][:, 0] - qa["P"][0, 0], axis=1))]
    return (pick(a, tube), loops(qa)[0]), (join(b, pick(a, ~tube), pick(s, beside)), loops(qb)[0])


def dome(q, n, height, straight=0.0, rings=4, centre=None, end_open=None, narrow=1.0, room=0.05):
    """Closes one loop: `straight` metres on along n, then a half ellipsoid of `height`. The cloth's picture runs on mirrored, to and fro over the last `room`
    metres before the cut; end_open = open sky (vertex red) at the pole; narrow = width of the end of the straight part; centre = a point the axis ends at
    (default: the middle of the loop)."""
    n = np.array(n, float) / np.linalg.norm(n)
    l = np.linalg.norm(q["P"][:, 1] - q["P"][:, 0], axis=1)
    mid = middle(q)
    end = mid if centre is None else np.array(centre, float)
    end = end + n * ((mid - end) @ n)
    m = len(q["K"])
    key = _ids(np.concatenate([q["P"], q["U"] * 0.1], 2))                         # one direction of the uv per corner (not across a seam)
    g = np.zeros((key.max() + 1, 2))
    cn = np.zeros(len(g))
    for c in (0, 1):
        np.add.at(g, key[:, c], q["G"])
        np.add.at(cn, key[:, c], 1)
    g = (g / cn[:, None])[key]
    rel = q["P"] - mid
    rel = rel - (rel @ n)[..., None] * n
    rad = np.maximum(np.linalg.norm(rel, axis=2, keepdims=True), 1e-6)
    r0 = float((rad[..., 0].mean(1) * l).sum() / l.sum())
    prof = [(0.0, 1.0, 0.0, 0.0)]                                               # along n, width, slope angle of the normal, length of the way
    ns = int(math.ceil(straight / 0.1)) if straight > 0 else 0
    for i in range(1, ns + 1):
        prof.append((straight * i / ns, 1 + (narrow - 1) * i / ns, 0.0, straight * i / ns))
    for i in range(1, rings + 1):
        a = math.pi / 2 * i / rings
        prof.append((straight + height * math.sin(a), narrow * math.cos(a), a, straight + (r0 + height) / 2 * a))
    lay = []
    for z, w, a, way in prof:
        f = min(z / max(straight + 0.5 * height, 1e-6), 1.0)
        f = f * f * (3 - 2 * f)
        p = mid + (end - mid) * f + rel * w + n * z
        nn = rel / rad * (math.cos(a) / max(r0, 1e-6)) + n * (math.sin(a) / max(height, 1e-6))
        nn = nn / np.linalg.norm(nn, axis=2, keepdims=True)
        b = min(way / 0.03, 1.0)
        nn = q["N"] * (1 - b) + nn * b
        nn = nn / np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-9)
        c = q["C"].copy()
        if end_open is not None:
            c[..., 0] = c[..., 0] * (1 - f) + end_open * f
        lay.append((p, q["U"] - g * (room - abs(way % (2 * room) - room)), nn, c))
    out = {k: [] for k in KEYS}
    for a, b in zip(lay, lay[1:]):
        last = b is lay[-1]
        for i, k in enumerate(KEYS):
            out[k].append(np.stack([a[i][:, 0], a[i][:, 1], b[i][:, 1] if not last else b[i].mean(1)], 1))
            if not last:
                out[k].append(np.stack([a[i][:, 0], b[i][:, 1], b[i][:, 0]], 1))
    r = {k: np.concatenate(v) for k, v in out.items()}
    r["K"] = np.resize(q["K"], len(r["P"]))
    return r


def closed_cut(s, at, n, height, least=0.03, whole=False, **kw):
    """cut() and a dome() on every loop longer than `least` metres. whole = the plane must meet one unbroken tube (else the lid would be a guess)."""
    s, e = cut(s, at, n)
    if not len(e["K"]):
        return s
    if whole:
        i = _ids(e["P"])
        if len(loops(e)) != 1 or set(i[:, 0]) != set(i[:, 1]):
            raise SystemExit("body_cut: the cut at %s does not meet one closed tube" % np.round(at, 3))
    return join(s, *[dome(q, n, height, **kw) for q in loops(e) if np.linalg.norm(q["P"][:, 1] - q["P"][:, 0], axis=1).sum() > least])


def seen_hollow(parts, others, eyes, least=0.0):
    """Looks from every point of `eyes` at the back of every triangle of `parts` (n,3,3): -> (seen area of insides in cm2 as the worst eye sees it, that eye, the
    place). others = triangles that may stand in front."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    al = np.concatenate([parts, others]) if len(others) else parts
    tree = BVHTree.FromPolygons([tuple(p) for p in al.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(al))])
    nr = np.cross(parts[:, 1] - parts[:, 0], parts[:, 2] - parts[:, 0])
    ar = np.linalg.norm(nr, axis=1) / 2
    mid = parts.mean(1)
    worst = (0.0, None, None)
    for eye in eyes:
        d = mid - np.array(eye, float)
        l = np.linalg.norm(d, axis=1)
        cs = (d * nr).sum(1) / np.maximum(l * ar * 2, 1e-12)                      # > 0: the eye is behind the triangle
        a, at = 0.0, []
        for i in np.where((cs > 0.08) & (ar > least))[0]:
            h = tree.ray_cast(Vector(eye), Vector(d[i] / l[i]), l[i] + 0.01)
            if h[0] is not None and h[3] > l[i] - 0.0015:
                a += ar[i] * cs[i] * 1e4
                at.append((ar[i] * cs[i], mid[i]))
        if a > worst[0]:
            worst = (a, tuple(eye), tuple(np.round(max(at, key=lambda x: x[0])[1], 3)))
    return worst
