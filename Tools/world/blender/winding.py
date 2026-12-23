"""winding.py - finds faces that look the wrong way (review round 4, R4V-6; DECISIONS FR-450). A closed or box-shaped part whose faces look inwards is culled
from outside: one sees the far inner walls, the light bake gives them no light and the mesh collider lets everything through.

check(name, co, faces, mats, lnor, two_sided) is called by the mesh builders of the nature owner (nature_lib.MB.to_object) and by streets_edges.py, so a
generator stops at the first wrong part. Three rules, on every connected part (corners welded to 0.1 mm) of materials that cull their back:
  inside out    all faces of a part with three or more faces that surround its middle look at that middle; or a closed part has a negative volume
  against light a face looks away from the shading normals that its generator wrote on it
  torn          two neighbours use their common edge in the same direction, so one of them is turned
  looks down    a face of a ground material (`up`) that can only be seen from below
A sheet that is laid twice, once for each side, is left out of the first and the third rule.
From the shell, on finished chunks (needs bpy):  /home/user/bpyvenv/bin/python Tools/world/blender/winding.py Assets/Iwatsuki/Art/World/Nature_*.fbx
"""
import sys
from collections import Counter, defaultdict

import numpy as np

EPS = 1e-4


def _normals(P, faces):
    """Newell normals (length = 2 x area) and middles."""
    n, c = np.zeros((len(faces), 3)), np.zeros((len(faces), 3))
    for i, f in enumerate(faces):
        p = P[f]
        q = np.roll(p, -1, 0)
        n[i] = np.cross(p - p[0], q - p[0]).sum(0)
        c[i] = p.mean(0)
    return n, c


def never(m):
    return False


def find(co, faces, mats, lnor=None, two_sided=never, up=never):
    """[(kind, material, faces, middle)] of the wrong parts."""
    use = [i for i, m in enumerate(mats) if not two_sided(m)]
    if not use:
        return []
    co = np.asarray(co, float)
    _, w = np.unique(np.round(co / EPS).astype(np.int64), axis=0, return_inverse=True)
    w = w.ravel()
    F = [faces[i] for i in use]
    n, c = _normals(co, F)
    area = np.linalg.norm(n, axis=1)
    par = {}

    def root(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for f in F:
        a = root(w[f[0]])
        for q in f[1:]:
            par[root(w[q])] = a
    twice = Counter(tuple(sorted(w[f])) for f in F)
    parts = defaultdict(list)
    for i, f in enumerate(F):
        if area[i] > 1e-8 and twice[tuple(sorted(w[f]))] == 1:
            parts[root(w[f[0]])].append(i)
    out = []
    for ps in parts.values():
        mat = mats[use[ps[0]]]
        ids = np.unique(np.concatenate([w[F[i]] for i in ps]))
        mid = np.array([co[F[i]].mean(0) for i in ps]).mean(0)
        edges = Counter()
        for i in ps:
            g = w[F[i]]
            for a, b in zip(g, np.roll(g, -1)):
                if a != b:
                    edges[int(a), int(b)] += 1
        und = Counter()
        for (a, b), k in edges.items():
            und[min(a, b), max(a, b)] += k
        torn = [e for e, k in und.items() if k == 2 and max(edges.get(e, 0), edges.get(e[::-1], 0)) == 2]
        nn = n[ps] / area[ps][:, None]
        if len(ids) == 4 and (nn @ nn.T).min() < -0.98:                         # one sheet laid twice, its two sides cut along different diagonals
            continue
        side = ((c[ps] - mid) * nn).sum(1)
        around = len(ps) >= 4 and (nn @ nn.T).min() < -0.5                      # faces on opposite sides: the part goes round its middle
        closed = len(ids) >= 4 and all(k == 2 for k in und.values())
        vol = ((c[ps] - mid) * n[ps]).sum() / 6.0
        if around and side.max() < -EPS or closed and not torn and vol < -1e-9:
            out.append(("inside out", mat, len(ps), mid))
        elif torn:
            out.append(("torn", mat, len(torn), mid))
    down = defaultdict(list)
    for k, i in enumerate(use):
        if up(mats[i]) and n[k, 2] < -0.3 * area[k] and area[k] > 1e-8:
            down[mats[i]].append(c[k])
    out += [("looks down", m, len(cs), cs[0]) for m, cs in down.items()]
    if lnor is not None:
        bad = defaultdict(list)
        for k, i in enumerate(use):
            q = lnor[i]
            if q is None or area[k] < 1e-8:
                continue
            q = np.asarray(q, float)
            q = q if q.ndim == 1 else q.mean(0)
            if q @ n[k] < -0.05 * area[k] * max(1e-6, np.linalg.norm(q)):
                bad[mats[i]].append(c[k])
        lit = Counter(mats[i] for i in use if lnor[i] is not None)
        for m, cs in bad.items():
            if len(cs) > 0.01 * lit[m]:                                          # a thin twig that bends sharply folds a face or two: no eye finds them
                out.append(("against light", m, len(cs), cs[0]))
    return out


def text(bad, most=6):
    s = Counter()
    for kind, m, k, _ in bad:
        s[kind, m] += 1
    lines = ["%d x %s, %s" % (v, k[0], k[1]) for k, v in s.items()]
    return "; ".join(lines) + " | " + "; ".join("%s %s %d faces at (%.2f, %.2f, %.2f)" % (b[0], b[1], b[2], *b[3]) for b in bad[:most])


def check(name, co, faces, mats, lnor=None, two_sided=never, up=never):
    bad = find(co, faces, mats, lnor, two_sided, up)
    if bad:
        raise AssertionError("%s: faces look the wrong way: %s" % (name, text(bad)))


def check_bm(name, bm, names, two_sided=never, up=never):
    """The same for the bmesh builder of the streets owner (streets_lib.MB: m.bm, m.mats)."""
    bm.verts.index_update()
    check(name, [tuple(v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], [names[f.material_index] for f in bm.faces], None, two_sided, up)


GROUND = ("Ballast", "CrossingPanel", "Ground_", "Nature_Soil", "Nature_Grass", "Nature_DirtGrass", "Nature_Yard", "Nature_Gravel", "Nature_LeafLitter", "Nature_MossGround")


def ground(m):
    return any(t in m for t in GROUND)


def main(paths):
    import bpy
    fail = 0
    for p in paths:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=p)
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            me = o.data
            names = [m.name if m else "" for m in me.materials] or [""]
            co = [tuple(o.matrix_world @ v.co) for v in me.vertices]
            fs = [list(q.vertices) for q in me.polygons]
            bad = find(co, fs, [names[q.material_index] for q in me.polygons], None, lambda m: "Atlas" in m and "Shrine" not in m,
                       lambda m: ground(m) and "base" not in o.name.lower())
            fail += len(bad)
            if bad:
                print("WRONG %s (%d faces): %s" % (o.name, len(fs), text(bad)))
    print("winding:", "PASS" if not fail else "FAIL (%d parts)" % fail)
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
