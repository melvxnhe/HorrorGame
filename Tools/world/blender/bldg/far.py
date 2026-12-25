"""bldg/far.py - what of a house one stops seeing first (P12): the thin and tiny pieces of its small parts (pipes under 30 mm, clips, hooks, pegs, beads, tins) get an object of their own,
`<id>_detail_fine`, which ends at FINE_END metres (IwWorldBuilder.Far.cs; without that rule it is simply drawn like `<id>_detail`). All measures: 1080 rows, 60 degrees, so 1 pixel = 1.07 mm per metre.

A piece = faces that share corners (0.5 mm). It is fine when it is under half a pixel thick or 3 pixels long all round where it ends. Whole pieces only: a piece keeps its light, its
wear and its round shading, whatever object it is in. Sheets that light, move or carry a picture stay (KEEPS).
"""
import numpy as np

from . import shade
from .core import MB, parts_cells

FINE_END = 45.0                 # metres from the middle of the object; the number in IwWorldBuilder.Far.cs
THIN, TINY = 0.030, 0.150       # metres: thickness of a rod, length of a crumb
KEEPS = ("Cloth", "Lamp", "Light", "Sign", "Glass", "Window", "Lit")        # by the name of the material: C# finds these pieces in "<id>_detail"


def pieces(mb):
    """(piece of every face, thickness, length) - thickness: of a rod with this surface and length; a single card counts with both sides."""
    n = np.array([len(f) for f in mb.F]); first = np.concatenate([[0], np.cumsum(n)[:-1]]); P = np.array(mb.V, np.float64)[np.fromiter((i for f in mb.F for i in f), np.int64, int(n.sum()))]; face = np.repeat(np.arange(len(n)), n)
    _, at = np.unique(np.round(P * 2000).astype(np.int64), axis=0, return_inverse=True); at = at.ravel(); up = np.arange(len(n) + at.max() + 1)            # corners are the numbers after the faces
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, g = connected_components(coo_matrix((np.ones(len(at)), (face, len(n) + at)), (len(up), len(up))), False); _, g = np.unique(g[:len(n)], return_inverse=True)
    q = P[first][face]; nxt = np.arange(len(P)) + 1; nxt[first + n - 1] = first; area = np.linalg.norm(np.add.reduceat(np.cross(P - q, P[nxt] - q), first), axis=1) / 2
    k = g[face]; lo, hi = np.full((g.max() + 1, 3), 1e9), np.full((g.max() + 1, 3), -1e9); np.minimum.at(lo, k, P); np.maximum.at(hi, k, P); size = np.linalg.norm(hi - lo, axis=1)
    single = np.bincount(g) == 1; return g, np.bincount(g, area) * np.where(single, 2, 1) / (np.pi * np.maximum(size, 1e-4)), size


def part(mb, faces):
    """These faces as a mesh of their own."""
    out = MB()
    for i in faces:
        b = len(out.V); out.V.extend(mb.V[j] for j in mb.F[i]); out.F.append(tuple(range(b, b + len(mb.F[i])))); out.UV.append(mb.UV[i]); out.MI.append(out._m(mb.mats[mb.MI[i]])); out.X.append(mb.X[i])
        if i in mb.C:
            out.C[len(out.F) - 1] = mb.C[i]
    return out


def split(mb):
    """(mesh without its fine pieces, the fine pieces), or (mb, None) when there are none."""
    if mb is None or not mb.F:
        return mb, None
    g, thick, size = pieces(mb); stay = np.array([any(w in m for w in KEEPS) for m in mb.mats])[np.array(mb.MI)]; keep = np.bincount(g, stay) > 0; fine = ((thick < THIN) | (size < TINY)) & ~keep; m = fine[g]
    if not m.any() or m.all():
        return mb, None
    if any(k in parts_cells() for k in mb.mats):              # painted faces that cross in one plane: the smaller one goes 1.5 mm deeper (shade.joints), also when the two part here
        places = shade.dress(mb, parts_cells())[4].tolist(); mb = part(mb, range(len(mb.F))); mb.V = [tuple(p) for p in places]
    return part(mb, np.nonzero(~m)[0].tolist()), part(mb, np.nonzero(m)[0].tolist())
