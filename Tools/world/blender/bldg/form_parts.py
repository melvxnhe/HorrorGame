"""form_parts.py - what a Form (forms.py) carries besides its walls: the roofs with their gutters and downpipes, roof terraces, narrow lower roofs over the ground floor
front, porch gables on posts, a cut-out balcony corner, the car port under a narrow house."""
import math

from .core import Fa, bevel_slab, dmb, fbox, mul, obox, tube
from .walls import wallq
from .balcony import balcony_fill, railing
from . import form_roofs as fr


def roofs(f, look):
    """Every group of roofs of the house. Returns [(group name, faces, lines, look)]."""
    mb, out = f.mb, []
    for b in f.hi + f.lo:
        b.inner = tuple((k, m or f.high) for k, m in b.inner)
    stand = f.Up + [d["rect"] for d in f.decks if d["kind"] == "box"]
    low = fr.Look(look.mat, look.fascia, look.pipe, look.soffit, layers=max(1, min(2, look.layers - 1)), oni=look.oni * 0.8, gutter=0.048, fh=0.15)
    main = [b for b in f.hi if not hasattr(b, "group")]
    out.append(("main", *fr.draw(mb, main, (), look), look))
    for b in f.hi:
        if hasattr(b, "group"):
            out.append(("wing", *fr.draw(mb, [b], b.group, look), look))
    for body, side, others in f.inners:
        fr.inner_gable(mb, body, f.real_side(side), others, f.high)
    if f.lo:
        out.append(("low", *fr.draw(mb, f.lo, stand, low), low))
    for b in f.canopies:
        out.append(("canopy", *fr.draw(mb, [b], [f.rect(0, f.W, 0, f.D)], low, gutters=b.over[f.real_side("F")] > 0.5), low))
    for b, blocks in f.porches:
        out.append(("porch", *fr.draw(mb, [b], blocks, low, gutters=False), low))
    return out


def downpipes(f, groups):
    """From the ends of the gutters down the corners of the house. Where a lower roof is in the way the pipe ends on it and another one lies over its tiles."""
    dm = dmb(f.mb)
    done = []
    for name, faces, lines, look in groups:
        if name not in ("main", "low", "wing"):
            continue
        eaves = [l for l in lines if l.kind == "eave" and l.L() > 1.2]
        for l in sorted(eaves, key=lambda q: -q.L()):
            face = l.face; we = -face.over
            u0, u1 = face.uw(l.a)[0], face.uw(l.b)[0]
            floor = 2 if name != "low" else 1
            for r in f.runs:
                if r.floor != floor or r.side != face.side or abs(r.F.n[0] * (r.F.o[0] - face.o[0]) + r.F.n[1] * (r.F.o[1] - face.o[1])) > 0.02:
                    continue
                for a in (0.075, r.L - 0.075):
                    if not r.ends[0 if a < 1 else 1]:
                        continue
                    p = r.F.P(a, 0.0); u = face.uw(p)[0]
                    if not u0 - 0.02 < u < u1 + 0.02 or any(math.hypot(p[0] - q[0], p[1] - q[1]) < 2.6 for q in done):
                        continue
                    if len([q for q in done if q[2] == name]) >= (2 if name == "main" else 1 if f.r.random() < 0.7 else 2):
                        continue
                    if pipe_down(f, dm, face, we, u, r, a, look):
                        done.append((p[0], p[1], name))


def pipe_down(f, dm, face, we, u, r, a, look):
    ze = face.z + face.pitch * we
    zg = ze - look.t - 0.032 - look.gutter
    s = next((k for k in r.segs if k.a0 - 1e-6 <= a <= k.a1 + 1e-6), None)
    if s is None:
        return False
    foot = None                                             # lower face the pipe ends on
    if r.floor == 2:
        if s.kind == "roof":
            q = r.F.P(a, 0.0, 0.03)
            h = [b.h(q[0], q[1]) for b in f.lo if b.covers(q[0], q[1])]
            if not h:
                return False
            foot = max(h)
        elif s.kind == "hang":
            return False
    if any(o[0] - 0.05 < a < o[1] + 0.05 for q in f.runs if q.side == r.side and abs(q.line - r.line) < 1e-4 and (foot is None or q is r) for o in q.occ):
        return False
    d, rr = 0.052, 0.030
    over = -we
    x = [r.F.P(a, zg + 0.02, over + 0.012), r.F.P(a, zg - 0.10, over + 0.012), r.F.P(a, zg - 0.10 - max(0.05, (over - d) * 0.75), d)]
    if over < 0.16:
        x = [r.F.P(a, zg + 0.02, over + 0.012), r.F.P(a, zg - 0.08, over + 0.012), r.F.P(a, zg - 0.16, d)]
    zt = x[-1][2]
    if foot is None:
        x += [r.F.P(a, 0.14, d), r.F.P(a, 0.03, d + 0.09)]
    else:
        x += [r.F.P(a, foot + 0.16, d), r.F.P(a, foot + 0.09, d + 0.10)]
    tube(dm, x, rr, look.pipe, sides=8)
    z = (foot or 0.0) + 0.7
    while z < zt - 0.25:
        fbox(dm, r.F, a - 0.036, a + 0.036, z, z + 0.028, 0.0, d + 0.034, look.pipe)
        z += 1.15
    if foot is not None:                                    # the pipe that lies on the lower roof
        for b in f.lo:
            for g in (fr.Face(b, k) for k in b.slopes):
                q = r.F.P(a, 0.0, 0.10); u2, w2 = g.uw(q)
                if g.g[0] * r.F.n[0] + g.g[1] * r.F.n[1] < -0.9 and b.covers(q[0], q[1]) and abs(g.H(q[0], q[1]) - foot) < 0.2:
                    pts = [g.P(u2, w2, 0.075), g.P(u2, -g.over + 0.02, 0.075), g.P(u2, -g.over - 0.03, 0.0)]
                    tube(dm, pts, 0.026, look.pipe, sides=6)
                    return True
    return True


# ------------------------------------------------------------------------------------------------ terraces
def deck_edges(f, d):
    """Outer edges of a terrace: [(facade frame, length)] where neither the upper floor nor another terrace goes on."""
    x0, x1, y0, y1 = d["rect"]
    out = []
    for F, side in ((Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0), "F"), (Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0), "R"),
                    (Fa((x1, y1, 0), (-1, 0, 0), (0, 1, 0), x1 - x0), "B"), (Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0), "L")):
        q = F.P(F.L / 2, 0.0, 0.1)
        if not any(a - 1e-6 <= q[0] <= b + 1e-6 and c - 1e-6 <= q[1] <= e + 1e-6 for a, b, c, e in f.Up):
            out.append((F, side))
    return out


def decks(f, rail):
    mb, dm = f.mb, dmb(f.mb)
    for d in f.decks:
        x0, x1, y0, y1 = d["rect"]; z, kind = d["z"], d["kind"]
        edges = deck_edges(f, d)
        sides = {s for _, s in edges}
        if kind == "box":                                   # waist wall in the wall's own material, cap of folded metal
            t, h = 0.13, 1.05
            top = z + h
            for F, side in edges:
                e0 = any(abs(F.P(0, 0)[0] - G.P(G.L, 0)[0]) + abs(F.P(0, 0)[1] - G.P(G.L, 0)[1]) < 1e-4 for G, _ in edges)
                e1 = any(abs(F.P(F.L, 0)[0] - G.P(0, 0)[0]) + abs(F.P(F.L, 0)[1] - G.P(0, 0)[1]) < 1e-4 for G, _ in edges)
                on_wall = any(r.side == side and r.floor == 1 and abs(r.line - (F.o[1] if side in "FB" else F.o[0])) < 1e-4 for r in f.runs)
                mat = d.get("mat") or f.high
                p, q = F.P(0, 0), F.P(F.L, 0)
                wallq(mb, (p[0], p[1]), (q[0], q[1]), z if on_wall else z - 0.4, top, mat)
                mb.poly_n([F.P(t if e0 else 0.0, z, -t), F.P(F.L - (t if e1 else 0.0), z, -t), F.P(F.L - (t if e1 else 0.0), top, -t), F.P(t if e0 else 0.0, top, -t)],
                          mul(F.n, -1), mat)
                bevel_slab(dm, F, -0.02 if e0 else 0.0, F.L + (0.024 if e1 else 0.0), top - 0.012, top + 0.028 + 0.002 * (side in "LR"), -t - 0.02, 0.022, "IW_Bldg_AluFrame", bev=0.008)
                if on_wall and d.get("line", True):         # drip strip where the terrace's floor is
                    bevel_slab(dm, F, -0.018 if e0 else 0.0, F.L + (0.020 if e1 else 0.0), z - 0.10, z + 0.02, 0.0, 0.018, f.belt[0] if f.belt else "IW_Bldg_Flashing", bev=0.005)
            mb.poly_n([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, 1), "IW_Roof_Flat")
        else:                                               # thin flat roof with a brim and a railing on it
            o, th = 0.14, 0.18
            ox0, ox1 = x0 - (o if "L" in sides else 0), x1 + (o if "R" in sides else 0)
            oy0, oy1 = y0 - (o if "F" in sides else 0), y1 + (o if "B" in sides else 0)
            obox(mb, (ox0, oy0, z - th), (ox1 - ox0, 0, 0), (0, oy1 - oy0, 0), (0, 0, th), "IW_Bldg_Concrete", skip=[(0, 0, 1)])
            mb.poly_n([(ox0, oy0, z), (ox1, oy0, z), (ox1, oy1, z), (ox0, oy1, z)], (0, 0, 1), "IW_Roof_Flat")
            for F, side in edges:                           # dark metal edge, posts and two rails (research A3) or bars
                a0, a1 = (-o if _corner(edges, F, 0) else 0.0), F.L + (o if _corner(edges, F, 1) else 0.0)
                bevel_slab(dm, F, a0 - 0.006, a1 + 0.006, z - 0.10, z + 0.035, o - 0.002, o + 0.014, "IW_Bldg_FasciaBrown", bev=0.004)
                G = Fa(F.P(0, 0, 0.03), F.r, F.n, F.L)
                b0, b1 = (-0.03 if _corner(edges, F, 0) else 0.03), F.L + (0.03 if _corner(edges, F, 1) else -0.03)
                dz = 0.003 * (side in "LR")
                if d.get("bars"):
                    railing(dm, G, b0, b1, z + 0.09 - dz, z + 1.02 - dz, 0.0, rail)
                else:
                    n = max(1, int(math.ceil((b1 - b0) / 1.5)))
                    for i in range(n + 1):
                        x = b0 + (b1 - b0) * i / n
                        fbox(dm, G, x - 0.018, x + 0.018, z, z + 0.93, -0.018, 0.018, rail, skip_back=False, extra_skip=[(0, 0, -1)])
                    for zz, h in ((0.93, 0.035), (0.55, 0.025), (0.22, 0.025)):
                        fbox(dm, G, b0 - 0.018, b1 + 0.018, z + zz - dz, z + zz + h - dz, -0.020, 0.020, rail, skip_back=False)
        behind = next((r for r in f.runs_of("F", 2) if r.depth < -y0 - 0.5 and r.lo <= d["p"][0] + 0.1 and r.hi >= d["p"][1] - 0.1), None)
        if behind and y1 - y0 > 0.8 and d.get("fill", True):
            a = sorted((behind.a(d["p"][0]), behind.a(d["p"][1])))
            balcony_fill(mb, behind.F, a[0] + 0.15, a[1] - 0.15, z, min(1.3, y1 - y0) - 0.15, False, rail=False)


def _corner(edges, F, end):
    p = F.P(F.L if end else 0.0, 0.0)
    return any(G is not F and min(math.dist(p, G.P(0, 0)), math.dist(p, G.P(G.L, 0))) < 1e-3 for G, _ in edges)


# ------------------------------------------------------------------------------------------------ porch, cut-out corner, car port
def porch_posts(f):
    """Two posts and a beam under the small gable that stands before the door."""
    dm = dmb(f.mb)
    for b, _ in f.porches:
        z = b.z - 0.02
        x0, x1, y = b.x0, b.x1, b.y0
        for x in (x0 + 0.06, x1 - 0.06):
            obox(f.mb, (x - 0.055, y + 0.005, 0.0), (0.11, 0, 0), (0, 0.11, 0), (0, 0, z - 0.16), f.post, skip=[(0, 0, 1), (0, 0, -1)])
            obox(dm, (x - 0.075, y - 0.015, 0.0), (0.15, 0, 0), (0, 0.15, 0), (0, 0, 0.16), "IW_Bldg_Stone", skip=[(0, 0, -1)])
        F = Fa((x0, y, 0), (1, 0, 0), (0, -1, 0), x1 - x0)
        fbox(f.mb, F, 0.0, F.L, z - 0.16, z, -0.12, 0.0, f.post, skip_back=False)
        for x, n in ((x0, -1), (x1, 1)):
            obox(f.mb, (x if n < 0 else x - 0.12, y + 0.12, z - 0.16), (0.12, 0, 0), (0, b.y1 - y - 0.12, 0), (0, 0, 0.16), f.post, skip=[(0, -1, 0), (0, 1, 0)])
        f.gable_part(F, 0.0, F.L, z, [b], f.high)
        f.mb.poly_n([(x0, y, z - 0.01), (x1, y, z - 0.01), (x1, b.y1, z - 0.01), (x0, b.y1, z - 0.01)], (0, 0, -1), "IW_Bldg_Soffit")


def lintel(f, F, a0, a1, z, plate, bodies, mat, t=0.13):
    """Wall over an open side: from z up to the plate and the roof."""
    mb = f.mb
    fbox(mb, F, a0, a1, z, plate, -t, 0.0, mat, skip_back=False, extra_skip=[(0, 0, 1)])
    f.gable_part(F, a0, a1, plate, bodies, mat)


def cutout(f):
    """Balcony corner cut out of the upper floor under the main roof: header over the open sides, ceiling, a post at the corner."""
    if not f.inset:
        return
    x0, x1, y0, y1 = f.rect(*f.inset)
    zc = f.f2 + 2.28
    F = Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0)
    right = not f.mirror
    G = Fa((x1, y0, 0), (0, 1, 0), (1, 0, 0), y1 - y0) if right else Fa((x0, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0)
    lintel(f, F, 0.0, F.L, zc, f.zp, f.hi, f.high)
    lintel(f, G, *((0.0, G.L) if right else (0.0, G.L)), zc, f.zp, f.hi, f.high)
    f.mb.poly_n([(x0, y0, zc + 0.10), (x1, y0, zc + 0.10), (x1, y1, zc + 0.10), (x0, y1, zc + 0.10)], (0, 0, -1), "IW_Bldg_Soffit")
    d = next(d for d in f.decks if d["kind"] == "box")
    px = x1 - 0.13 if right else x0
    obox(f.mb, (px, y0, d["z"] + 1.05), (0.13, 0, 0), (0, 0.13, 0), (0, 0, zc - d["z"] - 1.05), f.high, skip=[(0, 0, 1), (0, 0, -1)])


def carport_under(f):
    """The dark mouth of a narrow house: header, ceiling, lamp, concrete floor."""
    if not f.garage:
        return
    u0, u1, v0, vc, uv = f.garage
    x0, x1, y0, y1 = f.rect(u0, u1, v0, vc)
    zc = 2.42
    F = Fa((x0, y0, 0), (1, 0, 0), (0, -1, 0), x1 - x0)
    lintel(f, F, 0.0, F.L, zc - 0.12, f.zl, f.lo, f.low, t=0.16)
    f.mb.poly_n([(x0, y0, zc), (x1, y0, zc), (x1, y1, zc), (x0, y1, zc)], (0, 0, -1), "IW_Bldg_Soffit")
    f.mb.poly_n([(x0, y0, 0.03), (x1, y0, 0.03), (x1, y1, 0.03), (x0, y1, 0.03)], (0, 0, 1), "IW_Bldg_ConcretePad")
    fbox(dmb(f.mb), F, 0.0, F.L, 0.0, 0.03, -0.002, 0.0, "IW_Bldg_ConcretePad")
    dm = dmb(f.mb)
    xm = (x0 + x1) / 2
    fbox(dm, Fa((xm - 0.6, y0 + 2.0, 0), (1, 0, 0), (0, -1, 0), 1.2), 0.0, 1.2, zc - 0.06, zc, -0.05, 0.05, "IW_Bldg_LampFrost", skip_back=False)
