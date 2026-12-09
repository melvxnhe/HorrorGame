"""streets_world.py - world chunks of the streets owner, built at true world position from the layout
(Assets/Iwatsuki/Art/World/Streets_*.fbx). Brief W§2.2, W§3.1-W§3.6, W§5, W§8.

Chunks: Streets_Roads_R122 (Route 122 + west leg + P1 south leg), Streets_Roads_Pref2, Streets_Roads_Lanes (railway road,
mound lane, P6 cross road, back lanes), Streets_Markings, Streets_Ground_Lots, Streets_Walls, Streets_Railway,
Streets_Poles, Streets_Wires, Streets_Lamps, Streets_Backdrop (backdrop roads), Streets_GroundBase (flat base under
everything). UVs in metres (tiling in streets.json).

Surface heights (world y): roads sit in 1 cm tiers so overlapping junctions never z-fight: Pref Rd 2 0.00, Route 122 -0.01,
west leg -0.02, railway road / P1 south -0.03, lanes -0.04, backdrop roads -0.05, lots -0.06, ground base -0.08.
Junction pads lie 5 mm under the highest road of the junction. Paint is 8 mm above its road. Pavements: kerb_height.

Run on its own:  /home/user/bpyvenv/bin/python Tools/world/blender/streets_world.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_lib as S  # noqa: E402
from streets_lib import MB, v2  # noqa: E402
import wlib  # noqa: E402
from mathutils import Vector  # noqa: E402

PRIO = {"pref2": 6, "route122": 5, "railway_road": 3, "lane": 2, "backdrop": 1}
ROAD_PRIO = {"pref2": 6, "r122": 5, "r122_w": 4, "rail_road": 3, "p1_south": 3}
RAIL_BED_HALF = 3.6         # half width of the ballast crest around the track pair (track spacing 3.8 + sleepers)
RAIL_TOP = 0.30             # rail-head height; the road over the level crossing rises to it


class World:
    def __init__(self, L):
        self.L = L
        self.roads = {r["id"]: r for r in L["roads"]}
        self.rw = L["railway"]
        a, b = v2(self.rw["polyline"][0]), v2(self.rw["polyline"][-1])
        self.rail_a = a
        self.rail_t = (b - a).normalized()
        self.rail_n = Vector((-self.rail_t.y, self.rail_t.x))
        # paint stops inside signalised / multi-road junctions and across every zebra (W§3.2 crossroads)
        self.jblock = []
        self.zebra_segs = []
        for j in L["junctions"]:
            c = v2(j["pos"])
            for zb in j.get("zebras", []):
                self.zebra_segs.append((zb["a"], zb["b"], zb.get("width", 4.0)))
            if j.get("signal") or len(j["roads"]) >= 3:
                R = max([(v2(zb["a"]) + v2(zb["b"])).__truediv__(2).__sub__(c).length + zb.get("width", 4.0) / 2 + 0.3
                         for zb in j.get("zebras", [])] or [max(self.roads[r]["width"] for r in j["roads"]) / 2 + 1.0])
                self.jblock.append((c, R, set(j["roads"])))
        self.bbox = {}
        for rid, r in self.roads.items():
            xs = [p[0] for p in r["polyline"]]
            zs = [p[1] for p in r["polyline"]]
            m = r["width"] / 2 + self.side_max(r) + 2
            self.bbox[rid] = (min(xs) - m, min(zs) - m, max(xs) + m, max(zs) + m)

    # ---------------------------------------------------------------- road helpers
    def prio(self, rid):
        r = self.roads[rid]
        return ROAD_PRIO.get(rid, PRIO.get(r["kind"], 1) if r["kind"] != "backdrop" or r.get("zone") != "core_edge" else 3)

    def tier(self, rid):
        return {6: 0.0, 5: -0.01, 4: -0.02, 3: -0.03, 2: -0.04, 1: -0.05}[self.prio(rid)]

    @staticmethod
    def side_max(r):
        return max((r.get(k) or {}).get("width", 0.0) for k in ("sidewalk_left", "sidewalk_right"))

    def rail_d(self, p):
        """Signed distance of a 2D point from the track-pair centre line."""
        return (v2(p) - self.rail_a).dot(self.rail_n)

    def hump(self, rid, p):
        if rid != self.rw["crossing"]["road"]:
            return 0.0
        d = abs(self.rail_d(p))
        if d < RAIL_BED_HALF:
            return RAIL_TOP
        if d < RAIL_BED_HALF + 3.0:
            return RAIL_TOP * (RAIL_BED_HALF + 3.0 - d) / 3.0
        return 0.0

    def z(self, rid, p):
        return self.tier(rid) + self.hump(rid, p)

    def near(self, rid, p, pad):
        x0, z0, x1, z1 = self.bbox[rid]
        return x0 - pad <= p[0] <= x1 + pad and z0 - pad <= p[1] <= z1 + pad

    def dist_edge(self, rid, p):
        r = self.roads[rid]
        return r["width"] / 2 - S.dist_to_polyline(p, r["polyline"])

    def in_junction_or_zebra(self, p, rid):
        for c, R, rs in self.jblock:
            if rid in rs and (v2(p) - c).length < R:
                return True
        for a, b, w in self.zebra_segs:
            if S.dist_to_polyline(p, [a, b]) < w / 2 + 0.25:
                return True
        return False

    def blocked(self, p, rid, mode):
        """mode 'pave': other carriageways, plus pavements of higher-priority roads; 'line': carriageways of roads with
        priority >= own; 'edge': any other carriageway (+0.3 m)."""
        own = self.prio(rid)
        for oid, o in self.roads.items():
            if oid == rid or not self.near(oid, p, 0):
                continue
            hw = o["width"] / 2
            d = S.dist_to_polyline(p, o["polyline"])
            if mode == "pave":
                if d < hw + 0.1 or (self.prio(oid) > own and d < hw + self.side_max(o) + 0.1):
                    return True
            elif mode == "line":
                if self.prio(oid) >= own and d < hw + 0.3:
                    return True
            else:
                if d < hw + 0.3:
                    return True
        return False


# -------------------------------------------------------------------------------------------- ribbons along polylines
def pt(smp, off):
    p, n, s = smp
    return p + n * off


def keep_decimated(smps, i0, i1, every):
    """Indices from i0..i1 keeping every `every`-th sample and every bend."""
    out = [i0]
    for i in range(i0 + 1, i1):
        if (i - i0) % every == 0 or smps[i][1].angle(smps[out[-1]][1], 0) > 0.01 or \
                abs(smps[i][1].length - 1.0) > 1e-3:
            out.append(i)
    out.append(i1)
    return out


def ribbon(m, smps, idx, o1, o2, zf, mat, uv="along", ov1=None, ov2=None):
    """Horizontal strip between offsets o1 and o2 (left normal), heights zf(point2d). uv 'along': u = offset, v = s."""
    if o1 > o2:
        o1, o2 = o2, o1
    for a, b in zip(idx[:-1], idx[1:]):
        A0, A1 = pt(smps[a], o1), pt(smps[b], o1)
        B0, B1 = pt(smps[a], o2), pt(smps[b], o2)
        P = [(A0.x, A0.y, zf(A0)), (A1.x, A1.y, zf(A1)), (B1.x, B1.y, zf(B1)), (B0.x, B0.y, zf(B0))]
        sa, sb = smps[a][2], smps[b][2]
        if uv == "along":
            uvs = [(o1, sa), (o1, sb), (o2, sb), (o2, sa)]
        elif uv == "gutter":
            uvs = [(sa / 2.0, 0), (sb / 2.0, 0), (sb / 2.0, 1), (sa / 2.0, 1)]
        else:
            uvs = None
        m.face(P, mat, uvs)


def wall_strip(m, smps, idx, off, z0f, z1f, mat, face_left):
    for a, b in zip(idx[:-1], idx[1:]):
        A, B = pt(smps[a], off), pt(smps[b], off)
        za0, za1, zb0, zb1 = z0f(A), z1f(A), z0f(B), z1f(B)
        if za1 - za0 < 1e-4 and zb1 - zb0 < 1e-4:
            continue
        sa, sb = smps[a][2], smps[b][2]
        P = [(A.x, A.y, za0), (B.x, B.y, zb0), (B.x, B.y, zb1), (A.x, A.y, za1)]
        uvs = [(sa, za0), (sb, zb0), (sb, zb1), (sa, za1)]
        if face_left:
            P, uvs = list(reversed(P)), list(reversed(uvs))
        m.face(P, mat, uvs)


def end_cap(m, smp, o1, o2, z0, z1, mat, forward):
    A, B = pt(smp, o1), pt(smp, o2)
    P = [(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)]
    t = Vector((smp[1].y, -smp[1].x))  # forward direction
    e = (B - A)
    nrm = Vector((e.y, -e.x)) if True else None
    # make the cap face outwards (along +t at the run end, -t at the start)
    want = t if forward else -t
    if Vector((-(B - A).y, (B - A).x)).dot(want) > 0:
        pass
    n_face = Vector((e.y, -e.x))  # normal of P order seen from outside (right of A->B)
    if n_face.dot(want) < 0:
        P = list(reversed(P))
    m.face(P, mat, None)


# -------------------------------------------------------------------------------------------- U1 kerbs, gutters, grates, covers
KERB_W = 0.18          # kerb block top width (歩車道境界ブロック B, RESEARCH 3.1)
APRON_W = 0.40         # L-gutter apron width
UNIT = 0.6             # kerb / L-gutter / lid unit length
GAP = 0.008            # joint gap (exaggerated about 2x, RESEARCH 0)


def face_toward(m, pts, mat, want, uvs=None):
    """Face whose normal points along `want` (3-vector): reverses the winding when needed."""
    a, b, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2])
    nrm = (b - a).cross(c - b)
    if nrm.dot(Vector(want)) < 0:
        pts = list(reversed(pts))
        uvs = list(reversed(uvs)) if uvs else None
    return m.face(pts, mat, uvs)


def units(s0, s1, L=UNIT):
    n = max(1, int(round((s1 - s0) / L)))
    return [(s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n) for k in range(n)]


def P3(path, s, o, z):
    q = path.at(s, o)
    return (q.x, q.y, z)


def kerb_run(m, path, s0, s1, sgn, hw, zr, ztop):
    """Kerb blocks 0.6 m with 8 mm joints (dark filler recessed 3-4 mm), battered road face, two-step rounded top edge."""
    za = zr + 0.003
    d = [(0.0, zr - 0.05), (0.0, za), (0.012, ztop - 0.02), (0.019, ztop - 0.008), (0.029, ztop - 0.002), (0.04, ztop),
         (KERB_W, ztop), (KERB_W, zr - 0.05)]
    prof = [(sgn * (hw + dd), zz) for dd, zz in d]
    K = "IW_Kerb_Concrete"
    mats = [None, K, K, K, K, K, K, None]
    for a, b in units(s0, s1):
        fa = (P3(path, a + GAP / 2, 0.0, 0.0), path.frame(a + GAP / 2)[1])
        fb = (P3(path, b - GAP / 2, 0.0, 0.0), path.frame(b - GAP / 2)[1])
        m.sweep(fa, fb, prof, mats, caps=(True, True), cap_mat=K)
        if b < s1 - 1e-3:
            # joint filler: front face 4 mm back from the road face, top face 4 mm under the kerb top
            p0, nl = path.frame(b)
            t = path.tangent(b)
            out = Vector((nl.x * sgn, nl.y * sgn, 0)).normalized()
            c0 = p0 + nl * (sgn * (hw + 0.014))
            g0, g1 = c0 - t * (GAP / 2 + 0.002), c0 + t * (GAP / 2 + 0.002)
            face_toward(m, [(g0.x, g0.y, za), (g1.x, g1.y, za), (g1.x, g1.y, ztop - 0.004), (g0.x, g0.y, ztop - 0.004)],
                        "IW_Kerb_Joint", (-out.x, -out.y, 0))
            c1 = p0 + nl * (sgn * (hw + 0.02))
            c2 = p0 + nl * (sgn * (hw + KERB_W))
            q = [c1 - t * (GAP / 2 + 0.002), c1 + t * (GAP / 2 + 0.002), c2 + t * (GAP / 2 + 0.002), c2 - t * (GAP / 2 + 0.002)]
            face_toward(m, [(v.x, v.y, ztop - 0.004) for v in q], "IW_Kerb_Joint", (0, 0, 1))


def apron_run(m, md, path, s0, s1, sgn, hw, zr, grate_every=None, grate_from=10.0):
    """L-gutter apron (dished, 0.40 m, concrete lighter than asphalt) in 0.6 m units with dark joint lines, a 14 mm lip towards
    the asphalt and a black sealant seam on the asphalt; every `grate_every` metres a catch-basin grating replaces one unit.
    Returns the s of each grating."""
    A = "IW_Gutter_Apron"
    top = [(-APRON_W, zr + 0.014), (-APRON_W + 0.035, zr + 0.013), (-0.2, zr + 0.007), (-0.06, zr + 0.003), (0.0, zr + 0.003)]
    d = [(-APRON_W, zr - 0.02)] + top + [(0.0, zr - 0.02)]
    prof = [(sgn * (hw + dd), zz) for dd, zz in d]
    mats = [A, A, A, A, A, None, None]
    us = units(s0, s1)
    grates = []
    next_g = s0 + grate_from
    for k, (a, b) in enumerate(us):
        if grate_every and a >= next_g and b < s1 - 2.0:
            grates.append((a, b))
            next_g = a + grate_every
            catch_basin(m, md, path, a, b, sgn, hw, zr)
            continue
        fa = (P3(path, a, 0.0, 0.0), path.frame(a)[1])
        fb = (P3(path, b, 0.0, 0.0), path.frame(b)[1])
        m.sweep(fa, fb, prof, mats, caps=(False, False))
        if k > 0:
            t = path.tangent(a)
            for (o0, z0), (o1, z1) in zip(top[1:-1], top[2:]):
                q0, q1 = path.at(a, sgn * (hw + o0)), path.at(a, sgn * (hw + o1))
                face_toward(m, [(q0.x - t.x * 0.004, q0.y - t.y * 0.004, z0 + 0.0015), (q0.x + t.x * 0.004, q0.y + t.y * 0.004, z0 + 0.0015),
                                (q1.x + t.x * 0.004, q1.y + t.y * 0.004, z1 + 0.0015), (q1.x - t.x * 0.004, q1.y - t.y * 0.004, z1 + 0.0015)],
                            "IW_Kerb_Joint", (0, 0, 1))
    return grates


def saw_cut_edges(mk, q, zr, zz):
    """Saw-cut patch edges (RESEARCH 3.4): 4 mm side faces and a 40 mm black bitumen seal over each edge."""
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        d = (b - a).normalized()
        o = Vector((-d.y, d.x)) * 0.02
        cen = (q[0] + q[2]) / 2
        mid = (a + b) / 2
        out = (mid - cen).normalized()
        face_toward(mk, [(a.x, a.y, zr + 0.001), (b.x, b.y, zr + 0.001), (b.x, b.y, zz), (a.x, a.y, zz)], "IW_Road_CrackSeal",
                    (out.x, out.y, 0))
        face_toward(mk, [(a.x - o.x - d.x * 0.02, a.y - o.y - d.y * 0.02, zz + 0.0008), (b.x - o.x + d.x * 0.02, b.y - o.y + d.y * 0.02, zz + 0.0008),
                         (b.x + o.x + d.x * 0.02, b.y + o.y + d.y * 0.02, zz + 0.0008), (a.x + o.x - d.x * 0.02, a.y + o.y - d.y * 0.02, zz + 0.0008)],
                    "IW_Road_CrackSeal", (0, 0, 1))


def seal_seam(m, smps, ids, o_in, o_out, z):
    """Black bitumen seam strip on the asphalt (RESEARCH 3.1 / 3.4)."""
    ribbon(m, smps, ids, o_in, o_out, lambda p: z, "IW_Road_CrackSeal")


def grating(md, c, t, nrm, L, Wd, z, bars_across=True, pitch=0.03):
    """Steel grating (グレーチング): frame (25 mm) flush at z, bearing bars 6 mm x 25 mm at `pitch` into md (detail, no collider)."""
    G = "IW_Grate_Steel"
    hl, hw_ = L / 2, Wd / 2

    def Q(u, v, zz):
        q = c + t * u + nrm * v
        return (q.x, q.y, zz)
    fw = 0.025
    for (u0, u1, v0, v1) in ((-hl, hl, -hw_, -hw_ + fw), (-hl, hl, hw_ - fw, hw_), (-hl, -hl + fw, -hw_ + fw, hw_ - fw),
                             (hl - fw, hl, -hw_ + fw, hw_ - fw)):
        face_toward(md, [Q(u0, v0, z), Q(u1, v0, z), Q(u1, v1, z), Q(u0, v1, z)], G, (0, 0, 1))
    # inner frame faces (dark, 25 mm deep)
    for (ua, va, ub, vb) in ((-hl + fw, -hw_ + fw, hl - fw, -hw_ + fw), (hl - fw, -hw_ + fw, hl - fw, hw_ - fw),
                             (hl - fw, hw_ - fw, -hl + fw, hw_ - fw), (-hl + fw, hw_ - fw, -hl + fw, -hw_ + fw)):
        md.face([Q(ua, va, z - 0.025), Q(ub, vb, z - 0.025), Q(ub, vb, z), Q(ua, va, z)], G, None)
    rz = math.atan2(t.y, t.x)
    if bars_across:
        n = int((L - 2 * fw) / pitch)
        for i in range(n):
            u = -hl + fw + (i + 0.5) * (L - 2 * fw) / n
            q = c + t * u
            md.box((q.x, q.y, z - 0.0125), (0.006, Wd - 2 * fw, 0.025), G, rot_z=rz)
    else:
        n = int((Wd - 2 * fw) / pitch)
        for i in range(n):
            v = -hw_ + fw + (i + 0.5) * (Wd - 2 * fw) / n
            q = c + nrm * v
            md.box((q.x, q.y, z - 0.0125), (L - 2 * fw, 0.006, 0.025), G, rot_z=rz)
    # cross rods every 0.1 m along the other axis, slightly lower
    for k in range(1, int(L / 0.2) + 1 if not bars_across else int(Wd / 0.2) + 1):
        if bars_across:
            v = -hw_ + Wd * k / (int(Wd / 0.2) + 1)
            q = c + nrm * v
            md.box((q.x, q.y, z - 0.008), (L - 2 * fw, 0.008, 0.008), G, rot_z=rz)
        else:
            u = -hl + L * k / (int(L / 0.2) + 1)
            q = c + t * u
            md.box((q.x, q.y, z - 0.008), (0.008, Wd - 2 * fw, 0.008), G, rot_z=rz)


def pit(m, c, t, nrm, L, Wd, z, depth=0.3):
    """Dark open pit under a grating (walls + floor), in the collider object (shallow enough to walk over)."""
    hl, hw_ = L / 2, Wd / 2

    def Q(u, v, zz):
        q = c + t * u + nrm * v
        return (q.x, q.y, zz)
    face_toward(m, [Q(-hl, -hw_, z - depth), Q(hl, -hw_, z - depth), Q(hl, hw_, z - depth), Q(-hl, hw_, z - depth)], "IW_Pit_Dark", (0, 0, 1))
    for (ua, va, ub, vb), want in (((-hl, -hw_, hl, -hw_), nrm), ((hl, -hw_, hl, hw_), -t), ((hl, hw_, -hl, hw_), -nrm),
                                   ((-hl, hw_, -hl, -hw_), t)):
        face_toward(m, [Q(ua, va, z - depth), Q(ub, vb, z - depth), Q(ub, vb, z - 0.025), Q(ua, va, z - 0.025)], "IW_Pit_Dark",
                    (want.x, want.y, 0))


def catch_basin(m, md, path, a, b, sgn, hw, zr):
    """集水桝 in the L-gutter (RESEARCH 3.1): one apron unit becomes a concrete collar with a 0.30 x 0.52 grating over a dark pit."""
    s = (a + b) / 2
    t = path.tangent(s)
    p0, nl = path.frame(s)
    nrm = Vector((nl.x, nl.y)).normalized() * sgn
    c = p0 + nl * (sgn * (hw - APRON_W / 2))
    z = zr + 0.008
    L, Wd = (b - a) - 0.08, APRON_W - 0.1
    hl, hw_ = (b - a) / 2, APRON_W / 2

    def Q(u, v, zz):
        q = c + t * u + nrm * v
        return (q.x, q.y, zz)
    A = "IW_Gutter_Apron"
    il, iw = L / 2, Wd / 2
    for (u0, u1, v0, v1) in ((-hl, hl, -hw_, -iw), (-hl, hl, iw, hw_), (-hl, -il, -iw, iw), (il, hl, -iw, iw)):
        face_toward(m, [Q(u0, v0, z), Q(u1, v0, z), Q(u1, v1, z), Q(u0, v1, z)], A, (0, 0, 1))
    face_toward(m, [Q(-hl, -hw_, zr - 0.01), Q(hl, -hw_, zr - 0.01), Q(hl, -hw_, z), Q(-hl, -hw_, z)], A, (-nrm.x, -nrm.y, 0))
    pit(m, c, t, nrm, L, Wd, z, 0.35)
    grating(md, c, t, nrm, L, Wd, z, bars_across=True)


def lid_run(m, md, path, s0, s1, sgn, hw, zf, gw=0.36, grate_every=12):
    """Covered U-gutter along a kerb-less edge (RESEARCH 3.1): U-wall tops 40 mm each side, concrete lids 0.6 m with two slots
    (bevelled, 8 mm joints, dark below), every `grate_every`-th unit a steel grating over the open dark trough."""
    wall = 0.04
    us = units(s0, s1)
    for k, (a, b) in enumerate(us):
        sm = (a + b) / 2
        p0, nl = path.frame(sm)
        t = path.tangent(sm)
        nrm = Vector((nl.x, nl.y)).normalized() * sgn
        zt = zf(p0) + 0.012
        c = p0 + nl * (sgn * (hw + gw / 2))
        L = b - a
        if k % grate_every == grate_every // 2:
            pit(m, c, t, nrm, L - 0.01, gw - 2 * wall, zt, 0.3)
            grating(md, c, t, nrm, L - 0.01, gw - 2 * wall, zt, bars_across=True)
            continue
        hl = L / 2 - GAP / 2
        lw = gw / 2 - wall

        def Q(u, v, zz):
            q = c + t * u + nrm * v
            return (q.x, q.y, zz)
        e = 0.005
        face_toward(m, [Q(-hl + e, -lw + e, zt), Q(hl - e, -lw + e, zt), Q(hl - e, lw - e, zt), Q(-hl + e, lw - e, zt)], "IW_Gutter_Lid",
                    (0, 0, 1), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # bevels and sides of the lid
        ring_t = [Q(-hl + e, -lw + e, zt), Q(hl - e, -lw + e, zt), Q(hl - e, lw - e, zt), Q(-hl + e, lw - e, zt)]
        ring_b = [Q(-hl, -lw, zt - e), Q(hl, -lw, zt - e), Q(hl, lw, zt - e), Q(-hl, lw, zt - e)]
        ring_d = [Q(-hl, -lw, zt - 0.06), Q(hl, -lw, zt - 0.06), Q(hl, lw, zt - 0.06), Q(-hl, lw, zt - 0.06)]
        cen = Vector(Q(0, 0, zt))
        for i in range(4):
            j = (i + 1) % 4
            mid = (Vector(ring_b[i]) + Vector(ring_b[j])) / 2
            want = Vector((mid.x - cen.x, mid.y - cen.y, 0))
            face_toward(m, [ring_b[i], ring_b[j], ring_t[j], ring_t[i]], "IW_Kerb_Concrete", (want.x, want.y, 0.5))
            face_toward(m, [ring_d[i], ring_d[j], ring_b[j], ring_b[i]], "IW_Kerb_Concrete", (want.x, want.y, 0))
        # dark joint floor under the gap after this lid
        g0, g1 = c + t * (L / 2 - GAP), c + t * (L / 2 + 0.0)
        face_toward(m, [(g0.x - nrm.x * lw, g0.y - nrm.y * lw, zt - 0.03), (g1.x - nrm.x * lw, g1.y - nrm.y * lw, zt - 0.03),
                        (g1.x + nrm.x * lw, g1.y + nrm.y * lw, zt - 0.03), (g0.x + nrm.x * lw, g0.y + nrm.y * lw, zt - 0.03)],
                    "IW_Kerb_Joint", (0, 0, 1))


def manhole(mk, c, t, z, rng):
    """Manhole (RESEARCH 3.2): 600 mm lid in a steel frame ring, lid 4 mm sunk to 8 mm proud, inside a darker saw-cut repair
    patch (square or round) with a sealed edge; decal layer (Streets_Markings, no collider)."""
    nrm = Vector((-t.y, t.x))
    sq = rng.random() < 0.5
    R = 0.62 if sq else 0.56
    if sq:
        rot = rng.uniform(-0.1, 0.1)
        tt = Vector((t.x * math.cos(rot) - t.y * math.sin(rot), t.x * math.sin(rot) + t.y * math.cos(rot)))
        nn = Vector((-tt.y, tt.x))
        corners = [c - tt * R - nn * R, c + tt * R - nn * R, c + tt * R + nn * R, c - tt * R + nn * R]
        face_toward(mk, [(p.x, p.y, z + 0.002) for p in corners], "IW_Road_Patch", (0, 0, 1))
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            d = (b - a).normalized()
            o = Vector((-d.y, d.x)) * 0.02
            face_toward(mk, [(a.x - o.x - d.x * 0.02, a.y - o.y - d.y * 0.02, z + 0.003), (b.x - o.x + d.x * 0.02, b.y - o.y + d.y * 0.02, z + 0.003),
                             (b.x + o.x + d.x * 0.02, b.y + o.y + d.y * 0.02, z + 0.003), (a.x + o.x - d.x * 0.02, a.y + o.y - d.y * 0.02, z + 0.003)],
                        "IW_Road_CrackSeal", (0, 0, 1))
    else:
        mk.disc((c.x, c.y, z + 0.002), (0, 0, 1), R, 24, "IW_Road_Patch", up=(t.x, t.y, 0))
        ring = [(c.x + math.cos(2 * math.pi * i / 24) * R, c.y + math.sin(2 * math.pi * i / 24) * R) for i in range(24)]
        for i in range(24):
            a, b = ring[i], ring[(i + 1) % 24]
            q = [(a[0] + (a[0] - c.x) * 0.04, a[1] + (a[1] - c.y) * 0.04), (b[0] + (b[0] - c.x) * 0.04, b[1] + (b[1] - c.y) * 0.04),
                 (b[0] - (b[0] - c.x) * 0.03, b[1] - (b[1] - c.y) * 0.03), (a[0] - (a[0] - c.x) * 0.03, a[1] - (a[1] - c.y) * 0.03)]
            face_toward(mk, [(x, y, z + 0.003) for x, y in q], "IW_Road_CrackSeal", (0, 0, 1))
    zf_ = z + 0.007
    zl = z + rng.choice([0.0, 0.003, 0.011, 0.014])
    n = 20
    ro, ri = 0.34, 0.305
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        P = lambda a, rr, zz: (c.x + math.cos(a) * rr, c.y + math.sin(a) * rr, zz)  # noqa: E731
        face_toward(mk, [P(a0, ri, zf_), P(a1, ri, zf_), P(a1, ro, zf_), P(a0, ro, zf_)], "IW_Grate_Steel", (0, 0, 1))
        face_toward(mk, [P(a0, ro, z + 0.002), P(a1, ro, z + 0.002), P(a1, ro, zf_), P(a0, ro, zf_)], "IW_Grate_Steel",
                    (math.cos(a0 + math.pi / n), math.sin(a0 + math.pi / n), 0))
        za, zb = min(zl, zf_), max(zl, zf_)
        if zb - za > 0.001:
            want = (-math.cos(a0 + math.pi / n), -math.sin(a0 + math.pi / n), 0) if zl < zf_ else \
                (math.cos(a0 + math.pi / n), math.sin(a0 + math.pi / n), 0)
            face_toward(mk, [P(a0, ri - 0.002, za), P(a1, ri - 0.002, za), P(a1, ri - 0.002, zb), P(a0, ri - 0.002, zb)],
                        "IW_Grate_Steel" if zl > zf_ else "IW_Pit_Dark", want)
    mk.disc((c.x, c.y, zl), (0, 0, 1), ri - 0.002, n, "IW_Road_Manhole", up=(t.x, t.y, 0))


ASPHALT2 = ("pref2", "r122_w", "p1_south")


# -------------------------------------------------------------------------------------------- roads
def build_road(W, rid, m, mk, md=None):
    """Carriageway, pavements with kerbs, gutters, manholes, catch basins into m; paint into mk."""
    r = W.roads[rid]
    hw = r["width"] / 2
    smps = S.sample_polyline(r["polyline"], 0.5)
    n = len(smps)
    zf = lambda p: W.z(rid, p)  # noqa: E731
    core = r.get("zone") in ("core", "core_edge")
    asph = "IW_Road_AsphaltLane" if r["kind"] in ("lane", "backdrop") else "IW_Road_Asphalt"
    if rid in ASPHALT2:
        asph = "IW_Road_Asphalt2"          # U1 (RESEARCH 3.4): a second, more worn main-road asphalt
    idx = keep_decimated(smps, 0, n - 1, 12 if rid != W.rw["crossing"]["road"] else 2)
    ribbon(m, smps, idx, -hw, hw, zf, asph)

    # pavements (W§2.2): kerb strip + paving; red-brown spans; cut where other roads enter
    for side, sgn in (("sidewalk_left", 1), ("sidewalk_right", -1)):
        sw = r.get(side)
        if not sw:
            continue
        w = sw["width"]
        kh = max(sw.get("kerb_height", 0.15), 0.02)
        spans = [sp for sp in r.get("paving_spans", []) if (sp["side"] == "left") == (sgn > 0)]
        base_mat = {"redgrey": "IW_Pave_RedGrey", "concrete": "IW_Pave_Concrete", "asphalt": asph}[sw.get("paving", "concrete")]

        def pmat(s):
            for sp in spans:
                if sp["s0"] <= s <= sp["s1"]:
                    return "IW_Pave_RedBrown" if sp.get("tint") == "redbrown" else "IW_Pave_RedGrey"
            return base_mat
        ok = [not (W.blocked(pt(smp, sgn * hw), rid, "pave") or W.blocked(pt(smp, sgn * (hw + w)), rid, "pave")
                   or W.blocked(pt(smp, sgn * (hw + w / 2)), rid, "pave")) for smp in smps]
        for i0, i1 in S.runs(ok):
            # split by paving material
            cuts = [i0]
            for i in range(i0 + 1, i1 + 1):
                if pmat(smps[i][2]) != pmat(smps[i - 1][2]):
                    cuts.append(i)
            cuts.append(i1)
            ztop = lambda p: W.tier(rid) + kh  # noqa: E731
            kerbw = KERB_W if sw.get("kerb_height", 0.15) > 0.05 else 0.0
            u1 = core and kerbw > 0 and md is not None      # U1: real kerb blocks + L-gutter apron + catch basins
            zr = W.tier(rid)
            for a, b in zip(cuts[:-1], cuts[1:]):
                if b <= a:
                    continue
                ids = keep_decimated(smps, a, b, 10)
                if u1:
                    ribbon(m, smps, ids, sgn * (hw + kerbw), sgn * (hw + w), lambda p: zr + kh - 0.004, pmat(smps[(a + b) // 2][2]))
                else:
                    if kerbw:
                        ribbon(m, smps, ids, sgn * hw, sgn * (hw + kerbw), ztop, "IW_Kerb_Concrete")
                    ribbon(m, smps, ids, sgn * (hw + kerbw), sgn * (hw + w), ztop, pmat(smps[(a + b) // 2][2]))
                    wall_strip(m, smps, ids, sgn * hw, zf, ztop, "IW_Kerb_Concrete", face_left=(sgn < 0))
                wall_strip(m, smps, ids, sgn * (hw + w), lambda p: -0.08, ztop, "IW_Kerb_Concrete", face_left=(sgn > 0))
            for i, fwd in ((i0, False), (i1, True)):
                end_cap(m, smps[i], sgn * (hw + (kerbw if u1 else 0.0)), sgn * (hw + w), -0.08, W.tier(rid) + kh, "IW_Kerb_Concrete", fwd)
            if u1:
                pth = S.PathS(smps)
                sa, sb = smps[i0][2], smps[i1][2]
                kerb_run(m, pth, sa, sb, sgn, hw, zr, zr + kh)
                apron_run(m, md, pth, sa, sb, sgn, hw - 0.0, zr, grate_every=25.0)
                ids = keep_decimated(smps, i0, i1, 10)
                seal_seam(m, smps, ids, sgn * (hw - APRON_W - 0.035), sgn * (hw - APRON_W + 0.002), zr + 0.0015)
            elif core:
                # catch basins (grates) in the road edge every 25 m (W§5 drains)
                for i in range(i0 + 10, i1 - 5, 50):
                    c = pt(smps[i], sgn * (hw - 0.25))
                    t = Vector((smps[i][1].y, -smps[i][1].x))
                    nn = smps[i][1]
                    q = [c - t * 0.25 - nn * 0.2, c + t * 0.25 - nn * 0.2, c + t * 0.25 + nn * 0.2, c - t * 0.25 + nn * 0.2]
                    zz = zf(c) + 0.004
                    mk.face([(p.x, p.y, zz) for p in q], "IW_Gutter_Cover", [(0.76, 0.05), (0.99, 0.05), (0.99, 0.95), (0.76, 0.95)])

    # gutters with cover slabs along kerb-less edges of core streets (W§5); U1: real lids, gratings and U-wall tops
    if core:
        for side, sgn in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            if r.get(side):
                continue
            gw = 0.36
            ok = [not W.blocked(pt(smp, sgn * (hw + 0.17)), rid, "edge") for smp in smps]
            gz = lambda p: W.z(rid, p) + 0.012  # noqa: E731
            for i0, i1 in S.runs(ok):
                ids = keep_decimated(smps, i0, i1, 4)
                if md is not None:
                    pth = S.PathS(smps)
                    lid_run(m, md, pth, smps[i0][2], smps[i1][2], sgn, hw, lambda p: W.z(rid, p), gw)
                    ribbon(m, smps, ids, sgn * hw, sgn * (hw + 0.04), gz, "IW_Kerb_Concrete")
                    ribbon(m, smps, ids, sgn * (hw + gw - 0.04), sgn * (hw + gw), gz, "IW_Kerb_Concrete")
                    wall_strip(m, smps, ids, sgn * hw, zf, gz, "IW_Kerb_Concrete", face_left=(sgn < 0))
                    seal_seam(m, smps, ids, sgn * (hw - 0.035), sgn * (hw + 0.002), W.tier(rid) + 0.0015) if rid != W.rw["crossing"]["road"] else None
                else:
                    o1, o2 = sgn * hw, sgn * (hw + 0.35)
                    lo, hi = min(o1, o2), max(o1, o2)
                    for a, b in zip(ids[:-1], ids[1:]):
                        A0, A1, B0, B1 = pt(smps[a], lo), pt(smps[b], lo), pt(smps[a], hi), pt(smps[b], hi)
                        sa, sb = smps[a][2], smps[b][2]
                        vlo, vhi = (0, 1) if sgn > 0 else (1, 0)
                        m.face([(A0.x, A0.y, gz(A0)), (A1.x, A1.y, gz(A1)), (B1.x, B1.y, gz(B1)), (B0.x, B0.y, gz(B0))],
                               "IW_Gutter_Cover", [(sa / 2, vlo), (sb / 2, vlo), (sb / 2, vhi), (sa / 2, vhi)])
                wall_strip(m, smps, ids, sgn * (hw + gw), lambda p: -0.08, gz, "IW_Kerb_Concrete", face_left=(sgn > 0))

    # manholes (W§5 'round cast-iron manhole covers'), own pattern
    if core:
        k = 0
        mh_rng = __import__("random").Random("streets:manhole:" + rid)
        for i in range(24, n - 10, 80):
            off = (1.2 if k % 2 else -1.2) if hw > 3 else 0.0
            k += 1
            c = pt(smps[i], off)
            if W.blocked(c, rid, "edge") or abs(W.rail_d(c)) < 8:
                continue
            t = Vector((smps[i][1].y, -smps[i][1].x)).normalized()
            manhole(mk, c, t, zf(c), mh_rng)

    # patched rectangles and crack-seal lines (W§5 'Road markings'), as decals so they do not repeat with the texture
    if core:
        rng = __import__("random").Random("streets:patch:" + rid)
        s_at = rng.uniform(3, 12)
        while s_at < smps[-1][2] - 3:
            i = min(range(n), key=lambda k: abs(smps[k][2] - s_at))
            t = Vector((smps[i][1].y, -smps[i][1].x)).normalized()
            nn = Vector((-t.y, t.x))
            if rng.random() < 0.55:
                w, l = rng.uniform(0.8, 2.6), rng.uniform(0.8, 3.5)
                off = rng.uniform(-hw + w / 2 + 0.3, hw - w / 2 - 0.3) if hw - w / 2 - 0.3 > -hw + w / 2 + 0.3 else 0.0
                c = smps[i][0] + nn * off
                if not W.blocked(c, rid, "edge") and abs(W.rail_d(c)) > 6:
                    q = [c - t * l / 2 - nn * w / 2, c + t * l / 2 - nn * w / 2, c + t * l / 2 + nn * w / 2, c - t * l / 2 + nn * w / 2]
                    zz = zf(c) + 0.004
                    mk.face([(p.x, p.y, zz) for p in q], "IW_Road_Patch", None)
                    saw_cut_edges(mk, q, zf(c), zz)
            else:
                c = smps[i][0] + nn * rng.uniform(-hw + 0.5, hw - 0.5)
                ang = math.atan2(t.y, t.x) + rng.uniform(-1.2, 1.2)
                pts3 = []
                for k in range(rng.randint(5, 12)):
                    if W.blocked(c, rid, "edge") or W.dist_edge(rid, c) < 0.3 or abs(W.rail_d(c)) < 6:
                        break
                    pts3.append(c.copy())
                    ang += rng.uniform(-0.6, 0.6)
                    c = c + Vector((math.cos(ang), math.sin(ang))) * rng.uniform(0.3, 0.6)
                for a2, b2 in zip(pts3[:-1], pts3[1:]):
                    d = (b2 - a2).normalized()
                    o = Vector((-d.y, d.x)) * 0.025
                    zz = zf(a2) + 0.005
                    mk.face([(a2.x - o.x, a2.y - o.y, zz), (b2.x - o.x, b2.y - o.y, zz), (b2.x + o.x, b2.y + o.y, zz),
                             (a2.x + o.x, a2.y + o.y, zz)], "IW_Road_CrackSeal", None)
            s_at += rng.uniform(6, 18)

    # U1 (RESEARCH 3.4): utility-trench reinstatement strips (0.5-0.8 m, 12-45 m long) with sealed edges, 1-2 per core road
    if core and md is not None:
        rng2 = __import__("random").Random("streets:trench:" + rid)
        for _ in range(1 + (r["width"] > 6)):
            wdt = rng2.uniform(0.5, 0.8)
            off = rng2.choice([-1, 1]) * rng2.uniform(hw * 0.35, hw - wdt / 2 - 0.9)
            s0 = rng2.uniform(5, max(6, smps[-1][2] - 50))
            s1 = min(smps[-1][2] - 3, s0 + rng2.uniform(12, 45))
            okt = [s0 <= smp[2] <= s1 and not W.blocked(pt(smp, off), rid, "edge") and abs(W.rail_d(pt(smp, off))) > 6 for smp in smps]
            for i0, i1 in S.runs(okt):
                ids = keep_decimated(smps, i0, i1, 6)
                zt = lambda p: zf(p) + 0.003  # noqa: E731
                ribbon(mk, smps, ids, off - wdt / 2, off + wdt / 2, zt, "IW_Road_Trench")
                for e in (off - wdt / 2, off + wdt / 2):
                    ribbon(mk, smps, ids, e - 0.02, e + 0.02, lambda p: zf(p) + 0.0045, "IW_Road_CrackSeal")
                for i in (i0, i1):
                    a_, b_ = pt(smps[i], off - wdt / 2 - 0.02), pt(smps[i], off + wdt / 2 + 0.02)
                    tt = Vector((smps[i][1].y, -smps[i][1].x)).normalized() * 0.02
                    face_toward(mk, [(a_.x - tt.x, a_.y - tt.y, zf(a_) + 0.0045), (b_.x - tt.x, b_.y - tt.y, zf(b_) + 0.0045),
                                     (b_.x + tt.x, b_.y + tt.y, zf(b_) + 0.0045), (a_.x + tt.x, a_.y + tt.y, zf(a_) + 0.0045)],
                                "IW_Road_CrackSeal", (0, 0, 1))

    # paint (W§5): centre line, edge lines, coloured strip
    pz = lambda p: W.z(rid, p) + 0.008  # noqa: E731
    strip = r.get("strip")
    lines = []   # (offset, width, mat, dashed, mode)
    if r.get("centre_line") == "orange":
        lines.append((0.0, 0.15, "IW_Mark_Orange", False, "line"))
    elif r.get("centre_line") == "white":
        lines.append((0.0, 0.15, "IW_Mark_White", True, "line"))
    if r.get("edge_lines"):
        for sgn in (1, -1):
            o = sgn * (hw - 0.22)
            sw_ = r.get("sidewalk_left" if sgn > 0 else "sidewalk_right")
            if core and md is not None and sw_ and sw_.get("kerb_height", 0.15) > 0.05:
                o = sgn * (hw - APRON_W - 0.2)      # U1: edge line outside the L-gutter apron
            if strip and ((strip["side"] == "left") == (sgn > 0)):
                o = sgn * (hw - strip["width"] - 0.1)
            lines.append((o, 0.15, "IW_Mark_White", False, "edge"))
    if strip:
        sg = 1 if strip["side"] == "left" else -1
        col = "IW_Mark_Green" if strip["color"] == "green" else "IW_Mark_Ochre"
        lines.append((sg * (hw - strip["width"] / 2 - 0.02), strip["width"] - 0.04, col, False, "edge"))
    for off, wdt, mat, dashed, mode in lines:
        ok = []
        for smp in smps:
            p = pt(smp, off)
            good = not W.blocked(p, rid, mode) and not W.in_junction_or_zebra(p, rid)
            if dashed and (smp[2] % 10.0) > 5.0:
                good = False
            if rid == W.rw["crossing"]["road"] and abs(W.rail_d(p)) < RAIL_BED_HALF + 1.0:
                good = False
            ok.append(good)
        for i0, i1 in S.runs(ok):
            # U1 round 2 (review Streets 3): raised paint with side faces and a worn, chipped outline (wide strips wear less)
            paint_run(mk, smps[i0:i1 + 1], off - wdt / 2, off + wdt / 2, pz, mat, "%s:%s:%.2f:%d" % (rid, mat, off, i0),
                      worn=1.0 if wdt < 0.3 else 0.5)


# -------------------------------------------------------------------------------------------- U1 round 2: road paint with thickness
PAINT_T = 0.003            # thermoplastic paint 1.5-3 mm (RESEARCH 3.3): the side face; the top stays 8 mm over the road (decal order)
PAINT_STEP = 0.25          # outline resolution along a paint run


def _hn(seed, i):
    """Deterministic hash noise in [0, 1)."""
    return (wlib_hash("%s:%d" % (seed, i)) % 10007) / 10007.0


def _vnoise(seed, x):
    """Smooth 1D value noise in [0, 1) (cosine-interpolated lattice)."""
    i = math.floor(x)
    t = x - i
    t = (1 - math.cos(math.pi * t)) / 2
    return _hn(seed, i) * (1 - t) + _hn(seed, i + 1) * t


def paint_run(mk, path, o1, o2, zf, mat, seed, worn=1.0, cap_ends=True):
    """Paint strip between offsets o1 < o2 (left normal) along `path` = [(p2, left normal2, s)] (>= 2 samples): the top at zf(p)
    with a ragged, slightly eroded outline (smooth 0-8 mm erosion + a few chips 15-45 mm deep and 0.1-0.4 m long, deterministic per
    `seed`), and PAINT_T side faces on both long edges and the ends. UV of the top: u = offset (m), v = s (m)."""
    o1, o2 = min(o1, o2), max(o1, o2)
    wdt = o2 - o1
    s0, s1 = path[0][2], path[-1][2]
    n = max(1, int(math.ceil((s1 - s0) / PAINT_STEP)))
    ss = [s0 + (s1 - s0) * k / n for k in range(n + 1)]
    pts, j = [], 0
    for sv in ss:
        while j < len(path) - 2 and path[j + 1][2] < sv:
            j += 1
        a, b = path[j], path[j + 1]
        u = 0.0 if b[2] - a[2] < 1e-9 else (sv - a[2]) / (b[2] - a[2])
        u = max(0.0, min(1.0, u))
        pts.append((a[0].lerp(b[0], u), a[1].lerp(b[1], u), sv))
    # erosion per side: smooth wear + chips; never more than 30 % of the width per side
    cap = wdt * 0.3

    def erosion(side):
        e = [worn * 0.008 * _vnoise("%s%s" % (seed, side), sv / 0.7) for sv in ss]
        k = 1
        while k < len(ss) - 1:
            if _hn("%schip%s" % (seed, side), k) < 0.06 * worn:
                depth = 0.015 + 0.03 * _hn("%sdepth%s" % (seed, side), k)
                ln = 1 + int(_hn("%slen%s" % (seed, side), k) * 2)
                for q in range(k, min(len(ss) - 1, k + ln)):
                    e[q] += depth
                k += ln + 2
            k += 1
        return [min(cap, x) for x in e]
    eL, eR = erosion("L"), erosion("R")
    L_, R_ = [], []
    for (p, nn, sv), a, b in zip(pts, eL, eR):
        L_.append(p + nn * (o1 + a))
        R_.append(p + nn * (o2 - b))
    zs = [zf(p) for p, _, _ in pts]
    for k in range(n):
        mk.face([(L_[k].x, L_[k].y, zs[k]), (L_[k + 1].x, L_[k + 1].y, zs[k + 1]), (R_[k + 1].x, R_[k + 1].y, zs[k + 1]),
                 (R_[k].x, R_[k].y, zs[k])], mat, [(o1 + eL[k], ss[k]), (o1 + eL[k + 1], ss[k + 1]), (o2 - eR[k + 1], ss[k + 1]),
                                                   (o2 - eR[k], ss[k])])
        # side faces (outward), PAINT_T tall, foot 1 mm further out (rounded thermoplastic edge)
        for E, sgn, e_ in ((L_, -1, eL), (R_, 1, eR)):
            nn0, nn1 = pts[k][1], pts[k + 1][1]
            A, B = E[k], E[k + 1]
            Af, Bf = A + nn0 * (0.001 * sgn), B + nn1 * (0.001 * sgn)
            q = [(A.x, A.y, zs[k]), (Af.x, Af.y, zs[k] - PAINT_T), (Bf.x, Bf.y, zs[k + 1] - PAINT_T), (B.x, B.y, zs[k + 1])]
            uv = [(ss[k], 0.0), (ss[k], -PAINT_T), (ss[k + 1], -PAINT_T), (ss[k + 1], 0.0)]
            if sgn < 0:
                face_toward(mk, q, mat, (-nn0.x, -nn0.y, 0), uv)
            else:
                face_toward(mk, q, mat, (nn0.x, nn0.y, 0), uv)
    if cap_ends:
        for k, sg in ((0, -1), (n, 1)):
            t = Vector((pts[k][1].y, -pts[k][1].x)).normalized() * sg      # forward (left normal turned -90 deg), outward at each end
            A, B = L_[k], R_[k]
            q = [(A.x, A.y, zs[k]), (B.x, B.y, zs[k]), (B.x + t.x * 0.001, B.y + t.y * 0.001, zs[k] - PAINT_T),
                 (A.x + t.x * 0.001, A.y + t.y * 0.001, zs[k] - PAINT_T)]
            face_toward(mk, q, mat, (t.x, t.y, 0), [(o1, 0), (o2, 0), (o2, -PAINT_T), (o1, -PAINT_T)])


def paint_rect(mk, c, along, w, l, z, mat, seed, worn=1.0):
    """Rectangular paint block (zebra stripe, stop line, parking bay line) centred at c: length l along `along`, width w."""
    d = Vector(along).normalized()
    nl = Vector((-d.y, d.x))
    a = c - d * (l / 2)
    paint_run(mk, [(a, nl, 0.0), (a + d * l, nl, l)], -w / 2, w / 2, lambda p: z, mat, seed, worn)


def junction_pads(W, m):
    for j in W.L["junctions"]:
        rids = [r for r in j["roads"] if r in W.roads]
        if len(rids) < 2:
            continue
        R = max(W.roads[r]["width"] / 2 for r in rids) + 1.0
        z = max(W.tier(r) for r in rids) - 0.005
        c = v2(j["pos"])
        ring = [(c.x + R * math.cos(2 * math.pi * k / 24), c.y + R * math.sin(2 * math.pi * k / 24), z) for k in range(24)]
        m.face(ring, "IW_Road_Asphalt", None)


def road_text_quads(W, mk):
    """止まれ, 122, 県道2号, blue bicycle arrows, stop lines, zebras (W§2.2, W§5)."""
    for rid, r in W.roads.items():
        for mkd in r.get("markings", []):
            kind = mkd["kind"]
            c = v2(mkd["at"])
            f = S.heading_dir(mkd["facing"])
            right = Vector((f.y, -f.x))
            if kind == "stop_text":
                # 1.5 x 5.0 m (review 2026-12-09; elongated glyphs in the texture), upstream of the stop line (layout)
                w, l, mat = float(mkd.get("width", 1.5)), float(mkd.get("length", 5.0)), "IW_Mark_Tomare"
            elif kind == "route_text":
                if mkd.get("text") == "122":
                    w, l, mat = 1.8, 3.6, "IW_Mark_122"
                else:
                    w, l, mat = 1.5, 6.0, "IW_Mark_Pref2"
            elif kind == "bike_arrow":
                w, l, mat = 0.75, 2.0, "IW_Mark_BikeArrow"
            elif kind == "stop_line":
                w, l, mat = mkd.get("length", r["width"] / 2), 0.45, "IW_Mark_White"
            else:
                continue
            # keep paint off the level crossing: slide along the facing until clear of the track bed
            if rid == W.rw["crossing"]["road"]:
                need = RAIL_BED_HALF + 3.2 + l / 2
                step = f * 0.25 if abs(W.rail_d(c + f * 0.25)) > abs(W.rail_d(c)) else -f * 0.25
                for _ in range(80):
                    if abs(W.rail_d(c)) >= need:
                        break
                    c = c + step
            z = W.z(rid, c) + 0.008
            if mat == "IW_Mark_White":      # stop line: raised paint block, worn edges (U1 round 2)
                paint_rect(mk, c, right, l, w, z, mat, "stop:%s:%.1f:%.1f" % (rid, c.x, c.y))
                continue
            q = [c - right * w / 2 - f * l / 2, c + right * w / 2 - f * l / 2, c + right * w / 2 + f * l / 2, c - right * w / 2 + f * l / 2]
            mk.face([(p.x, p.y, z) for p in q], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
            # U1 round 2: the same cut-out glyphs 2.5 mm lower in a darker tint, so the letters read as a raised layer with an edge
            mk.face([(p.x, p.y, z - 0.0025) for p in q], mat + "_Side", [(0, 0), (1, 0), (1, 1), (0, 1)])
    # zebras: from junctions, plus road zebras no junction has
    zebras = []
    for j in W.L["junctions"]:
        for zb in j.get("zebras", []):
            zebras.append((v2(zb["a"]), v2(zb["b"]), zb.get("width", 4.0), zb.get("road")))
    for rid, r in W.roads.items():
        for mkd in r.get("markings", []):
            if mkd["kind"] != "zebra":
                continue
            c = v2(mkd["at"])
            if any(((a + b) / 2 - c).length < 1.5 for a, b, _, _ in zebras):
                continue
            f = S.heading_dir(mkd["facing"])
            right = Vector((f.y, -f.x))
            zebras.append((c - right * r["width"] / 2, c + right * r["width"] / 2, 4.0, rid))
    for a, b, wdt, rid in zebras:
        d = (b - a)
        L = d.length
        d.normalize()
        along = Vector((d.y, -d.x))
        nst = int(L / 0.9)
        st0 = (L - (nst * 0.9 - 0.45)) / 2
        z = (W.tier(rid) if rid in W.roads else 0.0) + 0.008
        for k in range(nst):
            s0 = st0 + k * 0.9
            cc = a + d * (s0 + 0.225)
            paint_rect(mk, cc, along, 0.45, wdt, z, "IW_Mark_White", "zebra:%.1f:%.1f:%d" % (a.x, a.y, k))


# -------------------------------------------------------------------------------------------- lots (W§4 I, W§3.6)
SOFT_LOTS = ("garden", "empty_lot", "vegetable_plot")


def build_lots(W, m, soft=None):
    LOT_MAT = {"coin_parking": "IW_Road_AsphaltLane", "car_park": "IW_Road_AsphaltLane", "plaza": "IW_Pave_PlazaStone",
               "empty_lot": "IW_Lot_Dirt", "vegetable_plot": "IW_Lot_Soil", "garden": "IW_Lot_Dirt",
               "building": "IW_Lot_Concrete", "railway_land": "IW_Lot_Dirt"}
    z = -0.06
    for lot in W.L["lots"]:
        if lot["use"] in SOFT_LOTS:
            continue          # soft ground (grass, dirt, soil) is the nature owner's Nature_Ground
        o = lot["outline"]
        mat = LOT_MAT.get(lot["use"], "IW_Lot_Dirt")
        if mat == "IW_Lot_Dirt" and soft is not None:
            soft.face([(p[0], p[1], z) for p in o], mat, None)
            continue
        zz = z + (0.005 if lot["use"] in ("plaza", "building") else 0.0)
        m.face([(p[0], p[1], zz) for p in o], mat, None)
        # bay lines (W§3.3 painted bays; coin parks with lock plates W§4 I)
        if lot["use"] in ("coin_parking", "car_park"):
            a, b, c, d = [v2(p) for p in o[:4]]
            rows = [(a, b, d)]
            if lot.get("bays", 0) > 20 or (lot["use"] == "car_park" and (d - a).length > 14):
                rows.append((c, d, b))     # second row along the opposite edge
            nb_total = lot.get("bays")
            for (p0, p1, pin) in rows:
                L = (p1 - p0).length
                t = (p1 - p0).normalized()
                inward = (pin - p0)
                inward = (inward - t * inward.dot(t)).normalized()
                nb = int(L // 2.5) if not nb_total else max(1, min(int(L // 2.4), int(math.ceil(nb_total / len(rows)))))
                wb = L / nb
                for k in range(nb + 1):
                    s = k * wb
                    s = min(max(s, 0.08), L - 0.08)
                    q0 = p0 + t * s + inward * 0.4
                    q1 = q0 + inward * 4.6
                    paint_rect(m, (q0 + q1) / 2, inward, 0.12, 4.6, zz + 0.008, "IW_Mark_White",
                               "bay:%s:%d:%d" % (lot["id"], rows.index((p0, p1, pin)), k), worn=0.6)


# -------------------------------------------------------------------------------------------- walls and fences
def seg_frames(poly):
    out = []
    for i in range(len(poly) - 1):
        a, b = v2(poly[i]), v2(poly[i + 1])
        L = (b - a).length
        if L < 1e-3:
            continue
        t = (b - a) / L
        out.append((a, b, t, Vector((-t.y, t.x)), L))
    return out


def slab(m, a, b, n, th, z0, z1, mat, s0=0.0, faces=("l", "r", "top", "ends"), top_mat=None):
    """Wall slab from a to b, thickness th (centred), between z0 and z1. UV u = s along (m), v = z (m)."""
    L = (b - a).length
    al, bl, ar, br = a + n * th / 2, b + n * th / 2, a - n * th / 2, b - n * th / 2
    if "r" in faces:
        m.face([(ar.x, ar.y, z0), (br.x, br.y, z0), (br.x, br.y, z1), (ar.x, ar.y, z1)], mat,
               [(s0, z0), (s0 + L, z0), (s0 + L, z1), (s0, z1)])
    if "l" in faces:
        m.face([(bl.x, bl.y, z0), (al.x, al.y, z0), (al.x, al.y, z1), (bl.x, bl.y, z1)], mat,
               [(-(s0 + L), z0), (-s0, z0), (-s0, z1), (-(s0 + L), z1)])
    if "top" in faces:
        m.face([(ar.x, ar.y, z1), (br.x, br.y, z1), (bl.x, bl.y, z1), (al.x, al.y, z1)], top_mat or mat, None)
    if "ends" in faces:
        m.face([(al.x, al.y, z0), (ar.x, ar.y, z0), (ar.x, ar.y, z1), (al.x, al.y, z1)], mat, None)
        m.face([(br.x, br.y, z0), (bl.x, bl.y, z0), (bl.x, bl.y, z1), (br.x, br.y, z1)], mat, None)


def screen(m, a, b, z0, z1, mat, u_scale=None, s0=0.0, offset=None):
    """Two-sided vertical sheet (cutout fences, boards, hoarding). u_scale: UV u = s / u_scale and v = (z-z0)/(z1-z0)
    (stretched textures); None: metres."""
    L = (b - a).length
    if offset is not None:
        a, b = a + offset, b + offset
    if u_scale:
        uv = [(s0 / u_scale, 0), ((s0 + L) / u_scale, 0), ((s0 + L) / u_scale, 1), (s0 / u_scale, 1)]
    else:
        uv = [(s0, z0), (s0 + L, z0), (s0 + L, z1), (s0, z1)]
    m.quad2((a.x, a.y, z0), (b.x, b.y, z0), (b.x, b.y, z1), (a.x, a.y, z1), mat, uv, two_sided=True)


def posts_along(poly, spacing):
    out = []
    fr = seg_frames(poly)
    for a, b, t, n, L in fr:
        k = int(math.ceil(L / spacing))
        for i in range(k):
            out.append((a + t * (L * i / k), t, n))
    if fr:
        a, b, t, n, L = fr[-1]
        out.append((b, t, n))
    return out


WALL_Z0 = 0.06          # top of the concrete footing / base course (U1); block courses of 0.2 m start here


def block_wall(W, m, md, frames, bh, wall, pierced, w):
    """U1 block wall (RESEARCH 2.3): concrete footing (base course) 50 mm proud each side with chamfered top, 390 x 190 blocks on the
    400 x 200 module with recessed horizontal joints as geometry (4 mm, vertical joints by texture + normal map), an optional pierced
    decorative row with real webs, capping 25 mm wider each side with chamfers and a shadowing underside, buttresses (控壁) every
    3.4 m on the side away from the road when the wall is over 1.2 m, and contact-shadow decals at the foot (md, no collider)."""
    t = 0.15 if bh > 1.0 else 0.12
    zc = WALL_Z0
    ncourse = max(1, int(round((bh - zc) / 0.2)))
    bh = zc + 0.2 * ncourse
    s0 = 0.0
    for a, b, tt, n, L in frames:
        rz = math.atan2(tt.y, tt.x)
        F = lambda s_, o, z: (a.x + tt.x * s_ + n.x * o, a.y + tt.y * s_ + n.y * o, z)  # noqa: E731
        fa, fb = (F(0, 0, 0), (n.x, n.y)), (F(L, 0, 0), (n.x, n.y))
        hb = t / 2 + 0.05
        m.sweep(fa, fb, [(-hb, -0.08), (hb, -0.08), (hb, zc - 0.012), (hb - 0.012, zc), (-hb + 0.012, zc), (-hb, zc - 0.012)],
                ["IW_Kerb_Concrete"] * 6, caps=(True, True))
        # courses: block face + recessed joint groove on both faces
        for side in (1, -1):
            o_f, o_g = side * t / 2, side * (t / 2 - 0.004)
            for k in range(ncourse):
                z0, z1 = zc + 0.2 * k, zc + 0.2 * (k + 1)
                if pierced and k == ncourse - 2:
                    continue
                zf0 = z0 + (0.005 if k > 0 else 0.0)
                zf1 = z1 - (0.005 if k < ncourse - 1 else 0.0)
                q = [F(0, o_f, zf0), F(L, o_f, zf0), F(L, o_f, zf1), F(0, o_f, zf1)]
                uv = [(s0 * side, zf0 - zc), ((s0 + L) * side, zf0 - zc), ((s0 + L) * side, zf1 - zc), (s0 * side, zf1 - zc)]
                face_toward(m, q, wall, (n.x * side, n.y * side, 0), uvs=uv)
                if k < ncourse - 1 and not (pierced and k + 1 == ncourse - 2):
                    zj0, zj1 = z1 - 0.005, z1 + 0.005
                    face_toward(m, [F(0, o_g, zj0), F(L, o_g, zj0), F(L, o_g, zj1), F(0, o_g, zj1)], "IW_Wall_Mortar", (n.x * side, n.y * side, 0))
                    face_toward(m, [F(0, o_g, zj0), F(L, o_g, zj0), F(L, o_f, zj0), F(0, o_f, zj0)], wall, (0, 0, 1))
                    face_toward(m, [F(0, o_g, zj1), F(L, o_g, zj1), F(L, o_f, zj1), F(0, o_f, zj1)], wall, (0, 0, -1))
        for s_end, want in ((0.0, -1), (L, 1)):
            face_toward(m, [F(s_end, -t / 2, zc), F(s_end, t / 2, zc), F(s_end, t / 2, bh), F(s_end, -t / 2, bh)], wall,
                        (tt.x * want, tt.y * want, 0))
        if pierced:
            zp0, zp1 = zc + 0.2 * (ncourse - 2), zc + 0.2 * (ncourse - 1)
            for sg in (1, -1):
                o = n * (sg * t / 2)
                m.quad2((a.x + o.x, a.y + o.y, zp0), (b.x + o.x, b.y + o.y, zp0), (b.x + o.x, b.y + o.y, zp1),
                        (a.x + o.x, a.y + o.y, zp1), "IW_Wall_BlockPierced",
                        [(s0 / 1.6, 0), ((s0 + L) / 1.6, 0), ((s0 + L) / 1.6, 1), (s0 / 1.6, 1)], two_sided=True)
            face_toward(m, [F(0, -t / 2, zp0), F(L, -t / 2, zp0), F(L, t / 2, zp0), F(0, t / 2, zp0)], wall, (0, 0, 1))
            face_toward(m, [F(0, -t / 2, zp1), F(L, -t / 2, zp1), F(L, t / 2, zp1), F(0, t / 2, zp1)], wall, (0, 0, -1))
            k0 = int(math.ceil(s0 / 0.4 - 1e-6))
            sx = k0 * 0.4 - s0
            while sx <= L + 1e-6:
                c = a + tt * sx
                m.box((c.x, c.y, (zp0 + zp1) / 2), (0.02, t - 0.004, zp1 - zp0), wall, rot_z=rz)
                sx += 0.4
        # capping (笠木): 0.6 m pieces, 6 mm joints, 25 mm overhang each side, chamfered top
        hc = t / 2 + 0.025
        cap = [(-hc, bh), (hc, bh), (hc, bh + 0.042), (hc - 0.014, bh + 0.06), (-hc + 0.014, bh + 0.06), (-hc, bh + 0.042)]
        face_toward(m, [F(0, -t / 2, bh), F(L, -t / 2, bh), F(L, t / 2, bh), F(0, t / 2, bh)], "IW_Wall_Mortar", (0, 0, 1))
        for ua, ub in units(0.0, L):
            ga = ua + (0.003 if ua > 0 else 0.0)
            gb = ub - (0.003 if ub < L - 1e-6 else 0.0)
            m.sweep((F(ga, 0, 0), (n.x, n.y)), (F(gb, 0, 0), (n.x, n.y)), cap, ["IW_Kerb_Concrete"] * 6, caps=(True, True))
        # buttresses on the side away from the nearest road, every 3.4 m (wall over 1.2 m)
        if bh > 1.2:
            side = -nearest_road_side(W, (a + b) / 2, n)
            nb = int(L // 3.4)
            for k in range(1, nb + 1):
                sb = L * k / (nb + 1) if L / (nb + 1) <= 3.4 else 3.4 * k
                c = a + tt * sb + n * (side * (t / 2 + 0.2))
                hbut = bh - 0.2
                m.box((c.x, c.y, (zc + hbut) / 2), (0.19, 0.4, hbut - zc), wall, rot_z=rz,
                      mats={"top": "IW_Kerb_Concrete"})
                cf = a + tt * sb + n * (side * (t / 2 + 0.22))
                m.box((cf.x, cf.y, (zc - 0.08) / 2), (0.29, 0.44, zc + 0.08), "IW_Kerb_Concrete", rot_z=rz)
        # contact shadow at the foot: sloped decal from the footing edge (z 0.03) 0.35 m out to z -0.07, alpha fades outwards
        for side in (1, -1):
            o0, o1 = side * (hb + 0.002), side * (hb + 0.35)
            q = [F(0, o0, 0.03), F(L, o0, 0.03), F(L, o1, -0.07), F(0, o1, -0.07)]
            face_toward(md, q, "IW_Contact_Shadow", (0, 0, 1), uvs=[(s0 / 2, 0), ((s0 + L) / 2, 0), ((s0 + L) / 2, 1), (s0 / 2, 1)])
        s0 += L


def build_wall(W, m, w, md=None):
    kind, h = w["kind"], w["height"]
    poly = w["polyline"]
    frames = seg_frames(poly)
    s0 = 0.0
    if kind in ("block", "block_fence"):
        bh = w.get("block_height", h) if kind == "block_fence" else h
        wall = "IW_Wall_BlockRusty" if "rusty" in (w.get("note", "") + w["id"]) else "IW_Wall_Block"
        pierced = kind == "block" and bh >= 1.2
        block_wall(W, m, md, frames, bh, wall, pierced, w)
        if kind == "block_fence":
            fh = w.get("fence_height", h - bh)
            bh = WALL_Z0 + 0.2 * max(1, int(round((bh - WALL_Z0) / 0.2)))
            z0 = bh + 0.06
            s0 = 0.0
            for a, b, t, n, L in frames:
                screen(m, a, b, z0, z0 + fh, "IW_Fence_SteelBars", 1.2, s0)
                slab(m, a, b, n, 0.04, z0 + fh - 0.04, z0 + fh, "IW_Steel_Black", s0)
                s0 += L
            for p, t, n in posts_along(poly, 2.0):
                m.box((p.x, p.y, z0 + fh / 2), (0.05, 0.05, fh), "IW_Steel_Black", rot_z=math.atan2(t.y, t.x))
    elif kind == "chainlink":
        for a, b, t, n, L in frames:
            screen(m, a, b, 0.0, h, "IW_Fence_ChainLink", None, s0)
            m.cyl((a.x, a.y, h), (b.x, b.y, h), 0.025, 4, "IW_Steel_Galv", cap1=False)
            s0 += L
        for p, t, n in posts_along(poly, 2.5):
            m.cyl((p.x, p.y, -0.05), (p.x, p.y, h + 0.05), 0.03, 5, "IW_Steel_Galv")
    elif kind == "board":
        # low weathered board fence along the railway (W§3.5): posts, two rails, boards
        for a, b, t, n, L in frames:
            screen(m, a, b, 0.05, h, "IW_Fence_Board", 1.2, s0)
            for z in (0.3, h - 0.25):
                o = n * 0.04
                slab(m, a + o, b + o, n, 0.03, z, z + 0.08, "IW_Fence_Board", s0, faces=("l", "r", "top"))
            s0 += L
        for p, t, n in posts_along(poly, 1.8):
            m.box((p.x + n.x * 0.07, p.y + n.y * 0.07, (h + 0.1) / 2 - 0.05), (0.09, 0.09, h + 0.1), "IW_Fence_Board",
                  rot_z=math.atan2(t.y, t.x))
    elif kind == "guardrail":
        # black steel pedestrian guard fence along the mound wall foot (W§3.5)
        mat = "IW_Steel_Black" if w.get("color", "black") == "black" else "IW_Steel_Galv"
        for a, b, t, n, L in frames:
            for z in (0.45, h):
                m.cyl((a.x, a.y, z), (b.x, b.y, z), 0.035, 6, mat, cap1=False)
        for p, t, n in posts_along(poly, 2.0):
            m.cyl((p.x, p.y, -0.05), (p.x, p.y, h + 0.03), 0.04, 6, mat)
    elif kind == "steel_fence":
        mat = "IW_Steel_Black"
        for a, b, t, n, L in frames:
            screen(m, a, b, 0.05, h, "IW_Fence_SteelBars", 1.2, s0)
            for z in (0.05, h - 0.03):
                slab(m, a, b, n, 0.04, z, z + 0.04, mat, s0)
            s0 += L
        for p, t, n in posts_along(poly, 2.0):
            m.box((p.x, p.y, h / 2), (0.05, 0.05, h + 0.02), mat, rot_z=math.atan2(t.y, t.x))
    elif kind == "low_stone":
        for a, b, t, n, L in frames:
            slab(m, a, b, n, 0.35, -0.05, h, "IW_Stone_DarkGrey", s0)
            s0 += L
        # name plates (W§3.6) on the street side, middle of the wall
        a, b, t, n, L = frames[len(frames) // 2]
        mid = (a + b) / 2
        side = 1 if nearest_road_side(W, mid, n) > 0 else -1
        nn = n * side
        c = mid + nn * 0.178
        right = Vector((nn.y, -nn.x)) * -1
        for txt in w.get("plates", [])[:1]:
            m.panel((c.x, c.y, h * 0.55), (right.x, right.y, 0), (0, 0, 1), 1.6, 0.3, "IW_Sign_MuseumPlate", depth=0.0)
    elif kind == "hoarding":
        build_hoarding(m, poly, h)


def nearest_road_side(W, p, n):
    best, side = 1e9, 1
    for r in W.roads.values():
        d = S.dist_to_polyline(p, r["polyline"])
        if d < best:
            best = d
            side = 1 if S.dist_to_polyline(p + n * 1.0, r["polyline"]) < d else -1
    return side


def build_hoarding(m, poly, h):
    s0 = 0.0
    for a, b, t, n, L in seg_frames(poly):
        np_ = max(1, int(round(L / 3.0)))
        for k in range(np_):
            p0, p1 = a + t * (L * k / np_), a + t * (L * (k + 1) / np_)
            screen(m, p0, p1, 0.0, h, "IW_Hoarding", (L / np_), 0.0)
        for k in range(np_ + 1):
            p = a + t * (L * k / np_) - n * 0.08
            m.box((p.x, p.y, h / 2), (0.06, 0.06, h), "IW_Steel_Galv", rot_z=math.atan2(t.y, t.x))
        s0 += L


def build_barrier(m, poly):
    """Road-closed barrier (W§2.3 natural boundary): two A-frame stands, a red-white bar, a 通行止め sign."""
    for a, b, t, n, L in seg_frames(poly):
        for q in (a + t * 0.3, b - t * 0.3):
            for sg in (1, -1):
                p0 = q + n * (0.25 * sg)
                m.cyl((p0.x, p0.y, 0.0), (q.x, q.y, 0.85), 0.025, 4, "IW_Steel_Galv")
        mid = (a + b) / 2
        for z in (0.75, 0.35):
            m.box((mid.x, mid.y, z), (L - 0.4, 0.03, 0.15), "IW_Stripe_RW", rot_z=math.atan2(t.y, t.x))
        right = t
        m.panel((mid.x - n.x * 0.03, mid.y - n.y * 0.03, 1.1), (right.x, right.y, 0), (0, 0, 1), 0.9, 0.45,
                "IW_Sign_RoadClosed", depth=0.01)
        m.cyl((mid.x, mid.y, 0.0), (mid.x, mid.y, 0.9), 0.025, 4, "IW_Steel_Galv")


# -------------------------------------------------------------------------------------------- railway (W§3.5, W§5)
def build_railway(W, m, trk, cat):
    rw = W.rw
    a, b = v2(rw["polyline"][0]), v2(rw["polyline"][-1])
    t, n = W.rail_t, W.rail_n
    Ltot = (b - a).length
    sp = rw.get("track_spacing", 3.8)
    gauge = rw.get("gauge", 1.067)
    cr = rw["crossing"]
    s_cr = (v2(cr["pos"]) - a).dot(t)
    road = W.roads[cr["road"]]
    cut = road["width"] / 2 + 1.0
    zb = 0.05

    def P(s, o, z):
        q = a + t * s + n * o
        return (q.x, q.y, z)
    # ballast bed: crest +-3.6 m, shoulders to +-4.6 m; split at the crossing; 25 m pieces
    pieces = []
    s = 0.0
    for s1 in [s_cr - cut, s_cr + cut, Ltot]:
        pass
    segs = [(0.0, s_cr - cut), (s_cr + cut, Ltot)]
    for s0, s1 in segs:
        k = max(1, int((s1 - s0) / 25))
        for i in range(k):
            sa, sb2 = s0 + (s1 - s0) * i / k, s0 + (s1 - s0) * (i + 1) / k
            prof = [(-4.6, -0.08), (-RAIL_BED_HALF, zb), (RAIL_BED_HALF, zb), (4.6, -0.08)]
            for j in range(3):
                o0, z0 = prof[j]
                o1, z1 = prof[j + 1]
                m.face([P(sa, o0, z0), P(sb2, o0, z0), P(sb2, o1, z1), P(sa, o1, z1)][::-1] if False else
                       [P(sa, o1, z1), P(sb2, o1, z1), P(sb2, o0, z0), P(sa, o0, z0)], "IW_Rail_Ballast",
                       [(o1, sa), (o1, sb2), (o0, sb2), (o0, sa)])
            # bed ends at the crossing
        for s_end, sgn in ((s0, -1), (s1, 1)):
            if 1.0 < s_end < Ltot - 1.0:
                ring = [P(s_end, -4.6, -0.08), P(s_end, -RAIL_BED_HALF, zb), P(s_end, RAIL_BED_HALF, zb), P(s_end, 4.6, -0.08)]
                m.face(ring if sgn > 0 else ring[::-1], "IW_Rail_Ballast", None)
    m = trk
    # sleepers (concrete, every 0.6 m) and rails (rust-brown sides, bright head)
    zs0, zs1 = 0.0, 0.14
    zr1 = RAIL_TOP
    for tc in (-sp / 2, sp / 2):
        s = 0.3
        while s < Ltot - 0.3:
            if abs(s - s_cr) > cut:
                c = a + t * s + n * tc
                m.box((c.x, c.y, (zs0 + zs1) / 2), (2.0, 0.2, zs1 - zs0), "IW_Rail_Sleeper", rot_z=math.atan2(n.y, n.x))
            s += 0.6
        for rs in (-gauge / 2, gauge / 2):
            o = tc + rs
            k = int(Ltot / 40) + 1
            for i in range(k):
                sa, sb2 = Ltot * i / k, Ltot * (i + 1) / k
                # web/foot (rusty) and head (polished)
                for oo, z0, z1, mat, wd in ((o, zs1, zr1 - 0.04, "IW_Rail_Steel", 0.07), (o, zr1 - 0.04, zr1, "IW_Rail_Head", 0.065)):
                    hw = wd / 2
                    m.face([P(sa, oo - hw, z0), P(sb2, oo - hw, z0), P(sb2, oo - hw, z1), P(sa, oo - hw, z1)][::-1],
                           mat, None)
                    m.face([P(sa, oo + hw, z0), P(sb2, oo + hw, z0), P(sb2, oo + hw, z1), P(sa, oo + hw, z1)], mat, None)
                    m.face([P(sa, oo - hw, z1), P(sb2, oo - hw, z1), P(sb2, oo + hw, z1), P(sa, oo + hw, z1)][::-1]
                           if False else [P(sa, oo + hw, z1), P(sb2, oo + hw, z1), P(sb2, oo - hw, z1), P(sa, oo - hw, z1)],
                           mat, None)
    # level crossing panels between and beside the rails (W§3.5), at rail-head height
    for o0, o1 in ((-RAIL_BED_HALF, -sp / 2 - gauge / 2 - 0.05), (-sp / 2 - gauge / 2 + 0.05, -sp / 2 + gauge / 2 - 0.05),
                   (-sp / 2 + gauge / 2 + 0.05, sp / 2 - gauge / 2 - 0.05), (sp / 2 - gauge / 2 + 0.05, sp / 2 + gauge / 2 - 0.05),
                   (sp / 2 + gauge / 2 + 0.05, RAIL_BED_HALF)):
        sa, sb2 = s_cr - cut, s_cr + cut
        m.face([P(sa, o1, zr1 - 0.005), P(sb2, o1, zr1 - 0.005), P(sb2, o0, zr1 - 0.005), P(sa, o0, zr1 - 0.005)],
               "IW_Rail_CrossingPanel", [(o1, sa), (o1, sb2), (o0, sb2), (o0, sa)])
    for sg in (-1, 1):
        s_e = s_cr + sg * cut
        m.face([P(s_e, RAIL_BED_HALF, -0.08), P(s_e, -RAIL_BED_HALF, -0.08), P(s_e, -RAIL_BED_HALF, zr1), P(s_e, RAIL_BED_HALF, zr1)]
               if sg > 0 else [P(s_e, -RAIL_BED_HALF, -0.08), P(s_e, RAIL_BED_HALF, -0.08), P(s_e, RAIL_BED_HALF, zr1),
                               P(s_e, -RAIL_BED_HALF, zr1)], "IW_Rail_CrossingPanel", None)
    # catenary: portals every 50 m (steel masts both sides + beam), contact and messenger wires per track (W§5)
    every = rw.get("catenary_masts_every", 50.0)
    k = int(Ltot / every)
    mast_s = [Ltot * i / k for i in range(k + 1)]
    mast_s = [s if abs(s - s_cr) > cut + 2 else s_cr + cut + 3 for s in mast_s]
    for s in mast_s:
        for o in (-sp / 2 - 2.6, sp / 2 + 2.6):
            c = a + t * s + n * o
            m.box((c.x, c.y, 3.9), (0.22, 0.22, 7.8), "IW_Rail_Mast", rot_z=math.atan2(t.y, t.x))
        p0, p1 = a + t * s + n * (-sp / 2 - 2.6), a + t * s + n * (sp / 2 + 2.6)
        mid = (p0 + p1) / 2
        m.box((mid.x, mid.y, 7.5), ((p1 - p0).length + 0.3, 0.18, 0.3), "IW_Rail_Mast", rot_z=math.atan2(n.y, n.x))
        for tc in (-sp / 2, sp / 2):
            c = a + t * s + n * tc
            m.cyl((c.x, c.y, 7.35), (c.x, c.y, 5.2), 0.02, 4, "IW_Rail_Mast")
    for tc in (-sp / 2, sp / 2):
        for i in range(len(mast_s) - 1):
            sa, sb2 = mast_s[i], mast_s[i + 1]
            cat.tube([P(sa, tc, 5.15), P(sb2, tc, 5.15)], 0.012, 3, "IW_Rail_Wire")
            pts = []
            for j in range(9):
                u = j / 8
                pts.append(P(sa + (sb2 - sa) * u, tc, 6.4 - 0.9 * 4 * u * (1 - u)))
            cat.tube(pts, 0.012, 3, "IW_Rail_Wire")
        # feeder on the mast tops
    for o in (-sp / 2 - 2.6, sp / 2 + 2.6):
        for i in range(len(mast_s) - 1):
            sa, sb2 = mast_s[i], mast_s[i + 1]
            pts = [P(sa + (sb2 - sa) * j / 6, o, 7.8 - 0.8 * 4 * (j / 6) * (1 - j / 6)) for j in range(7)]
            cat.tube(pts, 0.015, 3, "IW_Rail_Wire")


# -------------------------------------------------------------------------------------------- poles, wires, lamps (W§5)
def pole_frame(p):
    pos = v2(p["pos"])
    f = S.heading_dir(p.get("facing", 0.0))
    return pos, f, Vector((f.y, -f.x))


ARM_OFFS = (-0.8, -0.3, 0.8)
# U1 (RESEARCH 2.8): concrete distribution pole, taper 1/75 (top 0.19 m, ground 0.19 + h/75), HV crossarms (75 x 75 steel angle
# 1.9 m) 0.45 m under the top and 0.75 m apart with three pin insulators, LV rack on the road side under the arms, pole
# transformer(s) on the house side, telecom bundles on a short comms bracket at 6.7 / 6.4 m, step bolts from about 2 m.
ARM_TOP = 0.45
ARM_STEP = 0.75
INS_TOP = 0.165            # wire groove height above the arm top (pin insulator)
TEL_Z = (6.7, 6.4)         # comms attachment heights (TEPCO: 6.4 / 6.7 m)
# U1 round 2 (review Streets 1, wires through buildings): per-pole routing state, filled by route_plan() before the poles and wires
# are built. ARM_SHIFT: offset crossarm (片出し) along f where a centred arm would reach into a building; TEL_UP: comms brackets
# raised to 7.0 / 6.7 m (TEPCO protection-comms height) where a telecom bundle would clip an eave.
ARM_SHIFT = {}
TEL_UP = {}
TEL_OUT = {}               # comms attachment projection along f (m): -0.16 house-side bracket (default), +0.16 road-side bracket,
                           # +0.9 road-side comms arm (TEPCO comms crossarm projection 0.9 m) where the bundle would run along a facade
OBST = None                # Obstacles of the current build (route_plan sets it)
ROUTED = set()             # ids of the pole-to-pole spans that keep at least one cable after routing (guy_plan uses them)
REROUTES = []              # extra pole-to-pole spans added by route_plan for poles whose only span was dropped


def pole_r(p, z):
    """Pole radius at height z (U1: taper 1/75, top diameter 0.19 m)."""
    h = p["height"]
    rg, rt = (0.19 + h / 75.0) / 2, 0.095
    return rg + (rt - rg) * max(0.0, min(h, z)) / h


def pole_hash(p, tag=""):
    return wlib_hash(p["id"] + tag)


def wlib_hash(s):
    h = 2166136261
    for ch in s.encode("utf-8"):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def arm_z(p, k):
    return p["height"] - ARM_TOP - ARM_STEP * k


def arm_side(p):
    """The crossarms sit on the pole face (not through it): their centre line is this far along -r."""
    return pole_r(p, p["height"] - ARM_TOP) + 0.045


def pole_slot(p, cat, j):
    """Cable attachment point: cat 'hv' (j = 3 * arm + insulator), 'lv' (LV rack spool j), 'tel' (comms bundle slot j)."""
    pos, f, r = pole_frame(p)
    if cat == "hv":
        k, i = divmod(j, 3)
        k = min(k, p["crossarms"] - 1)
        q = pos + f * (ARM_OFFS[i] + ARM_SHIFT.get(p["id"], 0.0)) - r * arm_side(p)
        return (q.x, q.y, arm_z(p, k) + INS_TOP)
    if cat == "lv":
        z = lv_z(p) - 0.25 * min(j, 2)
        q = pos + f * (pole_r(p, z) + 0.2)
        return (q.x, q.y, z)
    g, i = divmod(j, 4)
    z = TEL_Z[min(g, 1)] + TEL_UP.get(p["id"], 0.0) - 0.04 * (i % 2)
    out = TEL_OUT.get(p["id"], -0.16)
    q = pos + f * math.copysign(pole_r(p, z) + abs(out), out) + r * (-0.09 + 0.06 * i)
    return (q.x, q.y, z)


def lv_z(p):
    return arm_z(p, p["crossarms"] - 1) - 1.25


def pole_slots(p):
    """Every attachment point of a pole (kept for callers: HV insulators, then LV spools, then telecom slots)."""
    return ([pole_slot(p, "hv", j) for j in range(3 * p["crossarms"])] + [pole_slot(p, "lv", j) for j in range(3)] +
            [pole_slot(p, "tel", j) for j in range(8)])


def low_slot(p):
    """Service drops leave from the lowest LV spool."""
    return pole_slot(p, "lv", 2)


def pin_insulator(m, x, y, z, mat="IW_Pole_Porcelain"):
    """6.6 kV pin insulator on its steel pin (U1): two sheds, groove at INS_TOP."""
    m.lathe((x, y, z), [(0.011, 0.0), (0.011, 0.035), (0.068, 0.06), (0.038, 0.085), (0.056, 0.118), (0.03, 0.14), (0.042, 0.158),
                        (0.001, 0.18)], 7, mat, mats=["IW_Steel_Galv"] + [mat] * 6, cap_top=False)


def build_poles(W, m, md):
    """U1: shafts and guard sleeves into m (colliders); everything else into md (`..._detail`, no collider)."""
    plates = {}
    import json
    cp = os.path.join(wlib.REPO, "Assets", "Iwatsuki", "Art", "Textures", "Streets_PolePlates", "Streets_PolePlates_cells.json")
    if os.path.exists(cp):
        plates = json.load(open(cp, encoding="utf-8"))["cells"]

    def cell_uv(k):
        cx, cy = k % 16, k // 16
        return (cx / 16 + 0.002, 1 - (cy + 1) / 4 + 0.002, (cx + 1) / 16 - 0.002, 1 - cy / 4 - 0.002)
    guys = guy_plan(W)
    for p in W.L["poles"]:
        pos, f, r = pole_frame(p)
        h = p["height"]
        hs = pole_hash(p)
        R = lambda z: pole_r(p, z)  # noqa: E731
        # shaft: 14-sided taper + a domed top plug
        m.lathe((pos.x, pos.y, -0.1), [(R(0), 0.0), (R(h), h + 0.1), (R(h) * 0.85, h + 0.13), (0.045, h + 0.16)], 14,
                "IW_Pole_Concrete", cap_top=True)
        if p.get("guard_sleeve"):
            z0, z1 = 0.3, 1.9
            m.lathe((pos.x, pos.y, 0.0), [(R(z0), z0), (R(z0) + 0.007, z0), (R(z1) + 0.007, z1), (R(z1), z1)], 14, "IW_Stripe_YB",
                    cap_top=False)
        # step bolts (足場ボルト): alternating at 0.45 m on the two faces across the line, from 1.8-2.6 m to 1 m under the top
        z = 1.8 + 0.8 * ((hs % 97) / 96.0)
        k = 0
        while z < h - 1.0:
            sg = 1 if k % 2 == 0 else -1
            d = r * sg
            a0 = pos + d * (R(z) - 0.01)
            a1 = pos + d * (R(z) + 0.19)
            if OBST is not None and OBST.inside_any((a1.x + d.x * 0.02, a1.y + d.y * 0.02, z + 0.03), 0.06):
                z += 0.45      # round 2: no step bolt into a wall next to the pole
                k += 1
                continue
            md.tube([(a0.x, a0.y, z), (a1.x, a1.y, z), (a1.x + d.x * 0.02, a1.y + d.y * 0.02, z + 0.05)], 0.009, 4, "IW_Steel_Galv")
            z += 0.45
            k += 1
        # crossarms: L-angle steel 75 x 75 x 6, 1.9 m, on the pole face (-r), band, two braces, three pin insulators
        side = arm_side(p)
        rz = math.atan2(f.y, f.x)
        for k in range(p["crossarms"]):
            za = arm_z(p, k)
            c = pos - r * side + f * ARM_SHIFT.get(p["id"], 0.0)
            md.box((c.x, c.y, za - 0.003), (1.9, 0.075, 0.006), "IW_Pole_Steel", rot_z=rz, bottom=True)
            cv = c - r * 0.0345
            md.box((cv.x, cv.y, za - 0.0375), (1.9, 0.006, 0.075), "IW_Pole_Steel", rot_z=rz, bottom=True)
            md.lathe((pos.x, pos.y, za - 0.1), [(R(za) + 0.008, 0.0), (R(za) + 0.008, 0.07)], 10, "IW_Pole_Steel", cap_top=False)
            for o in (-0.55, 0.55):
                q = c + f * o
                md.tube([(q.x, q.y, za - 0.07), (pos.x - r.x * (R(za - 0.6) + 0.01), pos.y - r.y * (R(za - 0.6) + 0.01), za - 0.6)],
                        0.011, 4, "IW_Pole_Steel")
            for i, o in enumerate(ARM_OFFS):
                q = c + f * o
                if k == 2:   # third arm: taller line-post insulators
                    md.lathe((q.x, q.y, za), [(0.03, 0.0), (0.05, 0.05), (0.033, 0.07), (0.05, 0.095), (0.033, 0.115), (0.045, 0.14),
                                              (0.03, 0.155), (0.001, 0.18)], 7, "IW_Pole_Porcelain", cap_top=False)
                else:
                    pin_insulator(md, q.x, q.y, za)
        # LV rack (低圧ラック) on the road side: flat bar on two bands, three spool insulators
        zl = lv_z(p)
        rb = pos + f * (R(zl) + 0.12)
        md.box((rb.x, rb.y, zl - 0.2), (0.012, 0.05, 0.8), "IW_Pole_Steel", rot_z=rz)
        for zz in (zl + 0.12, zl - 0.52):
            md.lathe((pos.x, pos.y, zz - 0.025), [(R(zz) + 0.006, 0.0), (R(zz) + 0.006, 0.05)], 10, "IW_Pole_Steel", cap_top=False)
            q0 = pos + f * R(zz)
            md.box(((q0.x + rb.x) / 2, (q0.y + rb.y) / 2, zz), (0.13, 0.04, 0.012), "IW_Pole_Steel", rot_z=rz)
        for j in range(3):
            zs = zl - 0.25 * j
            q = pos + f * (R(zs) + 0.2)
            md.lathe((q.x - r.x * 0.03, q.y - r.y * 0.03, zs), [(0.035, 0.0), (0.045, 0.012), (0.03, 0.03), (0.045, 0.048), (0.035, 0.06)],
                     8, "IW_Pole_Porcelain", axis=(r.x, r.y, 0), cap_top=True, cap_bottom=True)
            md.box(((q.x + rb.x) / 2, (q.y + rb.y) / 2, zs - 0.035), (0.09, 0.012, 0.01), "IW_Pole_Steel", rot_z=rz)
        # comms brackets for the telecom bundles (house side)
        tout = TEL_OUT.get(p["id"], -0.16)
        ts = 1 if tout > 0 else -1
        for zt in (z_ + TEL_UP.get(p["id"], 0.0) for z_ in TEL_Z):
            md.lathe((pos.x, pos.y, zt - 0.06), [(R(zt) + 0.007, 0.0), (R(zt) + 0.007, 0.06)], 10, "IW_Pole_Steel", cap_top=False)
            if abs(tout) < 0.5:
                q = pos + f * ts * (R(zt) + 0.08)
                md.box((q.x, q.y, zt - 0.03), (0.16, 0.36, 0.05), "IW_Pole_Steel", rot_z=rz)
            else:   # comms arm: 50 x 50 angle out to the bundle, cross plate at the end, flat brace down to the pole
                L_ = abs(tout) + 0.1
                q = pos + f * ts * (R(zt) + L_ / 2)
                md.box((q.x, q.y, zt - 0.055), (L_, 0.05, 0.05), "IW_Pole_Steel", rot_z=rz)
                q = pos + f * ts * (R(zt) + abs(tout))
                md.box((q.x, q.y, zt - 0.03), (0.06, 0.36, 0.03), "IW_Pole_Steel", rot_z=rz)
                qb = pos + f * ts * (R(zt) + abs(tout) * 0.7)
                q0 = pos + f * ts * (R(zt - 0.45) + 0.01)
                md.tube([(qb.x, qb.y, zt - 0.08), (q0.x, q0.y, zt - 0.45)], 0.01, 4, "IW_Pole_Steel")
        # slack coil (余長) on some poles: a 1 m loop under the lower comms bracket
        if hs % 4 == 1:
            cc = pos + f * ts * (R(5.9) + 0.2)
            ring = [(cc.x + r.x * 0.45 * math.cos(2 * math.pi * i / 12), cc.y + r.y * 0.45 * math.cos(2 * math.pi * i / 12),
                     5.85 + 0.45 * math.sin(2 * math.pi * i / 12)) for i in range(13)]
            if OBST is None or not any(OBST.inside_any(q, 0.06) for q in ring):
                md.tube(ring, 0.014, 4, "IW_Wire_Telecom")
        if p.get("transformer"):
            pole_transformer(p, md, two=(hs % 3 == 0), fins=(hs % 2 == 0))
        # plates on the road side: number plate (1.75 m) and blue address plate (2.45 m) from the atlas, with steel straps
        for txt, zc, (pw, ph) in zip(sorted(p.get("plates", []), key=lambda s: "丁目" in s), (1.75, 2.45), ((0.11, 0.40), (0.14, 0.46))):
            key = txt if "丁目" in txt else p["id"]
            if key not in plates:
                continue
            q = pos + f * (R(zc) + 0.012)
            md.panel((q.x, q.y, zc), (-r.x, -r.y, 0), (0, 0, 1), pw, ph, "IW_Pole_Plates", depth=0.006, uv=cell_uv(plates[key]))
            for zb in (zc + ph / 2 - 0.05, zc - ph / 2 + 0.05):
                md.lathe((pos.x, pos.y, zb - 0.01), [(R(zb) + 0.004, 0.0), (R(zb) + 0.004, 0.02)], 10, "IW_Steel_Galv", cap_top=False)
        # support wire (支線) with the yellow guard on end / corner poles
        g = guys.get(p["id"])
        if g:
            top = (pos.x + g.x * R(h - 0.8), pos.y + g.y * R(h - 0.8), h - 0.8)
            anc = pos + g * 3.4
            md.tube([top, (anc.x, anc.y, 0.12)], 0.007, 4, "IW_Steel_Galv")
            v = Vector((anc.x - top[0], anc.y - top[1], 0.12 - top[2])).normalized()
            b0 = Vector((anc.x, anc.y, 0.12))
            md.cyl(b0, b0 - v * 2.0, 0.035, 8, "IW_Pole_GuyGuard", cap0=True, cap1=True)
            md.cyl((anc.x, anc.y, -0.05), (anc.x, anc.y, 0.14), 0.02, 6, "IW_Steel_Galv")


def pole_transformer(p, md, two=False, fins=False):
    """Pole transformer(s) (柱上変圧器, U1 RESEARCH 2.8): grey drum 0.5 x 0.9 m with lid lip, 2 bushings, hanger bands and arms,
    cut-out switches on a short bracket above, leads to the bushings."""
    pos, f, r = pole_frame(p)
    R = lambda z: pole_r(p, z)  # noqa: E731
    zt1 = arm_z(p, p["crossarms"] - 1) - 1.05
    zt0 = zt1 - 0.9
    rz = math.atan2(f.y, f.x)
    for zz in (zt0 + 0.2, zt1 - 0.15):
        md.lathe((pos.x, pos.y, zz - 0.03), [(R(zz) + 0.008, 0.0), (R(zz) + 0.008, 0.06)], 10, "IW_Pole_Steel", cap_top=False)
    offs = (-0.3, 0.3) if two else (0.0,)
    for o in offs:
        c = pos - f * (R(zt1) + 0.33) + r * o
        md.lathe((c.x, c.y, zt0), [(0.2, -0.03), (0.235, 0.0), (0.25, 0.02), (0.25, 0.86), (0.262, 0.88), (0.262, 0.91),
                                   (0.2, 0.95), (0.06, 0.975), (0.001, 0.98)], 14, "IW_Pole_Transformer", cap_top=False, cap_bottom=True)
        if fins:
            for i in range(7):
                a = math.atan2(-f.y, -f.x) + (i - 3) * 0.32
                d = Vector((math.cos(a), math.sin(a)))
                q = c + d * 0.28
                md.box((q.x, q.y, zt0 + 0.42), (0.06, 0.008, 0.62), "IW_Pole_Transformer", rot_z=a)
        for zz in (zt0 + 0.2, zt1 - 0.15):
            q0 = pos - f * R(zz)
            q1 = c + f * 0.25
            mid = (q0 + q1) / 2
            md.box((mid.x, mid.y, zz), ((q1 - q0).length, 0.05, 0.05), "IW_Pole_Steel", rot_z=rz)
        for sg in (-1, 1):
            q = c + r * (0.1 * sg)
            md.lathe((q.x, q.y, zt1 - 0.03), [(0.03, 0.0), (0.03, 0.03), (0.045, 0.045), (0.025, 0.06), (0.04, 0.075), (0.022, 0.09),
                                             (0.008, 0.12), (0.001, 0.125)], 6, "IW_Pole_Porcelain", cap_top=False)
    # cut-out switches (COS) on a short bracket along r above the transformer, leads up to the lowest arm and down to the bushings
    zc = zt1 + 0.5
    cb = pos - f * (R(zc) + 0.1)
    md.box((cb.x, cb.y, zc - 0.17), (0.05, 0.9, 0.05), "IW_Pole_Steel", rot_z=rz)
    for i, o in enumerate((-0.3, 0.0, 0.3)):
        q = cb + r * o - f * 0.04
        md.box((q.x, q.y, zc), (0.08, 0.1, 0.28), "IW_Pole_Insulator", rot_z=rz)
        top = pole_slot(p, "hv", 3 * (p["crossarms"] - 1) + i)
        md.tube([(q.x, q.y, zc + 0.14), (q.x, q.y, zc + 0.35), top], 0.006, 3, "IW_Wire")
        if i < 2:
            c = pos - f * (R(zt1) + 0.33) + r * (offs[0] + (0.1 if i else -0.1))
            md.tube([(q.x, q.y, zc - 0.14), (q.x, q.y, zc - 0.3), (c.x, c.y, zt1 + 0.1)], 0.006, 3, "IW_Wire")


def guy_plan(W):
    """U1: guy direction per end / corner pole (support wire 支線), from the pole-to-pole wire spans; skipped where the anchor 3.4 m out
    would land on a carriageway or inside a building footprint."""
    poles = {p["id"]: p for p in W.L["poles"]}
    nb = {}
    for w in W.L["wires"] + REROUTES:
        if ROUTED and w["id"] not in ROUTED:
            continue
        if isinstance(w["to"], str) and w["to"] in poles and w["from"] in poles and w.get("kind", "line") != "cross":
            nb.setdefault(w["from"], set()).add(w["to"])
            nb.setdefault(w["to"], set()).add(w["from"])
    out = {}
    for pid, ns in nb.items():
        pos = v2(poles[pid]["pos"])
        ds = [(v2(poles[q]["pos"]) - pos).normalized() for q in sorted(ns)]
        if len(ds) == 1:
            g = -ds[0]
        elif len(ds) == 2 and ds[0].dot(ds[1]) > -0.88:
            g = -(ds[0] + ds[1])
            if g.length < 1e-3:
                continue
            g.normalize()
        else:
            continue
        anc = pos + g * 3.4
        if any(S.dist_to_polyline(anc, r["polyline"]) < r["width"] / 2 + 0.3 for r in W.roads.values()):
            continue
        if any(in_building(anc, b, 0.3) for b in W.L["buildings"]):
            continue
        out[pid] = g
    return out


def in_building(p, b, pad=0.0):
    c = v2(b["center"])
    f = S.heading_dir(b.get("facing", 0.0))
    rgt = Vector((f.y, -f.x))
    d = v2(p) - c
    w, dp = b["size"][0] / 2 + pad, b["size"][1] / 2 + pad
    return abs(d.dot(rgt)) <= w and abs(d.dot(f)) <= dp


def catenary(p0, p1, sag, segs):
    p0, p1 = Vector(p0), Vector(p1)
    return [p0.lerp(p1, i / segs) - Vector((0, 0, 4 * sag * (i / segs) * (1 - i / segs))) for i in range(segs + 1)]


# ---------------------------------------------------------------- U1 round 2: wire routing against the building meshes (review Streets 1)
class Obstacles:
    """Building volumes the cables must clear. Read-only import of the buildings owner's Assets/Iwatsuki/Art/World/Bldg_*.fbx (b_<id> and
    b_<id>_detail merged per building, backdrop merged chunks as one each); the imported data is removed again at once. Without those
    files (fresh checkout) the layout footprints + 0.6 m eave up to the layout height are used instead. Run streets_build.py after
    buildings.py so the routing sees the current buildings."""

    def __init__(self, W, use_fbx=True):
        from mathutils.bvhtree import BVHTree
        import bpy
        import glob
        self.full, self.main, self.box = {}, {}, {}
        files = sorted(glob.glob(os.path.join(wlib.WORLD_DIR, "Bldg_*.fbx"))) if use_fbx else []
        geo = {}
        if files:
            before = {k: set(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "images", "collections")}
            for fn in files:
                prev = set(bpy.data.objects)
                bpy.ops.import_scene.fbx(filepath=fn)
                for o in bpy.data.objects:
                    if o in prev or o.type != "MESH":
                        continue
                    name = o.name.split(".")[0]
                    bid = name[:-7] if name.endswith("_detail") else name
                    mw = o.matrix_world
                    vs = [mw @ v.co for v in o.data.vertices]
                    ps = [q.vertices[:] for q in o.data.polygons]
                    g = geo.setdefault(bid, {"vs": [], "ps": [], "mvs": None, "mps": None})
                    off = len(g["vs"])
                    g["vs"] += vs
                    g["ps"] += [tuple(i + off for i in q) for q in ps]
                    if not name.endswith("_detail"):
                        g["mvs"], g["mps"] = vs, ps
            for k in ("objects", "meshes", "materials", "images", "collections"):
                coll = getattr(bpy.data, k)
                for d in [d for d in coll if d not in before[k]]:
                    coll.remove(d)
            self.source = "fbx (%d files)" % len(files)
        else:
            for b in W.L["buildings"]:
                c = v2(b["center"])
                f = S.heading_dir(b.get("facing", 0.0))
                rg = Vector((f.y, -f.x))
                hw, hd, H = b["size"][0] / 2 + 0.6, b["size"][1] / 2 + 0.6, float(b["height"])
                cs = [c + rg * sx * hw + f * sy * hd for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                vs = [Vector((q.x, q.y, z)) for z in (0.0, H) for q in cs]
                ps = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
                geo[b["id"]] = {"vs": vs, "ps": ps, "mvs": vs, "mps": ps}
            self.source = "layout footprints"
        for bid, g in geo.items():
            if not g["ps"]:
                continue
            self.full[bid] = BVHTree.FromPolygons(g["vs"], g["ps"])
            if g["mvs"]:
                self.main[bid] = BVHTree.FromPolygons(g["mvs"], g["mps"])
            xs, ys, zs = [v.x for v in g["vs"]], [v.y for v in g["vs"]], [v.z for v in g["vs"]]
            self.box[bid] = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))

    def near(self, lo, hi, pad):
        return [k for k, (x0, y0, z0, x1, y1, z1) in self.box.items()
                if x0 - pad <= hi[0] and lo[0] <= x1 + pad and y0 - pad <= hi[1] and lo[1] <= y1 + pad and z0 - pad <= hi[2] and lo[2] <= z1 + pad]

    def hit(self, pts, clr=0.15, own=None, end=None, end_skip=0.0):
        """First building a cable polyline touches (closer than clr), as (id, z); None if clear. Points of building `own` within
        end_skip of `end` (the service-drop hook on its own wall) are ignored."""
        pts = [Vector(q) for q in pts]
        lo = [min(q[i] for q in pts) for i in range(3)]
        hi = [max(q[i] for q in pts) for i in range(3)]
        cand = self.near(lo, hi, clr + 0.05)
        if not cand:
            return None
        endv = Vector(end) if end is not None else None
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            L = d.length
            if L < 1e-6:
                continue
            n = max(1, int(math.ceil(L / 0.3)))
            for k in cand:
                t = self.full[k]
                skip = (k == own and endv is not None)
                for j in range(n + 1):
                    q = a + d * (j / n)
                    if skip and (q - endv).length < end_skip:
                        continue
                    if t.find_nearest(q, clr)[0] is not None:
                        return (k, q.z, q)
                if not skip:
                    h = t.ray_cast(a, d / L, L)
                    if h[0] is not None:
                        return (k, h[0].z, h[0])
        return None

    def inside_any(self, q, clr=0.3):
        """True if q is closer than clr to a building or inside a closed building shell (odd ray parity upwards)."""
        q = Vector(q)
        for k in self.near(q, q, clr + 0.05):
            t = self.full[k]
            if t.find_nearest(q, clr)[0] is not None:
                return True
            n, o = 0, q.copy()
            for _ in range(40):
                h = t.ray_cast(o, Vector((0, 0, 1)), 60.0)
                if h[0] is None:
                    break
                n += 1
                o = h[0] + Vector((0, 0, 1e-3))
            if n % 2 == 1 and k in self.main:
                return True
        return False


CLR = {"hv": 0.3, "lv": 0.3, "tel": 0.15}      # cable clearance to building meshes (m) used by the routing


def span_cables(pa, pb, w, sag_k=1.0):
    """The cables of a pole-to-pole span: [(i, cat, a, b, sag)], by category (U1): HV insulator -> same insulator, LV spool -> LV spool,
    telecom slot -> telecom slot."""
    cnt = w.get("count", 1)
    sag = w.get("sag", 0.4)
    nhv = 3 * min(pa["crossarms"], pb["crossarms"])
    out = []
    for i in range(cnt):
        if w.get("kind") == "cross":
            sa, sb = pole_slots(pa), pole_slots(pb)
            a, b, cat = sa[i % len(sa)], sb[i % len(sb)], "hv"
        elif i < nhv:
            a, b, cat = pole_slot(pa, "hv", i), pole_slot(pb, "hv", i), "hv"
        elif i < nhv + 3:
            a, b, cat = pole_slot(pa, "lv", i - nhv), pole_slot(pb, "lv", i - nhv), "lv"
        else:
            j = i - nhv - 3
            a, b, cat = pole_slot(pa, "tel", j), pole_slot(pb, "tel", j), "tel"
        s_i = sag * sag_k * (0.85 + 0.12 * (i % 4)) * {"hv": 1.0, "lv": 1.15, "tel": 1.35}[cat]
        out.append((i, cat, a, b, s_i))
    return out


def cable_pts(a, b, s):
    L = (Vector(a) - Vector(b)).length
    return catenary(a, b, s, max(4, min(14, int(L / 3.0))))


def arm_ends(p, shift):
    pos, f, r = pole_frame(p)
    out = []
    for k in range(p["crossarms"]):
        c = pos - r * arm_side(p) + f * shift
        za = arm_z(p, k)
        for o in (-0.95, -0.8, 0.8, 0.95):
            q = c + f * o
            out += [(q.x, q.y, za), (q.x, q.y, za + 0.17)]
    return out


def carriageway_low(W, pts, need=5.0):
    """True if a cable dips under `need` metres over a carriageway (TEPCO minimum line clearance above a road: 5 m)."""
    for q in pts:
        for r in W.roads.values():
            if r["kind"] == "backdrop" or not W.near(r["id"], (q[0], q[1]), 0):
                continue
            if S.dist_to_polyline((q[0], q[1]), r["polyline"]) < r["width"] / 2 and q[2] < need:
                return True
    return False


def drop_hooks(W, obst, pa, w):
    """Service-drop end on the building's near wall (U1 round 2): the layout end point is replaced by a hook 0.12 m off the wall facing
    the pole, at 3.0-5.0 m (preferred 4.5 m, RESEARCH 2.8 'service drops at 3.5-5 m'), and only where every cable of the drop clears
    all buildings (its own included, except the last 0.45 m) and stays >= 5 m over carriageways. Returns (wall point, wall normal,
    [cable ends]) or None (drop not built)."""
    bid = w.get("building")
    t = obst.main.get(bid) if bid else None
    a = low_slot(pa)
    cnt = w.get("count", 1)
    sag = w.get("sag", 0.4)
    if t is None:
        return None
    b = next((x for x in W.L["buildings"] if x["id"] == bid), None)
    if b is None:
        return None
    pos = Vector((a[0], a[1]))
    c = v2(b["center"])
    to_c = c - pos
    if to_c.length < 1e-3:
        return None
    dirn = to_c.normalized()
    lat = Vector((-dirn.y, dirn.x))
    best = None
    for z in (4.5, 4.2, 4.8, 3.9, 5.0, 3.6, 3.3, 3.0):
        for lo in (0.0, 1.2, -1.2, 2.4, -2.4, 3.6, -3.6):
            tgt2 = c + lat * lo
            o = Vector((pos.x, pos.y, z))
            d = Vector((tgt2.x - pos.x, tgt2.y - pos.y, 0.0))
            if d.length < 0.5:
                continue
            h = t.ray_cast(o, d.normalized(), d.length + 8.0)
            if h[0] is None:
                continue
            hp, hn = h[0], h[1].normalized()
            if abs(hn.z) > 0.3 or hn.dot(Vector((pos.x - hp.x, pos.y - hp.y, 0)).normalized()) < 0.35:
                continue
            nh = Vector((hn.x, hn.y, 0)).normalized()
            hook = hp + nh * 0.12
            ends, ok = [], True
            for i in range(cnt):
                aa = (a[0], a[1], a[2] - 0.25 * i)
                bb = (hook.x, hook.y, hook.z - 0.15 * i)
                pts = catenary(aa, bb, sag * (1 + 0.2 * i), max(3, min(8, int((Vector(aa) - Vector(bb)).length / 3))))
                if obst.hit(pts[1:], clr=0.12, own=bid, end=bb, end_skip=0.45) or carriageway_low(W, pts[1:-1]):
                    ok = False
                    break
                ends.append((aa, bb, pts))
            if ok:
                best = (hp, nh, ends)
                break
        if best:
            break
    return best


def route_plan(W, obst):
    """U1 round 2 (review Streets 1): fills ARM_SHIFT / TEL_UP and returns the cable plan used by build_wires:
    {"spans": {wire id: [(i, cat, pts, sag)]}, "drops": {wire id: hook or None}, "log": {...}}. Rules, in order (real practice):
    offset crossarm where a centred arm reaches into a building; telecom brackets raised 0.3 m (7.0 / 6.7 m) on both poles of a span
    whose bundle clips an eave; a tighter sag (x0.7, x0.5); otherwise that category is left off the span (a line routed elsewhere);
    service drops re-aimed at the near wall (drop_hooks)."""
    global OBST
    OBST = obst
    ARM_SHIFT.clear()
    TEL_UP.clear()
    TEL_OUT.clear()
    REROUTES.clear()
    ROUTED.clear()
    poles = {p["id"]: p for p in W.L["poles"]}
    log = {"arm_shift": [], "tel_up": [], "tight": [], "dropped_cat": [], "drop_moved": 0, "drop_removed": []}
    for p in W.L["poles"]:
        if any(obst.inside_any(q, 0.2) for q in arm_ends(p, 0.0)):
            for sh in (0.8, -0.8, 1.2, -1.2):
                if not any(obst.inside_any(q, 0.2) for q in arm_ends(p, sh)):
                    ARM_SHIFT[p["id"]] = sh
                    log["arm_shift"].append((p["id"], sh))
                    break
    spans = [w for w in W.L["wires"] if isinstance(w["to"], str) and w["from"] in poles and w["to"] in poles]
    # pass 1: telecom bundles that clip a building: move the comms attachment of a pole to the road side (bracket, then a 0.9 m comms
    # arm), then raise it 0.3 m (7.0 / 6.7 m); a pole keeps the first state that clears the bundle
    states = [(-0.16, 0.0), (0.16, 0.0), (0.9, 0.0), (-0.16, 0.3), (0.16, 0.3), (0.9, 0.3)]
    for w in spans:
        pa, pb = poles[w["from"]], poles[w["to"]]

        def tel_hit():
            return any(obst.hit(cable_pts(a, b, s), clr=CLR["tel"]) for _, c, a, b, s in span_cables(pa, pb, w) if c == "tel")
        if not tel_hit():
            continue
        cur = {pid: (TEL_OUT.get(pid, -0.16), TEL_UP.get(pid, 0.0)) for pid in (pa["id"], pb["id"])}
        done = False
        combos = sorted(((i, j) for i in range(states.index(cur[pa["id"]]), len(states))
                         for j in range(states.index(cur[pb["id"]]), len(states))), key=lambda ij: (ij[0] + ij[1], ij))
        for i, j in combos:
            TEL_OUT[pa["id"]], TEL_UP[pa["id"]] = states[i]
            TEL_OUT[pb["id"]], TEL_UP[pb["id"]] = states[j]
            if not tel_hit():
                done = True
                break
        if not done:
            for pid, st in cur.items():
                TEL_OUT[pid], TEL_UP[pid] = st
    for pid in sorted(set(TEL_OUT) | set(TEL_UP)):
        if TEL_OUT.get(pid, -0.16) == -0.16:
            TEL_OUT.pop(pid, None)
        if not TEL_UP.get(pid):
            TEL_UP.pop(pid, None)
    log["tel_up"] = sorted(TEL_UP)
    log["tel_out"] = sorted(TEL_OUT.items())
    def route_span(w, record=True):
        pa, pb = poles[w["from"]], poles[w["to"]]
        res, lost = [], []
        for cat in ("hv", "lv", "tel"):
            chosen = None
            for k in (1.0, 0.7, 0.5):
                cs = [c for c in span_cables(pa, pb, w, k) if c[1] == cat]
                if not cs:
                    break
                ps = [(i, ct, cable_pts(a, b, s), s) for i, ct, a, b, s in cs]
                if not any(obst.hit(q, clr=CLR[cat]) for _, _, q, _ in ps):
                    chosen = ps
                    if k < 1.0 and record:
                        log["tight"].append((w["id"], cat, k))
                    break
            if chosen is None and any(c[1] == cat for c in span_cables(pa, pb, w)):
                lost.append(cat)
            res += chosen or []
        if record:
            log["dropped_cat"] += [(w["id"], c) for c in lost]
        return sorted(res), lost
    out = {}
    for w in spans:
        out[w["id"]] = route_span(w)[0]
    # connectivity: a pole whose every span was dropped gets a new span to the nearest pole within 35 m that clears completely
    had, has = set(), set()
    for w in spans:
        had.update((w["from"], w["to"]))
        if out[w["id"]]:
            has.update((w["from"], w["to"]))
    log["reroutes"] = []
    for pid in sorted(had - has):
        p = poles[pid]
        for q in sorted(W.L["poles"], key=lambda q: ((v2(q["pos"]) - v2(p["pos"])).length, q["id"])):
            d = (v2(q["pos"]) - v2(p["pos"])).length
            if q["id"] == pid or d > 35.0 or q["id"] not in has:
                continue
            w = {"id": "wire_reroute_%s" % pid[5:], "from": q["id"], "to": pid, "count": 3 * min(p["crossarms"], q["crossarms"]) + 3,
                 "sag": 0.4, "kind": "line"}
            res, lost = route_span(w, record=False)
            if not lost:
                out[w["id"]] = res
                REROUTES.append(w)
                has.add(pid)
                log["reroutes"].append((q["id"], pid, round(d, 1)))
                break
    drops = {}
    for w in W.L["wires"]:
        if isinstance(w["to"], str) or w["from"] not in poles:
            continue
        hk = drop_hooks(W, obst, poles[w["from"]], w)
        if hk is None and w.get("building"):
            # the drop from the layout pole would cut an eave or another building: take it from the nearest other pole (<= 30 m) that
            # reaches the wall cleanly (a house is fed from whichever pole gives a clear line)
            bc = next((v2(b["center"]) for b in W.L["buildings"] if b["id"] == w["building"]), None)
            if bc is not None:
                for q in sorted(W.L["poles"], key=lambda q: ((v2(q["pos"]) - bc).length, q["id"])):
                    if q["id"] == w["from"] or (v2(q["pos"]) - bc).length > 30.0:
                        continue
                    hk = drop_hooks(W, obst, q, w)
                    if hk:
                        log.setdefault("drop_repoled", []).append((w["id"], q["id"]))
                        break
        drops[w["id"]] = hk
        if hk is None:
            log["drop_removed"].append(w["id"])
        else:
            log["drop_moved"] += 1
    had, has = set(), set()
    for w in spans + REROUTES:
        had.update((w["from"], w["to"]))
        if out[w["id"]]:
            has.update((w["from"], w["to"]))
    log["orphans"] = sorted(had - has)
    ROUTED.clear()
    ROUTED.update(k for k, v in out.items() if v)
    return {"spans": out, "drops": drops, "log": log}


def build_wires(W, m, md=None, plan=None):
    """U1: cable i of a span goes HV insulator -> same insulator, then LV spool -> LV spool, then telecom slot -> telecom slot
    (by category); telecom cables are thicker and get grey closures (0.14 x 0.55 m) near the pole on every other span.
    Round 2: cables follow route_plan (building clearance); service drops end on a wall hook (steel bracket + spool) in md."""
    poles = {p["id"]: p for p in W.L["poles"]}
    if plan is None:
        plan = route_plan(W, Obstacles(W, use_fbx=False))
    md = md if md is not None else m
    n = 0
    for w in W.L["wires"] + REROUTES:
        pa = poles.get(w["from"])
        if pa is None:
            continue
        if isinstance(w["to"], str):
            if poles.get(w["to"]) is None:
                continue
            first_tel = True
            for i, cat, pts, s_i in plan["spans"].get(w["id"], []):
                if cat == "tel":
                    m.tube(pts, 0.011 + 0.003 * (i % 3), 6, "IW_Wire_Telecom", smooth=True)
                    a, b = Vector(pts[0]), Vector(pts[-1])
                    L = (a - b).length
                    if first_tel and wlib_hash(w["from"] + w["to"]) % 2 == 0 and L > 8:
                        u0 = 1.8 / L
                        p0 = a.lerp(b, u0) - Vector((0, 0, 4 * s_i * u0 * (1 - u0)))
                        u1 = (1.8 + 0.55) / L
                        p1 = a.lerp(b, u1) - Vector((0, 0, 4 * s_i * u1 * (1 - u1)))
                        ax = (p1 - p0).normalized()
                        m.lathe(p0 - Vector((0, 0, 0.03)), [(0.03, -0.04), (0.07, 0.0), (0.07, 0.55), (0.03, 0.59)], 8, "IW_Pole_Closure",
                                axis=ax, cap_top=True, cap_bottom=True)
                    first_tel = False
                else:
                    m.tube(pts, 0.011 if cat == "hv" else 0.014, 4, "IW_Wire", smooth=True)
                n += 1
        else:
            hook = plan["drops"].get(w["id"])
            if not hook:
                continue
            hp, nh, ends = hook
            for aa, bb, pts in ends:
                m.tube(pts, 0.009, 3, "IW_Wire")
                n += 1
            # wall hook (引込線取付点): base plate, bar out to the stand-off, one spool per cable
            rz = math.atan2(nh.y, nh.x)
            ztop = ends[0][1][2]
            zbot = ends[-1][1][2]
            md.box((hp.x + nh.x * 0.006, hp.y + nh.y * 0.006, (ztop + zbot) / 2), (0.012, 0.07, ztop - zbot + 0.16), "IW_Pole_Steel", rot_z=rz)
            for aa, bb, pts in ends:
                md.box((hp.x + nh.x * 0.06, hp.y + nh.y * 0.06, bb[2] + 0.03), (0.11, 0.02, 0.02), "IW_Pole_Steel", rot_z=rz)
                md.lathe((bb[0], bb[1], bb[2] - 0.02), [(0.022, 0.0), (0.03, 0.01), (0.02, 0.025), (0.03, 0.04), (0.022, 0.05)], 6,
                         "IW_Pole_Porcelain", cap_top=True, cap_bottom=True)
    return n


def loft(m, sections, mat, cap0=True, cap1=True, smooth=False, mats=None):
    """Skin between closed rings of equal length (lists of 3D points), first -> last; optional end caps. mats[k] = material of band k."""
    n = len(sections[0])
    rings = [[m.v(Vector(q)) for q in sec] for sec in sections]
    for k in range(len(rings) - 1):
        mt = mats[k] if mats else mat
        for i in range(n):
            j = (i + 1) % n
            m.face(None, mt, None, smooth=smooth, verts=[rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]])
    if cap0:
        m.face(None, mat, None, verts=list(reversed(rings[0])))
    if cap1:
        m.face(None, mat, None, verts=rings[-1])


def arm_lamp_head(m, hc, dn, tilt=math.radians(5)):
    """U1 round 2: LED road-light head (道路灯 on a pole arm): tapered die-cast housing 0.66 x 0.26 m, rounded nose, cooling ribs on top,
    a lens recessed 12 mm into the flat underside behind a dark bezel (IW_Lamp_LED_Cool, the emissive the night script switches by
    name), and a slip-fitter sleeve at the back that takes the arm. hc = head centre (the layout lamp pos + 0.15 m along the arm);
    the bezel lip is at hc.z - 0.052 (2.5 cm under the lamp pos), so the Unity spot light 12 cm under the lamp pos is outside the head."""
    t = Vector((dn.x, dn.y, 0)).normalized()
    y = Vector((-t.y, t.x, 0))
    up = Vector((0, 0, 1))
    ct, st = math.cos(tilt), math.sin(tilt)
    X = t * ct + up * st                  # along the head, nose slightly up
    Z = up * ct - t * st
    c = Vector(hc)

    def P(x, yy, z):
        return c + X * x + y * yy + Z * z
    # sections along x: (x, half width, top z, bottom z); rounded-rectangle ring of 10 points
    prof = [(-0.33, 0.085, 0.040, -0.030), (-0.28, 0.115, 0.052, -0.036), (-0.15, 0.13, 0.058, -0.038), (0.12, 0.13, 0.052, -0.038),
            (0.27, 0.11, 0.040, -0.036), (0.33, 0.07, 0.025, -0.030), (0.345, 0.03, 0.012, -0.022)]

    def ring(x, w, zt, zb):
        r = min(0.02, w * 0.4)
        pts = [(w - r, zb), (w, zb + r), (w, zt - r * 1.6), (w - r * 1.4, zt), (0.0, zt + 0.006), (-(w - r * 1.4), zt), (-w, zt - r * 1.6),
               (-w, zb + r), (-(w - r), zb)]
        return [P(x, yy, zz) for yy, zz in pts]
    secs = [ring(*q) for q in prof]
    loft(m, secs, "IW_Lamp_Housing", cap0=True, cap1=True, smooth=True)
    # underside: a dark bezel frame 12 mm deep under the flat housing bottom, the lens recessed inside it (0.44 x 0.17)
    x0, x1, w, e = -0.2, 0.22, 0.085, 0.02
    zl, zf, zh = -0.0395, -0.0515, -0.037        # lens plane, bezel lip, housing bottom
    lens = [P(x0, -w, zl), P(x1, -w, zl), P(x1, w, zl), P(x0, w, zl)]
    lip_i = [P(x0, -w, zf), P(x1, -w, zf), P(x1, w, zf), P(x0, w, zf)]
    lip_o = [P(x0 - e, -w - e, zf), P(x1 + e, -w - e, zf), P(x1 + e, w + e, zf), P(x0 - e, w + e, zf)]
    top_o = [P(x0 - e, -w - e, zh), P(x1 + e, -w - e, zh), P(x1 + e, w + e, zh), P(x0 - e, w + e, zh)]
    down = -Z
    for i in range(4):
        j = (i + 1) % 4
        mid = (lens[i] + lens[j]) / 2
        face_toward(m, [lens[i], lens[j], lip_i[j], lip_i[i]], "IW_Prop_PlasticBlack", tuple((c - mid) - Z * (c - mid).dot(Z)))
        face_toward(m, [lip_i[i], lip_i[j], lip_o[j], lip_o[i]], "IW_Prop_PlasticBlack", tuple(down))
        face_toward(m, [lip_o[i], lip_o[j], top_o[j], top_o[i]], "IW_Prop_PlasticBlack", tuple((mid - c) - Z * (mid - c).dot(Z)))
    face_toward(m, lens, "IW_Lamp_LED_Cool", tuple(down), [(0, 0), (1, 0), (1, 1), (0, 1)])
    # cooling ribs on the top (5 shallow fins across)
    for k in range(5):
        xr = -0.18 + 0.075 * k
        m.box(tuple(P(xr, 0, 0.062)), (0.008, 0.16, 0.012), "IW_Lamp_Housing", rot_z=math.atan2(t.y, t.x))
    # slip fitter at the back
    m.cyl(tuple(P(-0.33, 0, 0.004)), tuple(P(-0.43, 0, 0.004)), 0.034, 10, "IW_Lamp_Housing", cap0=False, cap1=True)
    return P(-0.43, 0, 0.004)


def pole_clamp(m, base, R, z, h=0.05, mat="IW_Pole_Steel"):
    m.lathe((base.x, base.y, z - h / 2), [(R + 0.008, 0.0), (R + 0.008, h)], 12, mat, cap_top=False)


def lantern(m, c, zg, rot):
    """U1 round 2: castle-town lantern (W§3.6), hexagonal: bottom cone with a ring, tapered emissive glass inset behind six corner
    bars and two frame rings, an overhanging curved roof with a 15 mm eave lip, a finial ball and a hanger. Glass zg-0.2 .. zg+0.2;
    nothing under zg - 0.28 (the Unity point light hangs 0.32 m under zg)."""
    G = "IW_Lamp_Post_Green"
    x, y = c.x, c.y
    # bottom: frustum + ring
    m.lathe((x, y, zg - 0.27), [(0.03, 0.0), (0.07, 0.03), (0.15, 0.065), (0.16, 0.07), (0.16, 0.085)], 6, G, cap_top=True, cap_bottom=True,
            smooth=False, rot=rot)
    # glass (inset 8 mm behind the frame corners), widening upwards
    m.lathe((x, y, zg - 0.185), [(0.135, 0.0), (0.16, 0.37)], 6, "IW_Lamp_Lantern_Warm", cap_top=False, cap_bottom=False, smooth=False,
            rot=rot)
    # frame rings at the bottom and top of the glass
    m.lathe((x, y, zg - 0.2), [(0.15, 0.0), (0.155, 0.0), (0.155, 0.03), (0.15, 0.03)], 6, G, cap_top=False, smooth=False, rot=rot)
    m.lathe((x, y, zg + 0.17), [(0.175, 0.0), (0.18, 0.0), (0.18, 0.04), (0.175, 0.04)], 6, G, cap_top=False, smooth=False, rot=rot)
    # six corner bars, proud of the glass
    for k in range(6):
        a = rot + 2 * math.pi * k / 6
        b0 = (x + 0.148 * math.cos(a), y + 0.148 * math.sin(a), zg - 0.18)
        b1 = (x + 0.172 * math.cos(a), y + 0.172 * math.sin(a), zg + 0.18)
        m.cyl(b0, b1, 0.009, 4, G, cap1=False, smooth=False)
    # roof: flat underside, 15 mm lip, concave hip up to the finial
    m.lathe((x, y, zg + 0.21), [(0.13, 0.0), (0.235, 0.0), (0.24, 0.015), (0.2, 0.05), (0.13, 0.1), (0.07, 0.16), (0.035, 0.22),
                                (0.02, 0.26)], 6, G, cap_top=True, cap_bottom=True, smooth=False, rot=rot)
    m.lathe((x, y, zg + 0.47), [(0.001, 0.0), (0.03, 0.01), (0.035, 0.035), (0.03, 0.06), (0.001, 0.07)], 8, G, cap_top=False)
    return (x, y, zg + 0.54)


def build_lamps(W, m):
    """Street lamps from layout.lamps (W§8). Round 2: real arm-lamp heads (housing, recessed lens, bezel, slip fitter, pole clamps) and
    hexagonal lanterns with frame, roof and finial on a stepped post. Light positions are the layout's (the Unity builder places the
    lights); the emissive material names IW_Lamp_LED_Cool / IW_Lamp_Lantern_Warm are unchanged."""
    poles = {p["id"]: p for p in W.L["poles"]}
    for lp in W.L["lamps"]:
        pos3 = Vector(wlib.lay2bl(lp["pos"]))
        f = S.heading_dir(lp.get("facing", 0.0))
        if lp["kind"] == "pole_arm":
            pl = poles.get(lp.get("pole"))
            if pl:
                base = v2(pl["pos"])
            else:
                base = Vector((pos3.x, pos3.y)) - f * 1.3
                m.cyl((base.x, base.y, 0), (base.x, base.y, pos3.z + 0.8), 0.1, 8, "IW_Pole_Steel", r1=0.07)
            d = Vector((pos3.x, pos3.y)) - base
            L = max(d.length, 0.3)
            dn = d / L
            hc = Vector((pos3.x + dn.x * 0.15, pos3.y + dn.y * 0.15, pos3.z + 0.02))
            end = arm_lamp_head(m, hc, dn)
            # arm: 48.6 mm pipe from a bracket on the pole, rising then sweeping down into the slip fitter
            rp = pole_r(pl, pos3.z + 0.9) if pl else 0.08
            start = base + dn * (rp + 0.04)
            e2 = Vector((end.x, end.y))
            La = max(0.2, (e2 - start).length)
            pts = []
            for k in range(13):
                u = k / 12
                q = start + (e2 - start) * u
                z = (pos3.z + 0.9) + (end.z - (pos3.z + 0.9)) * (u ** 1.6) + 0.22 * math.sin(math.pi * u) * (1 - u * 0.3)
                pts.append((q.x, q.y, z))
            m.tube(pts, 0.024, 8, "IW_Lamp_Housing", smooth=True)
            # pole bracket: two clamp bands, a vertical strap and the arm root
            zt, zb = pos3.z + 0.95, pos3.z + 0.55
            if pl:
                pole_clamp(m, base, pole_r(pl, zt), zt)
                pole_clamp(m, base, pole_r(pl, zb), zb)
            q = base + dn * (rp + 0.02)
            m.box((q.x, q.y, (zt + zb) / 2), (0.012, 0.07, zt - zb + 0.06), "IW_Pole_Steel", rot_z=math.atan2(dn.y, dn.x))
            m.cyl((q.x, q.y, pos3.z + 0.9), (start.x + dn.x * 0.06, start.y + dn.y * 0.06, pts[1][2] * 0.0 + pos3.z + 0.9 + 0.01),
                  0.032, 8, "IW_Pole_Steel", cap0=False, cap1=False)
            q2 = base + dn * (rp + 0.03)
            m.tube([(q2.x, q2.y, zb + 0.02), (start.x + dn.x * 0.25, start.y + dn.y * 0.25, pos3.z + 0.95)], 0.012, 6, "IW_Pole_Steel")
        elif lp["kind"] in ("lantern3", "urakoji_lantern", "plain_pole", "wall"):
            # castle-town lantern posts (W§3.6): dark-green post, 2-3 lanterns on curved arms, warm
            G = "IW_Lamp_Post_Green"
            ph = lp.get("post_height", 5.5)
            c = Vector((pos3.x, pos3.y))
            # stepped octagonal base, fluted lower shaft, collar rings, slim upper shaft, finial
            m.lathe((c.x, c.y, 0.0), [(0.2, 0.0), (0.2, 0.08), (0.17, 0.11), (0.15, 0.11), (0.15, 0.36), (0.13, 0.42), (0.11, 0.5)], 8, G,
                    cap_top=True, smooth=False)
            m.cyl((c.x, c.y, 0.5), (c.x, c.y, ph), 0.08, 12, G, r1=0.06, cap1=False)
            for zz, rr in ((0.52, 0.1), (ph * 0.55, 0.085), (ph - 0.02, 0.08)):
                m.lathe((c.x, c.y, zz - 0.025), [(rr - 0.01, 0.0), (rr, 0.01), (rr, 0.04), (rr - 0.01, 0.05)], 12, G, cap_top=False)
            m.lathe((c.x, c.y, ph + 0.03), [(0.065, 0.0), (0.05, 0.08), (0.06, 0.14), (0.03, 0.22), (0.001, 0.32)], 10, G, cap_top=False)
            ng = lp.get("globes", 3) if lp["kind"] == "lantern3" else 1
            zg = pos3.z
            for k in range(ng):
                ang = math.atan2(f.y, f.x) + (2 * math.pi * k / ng if ng > 2 else (k - 0.5) * math.pi)
                dv = Vector((math.cos(ang), math.sin(ang)))
                tip = c + dv * 0.55
                hook = lantern(m, tip, zg, ang + math.pi / 6)
                # scroll arm: from the post, rising, curving over and down to the hanger above the lantern finial
                arc = []
                for i in range(9):
                    u = i / 8
                    q = c + dv * (0.06 + 0.49 * u)
                    arc.append((q.x, q.y, zg + 0.62 + 0.22 * math.sin(math.pi * u * 0.92) - 0.06 * u))
                m.tube(arc, 0.022, 6, G)
                m.cyl((tip.x, tip.y, arc[-1][2]), hook, 0.008, 4, G, cap1=False)
                # brace under the arm
                b0 = c + dv * 0.07
                b1 = c + dv * 0.32
                m.tube([(b0.x, b0.y, zg + 0.38), (b1.x, b1.y, zg + 0.74)], 0.012, 4, G)


# -------------------------------------------------------------------------------------------- base ground
def build_ground_base(W, m):
    x0, z0, x1, z1 = W.L["bounds"]["world"]
    step = 40.0
    nx, nz = int(math.ceil((x1 - x0) / step)), int(math.ceil((z1 - z0) / step))
    for i in range(nx):
        for j in range(nz):
            a, b = x0 + i * step, z0 + j * step
            c, d = min(x1, a + step), min(z1, b + step)
            m.face([(a, b, -0.08), (c, b, -0.08), (c, d, -0.08), (a, d, -0.08)], "IW_Ground_Base", None)


# -------------------------------------------------------------------------------------------- main
CHUNKS = ["Streets_Roads_R122", "Streets_Roads_Pref2", "Streets_Roads_Lanes", "Streets_Markings", "Streets_Ground_Lots",
          "Streets_Walls", "Streets_Railway", "Streets_Poles", "Streets_Wires", "Streets_Lamps", "Streets_Backdrop",
          "Streets_GroundBase"]


def build(only=None):
    L = wlib.load_layout()
    W = World(L)
    res = {}
    used = set()

    def emit(name, mbs, names=None):
        if only and name not in only:
            return
        S.clear_objects()
        objs = []
        for k, mb in enumerate(mbs):
            if mb is None or len(mb.bm.faces) == 0:
                continue
            used.update(mb.mats)
            if name.startswith("Streets_Roads") or name in ("Streets_Markings", "Streets_Ground_Lots", "Streets_GroundBase", "Streets_Backdrop"):
                flipped = mb.faces_up()
                if flipped:
                    wlib.log("chunk", name, "faces turned up:", flipped)
            objs.append(mb.to_object(names[k] if names else (name if k == 0 else "%s_%d" % (name, k))))
        res[name] = S.export(objs, os.path.join(wlib.WORLD_DIR, name + ".fbx"))
        wlib.log("chunk", name, res[name], "tris")

    groups = {"Streets_Roads_R122": ["r122", "r122_w", "p1_south"], "Streets_Roads_Pref2": ["pref2"]}
    lanes = [rid for rid, r in W.roads.items() if r["kind"] in ("railway_road", "lane")]
    groups["Streets_Roads_Lanes"] = lanes
    backdrop = [rid for rid in W.roads if rid not in groups["Streets_Roads_R122"] + groups["Streets_Roads_Pref2"] + lanes]
    mk = MB()
    for name in ("Streets_Roads_R122", "Streets_Roads_Pref2", "Streets_Roads_Lanes"):
        m, md = MB(), MB()
        for rid in groups[name]:
            build_road(W, rid, m, mk, md)
        if name == "Streets_Roads_R122":
            junction_pads(W, m)
        emit(name, [m, md], names=[name, name + "_detail"])
    road_text_quads(W, mk)
    mb_back = MB()
    mk_back = MB()
    for rid in backdrop:
        build_road(W, rid, mb_back, mk_back)
    emit("Streets_Markings", [mk])
    lots, lots_soft = MB(), MB()
    build_lots(W, lots, lots_soft)
    emit("Streets_Ground_Lots", [lots, lots_soft])
    walls, boards, walls_d = MB(), MB(), MB()
    for w in L["walls"]:
        build_wall(W, boards if w["kind"] == "board" else walls, w, walls_d)
    for bd in L["boundaries"]:
        if bd["kind"] == "hoarding":
            build_hoarding(walls, bd["polyline"], bd.get("height", 3.0))
        elif bd["kind"] == "road_closed" and not bd.get("works"):
            build_barrier(walls, bd["polyline"])          # works: true = road works built from kit props (layout, W§2.3)
    emit("Streets_Walls", [walls, boards, walls_d], names=["Streets_Walls", "Streets_Walls_1", "Streets_Walls_decal"])
    rail, track, cat = MB(), MB(), MB()
    build_railway(W, rail, track, cat)
    emit("Streets_Railway", [rail, track, cat], names=["Streets_Railway", "Streets_Railway_Track", "Streets_Railway_Wires"])
    obst = Obstacles(W)
    plan = route_plan(W, obst)
    lg = plan["log"]
    wlib.log("routing", obst.source, "arm shift", lg["arm_shift"], "tel out", lg["tel_out"], "reroutes", lg["reroutes"], "tel up", lg["tel_up"], "tight", len(lg["tight"]),
             "cat dropped", lg["dropped_cat"], "drops moved", lg["drop_moved"], "drops re-poled", lg.get("drop_repoled", []), "drops removed", lg["drop_removed"], "orphans", lg["orphans"])
    poles, poles_d = MB(), MB()
    build_poles(W, poles, poles_d)
    emit("Streets_Poles", [poles, poles_d], names=["Streets_Poles", "Streets_Poles_detail"])
    wires, wires_d = MB(), MB()
    nw = build_wires(W, wires, wires_d, plan)
    wlib.log("cables", nw)
    emit("Streets_Wires", [wires, wires_d], names=["Streets_Wires", "Streets_Wires_detail"])
    lamps = MB()
    build_lamps(W, lamps)
    emit("Streets_Lamps", [lamps])
    emit("Streets_Backdrop", [mb_back, mk_back])
    gb = MB()
    build_ground_base(W, gb)
    emit("Streets_GroundBase", [gb])
    S.clear_objects()
    return res, used


if __name__ == "__main__":
    wlib.reset_scene()
    only = sys.argv[1:] or None
    r, u = build(only)
    print("[streets] chunks:", r)
