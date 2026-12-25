"""asset_bake.py - unwrap, pack, bake high -> low, levels of detail and checks for assetlib.py (read the manual there).

Pictures are numpy arrays with row 0 at the BOTTOM (v = 0), as Blender and Unity count; save_set() turns them for the PNG.
Bake groups are pulled apart for the passes that look for the high-poly (normal, position, material), so a bolt never prints itself on the door behind it;
the light passes (corners, open sky) are baked on the low-poly in its real place, where everything shades everything.
"""
import hashlib
import math
import os
import pickle
import re
import sys
import time
import zlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage

import asset_geo as G
import winding

LOG = []


def note(*a):
    print("[asset]", *a, flush=True)


def _get(coll, attr, n, t=np.float32, d=1):
    a = np.empty(n * d, t)
    coll.foreach_get(attr, a)
    return a.reshape(-1, d) if d > 1 else a


def _face(me, k, t=np.int32):
    a = me.attributes.get(k)
    return _get(a.data, "value", len(me.polygons), t) if a is not None else np.zeros(len(me.polygons), t)


def _tri_areas(p):
    return np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2


def _uv_areas(u):
    a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    return (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2


# ==================================================================================================== unwrap
def _regions(me, todo, angle):
    """Charts for faces without one: grown from the largest faces over soft edges while the normal stays within `angle` of the first face."""
    nf = len(me.polygons)
    nor, area = _get(me.polygons, "normal", nf, d=3), _get(me.polygons, "area", nf)
    le = _get(me.loops, "edge_index", len(me.loops), np.int32).reshape(-1, 3)
    hard = _get(me.attributes["sharp_edge"].data, "value", len(me.edges), bool) if me.attributes.get("sharp_edge") else np.zeros(len(me.edges), bool)
    by = {}
    for f in np.nonzero(todo)[0]:
        for e in le[f]:
            if not hard[e]:
                by.setdefault(int(e), []).append(int(f))
    lim = math.cos(math.radians(angle))
    out = np.zeros(nf, np.int32)
    for f in sorted(np.nonzero(todo)[0], key=lambda i: (-round(float(area[i]), 9), i)):
        if out[f]:
            continue
        c = G.new_chart()
        out[f], stack, n0 = c, [int(f)], nor[f]
        while stack:
            g = stack.pop()
            for e in le[g]:
                for h in by.get(int(e), ()):
                    if not out[h] and nor[h] @ n0 > lim:
                        out[h] = c
                        stack.append(h)
    return out


def fa_all(order, k):
    return (order[k] // 3).tolist()


def _long(c, inv, co):
    long = np.zeros(len(c))
    for i in range(3):
        lo, hi = np.full(len(c), 1e9), np.full(len(c), -1e9)
        np.minimum.at(lo, inv, co[..., i].min(1)); np.maximum.at(hi, inv, co[..., i].max(1))
        long = np.maximum(long, hi - lo)
    return long


def _narrow(me, reg, co, a3, width):
    """Strips narrower than `width` metres join the chart beside them (over a soft edge): a fold of 1 mm needs no chart and no margin of its own."""
    le = _get(me.loops, "edge_index", len(me.loops), np.int32)
    hard = _get(me.attributes["sharp_edge"].data, "value", len(me.edges), bool) if me.attributes.get("sharp_edge") else np.zeros(len(me.edges), bool)
    el = np.linalg.norm(co[:, [1, 2, 0]] - co, axis=2).ravel()
    order = np.argsort(le, kind="stable")
    same = np.nonzero(le[order][1:] == le[order][:-1])[0]
    stiff = hard[le[order][same]]
    # a thin strip that runs round corners (the rim of a tray) becomes one strip per side first
    c, inv = np.unique(reg, return_inverse=True)
    wide = np.bincount(inv, a3) / np.maximum(_long(c, inv, co), 1e-9)
    ax = np.zeros((len(c), 3))
    for i in range(3):
        lo, hi = np.full(len(c), 1e9), np.full(len(c), -1e9)
        np.minimum.at(lo, inv, co[..., i].min(1)); np.maximum.at(hi, inv, co[..., i].max(1))
        ax[:, i] = hi - lo
    ax.sort(axis=1)
    run = (c > 0) & (wide < width * 3) & (ax[:, 1] > 6 * wide) & (ax[:, 1] > width * 3)
    if run.any():
        e = co[:, [1, 2, 0]] - co
        d = e[np.arange(len(co)), np.argmax(np.linalg.norm(e, axis=2), 1)]
        way = np.argmax(abs(d), 1)
        f = np.nonzero(run[inv])[0]
        old = reg[f] * 3 + way[f]
        u, k = np.unique(old, return_inverse=True)
        reg[f] = G.new_chart(len(u)) + k
        # opposite sides are two charts, not one
        par = {}

        def root(a):
            while par.setdefault(a, a) != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        on = set(f.tolist())
        for a, b in zip(fa_all(order, same), fa_all(order, same + 1)):
            if a in on and b in on and reg[a] == reg[b]:
                par[root(a)] = root(b)
        lab = {}
        for i in f.tolist():
            r = root(i)
            if r not in lab:
                lab[r] = G.new_chart()
        for i in f.tolist():
            reg[i] = lab[root(i)]
    fa, fb, ln = order[same] // 3, order[same + 1] // 3, el[order[same]]
    for _ in range(4):
        c, inv = np.unique(reg, return_inverse=True)
        area = np.bincount(inv, a3)
        ca, cb = inv[fa], inv[fb]
        w_ = area / np.maximum(_long(c, inv, co), 1e-9)
        on = (ca != cb) & (c[ca] > 0) & (c[cb] > 0) & (~stiff | (np.minimum(w_[ca], w_[cb]) < width * 0.6))
        rim = np.bincount(ca[on], ln[on], len(c)) + np.bincount(cb[on], ln[on], len(c))
        long = _long(c, inv, co)
        thin = (c > 0) & (area / np.maximum(long, 1e-9) < width) & (rim > 0)
        pair = {}
        for a, b, l_ in zip(ca[on], cb[on], ln[on]):
            pair[a, b] = pair.get((a, b), 0) + l_
            pair[b, a] = pair.get((b, a), 0) + l_
        best = {}
        for (a, b), l_ in sorted(pair.items()):
            if thin[a] and l_ > 0.25 * long[a] and (a not in best or l_ > best[a][0]) and (not thin[b] or area[b] > area[a]):
                best[a] = (l_, b)
        if not best:
            break
        to = np.arange(len(c))
        for a, (_, b) in best.items():
            if to[b] == b and to[a] == a:                                        # never into a chart that moves itself in this round
                to[a] = b
                best_b = best.get(b)
                if best_b is not None:
                    to[b] = b
        new = c[to[inv]]
        if np.array_equal(new, reg):
            break
        reg[:] = new


def _unfold(uv, co, tv, g, done):
    """Lays the faces round a flat field into its plane, each turned about the edge it shares with one that already lies there."""
    place, wait = {}, {}
    for f in g[done]:
        for k in range(3):
            place[int(tv[f, k])] = uv[f, k].copy()
    for f in g[~done]:
        for k in range(3):
            wait.setdefault(int(tv[f, k]), []).append(int(f))
    from collections import deque
    todo, line = set(int(f) for f in g[~done]), deque(int(f) for f in g[~done])
    stuck = 0
    while line and stuck <= len(line):
        f = line.popleft()
        v = [int(i) for i in tv[f]]
        have = [i in place for i in v]
        if sum(have) == 3:
            pass
        elif sum(have) == 2:
            k = have.index(False)
            a, b, c = co[f][(k + 1) % 3], co[f][(k + 2) % 3], co[f][k]
            A, B_ = place[v[(k + 1) % 3]], place[v[(k + 2) % 3]]
            e = b - a
            L = max(float(np.linalg.norm(e)), 1e-9)
            t = float((c - a) @ e) / L
            h = math.sqrt(max(float((c - a) @ (c - a)) - t * t, 0))
            d = (B_ - A) / max(float(np.linalg.norm(B_ - A)), 1e-9)
            place[v[k]] = A + d * t + np.array([-d[1], d[0]]) * h                     # counter-clockwise like the rest
        else:
            line.append(f)
            stuck += 1
            continue
        stuck = 0
        todo.discard(f)
        uv[f] = [place[i] for i in v]


def _turn(uv, length_dir):
    """Angle that lays the longest edges of a chart along the axes (exact pixels for straight edges)."""
    d, w = length_dir
    a = np.arctan2(d[:, 1], d[:, 0]) * 4
    return -math.atan2((np.sin(a) * w).sum(), (np.cos(a) * w).sum()) / 4


def unwrap(ob, size=2048, margin=0, angle=60.0, longest=None):
    """Lays the charts of a triangulated LOD0 into one square. Unrolled pieces (lathe, sweep, cloth) keep their UVs, the rest is cut at hard edges and
    where it turns by more than `angle`. All charts get the same number of pixels per metre (times Piece.texels), straight edges lie along the axes.
    longest = metres after which a strip is cut (default: what fits). Shared copies lie on the pixels of the first. Returns the pixels per metre."""
    me = ob.data
    t0 = time.time()
    nf, nl = len(me.polygons), len(me.loops)
    assert nl == nf * 3, "unwrap wants triangles (Piece.to_object does that)"
    ch, inst, sk, dn = _face(me, "ch"), _face(me, "inst"), _face(me, "sk"), _face(me, "dn", np.float32)
    si = _get(me.attributes["si"].data, "value", nl, np.int32)
    co = _get(me.vertices, "co", len(me.vertices), d=3)[_get(me.loops, "vertex_index", nl, np.int32)].reshape(-1, 3, 3)
    uv = _get(me.uv_layers[0].data, "uv", nl, d=2).reshape(-1, 3, 2).astype(float)
    first = inst == 0
    todo = first & (ch == 0)
    reg = _regions(me, todo, angle)
    a3 = _tri_areas(co)
    total = float((a3 * dn ** 2)[first].sum())
    guess = size * math.sqrt(0.62 / max(total, 1e-9))                            # px per metre to expect
    _narrow(me, reg, co, a3, 10.0 / guess)
    ch = np.where(todo, reg, ch)
    longest = longest or 0.92 * size / guess
    nor = _get(me.polygons, "normal", nf, d=3)

    def groups(mask):
        idx = np.nonzero(mask)[0]
        idx = idx[np.argsort(ch[idx], kind="stable")]
        cut = np.nonzero(np.diff(ch[idx]))[0] + 1
        return [g for g in np.split(idx, cut) if len(g)]
    # flat charts: projected; one large plane with folded edges: the edges are unfolded; the others: Blender's angle based unwrap
    bent = np.zeros(nf, bool)
    tv = _get(me.loops, "vertex_index", nl, np.int32).reshape(-1, 3)
    for g in groups(todo):
        n = nor[g[np.argmax(a3[g])]].astype(float)
        flat_ = nor[g] @ n > 0.9995
        if a3[g][flat_].sum() < 0.55 * a3[g].sum():
            bent[g] = True
            continue
        up = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([0, 1.0, 0])
        x = np.cross(up, n); x /= np.linalg.norm(x)
        uv[g] = np.stack([co[g] @ x, co[g] @ np.cross(n, x)], 2)
        if not flat_.all():
            _unfold(uv, co, tv, g, flat_)
    if bent.any():
        uv[bent] = _blender_unwrap(ob, ch, bent)[bent]
    # strips longer than the picture are cut where the mesh has an edge
    for g in groups(first & (ch > 0)):
        s = math.sqrt(a3[g].sum() / max(abs(_uv_areas(uv[g])).sum(), 1e-20)) if a3[g].sum() > 0 else 1.0
        uv[g] *= s
        for ax in (0, 1):
            lo, hi = uv[g][:, :, ax].min(1), uv[g][:, :, ax].max(1)
            L = (hi.max() - lo.min()) * dn[g].mean()
            if L > longest:
                k = math.ceil(L / longest)
                b = np.clip(((lo + hi) / 2 - lo.min()) / (hi.max() - lo.min()) * k, 0, k - 1e-6).astype(int)
                if len(np.unique(b)) > 1:
                    ids = np.array([G.new_chart() for _ in range(k)])
                    ch[g] = ids[b]
    _rings(ch, uv, co, a3, first, guess)
    gs = groups(first & (ch > 0))
    edges = _get(me.loops, "edge_index", nl, np.int32).reshape(-1, 3)
    wh = np.zeros((len(gs), 2))
    for i, g in enumerate(gs):
        u = uv[g] * float(np.average(dn[g], weights=a3[g] + 1e-12))
        e, le_ = (u[:, [1, 2, 0]] - u).reshape(-1, 2), edges[g].ravel()
        _, inv = np.unique(le_, return_inverse=True)
        w = np.linalg.norm(e, axis=1) * (np.bincount(inv)[inv] == 1)                # the outline of the chart
        t = _turn(u, (e, w ** 2 + 1e-12))
        c, s = math.cos(t), math.sin(t)
        u = u @ np.array([[c, s], [-s, c]])
        uv[g] = u - u.reshape(-1, 2).min(0)
        wh[i] = np.maximum(uv[g].reshape(-1, 2).max(0), 1e-5)
    margin = margin or max(3, size // 256)
    scale, pos, rot = pack_rects(wh, size, margin)
    for g, d, p, r in zip(gs, wh, pos, rot):
        u = uv[g]
        if r:                                                                    # a quarter turn
            u = np.stack([d[1] - u[..., 1], u[..., 0]], 2)
        uv[g] = (u * scale + p + margin / 2) / size
    me.attributes["ch"].data.foreach_set("value", ch)
    lay = me.uv_layers[0].data
    lay.foreach_set("uv", uv.astype(np.float32).ravel())
    # copies on the pixels of the first
    if (~first).any():
        key = {}
        L = np.nonzero(np.repeat(first & (sk > 0), 3))[0]
        ks = np.repeat(sk, 3)
        flat, lch = uv.reshape(-1, 2), np.repeat(ch, 3)
        for l in L:
            key[int(ks[l]), int(si[l])] = l
        for l in np.nonzero(np.repeat(~first, 3))[0]:
            q = key[int(ks[l]), int(si[l])]
            flat[l], lch[l] = flat[q], lch[q]
        uv = flat.reshape(-1, 3, 2)
        ch = lch[::3]
        lay.foreach_set("uv", uv.astype(np.float32).ravel())
        me.attributes["ch"].data.foreach_set("value", ch)
    au = abs(_uv_areas(uv))
    dens = size * math.sqrt(au[first].sum() / total)
    note("unwrap %s: %d charts, %.0f px per metre at weight 1, %.0f %% of the picture used, %.2f m2, %.1f s" %
         (ob.name, len(gs), dens, 100 * au[first].sum(), a3[first].sum(), time.time() - t0))
    return dens


def _edit(ob, faces, op):
    """Runs an edit-mode operator on the picked faces."""
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(False)
    vl.objects.active = ob
    ob.select_set(True)
    me = ob.data
    me.polygons.foreach_set("select", faces)
    e = np.zeros(len(me.edges), bool); v = np.zeros(len(me.vertices), bool)
    lv, le, on = _get(me.loops, "vertex_index", len(me.loops), np.int32), _get(me.loops, "edge_index", len(me.loops), np.int32), np.repeat(faces, 3)
    e[le[on]], v[lv[on]] = True, True
    me.edges.foreach_set("select", e); me.vertices.foreach_set("select", v)
    ts = bpy.context.scene.tool_settings
    ts.use_uv_select_sync, ts.mesh_select_mode = True, (False, False, True)
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        op()
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")


def _blender_unwrap(ob, ch, faces):
    me = ob.data
    le = _get(me.loops, "edge_index", len(me.loops), np.int32)
    lo, hi = np.full(len(me.edges), 1 << 30), np.full(len(me.edges), -1)
    c3 = np.repeat(ch, 3)
    np.minimum.at(lo, le, c3); np.maximum.at(hi, le, c3)
    me.edges.foreach_set("use_seam", lo != hi)
    old = _get(me.uv_layers[0].data, "uv", len(me.loops), d=2)
    _edit(ob, faces, lambda: bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.001))
    u = _get(me.uv_layers[0].data, "uv", len(me.loops), d=2).copy()
    me.uv_layers[0].data.foreach_set("uv", old.ravel())
    return u.reshape(-1, 3, 2)


def _rings(ch, uv, co, a3, first, guess):
    """A chart that runs round a hole (a door frame) is mitred into its sides: nothing else could use the hole."""
    idx = np.nonzero(first & (ch > 0))[0]
    idx = idx[np.argsort(ch[idx], kind="stable")]
    for g in np.split(idx, np.nonzero(np.diff(ch[idx]))[0] + 1):
        u = uv[g].reshape(-1, 2)
        lo, hi = u.min(0), u.max(0)
        w = hi - lo
        if len(g) < 8 or a3[g].sum() > 0.4 * w[0] * w[1] or w.min() * guess < 40:
            continue
        m = (uv[g].mean(1) - lo) / w
        side = np.argmin(np.stack([m[:, 0] * w[0], (1 - m[:, 0]) * w[0], m[:, 1] * w[1], (1 - m[:, 1]) * w[1]], 1), 1)
        if len(np.unique(side)) > 1:
            ids = np.array([G.new_chart() for _ in range(4)])
            ch[g] = ids[side]


def pack_rects(wh, size, margin):
    """Rectangles (metres) into a square of `size` pixels, turned where that helps, whole pixels between them: largest scale that fits (px per metre), places
    and turns. The free places are kept as the largest free rectangles (MaxRects, best short side)."""
    n = len(wh)
    order = np.lexsort((np.arange(n), -wh.min(1), -wh.max(1)))
    area = float((wh[:, 0] * wh[:, 1]).sum())

    def attempt(s):
        free = np.array([[0, 0, size, size]], np.int64)                          # x, y, w, h
        pos, rot = np.zeros((n, 2), np.int64), np.zeros(n, bool)
        px = np.ceil(wh * s - 1e-6).astype(np.int64) + margin
        for i in order:
            w, h = px[i]
            best = None
            for r, (a, b) in enumerate(((w, h), (h, w))):
                dx, dy = free[:, 2] - a, free[:, 3] - b
                ok = (dx >= 0) & (dy >= 0)
                if ok.any():
                    sc = np.where(ok, np.minimum(dx, dy) * 4096 + np.maximum(dx, dy), 1 << 60)
                    j = int(np.argmin(sc))
                    if best is None or sc[j] < best[0]:
                        best = (sc[j], j, r, a, b)
            if best is None:
                return None
            _, j, r, a, b = best
            x, y = free[j, 0], free[j, 1]
            pos[i], rot[i] = (x, y), bool(r)
            hit = (free[:, 0] < x + a) & (free[:, 0] + free[:, 2] > x) & (free[:, 1] < y + b) & (free[:, 1] + free[:, 3] > y)
            f = free[hit]
            X0, Y0, X1, Y1 = f[:, 0], f[:, 1], f[:, 0] + f[:, 2], f[:, 1] + f[:, 3]
            new = np.concatenate([np.stack([X0, Y0, x - X0, Y1 - Y0], 1), np.stack([np.full(len(f), x + a), Y0, X1 - x - a, Y1 - Y0], 1),
                                  np.stack([X0, Y0, X1 - X0, y - Y0], 1), np.stack([X0, np.full(len(f), y + b), X1 - X0, Y1 - y - b], 1)])
            new = np.unique(new[(new[:, 2] > margin) & (new[:, 3] > margin)], axis=0)
            keep = free[~hit]
            if len(new):                                                         # only those that do not lie in another one
                al = np.concatenate([keep, new])
                ins = (new[:, None, 0] >= al[None, :, 0]) & (new[:, None, 1] >= al[None, :, 1]) & (new[:, None, 0] + new[:, None, 2] <= al[None, :, 0] + al[None, :, 2]) & \
                      (new[:, None, 1] + new[:, None, 3] <= al[None, :, 1] + al[None, :, 3])
                ins[np.arange(len(new)), len(keep) + np.arange(len(new))] = False
                free = np.concatenate([keep, new[~ins.any(1)]])
            else:
                free = keep
            if not len(free):
                free = np.zeros((1, 4), np.int64)
        return pos, rot
    hi = size * math.sqrt(1.0 / max(area, 1e-12))
    lo, got = 0.0, None
    s = hi * 0.86
    for _ in range(11):
        r = attempt(s)
        if r is None:
            hi = s
        else:
            lo, got = s, r
        s = (lo + hi) / 2 if lo else s * 0.82
        if lo and hi / lo < 1.012:
            break
    assert got is not None, "charts do not fit"
    return lo, got[0], got[1]


# ==================================================================================================== bake
CACHE = os.environ.get("ASSETLIB_CACHE", "/tmp/assetlib_cache_%s" % os.path.basename(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))))


CACHE_MB = int(os.environ.get("ASSETLIB_CACHE_MB", "300"))                    # the whole folder, i.e. one family


def _store(low, high, name, *args):
    """File of the last bake: <asset>_<number of everything that goes into it>.bake (own folder per work tree)."""
    h = hashlib.sha1(repr(args).encode())
    me = low.data
    for a in (_get(me.vertices, "co", len(me.vertices), d=3), _get(me.loops, "vertex_index", len(me.loops), np.int32), _get(me.uv_layers[0].data, "uv", len(me.loops), d=2),
              np.round(_get(me.corner_normals, "vector", len(me.loops), d=3), 4) + 0.0, high.co.astype(np.float32), high.lv, high.m, high.tag, high.grp, _face(me, "grp"), _face(me, "inst")):
        h.update(np.ascontiguousarray(a).tobytes())
    h.update(repr((G.MATS, G.TAGS, G.GROUPS)).encode())
    with open(__file__, "rb") as f:
        h.update(f.read())
    return os.path.join(CACHE, "%s_%s.bake" % (re.sub(r"[^A-Za-z0-9-]+", "-", name or os.path.basename(sys.argv[0]) or "asset"), h.hexdigest()[:16]))


def _pack(B):
    """The bake small: only pixels inside the charts, 16 bit (places in steps of the asset's size / 65535), shares of materials 8 bit and pressed together."""
    v, d = B.valid, {}
    for k, a in B.__dict__.items():
        if k == "valid":
            d[k] = ("mask", a.shape, zlib.compress(np.packbits(a).tobytes(), 1))
        elif k == "P":
            q = a[v]
            lo, w = q.min(0), np.maximum(np.ptp(q, axis=0), 1e-6)
            d[k] = ("place", lo, w, np.rint((q - lo) / w * 65535).astype(np.uint16))
        elif k in ("ids", "tags", "groups"):
            d[k] = ("shares", {n: zlib.compress(np.rint(m[v] * 255).astype(np.uint8).tobytes(), 1) for n, m in a.items()})
        elif isinstance(a, np.ndarray):
            d[k] = ("half", 1024.0 if k == "mpp" else 1.0, float(np.median(a[v])) if k == "mpp" else 0.0, np.clip(a[v] * (1024.0 if k == "mpp" else 1.0), -65000, 65000).astype(np.float16))
        else:
            d[k] = ("as it is", a)
    return d


def _unpack(d):
    B, (_, shape, bits) = Bakes(), d["valid"]
    v = np.unpackbits(np.frombuffer(zlib.decompress(bits), np.uint8), count=shape[0] * shape[1]).astype(bool).reshape(shape)

    def full(a, empty=0.0):
        o = np.full(shape + a.shape[1:], empty, np.float32)
        o[v] = a
        return o
    for k, x in d.items():
        if x[0] == "mask":
            B.valid = v
        elif x[0] == "place":
            setattr(B, k, full(x[3].astype(np.float32) / 65535 * x[2] + x[1]))
        elif x[0] == "shares":
            setattr(B, k, {n: full(np.frombuffer(zlib.decompress(m), np.uint8).astype(np.float32) / 255) for n, m in x[1].items()})
        elif x[0] == "half":
            setattr(B, k, full(x[3].astype(np.float32) / x[1], x[2]))
        else:
            setattr(B, k, x[1])
    B.TN[~v] = (0, 0, 1)
    return B


def _keep(store, d):
    """Writes the bake, drops the older ones of the same asset, then the oldest of the family until CACHE_MB holds."""
    os.makedirs(CACHE, exist_ok=True)
    with open(store + ".%d.part" % os.getpid(), "wb") as f:
        pickle.dump(d, f, protocol=5)
    os.replace(store + ".%d.part" % os.getpid(), store)
    mine, now, total = os.path.basename(store)[:-22], time.time(), os.path.getsize(store)
    for f in sorted((os.path.join(CACHE, x) for x in os.listdir(CACHE)), key=os.path.getmtime, reverse=True):
        x = os.path.basename(f)
        if f == store or x.endswith(".part") and now - os.path.getmtime(f) < 900:
            continue
        total += os.path.getsize(f)
        if x[:-22] == mine or not re.search(r"_[0-9a-f]{16}\.bake$", x) or total > CACHE_MB * 1e6:
            total -= os.path.getsize(f)
            os.remove(f)
    note("bake kept: %.0f MB, the family together %.0f MB of %d (%s)" % (os.path.getsize(store) / 1e6, total / 1e6, CACHE_MB, CACHE))


class Bakes:
    """Result of bake_set: pictures (size, size, n). valid; P position (m, asset space); N normal of the high-poly (asset space); TN tangent normal -1..1;
    ao corners within 0.25 m; sky share of the open sky over the spot (0-1, a free wall has 0.5); cav gaps within 1 cm; kap curvature 1/m (+ edge, - groove);
    ids / tags / groups: {name: share of the pixel}; mpp metres per pixel."""


def _bake_material():
    m = bpy.data.materials.get("AQ_BAKE") or bpy.data.materials.new("AQ_BAKE")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m


def _emit(nt, build):
    """Emission material from build(nt) -> colour socket."""
    nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(build(nt), em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])


def _ao(nt, dist, samples=1, inside=False, up=False):
    n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    n.samples, n.inside = samples, inside
    n.inputs["Distance"].default_value = dist
    if up:
        c = nt.nodes.new("ShaderNodeCombineXYZ")
        c.inputs[2].default_value = 1.0
        nt.links.new(c.outputs[0], n.inputs["Normal"])
    return n.outputs["AO"]


def _rgb(nt, *socks):
    c = nt.nodes.new("ShaderNodeCombineColor")
    for i, s in enumerate(socks):
        nt.links.new(s, c.inputs[i])
    return c.outputs[0]


def _attr(name):
    def f(nt):
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = name
        return a.outputs["Color"]
    return f


def _colour(me, name, rgb):
    a = me.attributes.get(name) or me.attributes.new(name, "FLOAT_COLOR", "CORNER")
    n = _get(me.polygons, "loop_total", len(me.polygons), np.int32)
    a.data.foreach_set("color", np.concatenate([np.repeat(rgb, n, 0), np.ones((int(n.sum()), 1))], 1).astype(np.float32).ravel())


def _image(name, size):
    im = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True, is_data=True)
    im.generated_color = (0, 0, 0, 0)
    return im


def _run(low, img, kind, spp, high=None, cage=0.0, depth=0.0):
    s = bpy.context.scene
    s.cycles.samples = spp
    nt = low.data.materials[0].node_tree if high is None else bpy.data.materials["AQ_TARGET"].node_tree
    if high is not None and low.data.materials[0].name != "AQ_TARGET":
        low.data.materials[0] = bpy.data.materials["AQ_TARGET"]
    t = nt.nodes.get("target") or nt.nodes.new("ShaderNodeTexImage")
    t.name, t.image = "target", img
    nt.nodes.active = t
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in high or ():
        o.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type=kind, use_selected_to_active=high is not None, cage_extrusion=cage, max_ray_distance=cage + depth, margin=0, use_clear=True, normal_space="TANGENT")
    n = img.size[0]
    a = np.empty(n * n * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(n, n, 4)


def split_faces(ob, faces, name):
    """Copy of an object with only the picked faces."""
    import bmesh
    me = ob.data.copy()
    nor = _get(me.corner_normals, "vector", len(me.loops), d=3)
    a = me.attributes.new("keep_n", "FLOAT_VECTOR", "CORNER")
    a.data.foreach_set("vector", nor.ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~faces)[0]], context="FACES")
    bm.to_mesh(me)
    bm.free()
    n = _get(me.attributes["keep_n"].data, "vector", len(me.loops), d=3)
    me.attributes.remove(me.attributes["keep_n"])
    me.normals_split_custom_set(n)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def bake_set(low, high, size=2048, cage=0.004, depth=0.03, ground=True, spp=(6, 24), ao=0.25, occluders=(), name=None):
    """Bakes the high-poly on the unwrapped LOD0. low = object from Piece.to_object + unwrap; high = Piece of the build function at level -1.
    cage = how far (m) the high-poly may stand out over the low one; depth = how deep it may lie under it. ground = the floor shades the foot.
    spp = samples (shape passes, light passes). name = asset, for the cache (one bake per asset is kept). Returns Bakes."""
    t0 = time.time()
    store = _store(low, high, name, size, cage, depth, ground, spp, ao, [p.co.sum() for p in occluders])
    if os.path.exists(store):                                                   # same shape, same size: the bake of last time
        with open(store, "rb") as f:
            B = _unpack(pickle.load(f))
        os.utime(store)
        note("bake taken from %s" % store)
        return B
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device, s.cycles.use_denoising, s.cycles.use_adaptive_sampling, s.cycles.seed = "CPU", False, False, 0
    s.render.use_persistent_data = False
    s.cycles.max_bounces = 0
    B = Bakes()
    B.size = size
    me = low.data
    inst, grp = _face(me, "inst"), _face(me, "grp")
    ids = np.unique(grp)
    lo, hi = high.bounds()
    dim = np.maximum(hi - lo, 0.05) * 1.5 + 0.6
    k = math.ceil(len(G.GROUPS) ** (1 / 3))
    off = {int(g): np.array([g % k, g // k % k, g // (k * k)]) * dim for g in range(len(G.GROUPS))}
    bake, target = _bake_material(), bpy.data.materials.get("AQ_TARGET") or bpy.data.materials.new("AQ_TARGET")
    target.use_nodes = True
    # ---- high-poly: one mesh (Blender asks every object for every pixel), its groups pulled apart
    far = np.array([off[g] for g in range(len(G.GROUPS))])
    p = high.copy()
    real = np.zeros(len(p.co), np.int32)
    real[p.lv] = np.repeat(p.grp, p.fn)
    p.co = p.co + far[real]
    o = p.to_object("hi", triangulate=False)
    m = o.data
    vg = np.zeros(len(m.vertices), np.int32)
    vg[_get(m.loops, "vertex_index", len(m.loops), np.int32)] = np.repeat(_face(m, "grp"), _get(m.polygons, "loop_total", len(m.polygons), np.int32))
    m.attributes.new("rp", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (_get(m.vertices, "co", len(m.vertices), d=3) - far[vg] + 50).astype(np.float32).ravel())
    _colour(m, "bk", np.stack([_get(m.polygons, "material_index", len(m.polygons), np.int32) / 255.0, _face(m, "tag") / 255.0, _face(m, "grp") / 255.0], 1))
    m.polygons.foreach_set("material_index", np.zeros(len(m.polygons), np.int32))
    m.materials.clear()
    m.materials.append(bake)
    objs = [o]
    lost = [G.GROUPS[g] for g in ids if g not in high.grp]
    assert not lost, "groups without a high-poly: %s" % lost
    apart = split_faces(low, inst == 0, "lo_apart")
    v = apart.data
    vg = np.zeros(len(v.vertices), np.int32)
    vg[_get(v.loops, "vertex_index", len(v.loops), np.int32)] = np.repeat(_face(v, "grp"), 3)
    here = split_faces(low, inst == 0, "lo_here")
    nor = _get(v.corner_normals, "vector", len(v.loops), d=3)
    v.vertices.foreach_set("co", (_get(v.vertices, "co", len(v.vertices), d=3) + np.array([off[int(g)] for g in vg], np.float32)).ravel())
    v.normals_split_custom_set(nor)
    others = [split_faces(low, inst > 0, "lo_other")] if (inst > 0).any() else []
    others += [p.to_object("occ", triangulate=False) for p in occluders]
    if ground:
        r = 3.0 + float(abs(np.concatenate([lo, hi])).max())
        others.append(G.box((2 * r, 2 * r, 0.02), (0, 0, min(0.0, lo[2] + 0.001) - 0.011)).to_object("floor"))
    for o in [apart, here]:
        o.data.materials.clear()
        o.data.materials.append(target)
        o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
    mine = {o_.name for o_ in [apart, here] + objs + others}
    shown = [o_ for o_ in s.objects if o_.name not in mine and not o_.hide_render]
    for o_ in shown:                                                            # LOD1 in the same place would shade everything black
        o_.hide_render = True
    note("bake: high %d tris in %d groups, low %d tris, set up in %.1f s" % (high.tris(), len(ids), len(me.polygons), time.time() - t0))
    for o in [here] + others:
        o.hide_render = True
    times = []

    def go(what, lowob, kind, n, spp_, build=None, sel=None):
        t = time.time()
        if build:
            _emit((bake if sel is not None else here.data.materials[0]).node_tree, build)
        im = _image(what, n)
        a = _run(lowob, im, kind, spp_, sel, cage, depth)
        bpy.data.images.remove(im)
        times.append("%s %.1f" % (what, time.time() - t))
        return a
    a = go("normal", apart, "NORMAL", size, spp[0], lambda nt: _attr("bk")(nt), objs)
    tn = a[..., :3] * 2 - 1
    def objpos(nt):                                                             # the real place (+ 50 m, so that nothing is cut at 0)
        n_ = nt.nodes.new("ShaderNodeAttribute")
        n_.attribute_name = "rp"
        return n_.outputs["Vector"]

    def wnor(nt):
        c = nt.nodes.new("ShaderNodeNewGeometry"); m = nt.nodes.new("ShaderNodeVectorMath")
        m.operation = "MULTIPLY_ADD"; m.inputs[1].default_value = (0.5, 0.5, 0.5); m.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(c.outputs["Normal"], m.inputs[0])
        return m.outputs[0]
    a = go("position", apart, "EMIT", size, 1, objpos, objs)
    B.P, B.valid = a[..., :3] - 50.0, a[..., 3] > 0.5
    tn[~B.valid] = (0, 0, 1)
    B.TN = tn / np.maximum(np.linalg.norm(tn, axis=2, keepdims=True), 1e-6)
    n = go("shape", apart, "EMIT", size, spp[0], wnor, objs)[..., :3] * 2 - 1
    B.N = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    B.cav = go("gaps", apart, "EMIT", size, max(4, spp[1] // 3), lambda nt: _ao(nt, 0.01, 2), objs)[..., 0]
    a = go("materials", apart, "EMIT", size * 2, 1, _attr("bk"), objs)
    q = np.rint(a[..., :3] * 255).astype(np.int32)
    on = a[..., 3] > 0.5
    four = lambda x: (x[::2, ::2].astype(np.float32) + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4  # noqa: E731
    cover = np.maximum(four(on), 1e-6)
    for name, i, table in (("ids", 0, G.MATS), ("tags", 1, G.TAGS), ("groups", 2, G.GROUPS)):
        d = {}
        for j in np.unique(q[..., i][on]):
            if table[j]:
                d[table[j]] = four(on & (q[..., i] == j)) / cover
        setattr(B, name, d)
    # ---- light passes: the low-poly in its real place
    for o in objs + [apart]:
        o.hide_render = True
    for o in [here] + others:
        o.hide_render = False
    here.data.materials[0] = bake
    for o in others:
        o.data.materials.clear()
        o.data.materials.append(target)
    n = size // 2 if size > 1024 else size
    a = go("light", here, "EMIT", n, spp[1], lambda nt: _rgb(nt, _ao(nt, ao), _ao(nt, 1.5, 1, up=True), _ao(nt, 0.03)))
    v = a[..., 3] > 0.5
    a = fill(np.stack([blur(a[..., i], v, 0.7) for i in range(3)], 2), v)
    if n < size:
        a = ndimage.zoom(a, (2, 2, 1), order=1, mode="nearest", grid_mode=True)
    B.ao, B.sky, B.near = a[..., 0], a[..., 1], a[..., 2]
    # ---- metres per pixel from the chart scale
    uv = _get(me.uv_layers[0].data, "uv", len(me.loops), d=2).reshape(-1, 3, 2)
    co = _get(me.vertices, "co", len(me.vertices), d=3)[_get(me.loops, "vertex_index", len(me.loops), np.int32)].reshape(-1, 3, 3)
    ch = _face(me, "ch")
    c0 = np.unique(ch)
    A3, A2 = np.bincount(np.searchsorted(c0, ch), _tri_areas(co)), np.bincount(np.searchsorted(c0, ch), abs(_uv_areas(uv)))
    mpp = np.sqrt(A3 / np.maximum(A2, 1e-20)) / size
    _colour(here.data, "bk", np.stack([mpp[np.searchsorted(c0, _face(here.data, "ch"))] * 100] * 3, 1))
    a = go("scale", here, "EMIT", size, 1, _attr("bk"))[..., 0] / 100
    B.mpp = np.where(B.valid & (a > 0), a, np.median(mpp))
    B.density = 1 / float(np.average(mpp, weights=A3))
    for o in objs + [apart, here] + others:
        m = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(m)
    for o_ in shown:
        o_.hide_render = False
    B.kap = curvature(B)
    miss = B.valid & (abs(B.P).max(2) > 40)
    if miss.sum():
        note("WARN %.2f %% of the pixels found no high-poly (raise cage or depth)" % (100 * miss.sum() / B.valid.sum()))
        B.valid = B.valid & ~miss
    B.seconds = time.time() - t0
    note("bake %d px: %.0f s (%s)" % (size, B.seconds, ", ".join(times)))
    d = _pack(B)
    _keep(store, d)
    return _unpack(d)                                                           # the same numbers as next time from the file


def blur(a, valid, px):
    """Gauss inside the charts only."""
    if px <= 0:
        return a
    w = ndimage.gaussian_filter(valid.astype(np.float32), px, mode="constant")
    v = valid if a.ndim == 2 else valid[..., None]
    x = ndimage.gaussian_filter(np.where(v, a, 0).astype(np.float32), (px, px) if a.ndim == 2 else (px, px, 0), mode="constant")
    return np.where(v, x / np.maximum(w if a.ndim == 2 else w[..., None], 1e-4), 0)


def curvature(B, px=0.7):
    """Curvature (1/m) of the high-poly from its normals and positions: + on edges, - in grooves. Works through charts of any direction."""
    N, P = blur(B.N, B.valid, px), B.P
    out = np.zeros(B.valid.shape, np.float32)
    for ax in (0, 1):
        s1, s2 = [slice(None)] * 2, [slice(None)] * 2
        s1[ax], s2[ax] = slice(0, -2), slice(2, None)
        mid = [slice(None)] * 2
        mid[ax] = slice(1, -1)
        s1, s2, mid = tuple(s1), tuple(s2), tuple(mid)
        dP, dN = P[s2] - P[s1], N[s2] - N[s1]
        L2 = (dP * dP).sum(2)
        step = 2 * B.mpp[mid]
        ok = B.valid[s1] & B.valid[s2] & B.valid[mid] & (L2 < (step * 4) ** 2) & (L2 > (step * 0.1) ** 2)
        k = np.where(ok, (dP * dN).sum(2) / np.maximum(L2, 1e-12), 0)
        out[mid] += k
    return out


def fill(a, valid):
    """Pixels outside the charts take the nearest one inside (no dark seams in the mip levels)."""
    i = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return a[tuple(i)]


# ==================================================================================================== levels of detail
def uv_from(ob, src):
    """Gives a simpler mesh the UVs of LOD0: each face picks the chart that lies under it, each corner the nearest place in that chart."""
    a, b = src.data, ob.data
    co = _get(a.vertices, "co", len(a.vertices), d=3)
    tri = _get(a.loops, "vertex_index", len(a.loops), np.int32).reshape(-1, 3)
    uv = _get(a.uv_layers[0].data, "uv", len(a.loops), d=2).reshape(-1, 3, 2)
    key = _face(a, "ch").astype(np.int64) * 4096 + _face(a, "inst")
    mat = _get(a.polygons, "material_index", len(a.polygons), np.int32)
    nor = _get(a.polygons, "normal", len(a.polygons), d=3)
    vs = [Vector(v) for v in co]
    whole = {m: (BVHTree.FromPolygons(vs, tri[mat == m].tolist()), np.nonzero(mat == m)[0]) for m in np.unique(mat)}
    trees = {}

    def chart(k):
        if k not in trees:
            f = np.nonzero(key == k)[0]
            trees[k] = (BVHTree.FromPolygons(vs, tri[f].tolist()), f)
        return trees[k]
    bc = _get(b.vertices, "co", len(b.vertices), d=3)
    bt = _get(b.loops, "vertex_index", len(b.loops), np.int32).reshape(-1, 3)
    bn, bm = _get(b.polygons, "normal", len(b.polygons), d=3), _get(b.polygons, "material_index", len(b.polygons), np.int32)
    out, chs = np.zeros((len(bt), 3, 2), np.float32), np.zeros(len(bt), np.int32)
    R = float(np.linalg.norm(co.max(0) - co.min(0))) * 0.08 + 0.01

    def at(tree, faces, p):
        q, _, i, _ = tree.find_nearest(p)
        f = faces[i]
        A, B, C = co[tri[f]]
        e0, e1, e2 = B - A, C - A, np.array(q) - A
        d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1
        den = max(d00 * d11 - d01 * d01, 1e-20)
        v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
        return uv[f][0] * (1 - v - w) + uv[f][1] * v + uv[f][2] * w
    for i, t in enumerate(bt):
        p = bc[t]
        c = p.mean(0)
        tree, faces = whole.get(int(bm[i]), next(iter(whole.values())))
        best = None
        for q, _, j, d in tree.find_nearest_range(Vector(c), R) or [tree.find_nearest(Vector(c))]:
            s = d + R * 0.6 * (1 - float(nor[faces[j]] @ bn[i]))
            if best is None or s < best[0]:
                best = (s, faces[j])
        tr = chart(int(key[best[1]]))
        chs[i] = key[best[1]] // 4096
        mid = at(*tr, Vector(c))
        for j in range(3):
            u = at(*tr, Vector(p[j] + (c - p[j]) * 0.03))                        # a little inside: corners on a seam know their side
            out[i, j] = mid + (u - mid) / 0.97
    b.uv_layers[0].data.foreach_set("uv", np.clip(out, 0, 1).ravel())
    b.attributes["ch"].data.foreach_set("value", chs)
    return ob


def decimate(src, ratio, name, smooth=40.0, planar=2.0):
    """A simpler LOD from LOD0 by collapsing edges (rounded, organic shapes; for boxes write the simpler build with q.lod). UVs come from LOD0."""
    o = bpy.data.objects.new(name, src.data.copy())
    o.data.name = name
    bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("p", "DECIMATE")
    m.decimate_type, m.angle_limit, m.delimit = "DISSOLVE", math.radians(planar), {"MATERIAL"}
    m = o.modifiers.new("t", "TRIANGULATE")
    m = o.modifiers.new("c", "DECIMATE")
    m.decimate_type, m.ratio, m.use_collapse_triangulate = "COLLAPSE", ratio, True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear()
    old, o.data = o.data, me
    bpy.data.meshes.remove(old)
    me.name = name
    G.set_normals(o, smooth)
    return uv_from(o, src)


# ==================================================================================================== checks
def overlap(ob, n=1024):
    """Share of the used pixels that two different places share (copies marked as shared are left out)."""
    me = ob.data
    first = _face(me, "inst") == 0
    uv = _get(me.uv_layers[0].data, "uv", len(me.loops), d=2).reshape(-1, 3, 2)[first] * n
    cnt = np.zeros((n, n), np.uint8)
    for t in uv:
        x0, y0 = np.maximum(np.floor(t.min(0)), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(t.max(0)), n).astype(int)
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        a = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0])
        s = 1 if a > 0 else -1
        ins = np.ones(X.shape, bool)
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]
            ins &= s * ((q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])) > 1e-6
        cnt[y0:y1, x0:x1] += ins
    return float((cnt > 1).sum() / max(1, (cnt > 0).sum())), float((cnt > 0).mean())


def check(obs, size, glass=("glass",)):
    """Prints one line per LOD: triangles, materials, wrong sides, loose corners, thin faces, pixels per metre, overlap. Returns the faults."""
    bad = []
    note("%-26s %7s %4s %7s %6s %6s %18s %8s" % ("object", "tris", "mats", "corners", "loose", "thin", "px/m low/mid/high", "overlap"))
    for ob in obs:
        me = ob.data
        nf = len(me.polygons)
        co, lv = _get(me.vertices, "co", len(me.vertices), d=3), _get(me.loops, "vertex_index", len(me.loops), np.int32).reshape(-1, 3)
        names = [m.name if m else "" for m in me.materials]
        mi = _get(me.polygons, "material_index", nf, np.int32)
        a3 = _tri_areas(co[lv])
        uv = _get(me.uv_layers[0].data, "uv", len(me.loops), d=2).reshape(-1, 3, 2)
        d = np.sqrt(abs(_uv_areas(uv)) / np.maximum(a3, 1e-12)) * size
        big = np.repeat(np.sort(d), 1) if a3.sum() == 0 else d[np.argsort(d)]
        cum = np.cumsum(a3[np.argsort(d)]) / a3.sum()
        pc = [big[min(np.searchsorted(cum, q), nf - 1)] for q in (0.02, 0.5, 0.98)]
        loose = len(me.vertices) - len(np.unique(lv))
        thin = int((a3 < 1e-10).sum())
        w = winding.find(co, lv.tolist(), [names[i] for i in mi], two_sided=lambda m: any(g in m.lower() for g in glass))
        nor, un = _get(me.corner_normals, "vector", len(me.loops), d=3), np.unique
        corners = len(un(np.concatenate([lv.reshape(-1, 1).astype(np.float32), np.round(nor, 2), np.round(uv.reshape(-1, 2), 5)], 1), axis=0))
        ov = overlap(ob)[0] if ob is obs[0] else 0.0
        note("%-26s %7d %4d %7d %6d %6d %6.0f %5.0f %5.0f %7.2f%%  %s" % (ob.name, nf, len(un(mi)), corners, loose, thin, *pc, 100 * ov, winding.text(w)[:160] if w else ""))
        if w:
            bad.append("%s: faces look the wrong way: %s" % (ob.name, winding.text(w)))
        if loose:
            bad.append("%s: %d loose corners" % (ob.name, loose))
        if ov > 0.002:
            bad.append("%s: %.2f %% of the used pixels are used twice" % (ob.name, 100 * ov))
    for b in bad:
        note("FAIL", b)
    return bad
