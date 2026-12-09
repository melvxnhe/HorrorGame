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


# -------------------------------------------------------------------------------------------- roads
def build_road(W, rid, m, mk):
    """Carriageway, pavements with kerbs, gutters, manholes, catch basins into m; paint into mk."""
    r = W.roads[rid]
    hw = r["width"] / 2
    smps = S.sample_polyline(r["polyline"], 0.5)
    n = len(smps)
    zf = lambda p: W.z(rid, p)  # noqa: E731
    core = r.get("zone") in ("core", "core_edge")
    asph = "IW_Road_AsphaltLane" if r["kind"] in ("lane", "backdrop") else "IW_Road_Asphalt"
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
            for a, b in zip(cuts[:-1], cuts[1:]):
                if b <= a:
                    continue
                ids = keep_decimated(smps, a, b, 10)
                kerbw = 0.18 if sw.get("kerb_height", 0.15) > 0.05 else 0.0
                if kerbw:
                    ribbon(m, smps, ids, sgn * hw, sgn * (hw + kerbw), ztop, "IW_Kerb_Concrete")
                ribbon(m, smps, ids, sgn * (hw + kerbw), sgn * (hw + w), ztop, pmat(smps[(a + b) // 2][2]))
                wall_strip(m, smps, ids, sgn * hw, zf, ztop, "IW_Kerb_Concrete", face_left=(sgn < 0))
                wall_strip(m, smps, ids, sgn * (hw + w), lambda p: -0.08, ztop, "IW_Kerb_Concrete", face_left=(sgn > 0))
            for i, fwd in ((i0, False), (i1, True)):
                end_cap(m, smps[i], sgn * hw, sgn * (hw + w), -0.08, W.tier(rid) + kh, "IW_Kerb_Concrete", fwd)
            # catch basins (grates) in the road edge every 25 m (W§5 drains)
            if core:
                for i in range(i0 + 10, i1 - 5, 50):
                    c = pt(smps[i], sgn * (hw - 0.25))
                    t = Vector((smps[i][1].y, -smps[i][1].x))
                    nn = smps[i][1]
                    q = [c - t * 0.25 - nn * 0.2, c + t * 0.25 - nn * 0.2, c + t * 0.25 + nn * 0.2, c - t * 0.25 + nn * 0.2]
                    zz = zf(c) + 0.004
                    mk.face([(p.x, p.y, zz) for p in q], "IW_Gutter_Cover", [(0.76, 0.05), (0.99, 0.05), (0.99, 0.95), (0.76, 0.95)])

    # gutters with cover slabs along kerb-less edges of core streets (W§5)
    if core:
        for side, sgn in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            if r.get(side):
                continue
            o1, o2 = sgn * hw, sgn * (hw + 0.35)
            ok = [not W.blocked(pt(smp, sgn * (hw + 0.17)), rid, "edge") for smp in smps]
            gz = lambda p: W.z(rid, p) + 0.012  # noqa: E731
            for i0, i1 in S.runs(ok):
                ids = keep_decimated(smps, i0, i1, 4)
                lo, hi = min(o1, o2), max(o1, o2)
                for a, b in zip(ids[:-1], ids[1:]):
                    A0, A1, B0, B1 = pt(smps[a], lo), pt(smps[b], lo), pt(smps[a], hi), pt(smps[b], hi)
                    sa, sb = smps[a][2], smps[b][2]
                    vlo, vhi = (0, 1) if sgn > 0 else (1, 0)
                    m.face([(A0.x, A0.y, gz(A0)), (A1.x, A1.y, gz(A1)), (B1.x, B1.y, gz(B1)), (B0.x, B0.y, gz(B0))],
                           "IW_Gutter_Cover", [(sa / 2, vlo), (sb / 2, vlo), (sb / 2, vhi), (sa / 2, vhi)])
                wall_strip(m, smps, ids, sgn * (hw + 0.35), lambda p: -0.08, gz, "IW_Kerb_Concrete", face_left=(sgn > 0))

    # manholes (W§5 'round cast-iron manhole covers'), own pattern
    if core:
        k = 0
        for i in range(24, n - 10, 80):
            off = (1.2 if k % 2 else -1.2) if hw > 3 else 0.0
            k += 1
            c = pt(smps[i], off)
            if W.blocked(c, rid, "edge") or abs(W.rail_d(c)) < 8:
                continue
            mk.disc((c.x, c.y, zf(c) + 0.005), (0, 0, 1), 0.31, 12, "IW_Road_Manhole", up=(0, 1, 0))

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
            ribbon(mk, smps, keep_decimated(smps, i0, i1, 10 if rid != W.rw["crossing"]["road"] else 2),
                   off - wdt / 2, off + wdt / 2, pz, mat)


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
            q = [c - right * w / 2 - f * l / 2, c + right * w / 2 - f * l / 2, c + right * w / 2 + f * l / 2, c - right * w / 2 + f * l / 2]
            mk.face([(p.x, p.y, z) for p in q], mat, [(0, 0), (1, 0), (1, 1), (0, 1)] if mat != "IW_Mark_White" else None)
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
            p0 = a + d * s0
            p1 = a + d * (s0 + 0.45)
            q = [p0 - along * wdt / 2, p1 - along * wdt / 2, p1 + along * wdt / 2, p0 + along * wdt / 2]
            mk.face([(p.x, p.y, z) for p in q], "IW_Mark_White", None)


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
                    side = t * 0.06
                    mk_q = [q0 - side, q0 + side, q1 + side, q1 - side]
                    m.face([(p.x, p.y, zz + 0.008) for p in mk_q], "IW_Mark_White", None)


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


def build_wall(W, m, w):
    kind, h = w["kind"], w["height"]
    poly = w["polyline"]
    frames = seg_frames(poly)
    s0 = 0.0
    if kind in ("block", "block_fence"):
        bh = w.get("block_height", h) if kind == "block_fence" else h
        wall = "IW_Wall_BlockRusty" if "rusty" in (w.get("note", "") + w["id"]) else "IW_Wall_Block"
        pierced = kind == "block" and bh >= 1.2
        for a, b, t, n, L in frames:
            slab(m, a, b, n, 0.32, -0.08, 0.1, "IW_Kerb_Concrete", s0, faces=("l", "r", "ends"))   # footing
            if pierced:
                zp0, zp1 = bh - 0.4, bh - 0.2
                slab(m, a, b, n, 0.15, 0.1, zp0, wall, s0, faces=("l", "r", "top", "ends"))
                for sg in (1, -1):
                    o = n * (sg * 0.075)
                    m.quad2((a.x + o.x, a.y + o.y, zp0), (b.x + o.x, b.y + o.y, zp0), (b.x + o.x, b.y + o.y, zp1),
                            (a.x + o.x, a.y + o.y, zp1), "IW_Wall_BlockPierced",
                            [(s0 / 1.6, 0), ((s0 + L) / 1.6, 0), ((s0 + L) / 1.6, 1), (s0 / 1.6, 1)], two_sided=True)
                slab(m, a, b, n, 0.15, zp1, bh, wall, s0, faces=("l", "r", "ends"))
                slab(m, a, b, n, 0.17, bh, bh + 0.03, "IW_Kerb_Concrete", s0)
            else:
                slab(m, a, b, n, 0.15, 0.1, bh, wall, s0, faces=("l", "r", "ends"))
                slab(m, a, b, n, 0.17, bh, bh + 0.03, "IW_Kerb_Concrete", s0)
            s0 += L
        if kind == "block_fence":
            fh = w.get("fence_height", h - bh)
            z0 = bh + 0.03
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


def pole_slots(p):
    """Cable attachment points of a pole (power on the crossarms, then telecom and low voltage lower down)."""
    pos, f, r = pole_frame(p)
    h = p["height"]
    out = []
    for k in range(p["crossarms"]):
        z = h - 0.35 - 0.8 * k + 0.08
        for o in ARM_OFFS:
            q = pos + f * o
            out.append((q.x, q.y, z))
    for k in range(8):
        q = pos - f * 0.22
        out.append((q.x, q.y, h - 4.8 - 0.28 * k))
    return out


def low_slot(p):
    pos, f, r = pole_frame(p)
    q = pos + f * 0.2
    return (q.x, q.y, p["height"] - 4.2)


def build_poles(W, m):
    plates = {}
    import json
    cp = os.path.join(wlib.REPO, "Assets", "Iwatsuki", "Art", "Textures", "Streets_PolePlates", "Streets_PolePlates_cells.json")
    if os.path.exists(cp):
        plates = json.load(open(cp, encoding="utf-8"))["cells"]

    def cell_uv(k):
        cx, cy = k % 16, k // 16
        return (cx / 16 + 0.002, 1 - (cy + 1) / 4 + 0.002, (cx + 1) / 16 - 0.002, 1 - cy / 4 - 0.002)
    for p in W.L["poles"]:
        pos, f, r = pole_frame(p)
        h = p["height"]
        rz = math.atan2(f.y, f.x)
        m.cyl((pos.x, pos.y, -0.1), (pos.x, pos.y, h), 0.19, 10, "IW_Pole_Concrete", r1=0.12)
        if p.get("guard_sleeve"):
            m.cyl((pos.x, pos.y, 0.0), (pos.x, pos.y, 2.0), 0.205, 10, "IW_Stripe_YB", r1=0.197)
        for k in range(p["crossarms"]):
            z = h - 0.35 - 0.8 * k
            m.box((pos.x, pos.y, z), (0.08, 1.9, 0.08), "IW_Pole_Steel", rot_z=rz - math.pi / 2)
            for o in ARM_OFFS:
                q = pos + f * o
                m.cyl((q.x, q.y, z + 0.04), (q.x, q.y, z + 0.16), 0.045, 6, "IW_Pole_Insulator")
            # diagonal braces
            for o in (-0.6, 0.6):
                q = pos + f * o
                m.cyl((q.x, q.y, z - 0.03), (pos.x, pos.y, z - 0.5), 0.015, 3, "IW_Pole_Steel")
        if p.get("transformer"):
            q = pos - f * 0.45
            zt = h - 0.35 - 0.8 * p["crossarms"] - 1.4
            m.cyl((q.x, q.y, zt), (q.x, q.y, zt + 1.05), 0.24, 10, "IW_Pole_Transformer", cap0=True)
            m.box(((pos.x + q.x) / 2, (pos.y + q.y) / 2, zt + 0.6), (0.06, 0.4, 0.06), "IW_Pole_Steel", rot_z=rz - math.pi / 2)
            for k in range(2):
                qq = q + r * (0.1 * (2 * k - 1))
                m.cyl((qq.x, qq.y, zt + 1.05), (qq.x, qq.y, zt + 1.2), 0.03, 5, "IW_Pole_Insulator")
        # telecom bracket band and step bolts (simplified as a band)
        m.cyl((pos.x, pos.y, h - 5.0), (pos.x, pos.y, h - 4.7), 0.16, 8, "IW_Pole_Steel", cap1=False)
        # plates on the street side: number plate (1.7 m) and blue address plate (2.3 m) from the atlas
        q = pos + f * 0.2
        for txt, zc in zip(sorted(p.get("plates", []), key=lambda s: "丁目" in s), (1.75, 2.45)):
            key = txt if "丁目" in txt else p["id"]
            if key not in plates:
                continue
            uv = cell_uv(plates[key])
            m.panel((q.x, q.y, zc), (-r.x, -r.y, 0), (0, 0, 1), 0.12, 0.48, "IW_Pole_Plates", uv=uv)


def catenary(p0, p1, sag, segs):
    p0, p1 = Vector(p0), Vector(p1)
    return [p0.lerp(p1, i / segs) - Vector((0, 0, 4 * sag * (i / segs) * (1 - i / segs))) for i in range(segs + 1)]


def build_wires(W, m):
    poles = {p["id"]: p for p in W.L["poles"]}
    n = 0
    for w in W.L["wires"]:
        pa = poles.get(w["from"])
        if pa is None:
            continue
        cnt = w.get("count", 1)
        sag = w.get("sag", 0.4)
        if isinstance(w["to"], str):
            pb = poles.get(w["to"])
            if pb is None:
                continue
            sa, sb = pole_slots(pa), pole_slots(pb)
            for i in range(cnt):
                if w.get("kind") == "cross":
                    a, b = sa[i % len(sa)], sb[i % len(sb)]
                else:
                    a, b = sa[min(i, len(sa) - 1)], sb[min(i, len(sb) - 1)]
                L = (Vector(a) - Vector(b)).length
                segs = max(4, min(12, int(L / 3.5)))
                power = i < 3 * min(pa["crossarms"], pb["crossarms"])
                s_i = sag * (0.85 + 0.12 * (i % 4)) * (1.0 if power else 1.35)
                m.tube(catenary(a, b, s_i, segs), 0.011 if power else 0.018, 4, "IW_Wire", smooth=True)
                n += 1
        else:
            a = low_slot(pa)
            b = wlib.lay2bl(w["to"])
            for i in range(cnt):
                aa = (a[0], a[1], a[2] - 0.25 * i)
                bb = (b[0], b[1], b[2] - 0.2 * i)
                L = (Vector(aa) - Vector(bb)).length
                m.tube(catenary(aa, bb, sag * (1 + 0.2 * i), max(3, min(8, int(L / 3)))), 0.009, 3, "IW_Wire")
                n += 1
    return n


def build_lamps(W, m):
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
            start = base + dn * 0.15
            pts = []
            for k in range(7):
                u = k / 6
                q = start + dn * ((L - 0.15) * u)
                z = pos3.z + 0.9 - 0.9 * (u ** 1.6) + 0.25 * math.sin(math.pi * u)
                pts.append((q.x, q.y, z))
            m.tube(pts, 0.03, 4, "IW_Lamp_Housing")
            # LED head: flat box with an emissive underside (W§8 cool white)
            rz = math.atan2(dn.y, dn.x)
            m.box((pos3.x + dn.x * 0.15, pos3.y + dn.y * 0.15, pos3.z + 0.02), (0.6, 0.26, 0.09), "IW_Lamp_Housing", rot_z=rz,
                  bottom=False)
            c = Vector((pos3.x + dn.x * 0.15, pos3.y + dn.y * 0.15))
            t = Vector((-dn.y, dn.x))
            q = [c - dn * 0.26 - t * 0.1, c - dn * 0.26 + t * 0.1, c + dn * 0.26 + t * 0.1, c + dn * 0.26 - t * 0.1]
            zz = pos3.z - 0.026
            m.face([(p.x, p.y, zz) for p in q][::-1], "IW_Lamp_LED_Cool", [(0, 0), (1, 0), (1, 1), (0, 1)])
        elif lp["kind"] in ("lantern3", "urakoji_lantern", "plain_pole", "wall"):
            # castle-town lantern posts (W§3.6): dark-green post, 2-3 lantern globes on curved arms, warm
            ph = lp.get("post_height", 5.5)
            c = Vector((pos3.x, pos3.y))
            m.cyl((c.x, c.y, 0), (c.x, c.y, 0.5), 0.16, 8, "IW_Lamp_Post_Green", r1=0.12)
            m.cyl((c.x, c.y, 0.5), (c.x, c.y, ph), 0.08, 8, "IW_Lamp_Post_Green", r1=0.06)
            m.cyl((c.x, c.y, ph), (c.x, c.y, ph + 0.35), 0.05, 6, "IW_Lamp_Post_Green", r1=0.0)
            ng = lp.get("globes", 3) if lp["kind"] == "lantern3" else 1
            zg = pos3.z
            for k in range(ng):
                ang = math.atan2(f.y, f.x) + (2 * math.pi * k / ng if ng > 2 else (k - 0.5) * math.pi)
                dv = Vector((math.cos(ang), math.sin(ang)))
                tip = c + dv * 0.55
                arc = [(c.x + dv.x * 0.55 * u, c.y + dv.y * 0.55 * u, zg + 0.55 + 0.25 * math.sin(math.pi * u * 0.9)) for u in
                       (0, 0.25, 0.5, 0.75, 1.0)]
                m.tube(arc, 0.025, 4, "IW_Lamp_Post_Green")
                # lantern: hexagonal glass body + dark cap
                m.cyl((tip.x, tip.y, zg - 0.22), (tip.x, tip.y, zg + 0.22), 0.15, 6, "IW_Lamp_Lantern_Warm", r1=0.17,
                      cap0=True, smooth=False)
                m.cyl((tip.x, tip.y, zg + 0.22), (tip.x, tip.y, zg + 0.4), 0.21, 6, "IW_Lamp_Post_Green", r1=0.02,
                      cap0=True, smooth=False)
                m.cyl((tip.x, tip.y, zg + 0.4), (tip.x, tip.y, zg + 0.7), 0.012, 3, "IW_Lamp_Post_Green")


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
        m = MB()
        for rid in groups[name]:
            build_road(W, rid, m, mk)
        if name == "Streets_Roads_R122":
            junction_pads(W, m)
        emit(name, [m])
    road_text_quads(W, mk)
    mb_back = MB()
    mk_back = MB()
    for rid in backdrop:
        build_road(W, rid, mb_back, mk_back)
    emit("Streets_Markings", [mk])
    lots, lots_soft = MB(), MB()
    build_lots(W, lots, lots_soft)
    emit("Streets_Ground_Lots", [lots, lots_soft])
    walls, boards = MB(), MB()
    for w in L["walls"]:
        build_wall(W, boards if w["kind"] == "board" else walls, w)
    for bd in L["boundaries"]:
        if bd["kind"] == "hoarding":
            build_hoarding(walls, bd["polyline"], bd.get("height", 3.0))
        elif bd["kind"] == "road_closed" and not bd.get("works"):
            build_barrier(walls, bd["polyline"])          # works: true = road works built from kit props (layout, W§2.3)
    emit("Streets_Walls", [walls, boards])
    rail, track, cat = MB(), MB(), MB()
    build_railway(W, rail, track, cat)
    emit("Streets_Railway", [rail, track, cat], names=["Streets_Railway", "Streets_Railway_Track", "Streets_Railway_Wires"])
    poles = MB()
    build_poles(W, poles)
    emit("Streets_Poles", [poles])
    wires = MB()
    nw = build_wires(W, wires)
    wlib.log("cables", nw)
    emit("Streets_Wires", [wires])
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
