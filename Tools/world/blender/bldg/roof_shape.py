"""roof_shape.py - the plans of pitched roofs: gable, hip, half hip, hip-and-gable, mono-pitch over any rectangle, cut where they meet another roof or a higher wall, and
lean-to roofs against a wall. It finds the planes, their edges and lines (ridge, hip, valley); roof_cover.py and roof_edge.py make the parts. Used by roofs.py, which holds
the functions other modules call. Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from . import roof_cover as rc
from .core import CTX, add, dot, mul, own_rng, sub
from .roof_cover import Slope, area2, clip2


def tan_of(p):
    """Pitch as rise per run: given in 寸 (4.5 = 4.5 of 10) from 0.9 on, below that as a slope (0.45)."""
    return p / 10.0 if p >= 0.9 else float(p)


# ------------------------------------------------------------------------------------------------ how the roofs of one building look
ERA_AGE = {"s40": 0.95, "s50": 0.75, "h1": 0.5, "h10": 0.25, "r1": 0.05}
#            open eaves, bare rafter ends; fascia; soffit; pipes; square gutters
EAVES = {"s40": (0.85, 0.45, ("IW_Bldg_RafterWood", "IW_Bldg_RafterWood", "IW_Bldg_FasciaBrown"), ("IW_Bldg_SoffitCream",), ("IW_Bldg_PipeBrown", "IW_Bldg_PipeGrey", "IW_Bldg_PipeIvory"), 0.0),
         "s50": (0.40, 0.15, ("IW_Bldg_FasciaBrown", "IW_Bldg_FasciaBrown", "IW_Bldg_Fascia"), ("IW_Bldg_SoffitCream", "IW_Bldg_SoffitWhite"), ("IW_Bldg_PipeBrown", "IW_Bldg_PipeIvory", "IW_Bldg_PipeGrey"), 0.0),
         "h1": (0.05, 0.0, ("IW_Bldg_Fascia", "IW_Bldg_Fascia", "IW_Bldg_FasciaBrown"), ("IW_Bldg_SoffitWhite", "IW_Bldg_SoffitCream"), ("IW_Bldg_PipeIvory", "IW_Bldg_PipeBrown", "IW_Bldg_PipeWhite"), 0.15),
         "h10": (0.0, 0.0, ("IW_Bldg_Fascia", "IW_Bldg_FasciaBrown", "IW_Bldg_Fascia"), ("IW_Bldg_SoffitWhite",), ("IW_Bldg_PipeWhite", "IW_Bldg_PipeBrown", "IW_Bldg_PipeBlack"), 0.7),
         "r1": (0.0, 0.0, ("IW_Bldg_FasciaBlack", "IW_Bldg_Fascia", "IW_Bldg_FasciaBlack"), ("IW_Bldg_SoffitWhite",), ("IW_Bldg_PipeBlack", "IW_Bldg_PipeWhite", "IW_Bldg_PipeBlack"), 1.0)}
CAPS = {"s40": ("IW_Bldg_RoofCapBrown",), "s50": ("IW_Bldg_RoofCapBrown", "IW_Bldg_RoofCapSteel"), "h1": ("IW_Bldg_RoofCapSteel", "IW_Bldg_RoofCapBrown"),
        "h10": ("IW_Bldg_RoofCapSteel",), "r1": ("IW_Bldg_FasciaBlack", "IW_Bldg_RoofCapSteel")}
SHEETS = {"s40": "bar", "s50": "bar", "h1": "seam", "h10": "seam", "r1": "seam"}


class Look:
    """Materials and habits of a roof: style, mat (cover), sheet (kind of metal), age 0 to 1, eave ("open" rafters, "box", "slope" = boards along the roof), bare (rafter
    ends without a board), fascia, barge, soffit, band (which strip of the soffit picture), timber, pipe, bracket, gutter ("round", "square"), cap, layers (of the ridge),
    fascia_h, barge_h, rafter (distance)."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


def roof_look(mat, era=None, **over):
    """The look of a roof of the current building. All roofs of a house share eaves, gutters and pipes; the cover comes with `mat` (one of the public IW_Roof_ names).
    Keywords change single values."""
    era = era or CTX.era
    key = ("roof_look", era)
    if key not in CTX.notes:
        r = own_rng("roof look")
        op, bare, fas, sof, pip, sq = EAVES[era]
        f = r.choice(fas); p = r.choice(pip); q = r.random()
        CTX.notes[key] = dict(eave="open" if q < op else ("slope" if era == "r1" and r.random() < 0.5 else "box"), bare=r.random() < bare, fascia=f, barge=f, soffit=r.choice(sof), pipe=p,
                              gutter="square" if r.random() < sq else "round", cap=r.choice(CAPS[era]), age=min(1.0, max(0.0, ERA_AGE[era] + r.uniform(-0.15, 0.05))),
                              band="narrow" if era == "r1" and r.random() < 0.4 else ("holes" if era in ("h1", "h10", "r1") or r.random() < 0.4 else "boards"),
                              rafter=0.455 if r.random() < 0.7 else 0.303, fascia_h=round(r.uniform(0.165, 0.20) if era != "r1" else r.uniform(0.14, 0.17), 3),
                              barge_h=round(r.uniform(0.18, 0.21) if era in ("s40", "s50") else (r.uniform(0.21, 0.24) if era == "h1" else r.uniform(0.16, 0.20)), 3),
                              layers={"s40": 4, "s50": 3, "h1": 3, "h10": 1, "r1": 1}[era])
    d = dict(CTX.notes[key])
    style = rc.ROOF_STYLE.get(mat, "metal")
    d.update(style=style, mat=rc.NEAR.get(mat, mat), sheet=SHEETS[era], timber="IW_Bldg_RafterWood", era=era)
    d["bracket"] = d["pipe"] if d["pipe"] in ("IW_Bldg_PipeBlack", "IW_Bldg_PipeWhite") or era in ("h10", "r1") else "IW_Bldg_SteelGrey"
    d.update({k: v for k, v in over.items() if v is not None})
    if d["eave"] == "open" and d["barge"] == "IW_Bldg_Fascia":
        d["barge"] = d["fascia"]
    return Look(**d)


# ------------------------------------------------------------------------------------------------ faces
class Face:
    """One plane of a roof: S its Slope, polys its convex pieces (u, w), eaves [[ua, ub, ma, mb, kind a, kind b]], verges [(u, side, w0, w1, gap)], over = depth of the
    eave, side runs along walls in `lines` of the roof."""

    def __init__(self, S, polys, over):
        self.S, self.polys, self.over, self.eaves, self.verges, self.steps, self.lean = S, polys, over, [], [], None, {}


class Plan:
    """A roof before it is built: faces, lines [(kind, a, b, tan, end a, end b)] in 3D (kind: ridge, hip, rake, valley, wall), walls [(points, material)] = gable walls,
    box = (x0, x1, y0, y1) its walls in the plan."""

    def __init__(self, box):
        self.faces, self.lines, self.gables, self.box = [], [], [], box


def plan_of(x0, x1, y0, y1, z_eave, tan, axis="x", kind="gable", ends=None, eave=0.6, verge=0.35, high=1, setback=0.91, high_eave=None):
    """The planes of a roof over the walls [x0, x1] x [y0, y1]: see roofs.gable_roof_on for the meaning of the arguments (tan = rise per run)."""
    pair = lambda q: tuple(q) if isinstance(q, (tuple, list)) else (q, q)       # noqa: E731
    tan, eaves, vgs = pair(tan), pair(eave), pair(verge)
    eave, verge = max(eaves), max(vgs)
    if any(e in ("hip", "irimoya") for e in (ends or (kind, kind))):            # a hip roof has one depth all round
        eaves, vgs = (eave, eave), (verge, verge)
    if ends is None and kind == "hip" and (y1 - y0 > x1 - x0) == (axis == "x"):
        axis = "y" if axis == "x" else "x"                                      # the ridge of a hip roof lies along the longer side
    swap = axis == "y"
    if swap:                                                                    # turn so that the ridge runs along X
        X0, X1, Y0, Y1 = y0, y1, -x1, -x0
        tan, eaves = tan[::-1], eaves[::-1]                                     # (the side with the lower x is the far one there)

        def R(X, Y, z):
            return (-Y, X, z)

        def D(a, b):
            return (-b, a)
    else:
        X0, X1, Y0, Y1 = x0, x1, y0, y1

        def R(X, Y, z):
            return (X, Y, z)

        def D(a, b):
            return (a, b)
    t1, t2 = tan
    p = Plan((x0, x1, y0, y1))
    o = eave
    if kind == "shed":
        if (high < 0) != swap:                                                  # the high side is Y0 (with the ridge along y that is the larger x): turn round
            X0, X1, Y0, Y1 = -X1, -X0, -Y1, -Y0
            R0, D0 = R, D
            R = lambda X, Y, z: R0(-X, -Y, z)                                  # noqa: E731
            D = lambda a, b: D0(-a, -b)                                        # noqa: E731
            eaves, vgs = eaves[::-1], vgs[::-1]
        o = eaves[0]; vl, vr = vgs
        he = eaves[1] if high_eave is None else high_eave
        S = Slope(R(X0 - vl, Y0 - o, z_eave - t1 * o), D(1, 0), t1)
        L, W = X1 - X0 + vl + vr, Y1 - Y0 + o + he
        f = Face(S, [[(0, 0), (L, 0), (L, W), (0, W)]], o)
        e0, e1 = ends or ("gable", "gable")
        f.eaves.append([0.0, L, 0, 0, "verge", "verge"])
        f.verges += [(0.0, -1, 0.0, W, vl), (L, 1, 0.0, W, vr)]
        f.high = (0.0, L, W, he)
        p.faces.append(f)
        zh = z_eave + t1 * (Y1 - Y0)
        p.gables += [[R(X0, Y1, z_eave), R(X0, Y0, z_eave), R(X0, Y1, zh)], [R(X1, Y0, z_eave), R(X1, Y1, z_eave), R(X1, Y1, zh)],
                     [R(X1, Y1, z_eave), R(X0, Y1, z_eave), R(X0, Y1, zh), R(X1, Y1, zh)]]
        p.z_ridge, p.ze = zh, S.o[2]
        return p
    ends = list(ends or {"gable": ("gable", "gable"), "hip": ("hip", "hip"), "half_hip": ("half_hip", "half_hip"), "irimoya": ("irimoya", "irimoya")}[kind])
    r1 = (Y1 - Y0) * t2 / (t1 + t2); Yr = Y0 + r1; zr = z_eave + t1 * r1        # the ridge lies where both slopes reach one height
    te = max(t1, t2)
    d = min(setback, r1 * 0.7)                                                  # hip-and-gable: how far the small gable stands back from the wall
    zh = {"half_hip": z_eave + 0.52 * (zr - z_eave), "irimoya": z_eave + te * d}
    vg = verge
    reach = [{"gable": q, "hip": o, "half_hip": q, "irimoya": o, "wall": 0.0, "open": 0.0} for q in vgs]
    XL, XR = X0 - reach[0][ends[0]], X1 + reach[1][ends[1]]
    # each main slope in its own (u, w): the front one looks to -Y
    ridge_at = {}
    for side, (t, r_, yo, e, xs, o) in enumerate(((t1, r1, Y0 - eaves[0], 1, XL, eaves[0]), (t2, Y1 - Yr, Y1 + eaves[1], -1, XR, eaves[1]))):
        vv = vgs if side == 0 else vgs[::-1]
        S = Slope(R(xs, yo, z_eave - t * o), D(e, 0), t)
        L, W = XR - XL, r_ + o
        f = Face(S, [], o)
        ee = ends if side == 0 else ends[::-1]                                  # left and right end as this slope sees them
        low = [(0.0, 0.0), (L, 0.0), (L, W), (0.0, W)]
        upper = None
        k = [0.0, 0.0]
        for j, en in enumerate(ee):
            vg = vv[j]
            sg = 1 if j == 0 else -1; c = 0.0 if j == 0 else L                  # distance from this end: sg * (u - c)
            if en in ("hip", "irimoya"):
                low = clip2(low, sg * te, -t, -sg * c * te + (t - te) * o if te != t else -sg * c * te)
                k[j] = 1
            if en == "half_hip":                                                # height over the wall plane: zh + te * (distance - verge)
                low = clip2(low, sg * te, -t, zh[en] - z_eave + t * o - te * vg - sg * c * te)
        cut_w = None
        if "irimoya" in ee:
            cut_w = d + o
            upper = [(0.0, cut_w), (L, cut_w), (L, W), (0.0, W)]
            for j, en in enumerate(ee):
                sg = 1 if j == 0 else -1; c = 0.0 if j == 0 else L
                back = d + o - vg if en == "irimoya" else 0.0
                if en == "hip":
                    upper = clip2(upper, sg * te, -t, -sg * c * te)
                elif back > 0:
                    upper = clip2(upper, sg, 0, -(sg * c + back))
            low = clip2(low, 0, -1, cut_w)
        f.polys = [q for q in (low, upper) if q]
        f.eaves.append([0.0, L, k[0], k[1]] + [{"gable": "verge", "half_hip": "verge", "hip": "hip", "irimoya": "hip", "wall": "wall", "open": "open"}[en] for en in ee])
        for j, en in enumerate(ee):
            vg = vv[j]
            u, sd = (0.0, -1) if j == 0 else (L, 1)
            if en == "gable":
                f.verges.append((u, sd, 0.0, W, vg))
            elif en == "half_hip":
                f.verges.append((u, sd, 0.0, (zh[en] - z_eave) / t + o - te * vg / t, vg)); f.lean[sd] = te * vg / t
            elif en == "irimoya":
                f.verges.append((u - sd * (d + o - vg), sd, d + o, W, vg))
                p.lines.append(("rake", S.P(u - sd * (d + o), d + o), S.P(u - sd * (d + o), W), t, S, None))      # 降り棟: from the top of the hip to the ridge
            elif en == "wall":
                p.lines.append(("wall", S.P(u, 0.02), S.P(u, W), t, D(-sd * e, 0), S))
        p.faces.append(f)
    # ends
    o = eave
    for j, en in enumerate(ends):
        vg = vgs[j]
        X, sg = (X0, -1) if j == 0 else (X1, 1)
        if en in ("hip", "irimoya", "half_hip"):
            base, dist = (z_eave, o) if en != "half_hip" else (zh[en], vg)
            S = Slope(R(X + sg * dist, Y1 + o if j == 0 else Y0 - o, base - te * dist), D(0, sg), te)
            L = Y1 - Y0 + 2 * o
            f = Face(S, [], dist)
            q = [(0.0, 0.0), (L, 0.0), (L, (Y1 - Y0) + dist), (0.0, (Y1 - Y0) + dist)]
            ta, tb = (t2, t1) if j == 0 else (t1, t2)                           # the slopes on its left and on its right
            dz = (base - te * dist) - (z_eave)                                  # height of the eave line over the eave of the main slopes' wall line
            q = clip2(q, ta, -te, -ta * o - dz); q = clip2(q, -tb, -te, tb * (L - o) - dz)
            if en == "irimoya":
                q = clip2(q, 0, -1, o + d)
            f.polys = [q] if q else []
            c = rc.cross_u(q, 0.0) if q else None
            if c:
                f.eaves.append([c[0], c[1], te / ta if en != "half_hip" else te / ta, te / tb, "hip" if en != "half_hip" else "crown", "hip" if en != "half_hip" else "crown"])
            p.faces.append(f)
            wm = max(z[1] for z in q)
            top = [q_ for q_ in q if abs(q_[1] - wm) < 1e-6]
            ul, ur = min(z[0] for z in top), max(z[0] for z in top)
            p.lines.append(("hip", S.P(c[0], 0.0), S.P(ul, wm), te, "corner" if en != "half_hip" else "crown", "top"))
            p.lines.append(("hip", S.P(c[1], 0.0), S.P(ur, wm), te, "corner" if en != "half_hip" else "crown", "top"))
            if en == "irimoya":
                p.lines.append(("wall", S.P(ul, wm), S.P(ur, wm), te, D(sg, 0), S))
                Xg = X - sg * d; zg = z_eave + te * d
                ya, yb = Y0 + te * d / t1, Y1 - te * d / t2
                tri = [R(Xg, ya, zg), R(Xg, yb, zg), R(Xg, Yr, zr)]
                p.gables.append(tri if j else tri[::-1])
                p.small = True
            if en == "half_hip":
                zg = zh[en]; ya, yb = Y0 + (zg - z_eave) / t1, Y1 - (zg - z_eave) / t2
                q4 = [R(X, Y0, z_eave), R(X, Y1, z_eave), R(X, yb, zg), R(X, ya, zg)]
                p.gables.append(q4 if j else q4[::-1])
            ridge_at[j] = X - sg * ((zr - (zh[en] if en == "half_hip" else z_eave)) / te) if en != "irimoya" else X - sg * (d - vg)
        else:
            if en == "gable":
                tri = [R(X, Y0, z_eave), R(X, Y1, z_eave), R(X, Yr, zr)]
                p.gables.append(tri if j else tri[::-1])
            ridge_at[j] = X + sg * reach[j][en]
    if ridge_at[1] - ridge_at[0] > 0.05:
        kinds = [{"gable": "gable", "irimoya": "gable", "hip": "hip", "half_hip": "hip", "wall": "wall", "open": "open"}[en] for en in ends]
        p.lines.append(("ridge", R(ridge_at[0], Yr, zr), R(ridge_at[1], Yr, zr), (t1 + t2) / 2, kinds[0], kinds[1]))
    p.z_ridge, p.ze = zr, z_eave - max(t1, t2) * o
    return p


# ------------------------------------------------------------------------------------------------ where roofs meet
def _halfplanes(poly, S):
    """The sides of a face's polygon as (a, b, c) over the plan of the building: inside = a x + b y + c >= 0."""
    pts = [S.P(u, w)[:2] for u, w in poly]
    if area2(pts) < 0:
        pts = pts[::-1]
    out = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        dx, dy = q[0] - p[0], q[1] - p[1]; l = math.hypot(dx, dy)
        if l > 1e-6:
            out.append((-dy / l, dx / l, (dy * p[0] - dx * p[1]) / l))
    return out


def _rect_planes(b):
    return [(1, 0, -b[0]), (-1, 0, b[1]), (0, 1, -b[2]), (0, -1, b[3])]


def _height(S):
    """Height of a plane as (a, b, c): z = a x + b y + c."""
    a, b = S.g[0] * S.tan, S.g[1] * S.tan
    return a, b, S.o[2] - a * S.o[0] - b * S.o[1]


def _over(A, B, off=0.0):
    a, b = _height(A), _height(B)
    return (b[0] - a[0], b[1] - a[1], b[2] - a[2] - off)                        # B over A by more than off


def _to_uw(S, h):
    a, b, c = h
    return (a * S.e[0] + b * S.e[1], a * S.g[0] + b * S.g[1], a * S.o[0] + b * S.o[1] + c)


def _take(polys, region):
    """polys without the convex region (half-planes in u, w)."""
    out = []
    for q in polys:
        inside = q
        for h in region:
            inside = clip2(inside, *h)
            if not inside:
                break
        if not inside or area2(inside) < 1e-5:
            out.append(q); continue
        rest = q
        for a, b, c in region:
            o = clip2(rest, -a, -b, -c)
            if o and area2(o) > 1e-5:
                out.append(o)
            rest = clip2(rest, a, b, c)
            if not rest:
                break
    return out


def _span(p, q, region):
    """[t0, t1] of the segment p to q (u, w) inside a convex region, or None."""
    t0, t1 = 0.0, 1.0
    for a, b, c in region:
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp < 0 and fq < 0:
            return None
        if fp < 0 or fq < 0:
            t = fp / (fp - fq)
            t0, t1 = (max(t0, t), t1) if fp < 0 else (t0, min(t1, t))
    return (t0, t1) if t1 - t0 > 1e-6 else None


def _regions(S, other, back=0.0):
    """Where the plane S lies hidden under the roof `other` (a Plan): inside its walls, or within the thickness of its eaves. back: so much height earlier (the tiles keep
    clear of a valley)."""
    out = []
    for f in other.faces:
        for q in f.polys0:
            sides = _halfplanes(q, f.S)
            up = _over(S, f.S, 1e-4 - back)
            out.append([_to_uw(S, h) for h in _rect_planes(other.box) + sides + [up]])
            lim = _over(S, f.S, 0.30); out.append([_to_uw(S, h) for h in sides + [up, (-lim[0], -lim[1], -lim[2])]])
    return out


def _cut_runs(f, regions, others):
    """Takes the hidden stretches out of the eaves and verges of a face. A new end is a "valley" where the other roof has the same height there, else a "wall"."""
    S = f.S

    def new_end(u):
        x, y, z = S.P(u, 0.0)
        for o in others:
            for g in o.faces:
                if abs(g.S.z(x, y) - z) < 0.12 and any(_inside(_halfplanes(q, g.S), x, y, 0.15) for q in g.polys0):
                    return "valley", -1
        return "wall", 0
    runs = []
    for ua, ub, ma, mb_, ka, kb in f.eaves:
        L = ub - ua
        cuts = sorted(s for s in (_span((ua, 0.004), (ub, 0.004), g) for g in regions) if s)
        at, kind, m = 0.0, ka, ma
        for t0, t1 in cuts:
            if t0 > at + 0.05 / max(L, 0.1):
                k, n = new_end(ua + t0 * L)
                runs.append([ua + at * L, ua + t0 * L, m, n, kind, k])
            if t1 > at:
                at = t1; kind, m = new_end(ua + t1 * L)
        if 1.0 - at > 0.05 / max(L, 0.1):
            runs.append([ua + at * L, ub, m, mb_, kind, kb])
    f.eaves = runs
    vs = []
    for u, side, w0, w1, gap in f.verges:
        parts = [(w0, w1)]
        for g in regions:
            nxt = []
            for a, b in parts:
                s = _span((u - side * 0.01, a), (u - side * 0.01, b), g)
                if not s:
                    nxt.append((a, b)); continue
                if s[0] * (b - a) > 0.06:
                    nxt.append((a, a + s[0] * (b - a)))
                if (1 - s[1]) * (b - a) > 0.06:
                    nxt.append((a + s[1] * (b - a), b))
            parts = nxt
        vs += [(u, side, a, b, gap) for a, b in parts]
    f.verges = vs


def _inside(planes, x, y, tol=0.0):
    return all(a * x + b * y + c >= -tol for a, b, c in planes)


def meet(p, others=(), walls=(), valleys=True):
    """Cuts the plan p where it runs under the roofs `others` (Plans) or into higher walls (x0, x1, y0, y1, z_top), and adds the valley and flashing lines."""
    others = [o for o in others if o is not p]
    for q in list(others) + [p]:
        for f in q.faces:
            if not hasattr(f, "polys0"):
                f.polys0 = list(f.polys)
    boxes = [(w[:4], w[4], None) for w in walls] + [(o.box, None, o) for o in others]
    for f in p.faces:
        S = f.S
        if valleys:
            for o in others:
                for g in o.faces:                                               # valley: where both planes have one height, inside both
                    h = _to_uw(S, _over(S, g.S))
                    if math.hypot(h[0], h[1]) < 1e-6:
                        continue
                    for q in f.polys0:
                        us = _on_line(q, h)
                        for q2 in g.polys0 if us else ():
                            s = _span(us[0], us[1], [_to_uw(S, k) for k in _halfplanes(q2, g.S)])
                            if s:
                                a, b = [(us[0][0] + (us[1][0] - us[0][0]) * t, us[0][1] + (us[1][1] - us[0][1]) * t) for t in s]
                                if math.dist(a, b) > 0.08 and dot(S.n, g.S.n) < 0.9999:
                                    lo, hi = (a, b) if a[1] < b[1] else (b, a)
                                    p.lines.append(("valley", S.P(*lo), S.P(*hi), S.tan, S, g.S))
        runs = []
        for o in others:
            for g in _regions(S, o, 0.045):
                f.polys = _take(f.polys, g)
            runs += _regions(S, o)
        a, b, c = _height(S)
        for w in walls:
            g = [_to_uw(S, h) for h in _rect_planes(w[:4]) + [(-a, -b, w[4] - c)]]
            f.polys = _take(f.polys, g); runs.append(g)
        _cut_runs(f, runs, others)
        for (x0, x1, y0, y1), zt, o in boxes:                                   # flashing along the walls that the plane dies against
            for (ax, ay), (bx, by), n in (((x0, y0), (x1, y0), (0, -1)), ((x1, y0), (x1, y1), (1, 0)), ((x1, y1), (x0, y1), (0, 1)), ((x0, y1), (x0, y0), (-1, 0))):
                pa, pb = S.uw(ax + n[0] * 0.002, ay + n[1] * 0.002), S.uw(bx + n[0] * 0.002, by + n[1] * 0.002)
                for q in f.polys:
                    s = _span(pa, pb, _sides(q))
                    if not s or (s[1] - s[0]) * math.dist(pa, pb) < 0.05:
                        continue
                    u, w = [(pa[k] + (pb[k] - pa[k]) * (s[0] + s[1]) / 2) for k in (0, 1)]
                    x, y, z = S.P(u, w)
                    top = zt if o is None else max([g.S.z(x, y) for g in o.faces if any(_inside(_halfplanes(k, g.S), x, y, 0.01) for k in g.polys0)] or [-1e9])
                    if top - z > 0.25:
                        qa, qb = [(pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t) for t in s]
                        p.lines.append(("wall", S.P(*qa), S.P(*qb), S.tan, n, S))
    lines = []
    for ln in p.lines:                                                          # ridges and hips end where they disappear
        if ln[0] not in ("ridge", "hip"):
            lines.append(ln); continue
        a, b = ln[1], ln[2]
        t0, t1, ea, eb = 0.0, 1.0, ln[4], ln[5]
        for o in others:
            t0, t1, ea, eb = _hide(a, b, t0, t1, ea, eb, o)
        for w in walls:
            s = _span(a[:2], b[:2], _rect_planes(w[:4]))
            if s and max(a[2], b[2]) < w[4]:
                if s[0] <= t0 + 1e-6 and s[1] >= t1 - 1e-6:
                    t1 = t0
                elif s[0] <= t0 + 1e-6:
                    t0, ea = s[1], "wall"
                elif s[1] >= t1 - 1e-6:
                    t1, eb = s[0], "wall"
        if t1 - t0 > 1e-3:
            lines.append((ln[0], add(a, mul(sub(b, a), t0)), add(a, mul(sub(b, a), t1)), ln[3], ea, eb))
    p.lines = lines
    return p


def _hide(a, b, t0, t1, ea, eb, o):
    """Shortens a ridge a to b where it dives under the roof o."""
    for f in o.faces:
        ha, hb, hc = _height(f.S)
        for q in f.polys:
            reg = _halfplanes(q, f.S)
            s = _span(a[:2], b[:2], reg)
            if not s:
                continue
            da, db = [ha * p[0] + hb * p[1] + hc - p[2] for p in (a, b)]        # > 0: hidden
            lo, hi = s
            if abs(db - da) > 1e-9:
                t = da / (da - db)
                if db > da:
                    lo = max(lo, t)
                else:
                    hi = min(hi, t)
            elif da <= 0:
                continue
            if hi - lo < 1e-4 or da + (db - da) * (lo + hi) / 2 <= 0:
                continue
            if hi >= t1 - 1e-3 and lo > t0:
                t1, eb = lo, "roof"
            elif lo <= t0 + 1e-3 and hi < t1:
                t0, ea = hi, "roof"
    return t0, t1, ea, eb


def _sides(q):
    """A convex polygon as half-planes in its own 2D."""
    if area2(q) < 0:
        q = q[::-1]
    out = []
    for p, r in zip(q, q[1:] + q[:1]):
        dx, dy = r[0] - p[0], r[1] - p[1]; l = math.hypot(dx, dy)
        if l > 1e-7:
            out.append((-dy / l, dx / l, (dy * p[0] - dx * p[1]) / l))
    return out


def _on_line(q, h):
    """The two points where the line a u + b w + c = 0 crosses a convex polygon."""
    pts, n = [], len(q)
    for i in range(n):
        p, r = q[i], q[(i + 1) % n]
        fp, fr = [h[0] * z[0] + h[1] * z[1] + h[2] for z in (p, r)]
        if abs(fp) < 1e-7:
            pts.append(p)
        elif fp * fr < 0 and abs(fr) >= 1e-7:
            t = fp / (fp - fr); pts.append((p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t))
    if len(pts) < 2:
        return None
    a = min(pts); b = max(pts)
    return (a, b) if math.dist(a, b) > 1e-4 else None
