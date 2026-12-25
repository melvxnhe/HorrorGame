"""materials.py - what IwMaterialBuilder.cs, IwMaterialLooks.cs and IwNightEmissives make of the registries, and the pictures, for the house lab (../blender/bldg_lab.py)."""
import glob
import hashlib
import json
import os
import re

import numpy as np

from scene import CACHE, CAFE, FORMAT, HERE, REPO, log, once, sha

DAY_OFF = ("IW_Lamp_LED", "IW_Lamp_Lantern", "IW_Light_", "IW_Window_Lit", "IW_Bldg_Facade", "IW_Bldg_SignSpot", "IW_Bldg_SignBandLit", "IW_Bldg_SignVertLit", "IW_Bldg_ShopGlassLit")                                   # IwWorldConfig.DayNoEmissionPrefixes
DAY_DARK = {"IW_Window_LitWarm", "IW_Window_LitWarmEve", "IW_Window_LitCool", "IW_Window_LitCoolEve", "IW_Window_LitNight"}                          # .DayDarkWindows
LIT = "!lit"            # suffix of a door lamp that burns in the evening (IwWorldBuilder.LightSources.cs: WearNight)


# ------------------------------------------------------------------------------------------------ the game's shaders and their ports
class Port:
    """One of the game's shaders as the lab draws it: a "//@ shader" entry in the head of a file in shaders/ (LAB.md, "A new or changed shader")."""

    def __init__(self, name, file, src):
        self.name, self.file, self.src = name, file, src; self.key = file + " " + hashlib.sha1(src.encode()).hexdigest()[:8]; self.define = set(); self.keywords = {}; self.draw = "solid"; self.cutout = ""; self.two_sided = self.leaves = self.own_uv = self.full = False


def read_ports(folder):
    """{shader name: Port} of a folder of ports."""
    out = {}
    for f in sorted(glob.glob(folder + "/*.glsl")):
        with open(f, encoding="utf-8") as h:
            s = h.read()
        p = None
        for n, l in enumerate(s.split("\n"), 1):
            if not l.startswith("//@"):
                continue
            w = l[3:].split(None, 1); k, v = w[0], w[1].strip() if len(w) > 1 else ""
            if k == "shader":
                p = out[v] = Port(v, os.path.basename(f)[:-5], s); continue
            if p is None:
                raise SystemExit("%s:%d: the first //@ line must be //@ shader <name>" % (f, n))
            if k == "define":
                p.define |= set(v.split())
            elif k == "keyword":
                a, b = v.split(); p.keywords[a] = b
            elif k == "draw" and v in ("solid", "add", "fade", "clear"):
                p.draw = v
            elif k == "cutout" and v in ("never", "always"):
                p.cutout = v
            elif (k, v) == ("cull", "off"):
                p.two_sided = True
            elif (k, v) == ("uv", "own"):
                p.own_uv = True
            elif (k, v) == ("textures", "full"):
                p.full = True
            elif k == "leaves":
                p.leaves = True
            else:
                raise SystemExit("%s:%d: unknown line: %s" % (f, n, l))
    return out


_SHADERS = {}


def shader_file(repo, name):
    """The .shader file of the game with this name, or None."""
    d = os.path.join(repo, "Assets/Iwatsuki/Shaders")
    if d not in _SHADERS:
        _SHADERS[d] = {}
        for f in sorted(glob.glob(d + "/*.shader")):
            with open(f, encoding="utf-8") as h:
                m = re.search(r'^\s*Shader\s+"([^"]+)"', h.read(), re.M)
            if m:
                _SHADERS[d][m.group(1)] = f
    return _SHADERS[d].get(name)


def defaults(repo, name):
    """The Properties block of a shader: {name: number or tuple}, {name of a picture: "white" "gray" "bump" "black"}"""
    out, tex = {}, {}; f = shader_file(repo, name)
    if f:
        with open(f, encoding="utf-8") as h:
            s = h.read()
        for n, v in re.findall(r"(_\w+) *\(\"[^\"]*\", *[^)\n]*?(?:\([^)]*\))?\) *= *(\([^)]*\)|[-\d.]+)", s):
            out[n] = tuple(float(x) for x in v[1:-1].split(",")) if v[0] == "(" else float(v)
        tex = dict(re.findall(r"(_\w+) *\(\"[^\"]*\", *2D *\) *= *\"(\w*)\"", s))
    return out, tex


class Registry:
    """All materials by name. `own` = MATERIALS of a generator (they win over its json, which is only written at the end of a full run)."""

    def __init__(self, repo=REPO, own=None, parts=None, ports=None):
        """`ports`: folder with the ports of this version's shaders; None = those beside this file."""
        self.ports = read_ports(ports or os.path.join(HERE, "shaders")); self.told = set(); self.repo = repo; self.parts = parts or {}; self.raw = {}; d = os.path.join(repo, "Tools/world/materials")
        for f in sorted(glob.glob(d + "/*.json")):
            if not f.endswith("_ids.json"):
                with open(f, encoding="utf-8") as h:
                    for k, v in json.load(h).items():
                        if k.startswith("IW_"):
                            self.raw.setdefault(k, v)
        self.raw.update(own or {}); self.rules = []
        for f in sorted(glob.glob(d + "/looks/*.json")):
            with open(f, encoding="utf-8") as h:
                self.rules += json.load(h)["rules"]
        self._done = {}; g, stone = self.raw.get("IW_Cafe_Glass"), self.entry("IW_Cafe_StoneBlack")
        if g and stone and not g.get("shader"):       # GameAssembler.Cafe.cs CafeGlassMaterial: the registry has it opaque, the scene makes it clear
            self.raw["IW_Cafe_Glass"] = {**g, "shader": "IW/InteriorGlass", "transparent": 0.08, "metallic": 0.0, "props": {"_Mirror": 1.0, "_Lamps": 1.0, **{k: stone["props"][k] for k in ("_RoomCentre", "_RoomHalf", "_RoomAxis") if k in stone.get("props", {})}}}

    def entry(self, name):
        r = self.raw.get(name)
        if r is None:
            return None
        for u in self.rules:
            if any(name.startswith(m[:-1]) if m.endswith("*") else name == m for m in u["match"]):
                r = dict(r)
                for k, v in u["set"].items():
                    r[k] = {**(r.get("props") or {}), **v} if k == "props" else v
        return r

    def get(self, name, time):
        """The material as the scene of `time` (day, evening, night) wears it: entry + "em" (emission colour or None)."""
        key = (name, time)
        if key in self._done:
            return self._done[key]
        lit = name.endswith(LIT); n = name[:-len(LIT)] if lit else name
        if time == "day" and n in DAY_DARK:
            n = "IW_Window_Dark"
        if time == "night" and CAFE.get("night") == "night_open" and n + "_Late" in self.raw:       # the open café late in the evening
            n = n + "_Late"
        elif time == "night" and n + "_Night" in self.raw:
            n = n + "_Night"
        r = self.entry(n)
        if r is None:
            log("material not in the registries (magenta):", n); r = {"color": [1, 0, 1], "missing": True}
        r = dict(r); r["name"] = n; em = r.get("emission")
        if em is None and r.get("emissionTex"):
            em = [1, 1, 1]
        if r.get("night_only_emission") and time != "night" and not lit:
            em = None
        if time == "night" and em is not None and r.get("night_emission"):
            em = [e * r["night_emission"] for e in em]
        if time == "day" and n.startswith(DAY_OFF):
            em = None
        r["em"] = em
        self._done[key] = r
        return r

    def port(self, shader):
        """How the lab draws this shader; without a port it is Unity's Standard."""
        if shader and shader not in self.ports and shader not in self.told:
            self.told.add(shader); log("no port of the shader %s in Tools/world/lab/shaders: drawn as Standard (LAB.md)" % shader)
        return self.ports.get(shader) or self.ports["Standard"]

    def path(self, rel):
        if not rel:
            return None
        p = self.parts.get(os.path.normpath(rel)) or os.path.join(self.repo, rel)
        if not os.path.exists(p):
            p = os.path.join(REPO, rel)
        return p if os.path.exists(p) else None


def unity_size(path, w, h):
    """Largest side Unity imports this picture at: its .meta, or the rule of IwImportRules.cs for a new one."""
    m = re.search(r"maxTextureSize: (\d+)", open(path + ".meta", encoding="utf-8").read()) if os.path.exists(path + ".meta") else None
    return int(m.group(1)) if m else (2048 if max(w, h) >= 2048 else 1024)


def picture(path, cap=2048):
    """(pixels bottom row first, RGBA uint8; info) from the cache. info: size of the file, mean colour, whether it has holes, coverage thumbnail."""
    from PIL import Image
    meta = sha(path + ".meta") if os.path.exists(path + ".meta") else "-"
    key = hashlib.sha1(("%s %s %d %s" % (sha(path), meta, cap, FORMAT)).encode()).hexdigest()[:16]

    def make(d):
        im = Image.open(path); w, h = im.size; size = min(unity_size(path, w, h), cap); im = im.convert("RGBA")
        if max(w, h) > size:
            k = size / max(w, h); im = Image.merge("RGBA", [c.resize((max(1, round(w * k)), max(1, round(h * k))), Image.BOX) for c in im.split()])       # each channel by itself: packed maps carry data under alpha 0
        a = np.asarray(im)[::-1]; al = a[..., 3:4].astype(np.float32) / 255; lin = to_lin(a[..., :3] / 255.0); s = max(1e-6, float(al.sum()))
        t = np.asarray(Image.fromarray(np.ascontiguousarray(a[..., 3])).resize((min(256, a.shape[1]), min(256, a.shape[0])), Image.BOX))
        np.save(d + "/rgba.npy", a); np.save(d + "/cover.npy", t)
        with open(d + "/info.json", "w") as f:
            json.dump({"file": [w, h], "unity": [a.shape[1], a.shape[0]], "mean": [float((lin[..., c:c + 1] * al).sum() / s) for c in range(3)], "alpha": float(al.mean()), "holes": bool(a[..., 3].min() < 250)}, f)
    d = once("tex/" + key, make)
    with open(d + "/info.json") as f:
        info = json.load(f)
    info["dir"] = d
    return np.load(d + "/rgba.npy", mmap_mode="r"), info


def to_lin(c):
    c = np.asarray(c, np.float32); return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def to_gamma(c):
    c = np.maximum(np.asarray(c, np.float32), 0); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def sky(repo, name):
    """Sky picture (equirectangular, north in the middle, bottom row first) in Gamma values, half floats: "dusk_sky", "dusk_refl" ..."""
    p = os.path.join(repo, "Assets/Iwatsuki/Art/Skies/iw_%s.exr" % name)
    if not os.path.exists(p):
        p = os.path.join(REPO, "Assets/Iwatsuki/Art/Skies/iw_%s.exr" % name)

    def make(d):
        import bpy
        im = bpy.data.images.load(p); a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], -1)[..., :3]; bpy.data.images.remove(im)
        np.save(d + "/sky.npy", np.concatenate([np.minimum(to_gamma(a), 60000), np.ones_like(a[..., :1])], 2).astype(np.float16))
    return np.load(once("sky/%s_%s_%s" % (name, sha(p), FORMAT), make) + "/sky.npy", mmap_mode="r")
