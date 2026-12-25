"""gl.py - draws the house lab's pictures: the game's shaders (shaders.glsl) in software OpenGL (Mesa llvmpipe over EGL, no display, no GPU), the baked light per pixel from light.cpp.
One Scene holds the triangles, the light and the textures; picture() draws one camera. Values are Gamma values as in the engine's HDR target, top row first."""
import ctypes
import math
import os
import re
import time

import numpy as np

from materials import Registry, defaults, picture, sky, to_lin
from post import bloom
from scene import HERE, LIGHT, MAT, PAR, REPO, Tracer, log
import lights as LG

VS = ((3, "3f4", "aPos", 12), (4, "4i1", "aNrm", 4), (2, "2f4", "aUv", 8), (4, "4f1", "aCol", 4), (2, "2f4", "aUv1", 8))
STANDARD_SLOTS = ("_MainTex", "_BumpMap", "_EmissionMap", "_MetallicGlossMap")      # laid with the mesh's own UV x tiling: these may be loaded smaller when they are far away


LIBC = ctypes.CDLL(None)
for k, v in ((-3, 1 << 20), (-8, 2)):       # big arrays from the system and back to it, or the heap grows with every scene (M_MMAP_THRESHOLD, M_ARENA_MAX)
    LIBC.mallopt(k, v)


def camera(cam, res, near=0.08):
    """(x, y, z, yaw, pitch, fov): yaw from north to east, pitch as Unity's euler x (down is positive). -> matrix, forward, right, up, half extents"""
    x, y, z, yaw, pitch, fov = cam; a, p = math.radians(yaw), math.radians(pitch); F = np.array([math.sin(a) * math.cos(p), -math.sin(p), math.cos(a) * math.cos(p)]); R = np.array([math.cos(a), 0, -math.sin(a)]); U = np.array([math.sin(a) * math.sin(p), math.cos(p), math.cos(a) * math.sin(p)])
    ey = math.tan(math.radians(fov) / 2); ex = ey * res[0] / res[1]; n, f = near, 3000.0; V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = R, U, F; V[:3, 3] = -V[:3, :3] @ np.array([x, y, z])
    P = np.zeros((4, 4)); P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = 1 / ex, 1 / ey, (f + n) / (f - n), -2 * f * n / (f - n), 1
    return P @ V, F, R, U, (ex, ey)


class Context:
    """The GL context, the compiled programs and the textures; shared by all scenes of a process."""

    def __init__(self, threads=2, msaa=4):
        os.environ.setdefault("EGL_PLATFORM", "surfaceless"); os.environ["LP_NUM_THREADS"] = str(threads); os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1"); os.environ.setdefault("MESA_SHADER_CACHE_DIR", os.path.join(os.environ.get("BQ_HOME", "/home/user/bq"), "cache", "mesa"))
        import moderngl
        self.gl = moderngl; self.ctx = moderngl.create_context(standalone=True, backend="egl", require=430); self.ctx.gc_mode = "auto"; self.msaa = msaa; self.threads = threads; src = open(os.path.join(HERE, "shaders.glsl"), encoding="utf-8").read()
        p = re.split(r"^//== (\w+)\n", src, flags=re.M); self.src = dict(zip(p[1::2], p[2::2])); self.progs = {}; self.tex = {}; self.bytes = 0; self.clock = 0; self.none = {}; self.sky = {}
        self.white = self._small(255, 255, 255, 255); self.gray = self._small(128, 128, 128, 128); self.flat = self._small(128, 128, 255, 255); self.black = self._small(0, 0, 0, 255); self.fbos = {}

    def full(self, p):
        """One triangle over the whole picture."""
        if id(p) not in self.none:
            self.none[id(p)] = self.ctx.vertex_array(p, [])
        self.none[id(p)].render(vertices=3)

    def _small(self, *c):
        return self.ctx.texture((1, 1), 4, bytes(c))

    def prog(self, name, defs=(), vertex="vertex", common=True):
        """name: a part of shaders.glsl, or a materials.Port"""
        port = None if isinstance(name, str) else name; k = (port.key if port else name, tuple(sorted(defs)), vertex)
        if k not in self.progs:
            h = "#version 430\n" + "".join("#define %s\n" % d for d in k[1]); body = h + (self.src["common"] if common else ""); own = port.src if port else self.src[name]
            try:
                p = self.ctx.program(vertex_shader=h + self.src[vertex], fragment_shader=body + "#line 1\n" + own)
            except self.gl.Error as e:
                raise SystemExit("%s does not compile (defines: %s); line numbers count in that file:\n%s" % ("Tools/world/lab/shaders/%s.glsl" % port.file if port else "shaders.glsl, " + name, " ".join(k[1]) or "none", e))
            self.progs[k] = p; p.samplers = [n for n in p if getattr(p[n], "gl_type", 0) in (0x8B5E, 0x8DC1)]; p.arrays = [n for n in p.samplers if p[n].gl_type == 0x8DC1]
        return self.progs[k]

    def texture(self, path, need, cap):
        """GL texture of a picture as the game imports it: repeat, mip levels, anisotropic; `need` = the size that is enough here."""
        t = self.tex.get(path)
        if t is None or (t.need < need and t.need < max(t.full)):
            if t is not None:
                self.bytes -= t.width * t.height * 16 // 3; t.release()
            full = picture(path, cap)[1]["unity"]; px = picture(path, min(cap, need) if need < max(full) else cap)[0]; t = self.ctx.texture((px.shape[1], px.shape[0]), 4, np.ascontiguousarray(px)); t.build_mipmaps(); t.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR); t.anisotropy = 4.0; t.need, t.full = need, full; self.tex[path] = t; self.bytes += t.width * t.height * 16 // 3
        t.stamp = self.clock; return t

    def array(self, path, cap, grid=4):
        """A sheet of grid x grid squares as Unity cuts it into a texture array (sampler2DArray in a port): the first layer is the square at the top left."""
        k = path + " array"; t = self.tex.get(k)
        if t is None:
            px = np.asarray(picture(path, cap)[0])[::-1]; n = px.shape[0] // grid; a = np.concatenate([px[y * n:y * n + n, x * n:x * n + n][::-1] for y in range(grid) for x in range(grid)])
            t = self.ctx.texture_array((n, n, grid * grid), 4, np.ascontiguousarray(a)); t.build_mipmaps(); t.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR); t.anisotropy = 4.0; self.tex[k] = t; self.bytes += px.size * 4 // 3
        t.stamp = self.clock; return t

    def tidy(self, limit=600e6):
        """After a picture: forget the textures nobody used for the longest time."""
        self.clock += 1
        for p, t in sorted(self.tex.items(), key=lambda x: x[1].stamp):
            if self.bytes < limit or t.stamp >= self.clock - 1:
                break
            self.bytes -= t.width * t.height * getattr(t, "layers", 1) * 16 // 3; t.release(); del self.tex[p]

    def targets(self, res):
        if res not in self.fbos:
            c = self.ctx; g = [c.texture(res, 4, dtype="f4") for _ in range(2)]; ao = c.texture(res, 4, dtype="f1")
            for t in g + [ao]:
                t.filter = (self.gl.NEAREST, self.gl.NEAREST)
            ms = c.framebuffer([c.renderbuffer(res, 4, samples=self.msaa, dtype="f2")], c.depth_renderbuffer(res, samples=self.msaa))
            self.fbos[res] = (g, c.framebuffer(g, c.depth_renderbuffer(res)), ms, c.framebuffer([c.renderbuffer(res, 4, dtype="f2")]), ao, c.framebuffer([ao]))
        return self.fbos[res]

    def skies(self, repo, name):
        """The picture of the sky and its small twin for mirrors; kept, because Mesa holds on to a released texture that was drawn with."""
        k = (repo, name)
        if k not in self.sky:
            a = self.data(sky(repo, name + "_sky"), "f2"); a.filter = (self.gl.LINEAR, self.gl.LINEAR); b = self.data(sky(repo, name + "_refl"), "f2"); b.build_mipmaps(); b.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR); a.repeat_y = b.repeat_y = False; self.sky[k] = (a, b)
        return self.sky[k]

    def data(self, a, dtype):
        """An array (H, W, 4) as a texture read texel by texel, bottom row first."""
        t = self.ctx.texture((a.shape[1], a.shape[0]), a.shape[2] if a.ndim == 3 else 1, np.ascontiguousarray(a.astype(dtype)), dtype="f%d" % np.dtype(dtype).itemsize); t.filter = (self.gl.NEAREST, self.gl.NEAREST); return t


class Scene:
    def __init__(self, G, soup, reg, time_, layout, cams, mode="", texcap=2048, quality=1.0, indirect=1.0, texel=0.4):
        """soup: scene.Soup (its materials may be renamed for lamps that burn); reg: materials.Registry; mode "" | clay | texel | checker | wire."""
        self.G, self.soup, self.reg, self.time, self.mode, self.cap, self.quality = G, soup, reg, time_, mode, texcap, quality; self.ts = LG.time_set(time_, reg.repo); t = time.time()
        lamps = LG.street_lamps(layout, self.ts); lamps += LG.cafe_lamps(self.ts, reg.repo); probe = Tracer(soup, *self._tracer_mats(solid=True), threads=G.threads)
        glow = LG.glows(soup, reg, self.ts, layout, probe); lamps += glow; self.lamps = lamps; probe.close()
        self.m = [self._material(n) for n in soup.mats]; layer = np.array([m["layer"] for m in self.m] or [0]); self.layer = layer[soup.mat]; self.tr = Tracer(soup, *self._tracer_mats(), threads=G.threads); self.vbo = G.ctx.buffer(soup.v if soup.v.flags["C_CONTIGUOUS"] else np.ascontiguousarray(soup.v))
        self.sky, self.refl = G.skies(reg.repo, self.ts["sky"])
        self.par = np.zeros(1, PAR); self.par["ambient"] = LG.power(self.ts["ambient"], 1.0); self.par["indirect"] = self.ts.get("indirectIntensity", indirect) if isinstance(self.ts.get("indirectIntensity"), float) else indirect; self.par["nEnv"] = max(2, int(4 * quality)); self.par["filter"] = 1; self.par["ao"] = 1.0; self.par["texel"] = 0.0 if mode in ("clay", "wire") else texel; self.room = LG.cafe(reg.repo).get("cafe")
        self.skies = LG.skies(self.ts, quality); self.skies["n"] = np.where(self.skies["n"] > 0, np.maximum(2, (self.skies["n"] * 0.67).astype(int)), 0); self.back = [m["back"] for m in self.m]
        log("scene %s: %d triangles, %d materials, %d lamps (%.1f s)" % (time_, len(soup), len(soup.mats), len(lamps), time.time() - t))

    def close(self):
        self.tr.close(); self.vbo.release(); self.soup = self.layer = None; LIBC.malloc_trim(0)

    # ---------------------------------------------------------------- materials
    def _material(self, name):
        r = self.reg.get(name, self.time); port = self.reg.port(r.get("shader")); kw = r.get("keywords") or []; p, blank = defaults(self.reg.repo, r.get("shader")); p.update(r.get("props") or {}); tr = r.get("transparent")
        cut = port.cutout == "always" or bool(r.get("cutout")) and port.cutout != "never"; tr = None if cut and port.cutout != "always" else tr; defs = set(port.define) | {d for k, d in port.keywords.items() if k in kw}; layer = 1 if cut else 0; blend = None; shade = True
        if cut and port.cutout != "always":
            defs.add("CUTOUT")
        if port.draw == "add":
            layer, blend, shade = 2, "add", False
        elif port.draw == "fade":
            layer, blend, shade = 3, "fade", False
        elif port.draw == "clear":
            layer, blend, shade = 4, "premul", False; defs.add("OWN_LIGHT")
        elif tr is not None and not r.get("albedo"):
            layer, blend, shade = 4, "premul", False; defs |= {"PREMUL", "OWN_LIGHT"}
        elif tr is not None:
            layer, blend, shade = 4, "fade", False
        if r.get("normal") and "bump(" in port.src:
            defs.add("NORMALMAP")
        if p.get("_MetallicGlossMap") and "METALMAP" in port.src:
            defs.add("METALMAP")
        u = {k: v for k, v in p.items() if not isinstance(v, str) and k not in ("_Mode", "_SrcBlend", "_DstBlend", "_ZWrite", "_GlossyReflections")}
        col = list(r.get("color") or [1, 1, 1])[:4]; col += [1.0] * (4 - len(col)); em = r["em"] or [0, 0, 0]
        if tr is not None:
            col[3] = float(tr)
        u.update(_Color=col, _EmissionColor=list(em)[:3], _BumpScale=r.get("bumpScale") or 1.0, _Glossiness=r.get("smoothness") if r.get("smoothness") is not None else 0.1, _Metallic=r.get("metallic") or 0.0, _Cutoff=float(r.get("cutoff") or 0.5))
        t = {"_MainTex": r.get("albedo"), "_BumpMap": r.get("normal"), "_EmissionMap": r.get("emissionTex") if r["em"] is not None else None, **{k: v for k, v in p.items() if isinstance(v, str)}}
        return dict(name=r["name"], port=port, defs=defs, layer=layer, blend=blend, u=u, tex=t, blank=blank, tiling=[float(q) for q in (r.get("tiling") or [1, 1])], back=port.two_sided, shade=shade, soft=port.leaves, cut=cut, missing=r.get("missing"), entry=r)

    def _tracer_mats(self, solid=False):
        """For light.cpp: mean colour, own light, holes of every material."""
        M = np.zeros(max(1, len(self.soup.mats)), MAT); M["alpha"] = -1; M["albedo"] = 0.3; A = []; at = 0
        if solid:
            return M, np.zeros(1, np.uint8)
        for i, m in enumerate(self.m):
            col = to_lin(np.array(m["u"]["_Color"][:3], np.float32)); p = self.reg.path(m["tex"]["_MainTex"]); info = None
            if p:
                info = picture(p, self.cap)[1]; col = col * np.array(info["mean"], np.float32)
            M[i]["albedo"] = np.minimum(col, 0.9) * 0.78; M[i]["tile"] = m["tiling"]
            em = np.array(m["u"]["_EmissionColor"], np.float32)
            if em.max() > 0 and "ROOM" in m["defs"] and "_TintA" in m["u"]:              # a lit window of a house: the light bake sees its mean (Meta pass of IwWindow.shader)
                M[i]["emit"] = to_lin(em * (np.array(m["u"]["_TintA"][:3], np.float32) + np.array(m["u"]["_TintB"][:3], np.float32)) * (0.5 * m["u"]["_FlatGlow"]))
            elif em.max() > 0:
                e = self.reg.path(m["tex"]["_EmissionMap"]); M[i]["emit"] = to_lin(em) * (np.array(picture(e, self.cap)[1]["mean"], np.float32) if e else 1)
            if not m["shade"]:
                M[i]["alpha"] = -2; continue
            if m["cut"] and info and info["holes"]:
                c = np.load(info["dir"] + "/cover.npy"); M[i]["alpha"], M[i]["aw"], M[i]["ah"], M[i]["cutoff"] = at, c.shape[1], c.shape[0], m["u"]["_Cutoff"]; A.append(c.reshape(-1)); at += c.size
        return M, np.concatenate(A) if A else np.zeros(1, np.uint8)

    # ---------------------------------------------------------------- one picture
    def _visible(self, vp, eye, near):
        """Triangles in the picture that face the camera (leaves: both sides)."""
        P = self.soup.v["p"]; q = np.empty((len(P), 4), np.float32); M = vp.astype(np.float32); np.dot(P, M[:, :3].T, out=q); q += M[:, 3]; w = q[:, 3]; out = np.zeros(len(P), np.uint8)
        for k, a in enumerate((q[:, 0], q[:, 1])):
            out |= (a > w).astype(np.uint8) << (2 * k); out |= (a < -w).astype(np.uint8) << (2 * k + 1)
        out |= (w < max(0.02, near)).astype(np.uint8) << 4; o = out.reshape(-1, 3); m = (o[:, 0] & o[:, 1] & o[:, 2]) == 0; i = np.nonzero(m)[0]; T = P.reshape(-1, 3, 3)[i]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); face = np.einsum("ij,ij->i", n, np.asarray(eye, np.float32) - T[:, 0]) > 0
        # `face`: the corners run round the outside so that this product is positive for a front face (Blender's winding, axes swapped)
        s = self.sign(); keep = (face == (s > 0)) | np.array(self.back)[self.soup.mat[i]]; return i[keep], T[keep]

    def sign(self):
        """+1 / -1: which way round the corners run against the normals of the mesh."""
        if not hasattr(self, "_sign"):
            k = np.linspace(0, len(self.soup) - 1, 4000).astype(int); T = self.soup.v.reshape(-1, 3)[k]; n = np.cross(T["p"][:, 1] - T["p"][:, 0], T["p"][:, 2] - T["p"][:, 0]); self._sign = 1 if np.einsum("ij,ij->i", n, T["n"][:, 0, :3].astype(np.float32)).sum() > 0 else -1
        return self._sign

    def _vao(self, prog, ibo, own=None):
        c = []; f = []; used = set(prog)
        for _, fmt, name, size in VS:
            f.append(fmt if name in used else "%dx" % size); c += [name] if name in used else []
        L = [(self.vbo, " ".join(f), *c)]
        if own is not None:
            q = [n for n in ("aLight", "aDir") if n in used]; L += [(own, " ".join("4f4" if n in used else "16x" for n in ("aLight", "aDir")), *q)] if q else []
        return self.G.ctx.vertex_array(prog, L, index_buffer=ibo, index_element_size=4)

    def _set(self, prog, **kw):
        for k, v in kw.items():
            if k in prog:
                u = prog[k]
                if hasattr(v, "tobytes"):
                    u.write(v.tobytes())
                else:
                    n = getattr(u, "dimension", 1); u.value = (tuple(list(v)[:n]) + (0.0,) * (n - len(v)) if n > 1 else (v[0] if isinstance(v, (list, tuple)) else v))

    def _bind(self, prog, names):
        """names: {sampler: texture}"""
        for i, (k, t) in enumerate(names.items()):
            if k in prog:
                t.use(i); prog[k].value = i

    def _caps(self, tri, T, eye, fov, H):
        """Largest picture size each material needs from here: a road picture of 2048 that is 60 m away is loaded at 256 (the same mip level, a sixty-fourth of the memory)."""
        v = self.soup.v["t"].reshape(-1, 3, 2)[tri]; m = self.soup.mat[tri]; e, f = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]; ua = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]); a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); lo, hi = T.min(1), T.max(1)
        d = np.linalg.norm(np.maximum(np.maximum(lo - eye, eye - hi), 0), axis=1); px = H / (2 * math.tan(math.radians(fov / 2))) / np.maximum(d, 0.25); r = np.sqrt(ua / np.maximum(a, 1e-9)) / px; best = np.full(len(self.m), 1e9); np.minimum.at(best, m, np.where(a > 1e-6, r, 1e9)); out = {}
        for i in np.unique(m):       # best * size * tiling = texels per pixel where the material is nearest
            t = max(1e-9, float(best[i]) * min(abs(q) for q in self.m[i]["tiling"])); out[int(i)] = max(256, min(self.cap, 1 << max(0, math.ceil(math.log2(2.0 / t))))) if best[i] < 1e8 else 256
        return out

    def _groups(self, tri):
        """[(material, first, count)] and the index array for triangles sorted by material."""
        m = self.soup.mat[tri]; o = np.argsort(m, kind="stable"); tri = tri[o]; m = m[o]; u, f = np.unique(m, return_index=True); e = np.append(f[1:], len(m)); return [(int(a), int(b) * 3, int(c - b) * 3) for a, b, c in zip(u, f, e)], (tri[:, None] * 3 + np.arange(3)).astype(np.uint32).reshape(-1)

    def picture(self, cam, res=(960, 540), clock=None, near=0.08):
        """One camera -> (H, W, 3) float32, Gamma values of the HDR target after ambient occlusion and bloom, top row first."""
        G, ctx, gl = self.G, self.G.ctx, self.G.gl; T0 = time.time(); clock = clock if clock is not None else {}
        def tick(n):
            nonlocal T0
            clock[n] = clock.get(n, 0) + time.time() - T0; T0 = time.time()
        vp, F, R, U, ext = camera(cam, res, near); eye = np.array(cam[:3], np.float32); (gp, gn), gfb, ms, rs, aot, aofb = G.targets(res); tri, T = self._visible(vp, eye, near); lay = self.layer[tri]; VPb = vp.T.astype("f4"); move = np.eye(4); move[:3, 3] = eye; view = dict(VP=(vp @ move).T.astype("f4"), eye=tuple(float(e) for e in eye)); self.need = self._caps(tri, T, eye, cam[5], res[1]); tick("cull")
        solid = tri[lay <= 1]; g1, idx1 = self._groups(solid); g2, idx2 = self._groups(tri[(lay == 2) | (lay == 3)]); clear = tri[lay == 4]; d = np.linalg.norm(T[lay == 4].mean(1) - eye, axis=1)
        if len(clear):      # panes: far things first, thing by thing
            ob = self.soup.obj[clear]; mean = np.bincount(ob, d) / np.maximum(np.bincount(ob), 1); o = np.lexsort((self.soup.mat[clear], ob, -mean[ob])); clear = clear[o]
        m3 = self.soup.mat[clear]; cutp = np.append(0, np.nonzero(np.diff(m3) != 0)[0] + 1) if len(clear) else np.zeros(0, int); g3 = [(int(m3[a]), int(a) * 3, int(b - a) * 3) for a, b in zip(cutp, np.append(cutp[1:], len(clear)))]
        ids3 = (clear[:, None] * 3 + np.arange(3)).astype(np.uint32).reshape(-1); base2 = len(idx1); base3 = base2 + len(idx2); ibo = ctx.buffer(np.concatenate([idx1, idx2, ids3]) if len(idx1) + len(idx2) + len(ids3) else np.zeros(3, np.uint32)); tick("sort")
        # ---- 1. what is where
        ctx.enable(gl.DEPTH_TEST); ctx.disable(gl.CULL_FACE); ctx.disable(gl.BLEND); ctx.depth_func = "<"; gfb.use(); gfb.clear(0, 0, 0, 0, depth=1.0); p = G.prog("gbuffer", common=False); va = self._vao(p, ibo); self._set(p, **view)
        for mi, a, n in g1:
            m = self.m[mi]; self._set(p, tiling=m["tiling"] + [0, 0], cutoff=m["u"]["_Cutoff"] if m["cut"] else 0.0, kind=2.0 if m["soft"] else 1.0)
            if m["cut"]:
                self._bind(p, {"_MainTex": self._tex(mi, "_MainTex")})
            va.render(first=a, vertices=n)
        W, H = res; pos = np.frombuffer(gp.read(), "f4").reshape(H, W, 4); nrm = np.frombuffer(gn.read(), "f4").reshape(H, W, 4); tick("gbuffer")
        # ---- 2. light
        lamps = self.lamps.near([cam], 120); par0 = self.par; par0["vp"] = vp.reshape(-1); lp, ln = np.ascontiguousarray(pos[::2, ::2]), np.ascontiguousarray(nrm[::2, ::2]); 
        if self.room and par0["texel"] > 0 and self._indoors(eye):        # cafe_lightmap.py: the café's pages are finer than the town's
            par0 = par0.copy(); par0["texel"] = 0.1
        L, D = self.tr.light(lp, ln, par0, lamps, self.skies); day = self.ts["skyAngle"] <= 0; to = LG.toward(self.ts["sunAzimuth"], self.ts["sunElevation"]).astype(np.float32)
        sun = self.tr.sun(pos, nrm, to, eye) if day else np.zeros((1, 1), np.float32); own = None
        if len(ids3):       # panes and other clear things: light at their corners
            v = self.soup.v[ids3]; u, first, inv = np.unique(np.concatenate([np.round(v["p"], 3), v["n"][:, :3] * 0.01], 1), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); q = np.ones((1, len(u), 4), np.float32); q[0, :, :3] = v["p"][first]; c = q[0, :, :3]; k = np.zeros_like(q); k[0, :, :3] = v["n"][first, :3] / 127.0
            q[0, :, :3] = c + k[0, :, :3] * 0.02; par = self.par.copy(); par["filter"] = 0; par["texel"] = 0; par["nEnv"] = 24; sk = self.skies.copy(); sk["n"] *= 4; a, b = self.tr.light(q, k, par, lamps, sk); b[..., 3] = self.tr.sun(q, k, to, eye) if day else 0
            full = np.concatenate([a[0][inv], b[0][inv]], 1).astype(np.float32); vb = np.ascontiguousarray(v); own = (ctx.buffer(vb), ctx.buffer(full))
        tick("light"); td = [G.data(L, "f2"), G.data(D, "f2"), G.data(lp, "f4"), G.data(ln, "f4"), G.data(sun, "f4")]
        shared = dict(skyRefl=self.refl, loL=td[0], loD=td[1], loP=td[2], loN=td[3], hiP=gp, hiN=gn, hiS=td[4])
        glob = dict(**view, isDay=1.0 if day else 0.0, reflProbe=0.5 if day else 0.0, sunDir=tuple(float(e) for e in to), sunCol=tuple(float(c) * self.ts["sunIntensity"] for c in self.ts["sunColor"]) if day else (0.0, 0.0, 0.0),
                    _IwSkyMirror=(self.ts["refl"], self.ts["reflFull"], 6.0, 1.0 if self.ts["night"] else 0.0), loScale=0.5, _Night=1.0 if self.ts["night"] else 0.0, **{"_IwLampCount": 0.0, **LG.room_lamps(self.ts, cam, self.reg.repo)})
        # ---- 3. ambient occlusion of the stack
        aofb.use(); ctx.disable(gl.DEPTH_TEST); p = G.prog("ao", vertex="quad", common=False); self._set(p, VP=VPb, eye=glob["eye"]); self._bind(p, {"hiP": gp, "hiN": gn}); self.G.full(p); tick("ao")
        # ---- 4. the picture
        ctx.enable(gl.DEPTH_TEST); ms.use(); ms.clear(0, 0, 0, 1, depth=1.0); p = G.prog("wire", common=False); va = self._vao(p, ibo); self._set(p, **view, tiling=(1.0, 1.0, 0.0, 0.0)); ms.color_mask = (False,) * 4
        for mi, a, n in g1:
            if not self.m[mi]["cut"]:
                va.render(first=a, vertices=n)
        ms.color_mask = (True,) * 4; ctx.depth_func = "<="; cache = {}

        def draw(groups, base, own=None):
            for mi, a, n in groups:
                m = self.m[mi]; name, defs = self._look(m); p = G.prog(name, defs)
                if (id(p), own is None) not in cache:
                    cache[(id(p), own is None)] = self._vao(p, ibo) if own is None else self._own_vao(p, own); self._set(p, **glob)
                ctx.disable(gl.BLEND)
                if m["blend"] and not (self.mode and m["layer"] < 4):
                    ctx.enable(gl.BLEND); ctx.blend_func = {"add": (gl.ONE, gl.ONE), "fade": (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE), "premul": (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)}[m["blend"]]
                x = {k: self._tex(mi, k, k in p.arrays) for k in p.samplers if k not in shared}; x.update(shared); self._bind(p, x)
                self._set(p, tiling=[1.0, 1.0, 0, 0] if m["port"].own_uv else m["tiling"] + [0, 0], wallTiling=m["tiling"], **m["u"], mode=1.0 if self.mode == "checker" else 0.0, texSize=tuple(float(s) for s in (self._size(m))))
                cache[(id(p), own is None)].render(first=base + a, vertices=n)
        tick("depth"); draw(g1, 0); tick("shade"); ms.depth_mask = False
        if not self.mode:
            ctx.enable_only(gl.DEPTH_TEST | gl.BLEND); ctx.polygon_offset = (-1.0, -1.0); draw([g for g in g2 if self.m[g[0]]["layer"] == 2], base2); ctx.polygon_offset = (0.0, 0.0); draw([g for g in g2 if self.m[g[0]]["layer"] == 3], base2)
        if self.mode == "wire":
            self._wire(ibo, g1, view, res)
        p = G.prog("sky", vertex="skyvertex", common=False); self._set(p, F=tuple(F), R=tuple(R), U=tuple(U), ext=ext, exposure=self.ts["exposure"]); self._bind(p, {"skyTex": self.sky}); ctx.disable(gl.BLEND); self.G.full(p)
        ctx.disable(gl.DEPTH_TEST); ctx.enable(gl.BLEND); ctx.blend_func = gl.DST_COLOR, gl.ZERO; p = G.prog("aomix", vertex="quad", common=False); self._bind(p, {"aoT": aot, "hiP": gp, "hiN": gn}); self.G.full(p); ctx.enable(gl.DEPTH_TEST)
        if g3 and self.mode in ("", "wire"):
            draw(g3, 0, own)
        ms.depth_mask = True; ctx.disable(gl.BLEND); ctx.copy_framebuffer(rs, ms); a = np.frombuffer(rs.read(components=4, dtype="f2"), "f2").reshape(H, W, 4)[::-1, :, :3].astype(np.float32); tick("rest")
        for t in td + [ibo] + (list(own) if own else []) + list(cache.values()):
            t.release()
        a = np.nan_to_num(np.maximum(a, 0), nan=0, posinf=60); a = a if self.mode in ("texel", "checker") else bloom(a); tick("bloom"); self.last = (pos, nrm); G.tidy(); return a

    def _indoors(self, eye):
        """Is the camera inside the café?"""
        r = self.room; a = math.radians(r["facing"]); d = eye[[0, 2]] - np.array([r["center"][0], r["center"][2]]); return abs(d @ (math.cos(a), -math.sin(a))) < r["width"] / 2 and abs(d @ (math.sin(a), math.cos(a))) < r["depth"] / 2

    def _own_vao(self, p, own):
        c = []; f = []; used = set(p)
        for _, fmt, name, size in VS:
            f.append(fmt if name in used else "%dx" % size); c += [name] if name in used else []
        return self.G.ctx.vertex_array(p, [(own[0], " ".join(f), *c)] + ([(own[1], "4f4 4f4", "aLight", "aDir")] if "aLight" in used and "aDir" in used else [(own[1], "4f4 16x", "aLight")] if "aLight" in used else []))

    def _look(self, m):
        """Shader and switches of a material in this mode."""
        if self.mode in ("clay", "wire") and m["layer"] < 4:
            return "clay", {"CUTOUT"} if m["cut"] else set()
        if self.mode in ("texel", "checker"):
            return "texel", {"CUTOUT"} if m["cut"] else set()
        return m["port"], m["defs"]

    def _tex(self, mi, slot, array=False):
        m = self.m[mi]; p = self.reg.path(m["tex"].get(slot))
        if p and array:
            return self.G.array(p, self.cap)
        if p:
            return self.G.texture(p, self.need.get(mi, self.cap) if slot in STANDARD_SLOTS and not m["port"].full else self.cap, self.cap)
        if m["tex"].get(slot) and (slot, m["tex"][slot]) not in self.reg.told:
            self.reg.told.add((slot, m["tex"][slot])); log("%s: no picture %s" % (m["name"], m["tex"][slot]))
        return {"bump": self.G.flat, "gray": self.G.gray, "black": self.G.black}.get(m["blank"].get(slot, "bump" if slot == "_BumpMap" else "white"), self.G.white)

    def _size(self, m):
        p = self.reg.path(m["tex"].get("_MainTex")); return picture(p, self.cap)[1]["unity"] if p and self.mode in ("texel", "checker") else (1, 1)

    def _wire(self, ibo, groups, view, res):
        ctx, gl = self.G.ctx, self.G.gl; p = self.G.prog("wire", common=False); va = self._vao(p, ibo); self._set(p, **view, tiling=(1.0, 1.0, 0.0, 0.0)); ctx.wireframe = True; ctx.polygon_offset = (-1.0, -2.0)
        for mi, a, n in groups:
            if not self.m[mi]["cut"]:
                va.render(first=a, vertices=n)
        ctx.wireframe = False; ctx.polygon_offset = (0.0, 0.0)
