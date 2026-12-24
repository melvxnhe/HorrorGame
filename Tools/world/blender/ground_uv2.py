"""ground_uv2.py - the lightmap UVs of everything flat (graphics loop r1, ST-2; DECISIONS FR-181).

Unity's own unwrap gave every ribbon quad and every paint bar a chart of its own: at 1.5-4 texels per metre each had one to three texels, so
the light on the road jumped at every quad and paint never matched the road under it. Here the second UV layer is the plan of the town: every
object seen from above, one scale for both axes. IwImportRules switches Unity's unwrap off for the files in FILES.

  faces that look up        their place in the plan. Parts further apart than APART (single yards, single paint lines) are moved together,
                            each turned to its smallest rectangle, so that an object of a few lines does not take a square of 60 m
  faces under another one   (a side street under the main road, a pad under a junction) would share texels with the one on top: they are
                            packed beside the plan in their connected pieces, at the same scale. Small things that lie on a big face (gutter
                            aprons, seals on the carriageway) are moved out instead, so that the carriageway stays whole
  upright and tiny faces    keep the plan position, i.e. a line or a point: they read the light of the ground at their foot"""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

FILES = ("Streets_Roads_R122", "Streets_Roads_Pref2", "Streets_Roads_Lanes", "Streets_Markings", "Streets_Ground_Lots", "Streets_GroundBase",
         "Streets_Backdrop", "Streets_Edges", "Nature_Ground")
LAYER = "UVLight"
AREA = {}             # square metres of lightmap per mesh, for the log
RES = 0.05            # raster of the overlap test (m)
APART = 0.5           # parts of an object closer than this stay as they lie (m)
GAP = 0.6             # between packed parts (m): 2 texels at 4 per metre


def _min_rect(pts):
    """angle (rad) of the direction that gives the smallest bounding rectangle, long side along u"""
    best = None
    for k in range(90):
        a = math.radians(k)
        c, s = math.cos(a), math.sin(a)
        u, v = pts @ (c, s), pts @ (-s, c)
        w, h = np.ptp(u), np.ptp(v)
        if best is None or w * h < best[0] - 1e-6:
            best = (w * h, a if w >= h else a + math.pi / 2)
    return best[1]


def add(objects, block=0.0, lip=None, gap=GAP):
    """block > 0 (m): parts longer than that are cut, for thin crooked strips that would otherwise take the page of a whole street.
    lip (m): faces that reach below this height are the falling edge of the sheet; they read the light of the sheet's rim (FR-230: their own texels
    lay half under the gutter and came out black).
    gap (m): between packed parts. Light crosses two texels of the page in the bake, so small parts that come from different places need three
    (streets_edges.py, C5A-3 / FR-638)."""
    for ob in objects:
        if ob.type == "MESH" and len(ob.data.polygons):
            _add(ob, block, lip, gap)
    return objects


def _add(ob, block=0.0, lip=None, gap=GAP):
    me = ob.data
    nf, nl, nv = len(me.polygons), len(me.loops), len(me.vertices)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co)
    m = np.array(ob.matrix_world)
    co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    li = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", li)
    st = np.empty(nf, np.int32); me.polygons.foreach_get("loop_start", st)
    n = np.empty(nf * 3, np.float32); me.polygons.foreach_get("normal", n)
    n = n.reshape(-1, 3)
    ar = np.empty(nf, np.float32); me.polygons.foreach_get("area", ar)
    order = np.argsort(st)
    end = np.empty(nf, np.int32); end[order] = np.append(st[order][1:], nl)
    ang = _min_rect(co[:, :2].astype(np.float64)[:: max(1, nv // 4000)])
    c, s = math.cos(ang), math.sin(ang)
    uv = np.stack([co[:, 0] * c + co[:, 1] * s, -co[:, 0] * s + co[:, 1] * c], 1)[li]
    uv -= uv.min(0)
    W, H = uv.max(0) + 1e-3
    up = (n[:, 2] > 0.35) & (ar > 0.004)
    lips = []
    if lip is not None:
        lips = [f for f in np.nonzero(up)[0] if co[li[st[f]:end[f]], 2].min() < lip]
        up[lips] = False

    # which faces lie under another face of this object: painter's algorithm in a raster of the plan
    res = max(RES, max(W, H) / 4000.0)
    fz = np.array([co[li[st[f]:end[f]], 2].mean() for f in range(nf)])
    idx = Image.new("I", (int(W / res) + 2, int(H / res) + 2), 0)
    d = ImageDraw.Draw(idx)
    ups = np.nonzero(up)[0]
    def mask(f):
        q = uv[st[f]:end[f]] / res
        lo = np.maximum(np.floor(q.min(0)).astype(int), 0)
        sz = np.ceil(q.max(0) - lo).astype(int) + 2
        t = Image.new("1", (int(sz[0]), int(sz[1])), 0)
        ImageDraw.Draw(t).polygon([tuple(p) for p in q - lo], fill=1)
        return lo, np.asarray(t)
    for f in ups[np.argsort(fz[ups], kind="stable")]:
        d.polygon([tuple(p) for p in uv[st[f]:end[f]] / res], fill=int(f) + 1)
    plan = np.pad(np.asarray(idx), ((0, 4), (0, 4)))
    under, over = np.zeros(nf, bool), np.zeros(nf, bool)
    for f in ups:
        lo, t = mask(f)
        top = plan[lo[1]:lo[1] + t.shape[0], lo[0]:lo[0] + t.shape[1]]
        t = t[:top.shape[0], :top.shape[1]]
        other = top[t & (top != f + 1) & (top > 0)] - 1
        if len(other) * res * res < max(0.02, 0.04 * ar[f]):
            continue
        k, cnt = np.unique(other, return_counts=True)
        solid = fz[k] > fz[f] + 1e-4
        k, cnt = k[solid], cnt[solid] * res * res
        big = ar[k] >= 0.3 * ar[f]
        if cnt[big].sum() > 0.05 * ar[f] or cnt.sum() > 0.6 * ar[f]:
            under[f] = True
        else:
            over[k[cnt > 0.02]] = True
    over &= ~under
    small = under & (ar < 0.15)             # the backs of joints under a kerb row: a point, no texels of their own
    under &= ~small
    up &= ~small

    # connected pieces of the faces that move
    lab = np.arange(nv)
    uf = np.nonzero(under | over)[0]
    for _ in range(400):
        changed = False
        for f in uf:
            v = li[st[f]:end[f]]
            k = lab[v].min()
            if (lab[v] != k).any():
                lab[v] = k; changed = True
        if not changed:
            break
    pieces = {}
    for f in uf[under[uf]]:
        pieces.setdefault(int(lab[li[st[f]]]), []).append(f)
    if over.any():                          # strips of separate blocks (aprons): one piece per run
        im = Image.new("1", idx.size, 0)
        dd = ImageDraw.Draw(im)
        for f in np.nonzero(over)[0]:
            dd.polygon([tuple(p) for p in uv[st[f]:end[f]] / res], fill=1)
        near_ = ndimage.binary_dilation(np.asarray(im), np.ones((3, 3)), iterations=max(1, int(0.12 / res)))
        lo_, _ = ndimage.label(near_)
        for f in np.nonzero(over)[0]:
            p = np.clip((uv[st[f]:end[f]].mean(0) / res).astype(int), 0, np.array(idx.size) - 1)
            pieces.setdefault(-1 - int(lo_[p[1], p[0]]), []).append(f)
    parts = [np.concatenate([np.arange(st[f], end[f]) for f in fs]) for fs in pieces.values()]
    # parts of the plan that lie apart
    a = np.asarray(idx) > 0
    grown = ndimage.distance_transform_edt(np.pad(~a, 1, constant_values=True))[1:-1, 1:-1] * res <= APART / 2
    lab2, k = ndimage.label(grown, np.ones((3, 3)))
    near = ndimage.distance_transform_edt(lab2 == 0, return_distances=False, return_indices=True)
    free = np.nonzero(~(under | over))[0]
    mid = np.array([uv[st[f]:end[f]].mean(0) for f in free]) / res
    ij = np.clip(np.round(mid).astype(int), 0, np.array([a.shape[1], a.shape[0]]) - 1)
    at = lab2[near[0][ij[:, 1], ij[:, 0]], near[1][ij[:, 1], ij[:, 0]]]
    if block and len(free):
        c0 = np.array([co[li[st[f]:end[f]], :2].mean(0) for f in free])
        at = np.unique(np.concatenate([at[:, None], np.floor(c0 / block).astype(int)], 1), axis=0, return_inverse=True)[1].reshape(-1)
        k = at.max() + 1
    if k > 1:
        for j in np.unique(at):
            parts.append(np.concatenate([np.arange(st[f], end[f]) for f in free[at == j]]))
    elif len(free):
        parts.append(np.concatenate([np.arange(st[f], end[f]) for f in free]))
    rects = []
    for cs in parts:
        p = uv[cs]
        t = _min_rect(p[:: max(1, len(p) // 3000)].astype(np.float64))
        p = p @ np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
        uv[cs] = p - p.min(0)
        rects.append((np.ptp(p[:, 1]), np.ptp(p[:, 0]), cs))
    rects.sort(key=lambda r: -r[0])
    widest, total_a = max(r[1] for r in rects), sum((r[0] + gap) * (r[1] + gap) for r in rects)
    best = None
    for wide in sorted({widest} | {max(widest, math.sqrt(total_a) * q) for q in (0.9, 1.0, 1.15, 1.3, 1.6, 2.0)}):
        x, y, row, pos = 0.0, 0.0, 0.0, []
        for h, w, _ in rects:
            if x > 0 and x + w > wide + 1e-4:
                x, y, row = 0.0, y + row + gap, 0.0
            pos.append((x, y))
            x, row = x + w + gap, max(row, h)
        if best is None or wide * (y + row) < best[0]:
            best = (wide * (y + row), pos)
    for (_, _, cs), p in zip(rects, best[1]):
        uv[cs] += p
    tiny = np.nonzero(~up)[0]
    for f in tiny:
        if n[f, 2] < -0.35 or ar[f] <= 0.004 or small[f]:
            uv[st[f]:end[f]] = uv[st[f]:end[f]].mean(0)
    for f in lips:
        k = np.arange(st[f], end[f])
        top = k[co[li[k], 2] > lip]
        for q in k[co[li[k], 2] <= lip] if len(top) else ():
            uv[q] = uv[top[np.argmin(((co[li[top], :2] - co[li[q], :2]) ** 2).sum(1))]]
    size = uv.max(0) + 1e-3
    uv = uv / size.max()
    lay = me.uv_layers.get(LAYER) or me.uv_layers.new(name=LAYER, do_init=False)
    lay.data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.uv_layers.active_index = 0
    me.uv_layers[0].active_render = True
    AREA[ob.name.split("_c")[0]] = AREA.get(ob.name.split("_c")[0], 0.0) + size[0] * size[1]
    print("[uv2] %-34s %6.1f x %5.1f m, %d faces, under %d (%.0f m2), on top %d (%.0f m2), %d parts, filled %.0f %%" % (
        ob.name, size[0], size[1], nf, under.sum(), ar[under].sum(), over.sum(), ar[over].sum(), len(rects), 100 * ar[up].sum() / (size[0] * size[1])))
