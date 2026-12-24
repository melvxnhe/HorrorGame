"""cafe_lightmap.py - the lightmap UVs (second UV layer) of the café chunks (graphics loop r1, IN-4; DECISIONS FR-210).

Unity's unwrap gave every small facet its own chart with a wide gap round it, so the page rectangle of an object was nearly empty and
was scaled down: of the 10 texels per metre the café asked for, 0.1 to 1 arrived on walls, counters and tables, and no pool of light
could show there. Here the generator lays the charts out itself:
  sheet    coplanar faces that touch: one chart, drawn to scale
  wrap     the side of a lathe / tube / rounded edge (a face made with lm=(key, points)): one strip
  crumb    a chart smaller than about a texel: one texel of its own, so nothing is empty
Density per chart from density(); the packer works in whole texels with GAP texels between charts. The page side in texels goes into
cafe.json ("lightmap"), GameAssembler.CafeChunks turns it into m_ScaleInLightmap. Plain Python, no bpy.
"""
import math

GAP = 3                     # texels between two charts, so 4 from the edge of one to the edge of the next. A picture reads one texel over the edge, the baker spreads each
                            # chart by one, and the block compression mixes 4 x 4: with 2 a sugar pot in the darkest booth took the street lamp of the pots on the window
                            # counter beside it on the page (C6B-5, FR-644), and the side of the staff-room door that of the vestibule's frame (C6B-1)
COARSE = 1.5                # the quick bake (-iwBakeQuick) has 1 texel per metre where the full one has 1.5: pictures of it have to be right too
assert (GAP + 1) / COARSE >= 2.5, "charts too near each other (FR-613, FR-644)"
CRUMB = 0.9                 # a side shorter than this many texels is drawn as one texel


def _basis(n):
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 2:
        u = (1.0, 0.0, 0.0)
    elif ax == 1:
        u = (1.0, 0.0, 0.0)
    else:
        u = (0.0, 1.0, 0.0)
    d = sum(u[i] * n[i] for i in range(3))
    u = [u[i] - d * n[i] for i in range(3)]
    l = math.sqrt(sum(c * c for c in u))
    u = [c / l for c in u]
    v = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
    return u, v


def charts(mb, newell, density, name):
    """[(faces, {face: [(s, t) in metres]}, texels per metre)]"""
    out, planes, wraps = [], {}, {}
    for i, f in enumerate(mb.F):
        pts = [mb.V[k] for k in f]
        if mb.L[i] is not None:
            wraps.setdefault(mb.L[i][0], []).append((i, mb.L[i][1], pts))
            continue
        n = newell(pts)
        off = sum(n[k] * pts[0][k] for k in range(3))
        planes.setdefault((round(n[0], 2) + 0.0, round(n[1], 2) + 0.0, round(n[2], 2) + 0.0, round(off * 250)), []).append((i, n, pts))
    for lst in wraps.values():
        c = lst[0][2]
        d = max(density(name, mb.mats[mb.MI[i]], None, p[0]) for i, _, p in lst[:1])
        out.append(([i for i, _, _ in lst], {i: uv for i, uv, _ in lst}, d))
    for lst in planes.values():
        u, v = _basis(lst[0][1])
        items = []
        for i, n, pts in lst:
            uv = [(sum(p[k] * u[k] for k in range(3)), sum(p[k] * v[k] for k in range(3))) for p in pts]
            s = [a for a, _ in uv]; t = [b for _, b in uv]
            items.append([i, uv, min(s), max(s), min(t), max(t), density(name, mb.mats[mb.MI[i]], n, pts[0])])
        # union of touching rectangles of one density
        up = list(range(len(items)))

        def find(a):
            while up[a] != a:
                up[a] = up[up[a]]; a = up[a]
            return a
        order = sorted(range(len(items)), key=lambda a: items[a][2])
        e = 0.002
        for x, a in enumerate(order):
            A = items[a]
            for b in order[x + 1:]:
                B = items[b]
                if B[2] > A[3] + e:
                    break
                if B[4] <= A[5] + e and A[4] <= B[5] + e and A[6] == B[6]:
                    up[find(b)] = find(a)
        groups = {}
        for a in range(len(items)):
            groups.setdefault(find(a), []).append(items[a])
        for g in groups.values():
            w = max(q[3] for q in g) - min(q[2] for q in g); h = max(q[5] for q in g) - min(q[4] for q in g)
            fill = sum((q[3] - q[2]) * (q[5] - q[4]) for q in g) / max(1e-9, w * h)
            parts = [g] if fill > 0.35 or len(g) == 1 else [[q] for q in g]
            for part in parts:
                out.append(([q[0] for q in part], {q[0]: q[1] for q in part}, part[0][6]))
    return out


PATCH_TEXEL, PATCH_MOST = 1.35, 5      # facets smaller than this on both sides (texels); so many of them may lie side by side


def patchwork(mb, newell, density, name):
    """A bent surface whose facets are charts of one texel each: neighbours differ hard, it looks like a patchwork quilt (the cup stacks of FR-588, the sack of rice of
    C5D-4, FR-631). Such a surface needs one strip (lm=). [(facets, material, corner)] of every group of facets with a common edge, one material and much the same normal."""
    ch, of, small = charts(mb, newell, density, name), {}, []
    for k, (faces, uv, d) in enumerate(ch):
        s = [p[0] for f in faces for p in uv[f]]; t = [p[1] for f in faces for p in uv[f]]
        small.append(max(max(s) - min(s), max(t) - min(t)) * d < PATCH_TEXEL)
        of.update((f, k) for f in faces)
    edges, up = {}, list(range(len(ch)))

    def find(a):
        while up[a] != a:
            up[a] = up[up[a]]; a = up[a]
        return a
    for i, f in enumerate(mb.F):
        if small[of[i]]:
            q = [tuple(round(c, 4) for c in mb.V[j]) for j in f]; n = newell([mb.V[j] for j in f])
            for a, b in zip(q, q[1:] + q[:1]):
                for j, m in edges.setdefault((min(a, b), max(a, b)), []):
                    if of[i] != of[j] and mb.MI[i] == mb.MI[j] and sum(x * y for x, y in zip(n, m)) > 0.85:
                        up[find(of[i])] = find(of[j])
                edges[(min(a, b), max(a, b))].append((i, n))
    groups = {}
    for k in range(len(ch)):
        groups.setdefault(find(k), []).append(k)
    return [(len(g), mb.mats[mb.MI[ch[g[0]][0][0]]], tuple(round(c, 2) for c in mb.V[mb.F[ch[g[0]][0][0]][0]])) for g in groups.values() if len(g) > PATCH_MOST]


def pack(sizes):
    """Shelves of falling height in a square; [(x, y)], side."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    area = sum((w + GAP) * (h + GAP) for w, h in sizes)
    side = max(int(math.sqrt(area)) + 1, max(w for w, _ in sizes) + GAP, 4)
    while True:
        # skyline: heights per column, lowest place first
        sky = [0] * side
        at = [None] * len(sizes); ok = True
        shelves = []                                       # (y, height, x)
        y = 0
        for i in order:
            w, h = sizes[i][0] + GAP, sizes[i][1] + GAP
            best = None
            for s in shelves:
                if s[2] + w <= side and h <= s[1] and (best is None or s[1] - h < best[1] - h):
                    best = s
            if best is None:
                if y + h > side or w > side:
                    ok = False; break
                best = [y, h, 0]; shelves.append(best); y += h
            at[i] = (best[2], best[0]); best[2] += w
        if ok:
            return at, side
        side = int(side * 1.02) + 1


def layout(mb, newell, density, name):
    """(uv per face corner [[(u, v)...] per face], side in texels, statistics)"""
    ch = charts(mb, newell, density, name)
    sizes, boxes = [], []
    turned = []
    for faces, uv, d in ch:
        s = [p[0] for f in faces for p in uv[f]]; t = [p[1] for f in faces for p in uv[f]]
        s0, t0, w, h = min(s), min(t), max(s) - min(s), max(t) - min(t)
        W = max(1, int(math.ceil(w * d))); H = max(1, int(math.ceil(h * d)))
        tn = H > W
        turned.append(tn); boxes.append((s0, t0, w, h, W, H)); sizes.append(((H, W) if tn else (W, H)))
    # a texel more: the chart runs from the middle of its first texel to the middle of its last
    at, side = pack([(w + 1, h + 1) for w, h in sizes])
    out = [None] * len(mb.F)
    for (faces, uv, d), (s0, t0, w, h, W, H), tn, (x, y) in zip(ch, boxes, turned, at):
        for f in faces:
            r = []
            for (s, t) in uv[f]:
                a = (s - s0) / w * W if w > 1e-9 else 0.0; b = (t - t0) / h * H if h > 1e-9 else 0.0
                if tn:
                    a, b = b, a
                r.append(((x + 0.5 + GAP * 0.5 + a) / side, (y + 0.5 + GAP * 0.5 + b) / side))
            out[f] = r
    return out, side, {"charts": len(ch), "side": side}
