"""atlas.py - photographs modelled plants into the two pictures of a leaf set (Design/AssetQuality/plants/BRIEF.md "Pictures").

Leaves, blades and flowers are built in 3D (leaves.py), laid out in metres in the frame of the card (x right, y up, z towards the eye) and rendered straight
from the front into a cell: colour (with a little depth between the leaves), normal, light through the leaf, gloss, coverage. No light is painted in.

    import atlas as A, leaves as L
    at = A.Atlas("Herbs", (2048, 2048))                       # writes Assets/Iwatsuki/Art/Textures/Plant_Herbs/Plant_Herbs_Color.png + _Surf.png
    zel = L.leaf_set("zelkova", 6, seed=1, ppm=1870)          # six different leaves (pictures for 1870 pixels per metre)
    c = at.cell("spray", (0, 0, 1024, 1024), L.twig(zel, length=0.45, seed=3))       # x, y (from the top left), w, h in pixels; the camera fits itself
    c = at.cell("tuft", (1024, 0, 1024, 1024), meshes, ppm=1500, foot=True)          # fixed scale; foot=True: y = 0 (the ground) is the lower edge
    c = at.cell("leaf", (0, 1024, 512, 512), meshes, mean=(0.21, 0.26, 0.11))        # mean albedo of the covered pixels pulled to this colour
    at.strip("blade", (512, 1024, 128, 1024), L.blade_strip(...))                    # flat picture with coverage 1 for real geometry
    at.save()                                                 # pictures, Tools/world/plants/cells/Herbs.json, contact sheet in /home/user/pw/work/atlas/sheets/

A mesh generator (no rendering, no GL needed) reads the cells back:

    C = A.load_cells("Herbs")
    c = C["spray"]
    c.size            width and height in metres            c.window   x0, y0, x1, y1 in metres of the scene (0, 0 = root or foot of the plant)
    c.uv(x, y)        UV of a point of the scene in metres  c.rect     u0, v0, u1, v1 of the cell, v up
    c.card(nu, nv)    (points (x, y), uvs, quads): a card trimmed to the plant, row by row; bend it as you like
    c.coverage, c.mean, c.ppm, c.boxes (rects of the parts of a strip)

Work on one cell: Atlas(name, size, update=True) loads the pictures that are there; cells you do not call stay as they are.

Scene = list of Mesh (metres). Mesh(v, f, uv, mat, col): col = per vertex tint RGB and light-through factor A. Mat = pictures of a leaf (or one flat colour: Mat.flat).
Command line:  atlas.py sheet <Set or folder> [out.png] | zoom <Set> <cell> [out.png] | check <Set>
No GPU needed (Mesa llvmpipe through EGL). Deterministic.
"""
import json
import math
import os
import sys
import time

os.environ.setdefault("LP_NUM_THREADS", "2")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
CELLS = os.path.join(HERE, "cells")
SHEETS = os.environ.get("ATLAS_SHEETS", "/home/user/pw/work/atlas/sheets")


# ---------------------------------------------------------------- what a scene is made of

def _u8(a):
    a = np.asarray(a)
    return a if a.dtype == np.uint8 else np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)


class Mat:
    """Pictures of one leaf, all of one size, row 0 = top (tip of the leaf).
    top (h, w, 3 or 4) sRGB 0-1 or bytes, A = outline; under (h, w, 3) or None (made from top: paler, greyer); normal (h, w, 2) x right, y up, -1..1 or None;
    through (h, w) 0.5 = ordinary leaf; gloss (h, w) 0.5 = ordinary leaf. relief = strength of the normal, under_gloss = gloss of the underside."""
    __slots__ = ("top", "under", "surf", "relief", "under_gloss", "name", "_gl", "__weakref__")

    def __init__(self, top, under=None, normal=None, through=0.5, gloss=0.5, relief=1.0, under_gloss=0.45, name=""):
        top = np.asarray(top)
        h, w = top.shape[:2]
        t = _u8(top)
        if t.shape[2] == 3:
            t = np.dstack([t, np.full((h, w), 255, np.uint8)])
        self.top = np.ascontiguousarray(t)
        if under is None:
            g = t[..., :3].astype(np.float32) / 255
            grey = g.mean(2, keepdims=True)
            under = 0.45 * g + 0.55 * (grey * np.array([0.95, 1.05, 0.80], np.float32) + 0.10)
        self.under = np.ascontiguousarray(np.dstack([_u8(under)[..., :3], self.top[..., 3]]))
        s = np.empty((h, w, 4), np.uint8)
        if normal is None:
            s[..., :2] = 128
        elif np.asarray(normal).dtype == np.uint8:
            s[..., :2] = np.asarray(normal)[..., :2]
        else:
            s[..., :2] = np.clip(np.rint(np.asarray(normal)[..., :2] * 127) + 128, 1, 255)
        s[..., 2] = _u8(np.broadcast_to(np.asarray(through, np.float32) if not isinstance(through, np.ndarray) else through, (h, w)))
        s[..., 3] = _u8(np.broadcast_to(np.asarray(gloss, np.float32) if not isinstance(gloss, np.ndarray) else gloss, (h, w)))
        self.surf = s
        self.relief, self.under_gloss, self.name, self._gl = relief, under_gloss, name, None

    @staticmethod
    def flat(color, through=0.0, gloss=0.3, under=None, name="flat"):
        t = np.broadcast_to(np.asarray(color, np.float32)[:3], (2, 2, 3))
        u = t if under is None else np.broadcast_to(np.asarray(under, np.float32)[:3], (2, 2, 3))
        return Mat(t, u, None, float(through), float(gloss), name=name)


WHITE = Mat.flat((1, 1, 1), 1.0, 0.3, name="white")          # for meshes coloured by their vertices only: col = (r, g, b, through)


class Mesh:
    """v (n, 3) metres, f (m, 3) counter-clockwise seen from the upper side, uv (n, 2) v up, mat, col (n, 4) or (4,) tint and through factor."""
    __slots__ = ("v", "f", "uv", "mat", "col")

    def __init__(self, v, f, uv=None, mat=WHITE, col=(1, 1, 1, 1)):
        self.v = np.asarray(v, np.float32).reshape(-1, 3)
        self.f = np.asarray(f, np.int32).reshape(-1, 3)
        self.uv = np.zeros((len(self.v), 2), np.float32) if uv is None else np.asarray(uv, np.float32).reshape(-1, 2)
        self.mat = mat
        c = np.asarray(col, np.float32)
        if c.shape[-1] == 3:
            c = np.concatenate([c, np.ones(c.shape[:-1] + (1,), np.float32)], -1)
        self.col = np.array(np.broadcast_to(c, (len(self.v), 4)), np.float32)

    def copy(self):
        return Mesh(self.v.copy(), self.f, self.uv, self.mat, self.col.copy())

    def move(self, d):
        return Mesh(self.v + np.asarray(d, np.float32), self.f, self.uv, self.mat, self.col)

    def scale(self, s):
        return Mesh(self.v * np.asarray(s, np.float32), self.f, self.uv, self.mat, self.col)

    def turn(self, axis, angle, about=(0, 0, 0)):
        """Rotated by angle (radians) round an axis through `about`."""
        p = np.asarray(about, np.float32)
        return Mesh((self.v - p) @ rotation(axis, angle).T.astype(np.float32) + p, self.f, self.uv, self.mat, self.col)

    def frame(self, R, t=(0, 0, 0)):
        """v' = R v + t with R (3, 3)."""
        return Mesh(self.v @ np.asarray(R, np.float32).T + np.asarray(t, np.float32), self.f, self.uv, self.mat, self.col)

    def tint(self, rgb, through=1.0):
        return Mesh(self.v, self.f, self.uv, self.mat, self.col * np.array([*rgb, through], np.float32))


def rotation(axis, a):
    x, y, z = np.asarray(axis, float) / (np.linalg.norm(axis) + 1e-12)
    c, s = math.cos(a), math.sin(a)
    k = 1 - c
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s], [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


def flatten(scene):
    """A scene may be a mesh, or lists in lists of meshes."""
    if isinstance(scene, Mesh):
        return [scene]
    out = []
    for m in scene:
        out.extend(flatten(m))
    return out


def moved(scene, d=(0, 0, 0), axis=None, angle=0.0, scale=1.0, about=(0, 0, 0)):
    """The whole scene turned round `axis` through `about`, scaled, moved."""
    out = []
    for m in flatten(scene):
        if axis is not None and angle:
            m = m.turn(axis, angle, about)
        if scale != 1.0:
            m = m.scale(scale)
        out.append(m.move(d))
    return out


def bounds(scene):
    ms = flatten(scene)
    lo = np.min([m.v.min(0) for m in ms if len(m.v)], 0)
    hi = np.max([m.v.max(0) for m in ms if len(m.v)], 0)
    return lo, hi


def _normals(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    out = np.empty_like(v)
    idx = f.T.reshape(-1)
    for k in range(3):
        out[:, k] = np.bincount(idx, np.tile(n[:, k], 3), len(v))
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.maximum(ln, 1e-12)


# ---------------------------------------------------------------- the camera (OpenGL)

_VS = """#version 330
uniform vec4 win; uniform vec2 zr;
in vec3 pos; in vec3 nor; in vec2 uv; in vec4 col;
out vec3 p; out vec3 n; out vec2 t; out vec4 c;
void main() { p = pos; n = nor; t = uv; c = col;
  gl_Position = vec4((pos.xy - win.xy) / (win.zw - win.xy) * 2 - 1, (zr.y - pos.z) / (zr.y - zr.x) * 2 - 1, 1); }"""
_FS = """#version 330
uniform sampler2D top, und, srf; uniform float relief, ugloss, bias;
in vec3 p; in vec3 n; in vec2 t; in vec4 c;
layout(location = 0) out vec4 oc; layout(location = 1) out vec4 os;
void main() {
  bool back = !gl_FrontFacing;
  vec4 a = back ? texture(und, t, bias) : texture(top, t, bias);
  if (a.a < 0.5) discard;
  vec4 s = texture(srf, t, bias);
  vec3 N = normalize(n);
  vec3 dx = dFdx(p), dy = dFdy(p); vec2 ux = dFdx(t), uy = dFdy(t);
  float sd = ux.x * uy.y - ux.y * uy.x < 0 ? -1 : 1;
  vec3 T = (dx * uy.y - dy * ux.y) * sd, B = (dy * ux.x - dx * uy.x) * sd;
  float k = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-24));
  vec2 b = (s.rg * 255 - 128) / 127 * relief * (back ? 1.35 : 1.0);
  vec3 m = N * sqrt(max(0.05, 1 - dot(b, b))) + (T * b.x + B * b.y) * k;
  m = normalize(m); if (back) m = -m;
  m.z = max(m.z, 0.08); m = normalize(m);
  oc = vec4(a.rgb * c.rgb, 1);
  os = vec4((m.xy * 127 + 128) / 255, s.b * c.a, s.a * (back ? ugloss : 1.0));
}"""
# optical depth of everything along the line of sight: 1 for a thin leaf, 4 for wood
_FS_TAU = """#version 330
uniform sampler2D top, srf; uniform float bias; in vec3 p; in vec3 n; in vec2 t; in vec4 c; out vec4 o;
void main() { if (texture(top, t, bias).a < 0.5) discard; o = vec4(4 - 3 * clamp(texture(srf, t, bias).b * c.a * 2, 0, 1), 0, 0, 1); }"""
_VS_SH = """#version 330
uniform mat4 sm; in vec3 pos; in vec2 uv; out vec2 t; void main() { t = uv; gl_Position = sm * vec4(pos, 1); }"""
_FS_SH = """#version 330
uniform sampler2D top; in vec2 t; void main() { if (texture(top, t).a < 0.5) discard; }"""
_VS_Q = """#version 330
in vec2 q; out vec2 s; void main() { s = q * 0.5 + 0.5; gl_Position = vec4(q, 0, 1); }"""
# share of the open sky over the leaf (its own hemisphere), %d directions a pass, shadow maps side by side in one picture
_FS_AO = """#version 330
uniform sampler2D dep, srf; uniform sampler2DShadow sh; uniform vec4 win; uniform vec2 zr; uniform float nb; uniform mat4 sm[16]; uniform vec3 dir[16]; in vec2 s; out vec4 o;
void main() {
  float d = texture(dep, s).r; if (d >= 1) { o = vec4(0); return; }
  vec3 p = vec3(mix(win.xy, win.zw, s), mix(zr.y, zr.x, d));
  vec3 n; n.xy = (texture(srf, s).rg * 255 - 128) / 127; n.z = sqrt(max(0, 1 - dot(n.xy, n.xy)));
  float a = 0, w = 0;
  for (int i = 0; i < 16; i++) {
    float c = dot(n, dir[i]); if (c <= 0.03) continue;
    vec4 q = sm[i] * vec4(p + n * nb + dir[i] * nb, 1);
    vec2 tile = vec2(i %% 4, i / 4);
    vec3 u = vec3((q.xy * 0.5 + 0.5 + tile) * 0.25, q.z * 0.5 + 0.5);
    a += c * texture(sh, u); w += c;
  }
  o = vec4(a, w, 0, 1); }""".replace("%%", "%").replace("%d", "16")
_FS_RES = """#version 330
uniform sampler2D col, srf, tau, ao; uniform int ss; uniform ivec2 org; uniform float depth, aomax, behind, radius, blur;
layout(location = 0) out vec4 oc; layout(location = 1) out vec4 os; layout(location = 2) out vec4 oa;
void main() {
  ivec2 b = (ivec2(gl_FragCoord.xy) + org) * ss; int r = int(ceil(radius * ss));
  vec4 c = vec4(0), s = vec4(0); float w = 0, cov = 0, wa = 0; vec2 sz = vec2(textureSize(col, 0));
  float beh = 0, bw = 0;                                                // what lies behind the front leaf, blurred: light spreads inside a leaf, a thin stem behind it is a soft shadow
  for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) {
    ivec2 q = b + ss / 2 + ivec2(round(vec2(i, j) * blur / 3)); if (q.x < 0 || q.y < 0 || q.x >= int(sz.x) || q.y >= int(sz.y)) continue;
    float g = exp(-0.22 * float(i * i + j * j)); bw += g; if (texelFetch(col, q, 0).a <= 0) continue;
    beh += g * max(0, texelFetch(tau, q, 0).r - (4 - 3 * clamp(texelFetch(srf, q, 0).b * 2, 0, 1)));
  }
  beh /= max(bw, 1e-4);
  for (int j = -r; j < ss + r; j++) for (int i = -r; i < ss + r; i++) {
    ivec2 q = b + ivec2(i, j); if (q.x < 0 || q.y < 0 || q.x >= int(sz.x) || q.y >= int(sz.y)) continue;
    vec2 e = abs(vec2(i, j) + 0.5 - ss * 0.5) / ss;                     // distance from the middle of the pixel in pixels
    vec4 a = texelFetch(col, q, 0);
    float g = max(0, 1 - e.x / (0.5 + radius)) * max(0, 1 - e.y / (0.5 + radius));
    wa += g; cov += g * a.a;
    float h = (e.x < 0.5 && e.y < 0.5) ? 1.0 : 0.12 * g; h *= a.a; if (h <= 0) continue;
    vec4 t = texelFetch(srf, q, 0);
    vec2 k = texture(ao, (vec2(q) + 0.5) / sz).rg;
    float open = k.y > 0 ? clamp(k.x / k.y / aomax, 0, 1) : 1.0;
    c += h * vec4(a.rgb * (1 - depth * (1 - open)), open);
    s += h * vec4(t.rg, t.b * mix(1.0, exp(-0.55 * beh), behind), t.a); w += h;
  }
  oc = w > 0 ? vec4(c.rgb / w, cov / wa) : vec4(0); os = w > 0 ? s / w : vec4(0.502, 0.502, 0.5, 0.5); oa = vec4(w > 0 ? c.a / w : 0.0);
}"""


class _GL:
    ctx = None

    def __init__(self):
        import moderngl
        self.m = moderngl
        self.ctx = c = moderngl.create_standalone_context(backend="egl")
        self.geo = c.program(vertex_shader=_VS, fragment_shader=_FS)
        self.tau = c.program(vertex_shader=_VS, fragment_shader=_FS_TAU)
        self.shd = c.program(vertex_shader=_VS_SH, fragment_shader=_FS_SH)
        self.ao = c.program(vertex_shader=_VS_Q, fragment_shader=_FS_AO)
        self.res = c.program(vertex_shader=_VS_Q, fragment_shader=_FS_RES)
        self.quad = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.qao = c.vertex_array(self.ao, [(self.quad, "2f", "q")])
        self.qres = c.vertex_array(self.res, [(self.quad, "2f", "q")])
        self.shadow = None

    def mat(self, mat):
        if mat._gl is None:
            h, w = mat.top.shape[:2]
            out = []
            for a in (mat.top, mat.under, mat.surf):
                t = self.ctx.texture((w, h), 4, np.ascontiguousarray(a[::-1]).tobytes())
                t.repeat_x = t.repeat_y = max(h, w) <= 2
                if max(h, w) > 2:
                    t.build_mipmaps()
                    t.filter = (self.m.LINEAR_MIPMAP_LINEAR, self.m.LINEAR)
                out.append(t)
            mat._gl = out
        return mat._gl

    def drop(self, mats):
        for m in mats:
            if m._gl is not None:
                for t in m._gl:
                    t.release()
                m._gl = None


_gl = None


def _get_gl():
    global _gl
    if _gl is None:
        _gl = _GL()
    return _gl


def _directions(n):
    """n directions over the upper hemisphere (golden spiral), none flatter than 8 degrees."""
    out = []
    for i in range(n):
        z = 0.14 + 0.86 * (i + 0.5) / n
        a = i * 2.399963
        r = math.sqrt(1 - z * z)
        out.append((r * math.cos(a), r * math.sin(a), z))
    return np.array(out)


def photograph(scene, window, size, ss=4, depth=0.30, rays=32, behind=1.0, soft=0.35):
    """One picture of a scene: window x0, y0, x1, y1 in metres, size w, h in pixels. Returns colour (h, w, 4), surf (h, w, 4) as float 0-1 (row 0 = top), open sky (h, w).
    depth = how much darker (0-1) a leaf is that sees no sky; behind = how much the leaves behind take of the light through (0-1); soft = blur of the edge in pixels."""
    gl = _get_gl()
    ctx, mgl = gl.ctx, gl.m
    ms = [m for m in flatten(scene) if len(m.f)]
    w, h = size
    x0, y0, x1, y1 = window
    lo, hi = bounds(ms)
    pad = 1e-3 + 0.01 * float(hi[2] - lo[2])
    zr = (float(lo[2]) - pad, float(hi[2]) + pad)
    # one buffer per material
    by = {}
    for m in ms:
        by.setdefault(id(m.mat), []).append(m)
    draws, trash = [], []
    for group in by.values():
        off, vs, fs, uv, co = 0, [], [], [], []
        for m in group:
            vs.append(m.v)
            fs.append(m.f + off)
            uv.append(m.uv)
            co.append(m.col)
            off += len(m.v)
        v, f = np.concatenate(vs), np.concatenate(fs)
        data = np.concatenate([v, _normals(v, f), np.concatenate(uv), np.concatenate(co)], 1).astype("f4")
        vb, ib = ctx.buffer(data.tobytes()), ctx.buffer(f.astype("i4").tobytes())
        va = ctx.vertex_array(gl.geo, [(vb, "3f 3f 2f 4f", "pos", "nor", "uv", "col")], ib)
        vt = ctx.vertex_array(gl.tau, [(vb, "3f 12x 2f 4f", "pos", "uv", "col")], ib)
        vh = ctx.vertex_array(gl.shd, [(vb, "3f 12x 2f 16x", "pos", "uv")], ib)
        draws.append((group[0].mat, va, vt, vh))
        trash += [va, vt, vh, vb, ib]
    ctx.disable(mgl.CULL_FACE)
    # shadow maps of all directions
    ctr = (lo + hi) / 2
    rad = float(np.linalg.norm(hi - lo)) / 2 * 1.02 + 1e-4
    rounds = max(1, int(math.ceil(rays / 16))) if depth > 0 else 0
    dirs = _directions(rounds * 16) if rounds else []
    tile = 1024
    sms = []
    for d in dirs:
        up = np.array([0, 1, 0.0]) if abs(d[1]) < 0.9 else np.array([1, 0, 0.0])
        s = np.cross(up, d)
        s /= np.linalg.norm(s)
        u = np.cross(d, s)
        m = np.eye(4)
        m[0, :3], m[1, :3], m[2, :3] = s / rad, u / rad, -d / rad
        m[:3, 3] = -m[:3, :3] @ ctr
        sms.append(m * np.array([0.99, 0.99, 1, 1])[:, None])
    shadows = []
    for r in range(rounds):
        t = ctx.depth_texture((tile * 4, tile * 4))
        t.compare_func, t.filter = "<=", (mgl.LINEAR, mgl.LINEAR)
        fb = ctx.framebuffer(depth_attachment=t)
        fb.use()
        fb.clear(depth=1.0)
        ctx.enable(mgl.DEPTH_TEST)
        for i in range(16):
            ctx.viewport = ((i % 4) * tile, (i // 4) * tile, tile, tile)
            gl.shd["sm"].write(sms[r * 16 + i].T.astype("f4").tobytes())
            for mat, _, _, vh in draws:
                gl.mat(mat)[0].use(0)
                vh.render()
        shadows.append(t)
        trash += [fb, t]
    nb = max(2.0 * 2 * rad / tile, 2e-4)
    out_c, out_s, out_a = np.zeros((h, w, 4), np.float32), np.zeros((h, w, 4), np.float32), np.zeros((h, w), np.float32)
    ppx, ppy = (x1 - x0) / w, (y1 - y0) / h
    step, mar = 1024, 2
    aomax = None
    parts = [(tx, ty, min(step, w - tx), min(step, h - ty)) for ty in range(0, h, step) for tx in range(0, w, step)]
    for tx, ty, tw, th in parts:                                    # pixels from the lower left
        W, H = (tw + 2 * mar) * ss, (th + 2 * mar) * ss
        win = (x0 + (tx - mar) * ppx, y0 + (ty - mar) * ppy, x0 + (tx + tw + mar) * ppx, y0 + (ty + th + mar) * ppy)
        tc, tn, td, tt = ctx.texture((W, H), 4), ctx.texture((W, H), 4), ctx.depth_texture((W, H)), ctx.texture((W, H), 1, dtype="f2")
        td.compare_func = ""
        for t in (tc, tn, tt, td):
            t.filter = (mgl.NEAREST, mgl.NEAREST)
            t.repeat_x = t.repeat_y = False
        fb = ctx.framebuffer([tc, tn], td)
        fb.use()
        fb.clear(0, 0, 0, 0, depth=1.0)
        ctx.enable(mgl.DEPTH_TEST)
        ctx.disable(mgl.BLEND)
        P = gl.geo
        P["win"].value, P["zr"].value, P["top"].value, P["und"].value, P["srf"].value, P["bias"].value = win, zr, 0, 1, 2, -0.5
        for mat, va, _, _ in draws:
            for k, t in enumerate(gl.mat(mat)):
                t.use(k)
            P["relief"].value, P["ugloss"].value = mat.relief, mat.under_gloss
            va.render()
        fbt = ctx.framebuffer([tt])
        fbt.use()
        fbt.clear()
        ctx.disable(mgl.DEPTH_TEST)
        ctx.enable(mgl.BLEND)
        ctx.blend_func = mgl.ONE, mgl.ONE
        P = gl.tau
        P["win"].value, P["zr"].value, P["top"].value, P["srf"].value, P["bias"].value = win, zr, 0, 2, -0.5
        for mat, _, vt, _ in draws:
            g = gl.mat(mat)
            g[0].use(0)
            g[2].use(2)
            vt.render()
        # open sky at half the fine resolution
        aw, ah = max(1, W * 2 // ss), max(1, H * 2 // ss)
        ta = ctx.texture((aw, ah), 2, dtype="f2")
        ta.filter = (mgl.LINEAR, mgl.LINEAR)
        ta.repeat_x = ta.repeat_y = False
        fba = ctx.framebuffer([ta])
        fba.use()
        fba.clear()
        P = gl.ao
        P["dep"].value, P["srf"].value, P["sh"].value, P["win"].value, P["zr"].value, P["nb"].value = 0, 1, 2, win, zr, nb
        td.use(0)
        tn.use(1)
        for r in range(rounds):
            shadows[r].use(2)
            P["sm"].write(np.array([m.T for m in sms[r * 16:r * 16 + 16]], "f4").tobytes())
            P["dir"].write(np.asarray(dirs[r * 16:r * 16 + 16], "f4").tobytes())
            gl.qao.render(mgl.TRIANGLE_STRIP)
        ctx.disable(mgl.BLEND)
        if aomax is None:
            if rounds:
                a = np.frombuffer(ta.read(), np.float16).reshape(-1, 2).astype(np.float32)
                a = a[a[:, 1] > 0]
                aomax = float(np.percentile(a[:, 0] / a[:, 1], 92)) if len(a) else 1.0
            else:
                aomax = 1.0
        rc, rs, ra = (ctx.texture((tw, th), 4, dtype="f4") for _ in range(3))
        fr = ctx.framebuffer([rc, rs, ra])
        fr.use()
        P = gl.res
        tc.use(0), tn.use(1), tt.use(2), ta.use(3)
        P["col"].value, P["srf"].value, P["tau"].value, P["ao"].value = 0, 1, 2, 3
        P["ss"].value, P["org"].value, P["depth"].value, P["aomax"].value, P["behind"].value, P["radius"].value = ss, (mar, mar), depth, max(aomax, 0.05), behind, soft
        P["blur"].value = float(np.clip(0.0011 * size[0] / (window[2] - window[0]), 0.5, 6.0) * ss)
        gl.qres.render(mgl.TRIANGLE_STRIP)
        ys, ye = h - ty - th, h - ty
        out_c[ys:ye, tx:tx + tw] = np.frombuffer(rc.read(), np.float32).reshape(th, tw, 4)[::-1]
        out_s[ys:ye, tx:tx + tw] = np.frombuffer(rs.read(), np.float32).reshape(th, tw, 4)[::-1]
        out_a[ys:ye, tx:tx + tw] = np.frombuffer(ra.read(), np.float32).reshape(th, tw, 4)[::-1, :, 0]
        for t in (fb, fbt, fba, fr, tc, tn, td, tt, ta, rc, rs, ra):
            t.release()
    for t in trash:
        t.release()
    gl.drop({id(d[0]): d[0] for d in draws}.values())
    return out_c, out_s, out_a


# ---------------------------------------------------------------- pictures

def push_pull(a, w):
    """Fills what has no weight from what has: a (h, w, k), w (h, w) 0-1. A full pyramid: every empty pixel gets the colour of the nearest leaves."""
    a = a * w[..., None]
    lev = [(a, w)]
    while min(lev[-1][1].shape) > 1:
        a, w = lev[-1]
        H, W = w.shape
        a = np.pad(a, ((0, H % 2), (0, W % 2), (0, 0)), "edge")
        w = np.pad(w, ((0, H % 2), (0, W % 2)), "edge")
        a = a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]
        w = w[0::2, 0::2] + w[1::2, 0::2] + w[0::2, 1::2] + w[1::2, 1::2]
        k = 1 / np.maximum(w, 1.0)
        lev.append((a * k[..., None], w * k))
    a, w = lev[-1]
    cur = a / np.maximum(w, 1e-6)[..., None]
    for a, w in reversed(lev[:-1]):
        H, W = w.shape
        up = cur.repeat(2, 0).repeat(2, 1)
        up = np.pad(up, ((1, 1), (1, 1), (0, 0)), "edge")                          # soft steps
        up = (up[1:-1, 1:-1] * 2 + up[:-2, 1:-1] + up[2:, 1:-1] + up[1:-1, :-2] + up[1:-1, 2:]) / 6
        cur = a + (1 - np.minimum(w, 1))[..., None] * up[:H, :W]
    return cur


def calibrate(col, alpha, mean, strength=1.0, limits=(0.35, 2.8)):
    """Pulls the mean colour of the covered pixels to `mean` (sRGB 0-1) with one gain per channel; returns the colours."""
    m = alpha > 0.5
    if not m.any():
        return col
    g = np.ones(3, np.float32)
    for _ in range(6):
        now = np.clip(col[m][:, :3] * g, 0, 1).mean(0)
        g = np.clip(g * (np.asarray(mean, np.float32) / np.maximum(now, 1e-4)), *limits)
    return np.clip(col * (1 + (g - 1) * strength), 0, 1)


class Cell:
    """Place of a cell in the picture and in metres."""

    def __init__(self, d, name=""):
        self.d, self.name = d, name
        self.rect, self.window, self.ppm = tuple(d["rect"]), tuple(d["window"]), d["ppm"]
        self.coverage, self.mean, self.rows, self.boxes = d.get("coverage", 1.0), tuple(d.get("mean", (0, 0, 0))), d.get("rows", []), d.get("boxes", {})
        self.size = (self.window[2] - self.window[0], self.window[3] - self.window[1])

    def uv(self, x, y):
        x0, y0, x1, y1 = self.window
        u0, v0, u1, v1 = self.rect
        return u0 + (u1 - u0) * (x - x0) / (x1 - x0), v0 + (v1 - v0) * (y - y0) / (y1 - y0)

    def extent(self, y, grow=0.0):
        """(left, right) of the plant in metres at the height y."""
        n = len(self.rows)
        if not n:
            return self.window[0], self.window[2]
        k = min(n - 1, max(0, int((y - self.window[1]) / self.size[1] * n)))
        a, b = self.rows[k]
        return max(self.window[0], a - grow), min(self.window[2], b + grow)

    def card(self, nu=2, nv=4, x=None, y=None):
        """Points (x, y) in metres, uvs and quads (counter-clockwise from the front) of a card with nu x nv faces, each row cut to the width of the plant there."""
        y0, y1 = y or (self.window[1], self.window[3])
        if self.rows and y is None:
            used = [i for i, r in enumerate(self.rows) if r[1] > r[0]]
            if used:
                s = self.size[1] / len(self.rows)
                y0, y1 = self.window[1] + used[0] * s, self.window[1] + (used[-1] + 1) * s
        pts, uvs, quads = [], [], []
        for j in range(nv + 1):
            yy = y0 + (y1 - y0) * j / nv
            band = [self.extent(yy + (y1 - y0) / nv * k * 0.125) for k in range(-8, 9) if y0 <= yy + (y1 - y0) / nv * k * 0.125 <= y1]
            band = [b for b in band if b[1] > b[0]] or [self.extent(yy)]
            a, b = (min(q[0] for q in band), max(q[1] for q in band)) if x is None else x
            for i in range(nu + 1):
                xx = a + (b - a) * i / nu
                pts.append((xx, yy))
                uvs.append(self.uv(xx, yy))
        for j in range(nv):
            for i in range(nu):
                p = j * (nu + 1) + i
                quads.append((p, p + 1, p + nu + 2, p + nu + 1))
        return pts, uvs, quads


class Atlas:
    def __init__(self, name, size=(2048, 2048), cells=None, out=None, update=False, ss=4, rays=32):
        """cells: optional {name: (x, y, w, h)} so that cell(name, scene) needs no rect. out: folder for the pictures (default: the game's textures)."""
        self.name, self.size, self.ss, self.rays = name, tuple(size), ss, rays
        self.rects = dict(cells or {})
        self.dir = out or os.path.join(TEX, "Plant_" + name)
        self.json = os.path.join(out, name + ".json") if out else os.path.join(CELLS, name + ".json")
        w, h = self.size
        self.col, self.srf = np.zeros((h, w, 4), np.float32), np.zeros((h, w, 4), np.float32)
        self.srf[:] = (128 / 255, 128 / 255, 0.5, 0.5)
        self.filled = np.zeros((h, w), bool)
        self.cells, self.t0 = {}, time.time()
        if update and os.path.exists(self.path("Color")) and os.path.exists(self.json):
            c = np.asarray(Image.open(self.path("Color")).convert("RGBA"), np.float32) / 255
            if c.shape[:2] == (h, w):
                self.col, self.srf = c.copy(), np.asarray(Image.open(self.path("Surf")).convert("RGBA"), np.float32).copy() / 255
                with open(self.json, encoding="utf-8") as f:
                    self.cells = json.load(f)["cells"]
                for d in self.cells.values():
                    x, y, cw, ch = d["px"]
                    self.filled[y:y + ch, x:x + cw] = True

    def path(self, part):
        return os.path.join(self.dir, "Plant_%s_%s.png" % (self.name, part))

    def _rect(self, name, rect):
        rect = tuple(int(v) for v in (rect or self.rects[name]))
        x, y, w, h = rect
        assert 0 <= x and 0 <= y and x + w <= self.size[0] and y + h <= self.size[1], "%s: cell %s outside the picture" % (name, rect)
        for n, d in self.cells.items():
            a, b, c, e = d["px"]
            assert n == name or x >= a + c or a >= x + w or y >= b + e or b >= y + h, "cells %s and %s overlap" % (name, n)
        return rect

    def cell(self, name, scene=None, rect=None, window=None, ppm=None, center=None, foot=False, pad=6, mean=None, mean_strength=1.0, depth=0.30, behind=1.0, thin=0.0, soft=0.35,
             gain=(1, 1, 1), rays=None, post=None):
        """Photographs a scene into a cell; cell(name, rect, scene) works too. Without window and ppm the scene fills the cell. center = scene point in the middle,
        foot = the ground y = 0 lies `pad` pixels over the lower edge. mean = target mean albedo, depth = darkness between the leaves, thin = 0-1 keeps hairs that are
        thinner than a pixel (bristles, needles). post(colour, surf, alpha) may change the arrays before they are stored."""
        if scene is not None and rect is not None and isinstance(scene, (tuple, list)) and len(scene) == 4 and isinstance(scene[0], (int, np.integer)):
            scene, rect = rect, scene
        x, y, w, h = self._rect(name, rect)
        t = time.time()
        ms = flatten(scene)
        if window is None:
            lo, hi = bounds(ms)
            if ppm is None:
                ppm = min((w - 2 * pad) / max(hi[0] - lo[0], 1e-6), (h - 2 * pad) / max((hi[1] - (0 if foot else lo[1])), 1e-6))
            cx, cy = center if center is not None else ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
            y0 = -pad / ppm if foot else cy - h / 2 / ppm
            window = (cx - w / 2 / ppm, y0, cx + w / 2 / ppm, y0 + h / ppm)
        else:
            ppm = w / (window[2] - window[0])
        window = tuple(float(v) for v in window)
        c, s, _ = photograph(ms, window, (w, h), self.ss, depth, rays or self.rays, behind, soft)
        a = c[..., 3]
        if thin > 0:
            a = np.clip(a + thin * 2 * a * (1 - a), 0, 1)
        rgb = np.clip(c[..., :3] * np.asarray(gain, np.float32), 0, 1)
        if mean is not None:
            rgb = calibrate(rgb, a, mean, mean_strength)
        if post:
            rgb, s, a = post(rgb, s, a)
        self._store(name, (x, y, w, h), rgb, s, a, window, float(ppm))
        d = self.cells[name]
        print("%-14s %4dx%-4d %5.0f px/m  %.3f x %.3f m  covered %2.0f%%  mean %.3f %.3f %.3f  %6d faces  %.1f s" % (
            name, w, h, ppm, w / ppm, h / ppm, d["coverage"] * 100, *d["mean"], sum(len(m.f) for m in ms), time.time() - t), flush=True)
        return Cell(d, name)

    def strip(self, name, rect, pic, size_m=None, boxes=None, mean=None):
        """A flat picture for real geometry (blades, stems, petals): pic = dict(albedo, normal, through, gloss[, alpha]) or a Mat; it is scaled to the cell; coverage 1
        unless alpha is given. size_m = its width and height in metres, boxes = {part: (x0, y0, x1, y1)} 0-1 with y up (blade_strip gives them)."""
        if isinstance(pic, tuple) and len(pic) == 2:
            pic, boxes = pic
        x, y, w, h = self._rect(name, rect)
        if isinstance(pic, Mat):
            pic = {"albedo": pic.top[..., :3] / 255.0, "normal": (pic.surf[..., :2].astype(np.float32) - 128) / 127, "through": pic.surf[..., 2] / 255.0, "gloss": pic.surf[..., 3] / 255.0}
        k = pic["albedo"].shape

        def fit(p, c):
            p = np.asarray(p, np.float32)
            if p.ndim == 0:
                return np.full((h, w, c), float(p), np.float32)
            p = p.reshape(p.shape[0], p.shape[1], -1)
            if p.shape[:2] == (h, w):
                return p
            return np.dstack([np.asarray(Image.fromarray(p[..., i], "F").resize((w, h), Image.BOX if k[0] >= h else Image.BICUBIC)) for i in range(p.shape[2])])
        rgb = np.clip(fit(pic["albedo"], 3)[..., :3], 0, 1)
        n = fit(pic.get("normal", 0.0), 2)[..., :2]
        s = np.dstack([(n * 127 + 128) / 255, fit(pic.get("through", 0.5), 1), fit(pic.get("gloss", 0.5), 1)])
        a = fit(pic["alpha"], 1)[..., 0] if pic.get("alpha") is not None else np.ones((h, w), np.float32)
        if mean is not None:
            rgb = calibrate(rgb, a, mean)
        size_m = size_m or pic.get("size_m") or (w / 1000.0, h / 1000.0)
        self._store(name, (x, y, w, h), rgb, s, a, (0.0, 0.0, float(size_m[0]), float(size_m[1])), w / size_m[0])
        W, H = self.size
        if boxes:
            self.cells[name]["boxes"] = {str(b): [round((x + r[0] * w) / W, 6), round(1 - (y + h - r[1] * h) / H, 6), round((x + r[2] * w) / W, 6), round(1 - (y + h - r[3] * h) / H, 6)]
                                         for b, r in boxes.items()}
        return Cell(self.cells[name], name)

    def _store(self, name, px, rgb, s, a, window, ppm):
        x, y, w, h = px
        W, H = self.size
        wt = np.clip(a * 1.5 - 0.02, 0, 1)
        if wt.min() < 1:
            f = push_pull(np.dstack([rgb, s]), wt)
        else:
            f = np.dstack([rgb, s])
        self.col[y:y + h, x:x + w, :3], self.col[y:y + h, x:x + w, 3] = f[..., :3], a
        self.srf[y:y + h, x:x + w] = f[..., 3:]
        self.filled[y:y + h, x:x + w] = True
        m = a > 0.5
        n = min(64, h)
        rows = []
        for i in range(n):                                       # width of the plant in 64 bands from the foot up
            b = np.flatnonzero((a[h - (i + 1) * h // n:h - i * h // n] > 0.3).any(0))
            rows.append([round(window[0] + max(0, b[0] - 1) / ppm, 5), round(window[0] + min(w, b[-1] + 2) / ppm, 5)] if len(b) else [0.0, 0.0])
        self.cells[name] = {"px": [x, y, w, h], "rect": [round(x / W, 6), round(1 - (y + h) / H, 6), round((x + w) / W, 6), round(1 - y / H, 6)], "window": [round(v, 6) for v in window],
                            "ppm": round(ppm, 2), "coverage": round(float(m.mean()), 4), "mean": [round(float(v), 4) for v in (rgb[m].mean(0) if m.any() else (0, 0, 0))], "rows": rows}

    def save(self, sheet=True):
        os.makedirs(self.dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.json), exist_ok=True)
        col, srf = self.col, self.srf
        if not self.filled.all():
            f = push_pull(np.dstack([col[..., :3], srf]), self.filled.astype(np.float32))
            col = np.dstack([f[..., :3], np.where(self.filled, col[..., 3], 0)])
            srf = f[..., 3:]
        Image.fromarray(_u8(col), "RGBA").save(self.path("Color"), compress_level=6)
        Image.fromarray(_u8(srf), "RGBA").save(self.path("Surf"), compress_level=6)
        with open(self.json, "w", encoding="utf-8") as f:
            json.dump({"set": self.name, "size": list(self.size), "cells": self.cells}, f, indent=None, separators=(",", ":"), sort_keys=True)
            f.write("\n")
        print("Plant_%s %dx%d: %d cells, %.0f s" % (self.name, *self.size, len(self.cells), time.time() - self.t0), flush=True)
        if sheet:
            os.makedirs(SHEETS, exist_ok=True)
            p = os.path.join(SHEETS, self.name + ".png")
            contact_sheet(col, srf, self.cells).save(p)
            print("sheet", p)
        return self


def load_cells(name, folder=None):
    """{cell: Cell} of a set that was photographed before."""
    with open(os.path.join(folder, name + ".json") if folder else os.path.join(CELLS, name + ".json"), encoding="utf-8") as f:
        return {k: Cell(d, k) for k, d in json.load(f)["cells"].items()}


# ---------------------------------------------------------------- looking at it

def lit(col, srf, light=(-0.5, 0.6, 0.62), sun=0.85, sky=0.42, trans=0.7, gloss=0.35, bump=1.0, wrap=0.4, bg=(0.33, 0.34, 0.35), trans_tint=(0.95, 1.0, 0.60)):
    """Picture of a cell as a flat card under one lamp (the maths of IwFoliage.shader, eye in front). light z < 0 = from behind."""
    l = np.asarray(light, np.float32)
    l = l / np.linalg.norm(l)
    n = np.dstack([(srf[..., 0] * 2 - 1.004) * bump, (srf[..., 1] * 2 - 1.004) * bump, np.ones(srf.shape[:2], np.float32)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    nl = np.clip((n @ l + wrap) / (1 + wrap), 0, 1)
    b = l + n * 0.3
    b /= np.linalg.norm(b, axis=2, keepdims=True) + 1e-6
    thr = np.clip(-b[..., 2], 0, 1) ** 2 * trans * srf[..., 2] * 2
    g = srf[..., 3] * gloss
    hv = l + np.array([0, 0, 1], np.float32)
    hv /= np.linalg.norm(hv) + 1e-6
    e = np.exp2(3 + 4.5 * g)
    sp = np.clip(n @ hv, 1e-4, 1) ** e * (e + 8) * 0.04 * g * np.clip(n @ l * 4, 0, 1)
    c = col[..., :3] * (nl[..., None] * sun + thr[..., None] * np.asarray(trans_tint, np.float32) * sun + sky * (0.75 + 0.25 * n[..., 1:2]) + sky * 0.35 * (srf[..., 2:3] * trans)) + sp[..., None] * sun
    a = np.clip((col[..., 3:4] - 0.5) * 3 + 0.5, 0, 1)
    return np.clip(c * a + np.asarray(bg, np.float32) * (1 - a), 0, 1)


LIGHTS = ((-0.75, 0.35, 0.55), (0.0, 0.8, 0.6), (0.75, 0.35, 0.55), (0.25, 0.35, -0.9))


def contact_sheet(col, srf, cells, tile=300):
    """A row per cell: colour on grey, normal, light through, gloss, coverage, then lit from the left, above, the right, behind."""
    names = list(cells)
    head = ["colour", "normal", "through", "gloss", "coverage", "light left", "light above", "light right", "light behind"]
    W = Image.new("RGB", (tile * len(head), (tile + 14) * len(names)), (40, 40, 42))
    dr = ImageDraw.Draw(W)
    for j, n in enumerate(names):
        x, y, w, h = cells[n]["px"]
        c, s = col[y:y + h, x:x + w], srf[y:y + h, x:x + w]
        k = min(tile / w, tile / h)
        a = c[..., 3:4]
        nz = np.sqrt(np.clip(1 - ((s[..., :2] * 2 - 1) ** 2).sum(2), 0, 1))
        pics = [c[..., :3] * a + 0.45 * (1 - a), np.dstack([s[..., 0], s[..., 1], nz * 0.5 + 0.5]) * (0.35 + 0.65 * a), s[..., 2:3].repeat(3, 2) * (0.2 + 0.8 * a), s[..., 3:4].repeat(3, 2) * (0.2 + 0.8 * a),
                a.repeat(3, 2)] + [lit(c, s, l, sun=0.85 if l[2] > 0 else 2.2) for l in LIGHTS]
        for i, p in enumerate(pics):
            im = Image.fromarray(_u8(p)).resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS if k < 1 else Image.BICUBIC)
            W.paste(im, (i * tile, j * (tile + 14) + 14))
            dr.text((i * tile + 3, j * (tile + 14) + 1), (n + "  " if i == 0 else "") + head[i], fill=(235, 235, 235))
    return W


def zoom(col, srf, px, k=1, lights=None):
    """Full-size view of a cell: colour and lit pictures side by side."""
    x, y, w, h = px
    c, s = col[y:y + h, x:x + w], srf[y:y + h, x:x + w]
    a = np.clip((c[..., 3:4] - 0.5) * 3 + 0.5, 0, 1)
    p = [c[..., :3] * a + 0.36 * (1 - a)] + [lit(c, s, l, sun=0.85 if l[2] > 0 else 2.2) for l in (lights or (LIGHTS[0], LIGHTS[3]))]
    im = Image.fromarray(_u8(np.concatenate(p, 1)))
    return im if k == 1 else im.resize((int(im.size[0] * k), int(im.size[1] * k)), Image.BICUBIC)


def _load(name):
    if os.path.isdir(name):
        j = [f for f in os.listdir(name) if f.endswith(".json")][0]
        folder, name = name, j[:-5]
        jp = os.path.join(folder, j)
    else:
        folder, jp = os.path.join(TEX, "Plant_" + name), os.path.join(CELLS, name + ".json")
    c, s = (np.asarray(Image.open(os.path.join(folder, "Plant_%s_%s.png" % (name, p))).convert("RGBA"), np.float32) / 255 for p in ("Color", "Surf"))
    with open(jp, encoding="utf-8") as f:
        return name, c, s, json.load(f)["cells"]


def check(name):
    """Rules of BRIEF.md: size, coverage, flat background, gutter, range of the light through."""
    name, c, s, cells = _load(name)
    bad = 0
    h, w = c.shape[:2]
    if (w, h) not in [(a, b) for a in (1024, 2048, 4096) for b in (a, a // 2, a * 2) if b >= 512]:
        print("WARN size %dx%d" % (w, h))
        bad += 1
    for n, d in cells.items():
        x, y, cw, ch = d["px"]
        a, t = c[y:y + ch, x:x + cw, 3], s[y:y + ch, x:x + cw]
        m = a > 0.5
        msg = []
        if m.mean() < 0.45:
            msg.append("covers only %.0f%%" % (m.mean() * 100))
        if m.mean() < 0.999 and max(a[0].max(), a[-1].max() if d["window"][1] < -0.002 or d["window"][1] > 0.002 else 0, a[:, 0].max(), a[:, -1].max()) > 0.5:
            msg.append("the plant touches the edge of the cell")
        nl = np.hypot(t[..., 0][m] - 0.502, t[..., 1][m] - 0.502)
        if nl.mean() < 0.01:
            msg.append("no relief")
        print("%-14s covered %3.0f%%  mean %.3f %.3f %.3f  through %.2f  gloss %.2f  relief %.2f  %4.0f px/m  %s" % (
            n, m.mean() * 100, *(c[y:y + ch, x:x + cw, :3][m].mean(0)), t[..., 2][m].mean(), t[..., 3][m].mean(), nl.mean() * 2, d["ppm"], "WARN " + ", ".join(msg) if msg else "ok"))
        bad += len(msg)
    return bad


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    if a[0] == "sheet":
        name, c, s, cells = _load(a[1])
        os.makedirs(SHEETS, exist_ok=True)
        p = a[2] if len(a) > 2 else os.path.join(SHEETS, name + ".png")
        contact_sheet(c, s, cells).save(p)
        print(p)
    elif a[0] == "zoom":
        name, c, s, cells = _load(a[1])
        os.makedirs(SHEETS, exist_ok=True)
        p = a[3] if len(a) > 3 else os.path.join(SHEETS, "%s_%s.png" % (name, a[2]))
        zoom(c, s, cells[a[2]]["px"]).save(p)
        print(p)
    elif a[0] == "check":
        raise SystemExit(1 if check(a[1]) else 0)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
