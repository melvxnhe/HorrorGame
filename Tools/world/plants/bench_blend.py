"""bench_blend.py - lets the bench blend what the game blends (family EARTH, round 2). `import bench_blend` before the first Renderer is made.

bench_gl.py cuts a transparent picture at half: a soft stain becomes hard black blots (claims C1, R1, R3 of the first disprove round: the contact shadows at the foot of walls, benches and
machines). Unity draws them in the mode Fade (IwMaterialBuilder: SrcAlpha, OneMinusSrcAlpha, no depth). Here the same: first everything solid, then the pictures with alpha over it."""
import bench_gl as G

_material, _draw = G.Renderer._material, G.Renderer.draw_items
_CUT = "        cover = sat((c.a - uCutoff) / max(fwidth(c.a), 0.004) + 0.5);\n        if (uCount == 0 && cover < 0.3) discard;"


def fades(r, source, name):
    e = r.registry(source).get(r.rename(name, r.registry(source))) or {}
    return bool(e.get("transparent") and e.get("albedo") and not e.get("cutout"))


def material(self, source, name, prog):
    f = fades(self, source, name)
    want = getattr(self, "_fade", None)
    if want is not None and f != want:
        return None
    got = _material(self, source, name, prog)
    if got is not None and f:
        self.put(got[0], "uCutoff", -1.0)
    return got


def draw_items(self, items, clip, cam, L, prog=None, count=False, **k):
    self._fade = False
    _draw(self, items, clip, cam, L, prog=prog, count=count, **k)
    if prog is None and not count:
        c, gl = self.ctx, self.gl
        self._fade = True
        if self.msaa:
            c.disable_direct(0x809E)
        c.enable(gl.BLEND)
        c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.ms.depth_mask = False
        _draw(self, items, clip, cam, L, prog=prog, count=count, **k)
        self.ms.depth_mask = True
        c.disable(gl.BLEND)
        if self.msaa:
            c.enable_direct(0x809E)
    self._fade = None


assert _CUT in G.STANDARD
G.STANDARD = G.STANDARD.replace(_CUT, "        if (uCutoff < 0.0) cover = c.a;\n        else { cover = sat((c.a - uCutoff) / max(fwidth(c.a), 0.004) + 0.5); if (uCount == 0 && cover < 0.3) discard; }")
G.STANDARD = G.STANDARD.replace("oMask = vec4(uMaskValue.rgb, 1.0);", "oMask = vec4(uMaskValue.rgb, uCutoff < 0.0 ? 0.0 : 1.0);")
G.Renderer._material, G.Renderer.draw_items = material, draw_items
