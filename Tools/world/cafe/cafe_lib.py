"""cafe_lib.py - mesh helpers for the café build (owner: café modeller). Polygon soup with per-face material names and metric UVs,
modelled either in the café's local frame (x = SW along the front, y = back, z = up above FFL; see cafe_common.py) or in a kit
piece's own frame (Blender: X right seen from the front, Y back, front faces -Y, origin at the footprint centre on the floor).

The café frame is left-handed in the world (x = bearing 235, y = bearing 325), so MB.to_object(world=True) maps every vertex to the
world and reverses each polygon's winding; normals then point the same way they did in the local model.
"""
import math

import bpy

import cafe_common as C


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    l = math.sqrt(dot(a, a))
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 1.0)


def newell(pts):
    n = [0.0, 0.0, 0.0]
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        n[0] += (p[1] - q[1]) * (p[2] + q[2]); n[1] += (p[2] - q[2]) * (p[0] + q[0]); n[2] += (p[0] - q[0]) * (p[1] + q[1])
    return norm(n)


MAT_COLORS = {}          # material name -> preview colour (filled by cafe_build from the registry)
MAT_SPECS = {}           # material name -> registry entry (cafe_materials.MATERIALS); textures are used by the Blender previews
REPO = None              # repository root (set by cafe_build) for the texture paths of the registry


def _lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def _img(path):
    import os
    if not path or REPO is None:
        return None
    full = os.path.join(REPO, path)
    if not os.path.exists(full):
        return None
    im = bpy.data.images.get(os.path.basename(full))
    return im or bpy.data.images.load(full, check_existing=True)


def get_mat(name):
    """Blender material for a registry name. Only the name reaches Unity (FBX, path_mode STRIP); the node set is for previews."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    spec = MAT_SPECS.get(name, {})
    col, em = MAT_COLORS.get(name, ((0.6, 0.6, 0.6), None))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    lin = _lin(col)
    m.diffuse_color = (*lin, 1.0)
    if bsdf is None:
        return m
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = max(0.05, 1.0 - float(spec.get("smoothness", 0.3)))
    bsdf.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    tl = spec.get("tiling") or [1, 1]
    uvn = None

    def tex(path, non_color=False):
        nonlocal uvn
        im = _img(path)
        if im is None:
            return None
        if uvn is None:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            uvn = nt.nodes.new("ShaderNodeMapping")
            uvn.inputs["Scale"].default_value = (tl[0], tl[1], 1.0)
            nt.links.new(tc.outputs["UV"], uvn.inputs["Vector"])
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        if non_color:
            im.colorspace_settings.name = "Non-Color"
        nt.links.new(uvn.outputs["Vector"], t.inputs["Vector"])
        return t

    ta = tex(spec.get("albedo"))
    if ta is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(ta.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = (*lin, 1.0)
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        if spec.get("cutout"):
            nt.links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])
            try:
                m.blend_method = "CLIP"
            except Exception:
                pass
    if em is not None:
        le = _lin(em)
        te = tex(spec.get("emissionTex"))
        bsdf.inputs["Emission Strength"].default_value = 2.0
        if te is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            nt.links.new(te.outputs["Color"], mix.inputs[6])
            mix.inputs[7].default_value = (*le, 1.0)
            nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = (*le, 1.0)
    if name.startswith("IW_Cafe_Glass"):          # previews: see-through glass
        bsdf.inputs["Alpha"].default_value = 0.25
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    # previews cull back faces like Unity (review C2-B X1: Cycles rendered the back of the outer walls, so the missing interior
    # wall faces never showed in a preview): back-facing samples are a Transparent BSDF
    out = next((nd for nd in nt.nodes if nd.type == "OUTPUT_MATERIAL"), None)
    if out is not None:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return m


TRACK = None           # cafe_build sets a list here: every MB created is logged with its source line (review C2-B X1 export check)


class MB:
    """Polygon soup: vertices not shared (flat shading), one material name and UV list per face."""

    def __init__(self):
        self.V, self.F, self.UV, self.MI, self.mats, self._mi = [], [], [], [], [], {}
        self.consumed = False          # True once merged into another MB with extend() (then it need not be exported itself)
        if TRACK is not None:
            import sys
            f = sys._getframe(1)
            TRACK.append((self, "%s:%d" % (f.f_code.co_filename.rsplit("/", 1)[-1], f.f_lineno)))

    def _m(self, name):
        assert name.startswith("IW_Cafe_"), name
        if name not in self._mi:
            self._mi[name] = len(self.mats); self.mats.append(name)
        return self._mi[name]

    def poly(self, pts, mat, uv=None, uvscale=1.0):
        pts = [(float(p[0]), float(p[1]), float(p[2])) for p in pts]
        if uv is None:
            n = newell(pts)
            ax = max(range(3), key=lambda i: abs(n[i]))
            if ax == 2:
                uv = [(p[0], p[1] * (1 if n[2] > 0 else -1)) for p in pts]
            elif ax == 0:
                uv = [(p[1] * (1 if n[0] > 0 else -1), p[2]) for p in pts]
            else:
                uv = [(p[0] * (-1 if n[1] > 0 else 1), p[2]) for p in pts]
            uv = [(u / uvscale, v / uvscale) for u, v in uv]
        b = len(self.V)
        self.V.extend(pts); self.F.append(tuple(range(b, b + len(pts)))); self.UV.append(list(uv)); self.MI.append(self._m(mat))

    def poly_n(self, pts, n, mat, uv=None, uvscale=1.0):
        if dot(newell(pts), n) < 0:
            pts = pts[::-1]
            if uv is not None:
                uv = uv[::-1]
        self.poly(pts, mat, uv, uvscale)

    def quad_uv(self, pts, n, mat, rect):
        """Quad with an atlas cell: pts in order bottom-left, bottom-right, top-right, top-left seen from the side n points to."""
        u0, v0, u1, v1 = rect
        uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if dot(newell(pts), n) < 0:
            pts = pts[::-1]; uv = uv[::-1]
        self.poly(pts, mat, uv)

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def extend(self, other, fn=None):
        other.consumed = True
        b = len(self.V)
        for v in other.V:
            self.V.append(fn(v) if fn else v)
        for f, uv, mi in zip(other.F, other.UV, other.MI):
            self.F.append(tuple(i + b for i in f)); self.UV.append(uv); self.MI.append(self._m(other.mats[mi]))

    def to_object(self, name, world=False, location=(0, 0, 0), collection=None):
        """world=True: vertices are café-local (x, y, z above FFL) and go to Blender world coordinates (winding reversed)."""
        V, F, UV = self.V, self.F, self.UV
        if world:
            V = []
            for (x, y, z) in self.V:
                wx, wz = C.to_world(x, y)
                V.append((wx, wz, z + C.FFL))
            F = [tuple(reversed(f)) for f in self.F]
            UV = [list(reversed(u)) for u in self.UV]
        me = bpy.data.meshes.new(name)
        me.from_pydata(V, [], F)
        uvl = me.uv_layers.new(name="UVMap")
        k = 0
        for poly_uv in UV:
            for (u, v) in poly_uv:
                uvl.data[k].uv = (u, v); k += 1
        for mn in self.mats:
            me.materials.append(get_mat(mn))
        me.polygons.foreach_set("material_index", self.MI)
        me.validate(clean_customdata=False)
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = location
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


# ------------------------------------------------------------------------------------------------ primitives
RECORD = None          # cafe_clearance.py sets a list here to log every box / sign quad (wall-hung overlap test, review D2)

def box(mb, x0, x1, y0, y1, z0, z1, mat, skip=(), uvscale=1.0, mats=None):
    """Axis box. skip: subset of 'xXyYzZ' (x = -x face, X = +x face ...). mats: optional dict face-letter -> material."""
    if x1 < x0: x0, x1 = x1, x0
    if y1 < y0: y0, y1 = y1, y0
    if z1 < z0: z0, z1 = z1, z0
    if RECORD is not None:
        RECORD.append(("box", id(mb), (x0, x1, y0, y1, z0, z1), mat))
    faces = {
        "x": ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
        "X": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
        "y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        "Y": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
        "z": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1)),
        "Z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
    }
    for k, (pts, n) in faces.items():
        if k in skip:
            continue
        mb.poly_n(pts, n, (mats or {}).get(k, mat), uvscale=uvscale)


def cyl(mb, cx, cy, z0, z1, r, mat, n=12, caps=(True, True), r1=None, axis="z"):
    """Prism / frustum along z (or 'x' / 'y'), centre (cx, cy) in the other two axes."""
    r1 = r if r1 is None else r1
    def P(a, h, rr):
        c, s = math.cos(a) * rr, math.sin(a) * rr
        if axis == "z":
            return (cx + c, cy + s, h)
        if axis == "x":
            return (h, cx + c, cy + s)
        return (cx + c, h, cy + s)
    ax = {"z": (0, 0, 1), "x": (1, 0, 0), "y": (0, 1, 0)}[axis]
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pts = [P(a0, z0, r), P(a1, z0, r), P(a1, z1, r1), P(a0, z1, r1)]
        am = (a0 + a1) / 2
        if axis == "z":
            out = (math.cos(am), math.sin(am), 0)
        elif axis == "x":
            out = (0, math.cos(am), math.sin(am))
        else:
            out = (math.cos(am), 0, math.sin(am))
        L = 2 * math.pi * max(r, r1)
        mb.poly_n(pts, out, mat, uv=[(i / n * L, z0), ((i + 1) / n * L, z0), ((i + 1) / n * L, z1), (i / n * L, z1)])
    if caps[0] and r > 1e-4:
        mb.poly_n([P(2 * math.pi * i / n, z0, r) for i in range(n)], mul(ax, -1), mat)
    if caps[1] and r1 > 1e-4:
        mb.poly_n([P(2 * math.pi * i / n, z1, r1) for i in range(n)], ax, mat)


def sphere(mb, cx, cy, cz, r, mat, n=10, m=6, zcut=None):
    """UV sphere; zcut (relative -1..1) keeps only the part below/above: (lo, hi)."""
    lo, hi = zcut if zcut else (-1.0, 1.0)
    rings = []
    for j in range(m + 1):
        t = -math.pi / 2 + math.pi * j / m
        zz = math.sin(t)
        if zz < lo - 1e-6 or zz > hi + 1e-6:
            rings.append(None); continue
        rings.append([(cx + r * math.cos(t) * math.cos(2 * math.pi * i / n), cy + r * math.cos(t) * math.sin(2 * math.pi * i / n), cz + r * zz) for i in range(n)])
    for j in range(m):
        a, b = rings[j], rings[j + 1]
        if a is None or b is None:
            continue
        for i in range(n):
            pts = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
            c = mul(add(add(pts[0], pts[1]), add(pts[2], pts[3])), 0.25)
            pts2 = [p for k, p in enumerate(pts) if p != pts[k - 1]]
            if len(pts2) >= 3:
                mb.poly_n(pts2, sub(c, (cx, cy, cz)), mat)


def wall_with_holes(mb, axis, c, a0, a1, z0, z1, holes, t, mat, mat_b=None, cap_mat=None, sides="both", reveals=True, ends=True, top=True):
    """A wall slab: axis 'x' = wall runs along x at y = c (thickness t centred), axis 'y' = runs along y at x = c.
    holes: list of (a0, a1, z0, z1) openings (reveals get cap_mat). Faces: '-' side (y0 / x0) mat, '+' side mat_b."""
    mat_b = mat_b or mat
    cap_mat = cap_mat or mat
    h0, h1 = c - t / 2, c + t / 2
    # split into vertical strips at hole edges
    xs = sorted({a0, a1} | {max(a0, min(a1, h[0])) for h in holes} | {max(a0, min(a1, h[1])) for h in holes})
    def P(a, z, d):
        return (a, d, z) if axis == "x" else (d, a, z)
    n_minus = (0, -1, 0) if axis == "x" else (-1, 0, 0)
    n_plus = mul(n_minus, -1)
    for i in range(len(xs) - 1):
        s0, s1 = xs[i], xs[i + 1]
        if s1 - s0 < 1e-5:
            continue
        mid = (s0 + s1) / 2
        cuts = sorted([(h[2], h[3]) for h in holes if h[0] <= mid <= h[1]])
        zs = []
        cur = z0
        for (hz0, hz1) in cuts:
            if hz0 > cur:
                zs.append((cur, hz0))
            cur = max(cur, hz1)
        if cur < z1:
            zs.append((cur, z1))
        for (za, zb) in zs:
            if sides in ("both", "-"):
                mb.poly_n([P(s0, za, h0), P(s1, za, h0), P(s1, zb, h0), P(s0, zb, h0)], n_minus, mat)
            if sides in ("both", "+"):
                mb.poly_n([P(s0, za, h1), P(s1, za, h1), P(s1, zb, h1), P(s0, zb, h1)], n_plus, mat_b)
            # reveal caps at hole top/bottom
            if reveals and za > z0 + 1e-5:
                mb.poly_n([P(s0, za, h0), P(s1, za, h0), P(s1, za, h1), P(s0, za, h1)], (0, 0, -1), cap_mat)
            if reveals and zb < z1 - 1e-5:
                mb.poly_n([P(s0, zb, h0), P(s1, zb, h0), P(s1, zb, h1), P(s0, zb, h1)], (0, 0, 1), cap_mat)
    # reveal side jambs
    for (ha0, ha1, hz0, hz1) in (holes if reveals else []):
        for a, sgn in ((ha0, 1), (ha1, -1)):
            if a0 + 1e-5 < a < a1 - 1e-5:
                n = (sgn, 0, 0) if axis == "x" else (0, sgn, 0)
                mb.poly_n([P(a, hz0, h0), P(a, hz0, h1), P(a, min(hz1, z1), h1), P(a, min(hz1, z1), h0)], n, cap_mat)
    # wall ends
    for a, sgn in (((a0, -1), (a1, 1)) if ends else ()):
        n = (sgn, 0, 0) if axis == "x" else (0, sgn, 0)
        mb.poly_n([P(a, z0, h0), P(a, z0, h1), P(a, z1, h1), P(a, z1, h0)], n, cap_mat)
    if top:
        mb.poly_n([P(a0, z1, h0), P(a1, z1, h0), P(a1, z1, h1), P(a0, z1, h1)], (0, 0, 1), cap_mat)


def rod(mb, p0, p1, r, mat, n=6):
    """Prism of radius r between two arbitrary points (a leaning umbrella, a stair stringer, a strut)."""
    d = sub(p1, p0)
    L = math.sqrt(dot(d, d))
    if L < 1e-6:
        return
    w = mul(d, 1.0 / L)
    a = (0, 0, 1) if abs(w[2]) < 0.9 else (1, 0, 0)
    u = norm(cross(w, a))
    v = cross(w, u)
    ring = lambda p, i: add(p, add(mul(u, r * math.cos(2 * math.pi * i / n)), mul(v, r * math.sin(2 * math.pi * i / n))))
    for i in range(n):
        q = [ring(p0, i), ring(p0, i + 1), ring(p1, i + 1), ring(p1, i)]
        c = mul(add(ring(p0, i), ring(p0, i + 1)), 0.5)
        mb.poly_n(q, sub(c, p0), mat)
    mb.poly_n([ring(p0, i) for i in range(n)], mul(w, -1), mat)
    mb.poly_n([ring(p1, i) for i in range(n)], w, mat)


def slab(mb, pts2, z0, z1, mat):
    """Vertical prism over a convex 2D polygon (x, y) from z0 to z1 (stair stringers seen side-on, wedges)."""
    n = len(pts2)
    mb.poly_n([(x, y, z1) for (x, y) in pts2], (0, 0, 1), mat)
    mb.poly_n([(x, y, z0) for (x, y) in pts2], (0, 0, -1), mat)
    cx = sum(p[0] for p in pts2) / n
    cy = sum(p[1] for p in pts2) / n
    for i in range(n):
        (ax, ay), (bx, by) = pts2[i], pts2[(i + 1) % n]
        mb.poly_n([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], ((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0), mat)
