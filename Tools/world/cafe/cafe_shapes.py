"""cafe_shapes.py - round and soft shapes for the café (graphics loop r1): lathe, tube, ring, rounded boxes, upholstery and the small things of
a coffee bar. All with smooth normals, metric UVs and lightmap strips (cafe_lib.MB, cafe_lightmap.py). Own shapes, no downloads."""
import math

import cafe_common as C
import cafe_lib
from cafe_lib import MB, RIMS, add, box, cross, cyl, dot, lm_key, mul, norm, sub

PI2 = 2 * math.pi


def lathe(mb, c, prof, mat, n=16, axis="z", a0=0.0, a1=PI2, inside=False, uvr=None, creases=(), mats=None, one_strip=False):
    """Turns the profile [(radius, height), ...] about an axis through c. inside=True: the faces look at the axis (inner side of a glass or cup).
    creases: indices of profile points with a hard edge. mats: material per profile segment. one_strip: the whole side is one lightmap strip,
    undersides too (for a side of many low rings)."""
    def P(a, r, h):
        x, y = math.cos(a) * r, math.sin(a) * r
        return add(c, {"z": (x, y, h), "x": (h, x, y), "y": (x, h, y)}[axis])
    def D(a, nr, nh):
        x, y = math.cos(a) * nr, math.sin(a) * nr
        v = norm({"z": (x, y, nh), "x": (nh, x, y), "y": (x, nh, y)}[axis])
        return mul(v, -1) if inside else v
    m = len(prof)
    seg = []
    for i in range(m - 1):
        dr, dh = prof[i + 1][0] - prof[i][0], prof[i + 1][1] - prof[i][1]
        l = math.hypot(dr, dh) or 1e-9
        seg.append((dh / l, -dr / l, l))                       # outward normal (radial, height), length
    def pn(i, s):
        """normal at profile point i for the segment s next to it"""
        if i in creases or i == 0 or i == m - 1:
            if i == 0 and prof[0][0] < 1e-6 and 0 not in creases:
                return (0.0, 1.0 if seg[0][1] > 0 else -1.0)
            if i == m - 1 and prof[-1][0] < 1e-6 and i not in creases:
                return (0.0, 1.0 if seg[-1][1] > 0 else -1.0)
            return seg[s][:2]
        a, b = seg[i - 1], seg[i]
        return (a[0] + b[0], a[1] + b[1])
    key, low = lm_key(), None
    R = uvr or max(p[0] for p in prof)
    t = [0.0]
    for q in seg:
        t.append(t[-1] + q[2])
    for s in range(m - 1):
        (r0, h0), (r1, h1) = prof[s], prof[s + 1]
        n0, n1 = pn(s, s), pn(s + 1, s)
        if not one_strip and low is not None and low != (seg[s][1] < -0.3):
            key = lm_key()                                       # an underside gets no light: in one strip with the top it would black out a saucer
        low = seg[s][1] < -0.3
        for i in range(n):
            b0, b1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            pts = [P(b0, r0, h0), P(b1, r0, h0), P(b1, r1, h1), P(b0, r1, h1)]
            nrm = [D(b0, *n0), D(b1, *n0), D(b1, *n1), D(b0, *n1)]
            uv = [(b0 * R, t[s]), (b1 * R, t[s]), (b1 * R, t[s + 1]), (b0 * R, t[s + 1])]
            keep = [k for k in range(4) if math.dist(pts[k], pts[k - 1]) > 1e-7]
            if len(keep) < 3:
                continue
            am = (b0 + b1) / 2
            out = D(am, *seg[s][:2])
            mb.poly_n([pts[k] for k in keep], out, mats[s] if mats else mat, uv=[uv[k] for k in keep], nrm=[nrm[k] for k in keep], lm=(key, [uv[k] for k in keep]))


def wall_clock(mb, c, axis, r, mat, tint=None, n=24):
    """A round wall clock (C5D-6, FR-633): a case with a raised rim, the face cut round out of its square picture, the pin of the hands. c = its middle on
    the wall, axis = the way it looks ('+x', '+y', '-y' in the plan). The hands are not here: they turn."""
    from cafe_geo import cellr
    s, a = (1 if axis[0] == "+" else -1), axis[1]
    if cafe_lib.RECORD is not None:                             # the wall-hung overlap test of cafe_clearance
        cafe_lib.RECORD.append(("quad", id(mb), (c, axis, 2 * r, 2 * r), mat))
    mb.tint = tint
    lathe(mb, c, [(q, s * h) for q, h in ((r, 0.0), (r, 0.028), (r - 0.005, 0.034), (r - 0.011, 0.034), (r - 0.014, C.CLOCK_FACE))], mat, n=n, axis=a, inside=s < 0, creases=(3,))
    mb.tint = None
    u0, v0, u1, v1 = cellr("paper", "clock"); f = r - C.CLOCK_RIM
    right = {"+x": -1, "+y": 1, "-y": -1}[axis]                # the plan is mirrored in the world (cafe_lib): what lies to the right of somebody who looks at the clock
    pts, uv = [], []
    for i in range(n):
        p, q = math.cos(PI2 * i / n), math.sin(PI2 * i / n); d = s * C.CLOCK_FACE
        pts.append(add(c, (d, p * f, q * f) if a == "x" else (p * f, d, q * f)))
        uv.append(((u0 + u1) / 2 + right * p * 0.472 * (u1 - u0), (v0 + v1) / 2 + q * 0.472 * (v1 - v0)))
    mb.poly_n(pts, (s, 0, 0) if a == "x" else (0, s, 0), "IW_Cafe_Paper", uv=uv)
    lathe(mb, add(c, (s * C.CLOCK_FACE, 0, 0) if a == "x" else (0, s * C.CLOCK_FACE, 0)), [(0.007, 0.0), (0.007, s * 0.0105), (0.0, s * 0.012)], "IW_Cafe_PlasticBlack", n=8, axis=a, inside=s < 0, creases=(1,))


def disc(mb, c, r, mat, n=16, up=1, uv01=False):
    pts = [(c[0] + r * math.cos(PI2 * i / n), c[1] + r * math.sin(PI2 * i / n), c[2]) for i in range(n)]
    uv = [(0.5 + 0.5 * math.cos(PI2 * i / n), 0.5 + 0.5 * math.sin(PI2 * i / n)) for i in range(n)] if uv01 else None
    mb.poly_n(pts, (0, 0, up), mat, uv=uv)


def tube(mb, path, r, mat, n=8, closed=False, caps=True, rs=None):
    """A pipe of radius r along the points of `path` (rs: radius per point); smooth round and along the bends."""
    m = len(path)
    if m < 2:
        return
    def tang(i):
        a = path[(i - 1) % m] if closed or i > 0 else path[i]
        b = path[(i + 1) % m] if closed or i < m - 1 else path[i]
        return norm(sub(b, a))
    T = [tang(i) for i in range(m)]
    u = norm(cross(T[0], (0, 0, 1) if abs(T[0][2]) < 0.9 else (1, 0, 0)))
    U = []
    for i in range(m):
        u = norm(sub(u, mul(T[i], dot(u, T[i]))))
        U.append(u)
    key = lm_key()
    L = [0.0]
    for i in range(1, m + (1 if closed else 0)):
        L.append(L[-1] + math.dist(path[i % m], path[i - 1]))
    def ring(i, k):
        a = PI2 * k / n
        d = add(mul(U[i % m], math.cos(a)), mul(cross(T[i % m], U[i % m]), math.sin(a)))
        return d
    w = PI2 * r / n
    for i in range(m if closed else m - 1):
        j = i + 1
        ri, rj = (rs[i], rs[j % m]) if rs else (r, r)
        for k in range(n):
            d = [ring(i, k), ring(i, k + 1), ring(j, k + 1), ring(j, k)]
            pts = [add(path[i], mul(d[0], ri)), add(path[i], mul(d[1], ri)), add(path[j % m], mul(d[2], rj)), add(path[j % m], mul(d[3], rj))]
            uv = [(k * w, L[i]), ((k + 1) * w, L[i]), ((k + 1) * w, L[j]), (k * w, L[j])]
            mb.poly_n(pts, norm(add(d[0], d[2])), mat, uv=uv, nrm=d, lm=(key, uv))
    if caps and not closed:
        for i, s in ((0, -1), (m - 1, 1)):
            rr = rs[i] if rs else r
            mb.poly_n([add(path[i], mul(ring(i, k), rr)) for k in range(n)], mul(T[i], s), mat)


def arc(c, r, a0, a1, n, plane="xz"):
    """Points of an arc about c in a plane; angles in degrees."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        x, y = r * math.cos(a), r * math.sin(a)
        out.append(add(c, {"xz": (x, 0, y), "yz": (0, x, y), "xy": (x, y, 0)}[plane]))
    return out


def rbox(mb, x0, x1, y0, y1, z0, z1, mat, b=0.006, skip="", mats=None, uvscale=1.0):
    """Box with its edges broken by a chamfer of width b (the light catches on them). skip as in cafe_lib.box; chamfers next to a skipped face stay
    out. The chamfer takes the normals of the two faces, so it shades as a soft edge."""
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
    b = min(b, (x1 - x0) * 0.45, (y1 - y0) * 0.45, (z1 - z0) * 0.45)
    lo, hi = (x0, y0, z0), (x1, y1, z1)
    N = {"x": (-1, 0, 0), "X": (1, 0, 0), "y": (0, -1, 0), "Y": (0, 1, 0), "z": (0, 0, -1), "Z": (0, 0, 1)}
    on = {k: k not in skip for k in N}
    ax = {"x": 0, "y": 1, "z": 2}
    def lim(axis, neighbours):
        """extent of a face along `axis`: inset by b where the neighbour face exists"""
        a, A = "xyz"[axis], "XYZ"[axis]
        return (lo[axis] + (b if on[a] else 0.0), hi[axis] - (b if on[A] else 0.0))
    for k, n in N.items():
        if not on[k]:
            continue
        i = ax[k.lower()]; j, l = [q for q in range(3) if q != i]
        cst = lo[i] if k.islower() else hi[i]
        (j0, j1), (l0, l1) = lim(j, None), lim(l, None)
        pts = []
        for (p, q) in ((j0, l0), (j1, l0), (j1, l1), (j0, l1)):
            v = [0, 0, 0]; v[i] = cst; v[j] = p; v[l] = q; pts.append(tuple(v))
        mb.poly_n(pts, n, (mats or {}).get(k, mat), uvscale=uvscale)
    for i in range(3):                                          # edges along axis i
        j, l = [q for q in range(3) if q != i]
        for sj in (0, 1):
            for sl in (0, 1):
                kj, kl = ("xyz", "XYZ")[sj][j], ("xyz", "XYZ")[sl][l]
                if not (on[kj] and on[kl]):
                    continue
                e0, e1 = lim(i, None)
                pj, pl = (lo, hi)[sj][j], (lo, hi)[sl][l]
                ij, il = pj + (b if sj == 0 else -b), pl + (b if sl == 0 else -b)
                pts, nn = [], []
                for (e, which) in ((e0, 0), (e1, 0), (e1, 1), (e0, 1)):
                    v = [0, 0, 0]; v[i] = e
                    if which == 0:
                        v[j] = pj; v[l] = il; nn.append(N[kj])
                    else:
                        v[j] = ij; v[l] = pl; nn.append(N[kl])
                    pts.append(tuple(v))
                mb.poly_n(pts, add(N[kj], N[kl]), (mats or {}).get(kj, mat), nrm=nn, uvscale=uvscale)
    for sx in (0, 1):                                           # corners
        for sy in (0, 1):
            for sz in (0, 1):
                ks = ("xX"[sx], "yY"[sy], "zZ"[sz])
                if not all(on[k] for k in ks):
                    continue
                q = [(lo, hi)[s][i] for i, s in enumerate((sx, sy, sz))]
                d = [b if s == 0 else -b for s in (sx, sy, sz)]
                pts = [(q[0], q[1] + d[1], q[2] + d[2]), (q[0] + d[0], q[1], q[2] + d[2]), (q[0] + d[0], q[1] + d[1], q[2])]
                mb.poly_n(pts, add(add(N[ks[0]], N[ks[1]]), N[ks[2]]), (mats or {}).get(ks[2], mat), nrm=[N[k] for k in ks])


def sweep(mb, prof, u0, u1, frame, mat, ends=True, creases=(), uvscale=1.0, tint=None, nu=1, flip=False):
    """Extrudes an open profile [(d, z), ...] along a straight line: frame(u, d, z) -> point. Smooth across the profile, for cushions, rolls and rails.
    tint: function of the arc position 0..1 -> colour."""
    m = len(prof)
    seg = []
    for i in range(m - 1):
        a, b = prof[i], prof[i + 1]
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
        seg.append((-(b[1] - a[1]) / l, (b[0] - a[0]) / l, l))
    o = frame(0, 0, 0); ed = sub(frame(0, 1, 0), o); ez = sub(frame(0, 0, 1), o); eu = sub(frame(1, 0, 0), o)
    area = sum(prof[i][0] * prof[(i + 1) % m][1] - prof[(i + 1) % m][0] * prof[i][1] for i in range(m))
    sgn = (1.0 if area <= 0 else -1.0) * (-1.0 if flip else 1.0)       # outward for a profile drawn round its body; flip: the other side of a sheet
    def nrm(i, s):
        a = seg[s][:2] if (i in creases or i in (0, m - 1)) else (seg[i - 1][0] + seg[i][0], seg[i - 1][1] + seg[i][1])
        return norm(add(mul(ed, sgn * a[0]), mul(ez, sgn * a[1])))
    key = lm_key(); t = [0.0]
    for q in seg:
        t.append(t[-1] + q[2])
    for k in range(nu):
        a, b = u0 + (u1 - u0) * k / nu, u0 + (u1 - u0) * (k + 1) / nu
        for s in range(m - 1):
            p0, p1 = prof[s], prof[s + 1]
            pts = [frame(a, *p0), frame(b, *p0), frame(b, *p1), frame(a, *p1)]
            n0, n1 = nrm(s, s), nrm(s + 1, s)
            uv = [(a / uvscale, t[s] / uvscale), (b / uvscale, t[s] / uvscale), (b / uvscale, t[s + 1] / uvscale), (a / uvscale, t[s + 1] / uvscale)]
            col = [tint(t[s] / t[-1])] * 2 + [tint(t[s + 1] / t[-1])] * 2 if tint else None
            mb.poly_n(pts, norm(add(n0, n1)), mat, uv=uv, nrm=[n0, n0, n1, n1], col=col, lm=(key, [(a, t[s]), (b, t[s]), (b, t[s + 1]), (a, t[s + 1])]))
    if ends:
        for u, d in ((u0, -1), (u1, 1)):
            mb.poly_n([frame(u, *p) for p in prof], mul(eu, d), mat, uv=[(p[0] / uvscale, p[1] / uvscale) for p in prof], col=[tint(0.5)] * m if tint else None)


# ------------------------------------------------------------------------------------------------ upholstery
def channel_back(mb, u0, u1, z0, z1, frame, mat, n=5, depth=0.03, thick=0.12, nz=2, seg=6, shade=0.55, buttons=None, crown=0.0):
    """Upright half-round channels (縦溝) on a bench back: frame(u, d, z), d = towards the seat. The grooves are darker, the top edge is worn lighter."""
    w = (u1 - u0) / n
    key = lm_key()
    def d_of(a):
        return thick - depth + depth * math.sin(a) ** 0.8 if a not in (0.0, math.pi) else thick - depth
    o = frame(0, 0, 0); eu = sub(frame(1, 0, 0), o); ed = sub(frame(0, 1, 0), o)
    zs = [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
    for c in range(n):
        uc = u0 + (c + 0.5) * w
        prof = []
        for i in range(seg + 1):
            a = math.pi * i / seg
            nn = norm(add(mul(eu, -math.cos(a)), mul(ed, 0.35 + math.sin(a))))
            prof.append((uc - math.cos(a) * w / 2, d_of(a), nn, shade + (1.0 - shade) * math.sin(a) ** 0.6))
        for i in range(seg):
            for k in range(nz):
                A, B = prof[i], prof[i + 1]
                t = [(zs[k] - z0) / (z1 - z0), (zs[k + 1] - z0) / (z1 - z0)]
                worn = [0.86 + 0.28 * q for q in t]
                pts = [frame(A[0], A[1], zs[k]), frame(B[0], B[1], zs[k]), frame(B[0], B[1], zs[k + 1]), frame(A[0], A[1], zs[k + 1])]
                col = [(A[3] * worn[0],) * 3, (B[3] * worn[0],) * 3, (B[3] * worn[1],) * 3, (A[3] * worn[1],) * 3]
                uv = [(A[0], zs[k]), (B[0], zs[k]), (B[0], zs[k + 1]), (A[0], zs[k + 1])]
                mb.poly_n(pts, norm(add(A[2], B[2])), mat, uv=uv, nrm=[A[2], B[2], B[2], A[2]], col=col, lm=(key, uv))
        if buttons is not None:
            p = frame(uc, thick - 0.004, buttons)
            button(mb, p, ed, 0.014, mat)


def button(mb, p, d, r, mat):
    """A covered button: a flat cone of 6 sides looking along d."""
    u = norm(cross(d, (0, 0, 1))); v = cross(d, u)
    top = add(p, mul(d, r * 0.7))
    ring = [add(p, add(mul(u, r * math.cos(PI2 * i / 6)), mul(v, r * math.sin(PI2 * i / 6)))) for i in range(6)]
    for i in range(6):
        a, b = ring[i], ring[(i + 1) % 6]
        na, nb = norm(add(mul(sub(a, p), 1 / r), mul(d, 0.8))), norm(add(mul(sub(b, p), 1 / r), mul(d, 0.8)))
        mb.poly_n([a, b, top], add(na, nb), mat, nrm=[na, nb, d], col=[(0.7, 0.7, 0.7)] * 2 + [(1.1, 1.1, 1.1)])


def roll_profile(d0, d1, z0, z1, r=None, n=8):
    """Half-round top of a back, from the wall side over the top to the front: list of (d, z)."""
    c = (d0 + d1) / 2; R = (d1 - d0) / 2; h = z1 - z0
    return [(d0, z0)] + [(c - R * math.cos(math.pi * i / n), z0 + h - min(h, R) + min(h, R) * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(d1, z0)]


def seat_profile(d0, d1, z0, z1, r=0.035, n=4, crown=0.012):
    """Seat cushion from its back edge over the top round the front edge: list of (d, z)."""
    top = [(d0, z1 - crown), ((d0 + d1) / 2, z1), (d1 - r, z1 - crown * 0.3)]
    for i in range(1, n + 1):
        a = math.pi / 2 * (1 - i / n)
        top.append((d1 - r + r * math.cos(a), z1 - crown * 0.3 - r + r * math.sin(a)))
    top.append((d1, z0))
    return top


# ------------------------------------------------------------------------------------------------ cups, glasses, food
def cup(mb, x, y, z, mat, r=0.04, h=0.065, n=20, saucer=True, fill="IW_Cafe_Coffee", handle=0.0, inner=True, level=0.8, lite=False):
    """Coffee cup: footed bowl, bright rim, dark inside (coffee or empty), handle; saucer with a raised rim. About 230 triangles (n 12: 140, lite 55).
    20 sides where the player sits or works (critic r3 11: ten could be counted), 12 and less elsewhere.
    inner=None: a cup on a shelf above eye level, nothing on top."""
    if saucer:
        R = r * 1.85
        lathe(mb, (x, y, z), [(R * 0.55, 0.0), (R, 0.012), (R * 0.97, 0.014), (R * 0.5, 0.006), (0.0, 0.006)] if not lite else ([(R * 0.6, 0.0), (R, 0.012), (0.0, 0.007)] if inner is not None else [(R * 0.6, 0.0), (R, 0.012)]), mat, n=n)
        z += 0.007
    lathe(mb, (x, y, z), [(r * 0.55, 0.0), (r * 0.72, h * 0.25), (r * 0.95, h * 0.65), (r, h)] if not lite else [(r * 0.55, 0.0), (r * 0.9, h * 0.45), (r, h)], mat, n=n)
    if inner:
        lathe(mb, (x, y, z), [(r, h), (r * 0.9, h - 0.002), (r * 0.78, h * level)], mat, n=n, inside=False, creases=(1,))
        disc(mb, (x, y, z + h * level), r * 0.8, fill or mat, n=n)
    elif inner is not None:
        disc(mb, (x, y, z + h * 0.97), r * 0.97, fill or mat, n=n)
    if handle is not None:
        c, s = math.cos(handle), math.sin(handle)
        pts = [(r * 0.93, h * 0.80), (r * 1.28, h * 0.86), (r * 1.50, h * 0.74), (r * 1.52, h * 0.54), (r * 1.30, h * 0.36), (r * 0.80, h * 0.26)] if not lite else [(r * 0.93, h * 0.82), (r * 1.5, h * 0.6), (r * 0.8, h * 0.28)]
        tube(mb, [(x + c * a, y + s * a, z + b) for a, b in pts], 0.004, mat, n=3 if lite else 5, caps=False)


def bulb(mb, c, r, mat, shade, n=24, m=12, zcut=(-1.0, 1.0), tint=(1.0, 0.90, 0.72), inside=False):
    """A glass ball that glows: corner colours by height, k = shade(-1 .. 1), so it is brightest where the light stands behind it and brown at the
    ends (IW/Interior multiplies the emission by them). tint: how the dark parts turn amber. inside: only its far half shows, from within - drawn a
    little larger round a ball it is the dark rim of the glass from every side, which vertex colours alone cannot give (critic r3 11, FR-495)."""
    key = lm_key()
    if inside:
        RIMS.add(key)
    t0, t1 = math.asin(max(-1.0, zcut[0])), math.asin(min(1.0, zcut[1]))

    def at(i, j):
        t, a = t0 + (t1 - t0) * j / m, PI2 * i / n
        d = (math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t))
        k = shade(d[2])
        return add(c, mul(d, r)), d, tuple(k * (g + (1.0 - g) * k) for g in tint), (a * r, t * r)
    for j in range(m):
        for i in range(n):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            q = [p for h, p in enumerate(q) if math.dist(p[0], q[h - 1][0]) > 1e-7]
            if len(q) < 3:
                continue
            s = -1 if inside else 1
            o = [sum(p[1][k] for p in q) * s for k in range(3)]
            mb.poly_n([p[0] for p in q], o, mat, nrm=[mul(p[1], s) for p in q], col=[p[2] for p in q], lm=(key, [p[3] for p in q]))


def window_glint(mb, c, r, d, w, h, mat, col=(1.0, 1.0, 1.0)):
    """The window in a glass ball: two small panes on its surface, looking along d."""
    d = norm(d); u = norm(cross((0, 0, 1), d)); v = cross(d, u)
    for s in (-1, 1):
        q = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = add(mul(d, r), add(mul(u, s * w * 0.29 + a * w * 0.21), mul(v, b * h / 2)))
            q.append(add(c, mul(norm(p), r)))
        mb.poly_n(q, d, mat, col=[col] * 4)


def tumbler(mb, x, y, z, r=0.032, h=0.1, mat="IW_Cafe_GlassSmall", water=None, n=16, level=0.7, taper=0.86, lite=False):
    """Drinking glass: walls with a bright rim ring; water or a drink inside as an opaque core."""
    lathe(mb, (x, y, z), [(r * taper, 0.0), (r, h)], mat, n=n)
    lathe(mb, (x, y, z), [(r, h), (r * 0.9, h)], "IW_Cafe_GlassRim", n=n)
    if not lite:
        lathe(mb, (x, y, z), [(r * taper, 0.001), (r * taper, 0.008)], "IW_Cafe_GlassRim", n=n)
    if water:
        rr = r * (taper + (1 - taper) * level) * 0.93
        lathe(mb, (x, y, z), [(r * taper * 0.92, 0.008), (rr, h * level)], water, n=n)
        disc(mb, (x, y, z + h * level), rr, water, n=n)


def paper_cup(mb, x, y, z, r=0.038, h=0.11, lid=False, sleeve=False, n=18, mat="IW_Cafe_CupPaper"):
    lathe(mb, (x, y, z), [(r * 0.7, 0.0), (r, h), (r * 1.05, h + 0.002), (r * 1.05, h + 0.006), (r * 0.94, h + 0.006)], mat, n=n, creases=(1, 3))
    if sleeve:
        lathe(mb, (x, y, z), [(r * 0.79, h * 0.28), (r * 0.99, h * 0.8)], "IW_Cafe_Cardboard", n=n)
    if lid:
        lathe(mb, (x, y, z), [(r * 1.08, h), (r * 1.08, h + 0.012), (r * 0.86, h + 0.018), (r * 0.84, h + 0.006), (0.0, h + 0.006)], "IW_Cafe_PlasticWhite", n=n, creases=(1, 2))
    else:
        disc(mb, (x, y, z + h * 0.86), r * 0.93, "IW_Cafe_SteelBlack", n=n)


def cup_stack(mb, x, y, z, count, r=0.04, step=0.016, mat="IW_Cafe_CupPaper", n=10):
    """Upside-down stack of paper cups: the rims show as rings, and each ring leans in like the cup it belongs to. One lightmap strip for the whole
    side: with a strip of its own a ring was half a texel high, and the stack stood as a dark block under the bright topmost cup (FR-588)."""
    prof = []; f = 1.0 - 0.3 * step / 0.11                    # paper_cup: r at the rim, 0.7 r at the foot, 11 cm
    for k in range(count):
        zz = k * step
        prof += [(r, zz), (r * f, zz + step - 0.0005) if k < count - 1 else (r, zz + 0.004)] if k else [(r, zz), (r * f, zz + step - 0.0005)]
    prof += [(r * 0.95, (count - 1) * step + 0.005), (r * 0.72, count * step + 0.075), (0.0, count * step + 0.075)]
    lathe(mb, (x, y, z), prof, mat, n=n, creases=tuple(range(len(prof) - 1)), one_strip=True)


def ring_stain(mb, x, y, z, r, mat, n=14):
    """Coffee ring a cup left on a table (cutout quad of the paper atlas is not needed: a thin flat ring)."""
    lathe(mb, (x, y, z), [(r, 0.0006), (r * 0.9, 0.0006)], mat, n=n)
