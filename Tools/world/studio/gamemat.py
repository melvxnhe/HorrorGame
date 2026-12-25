"""gamemat.py - the materials of the game as Cycles node trees. Owner: picture studio (README.md "How faithful it is").

Registry (Tools/world/materials/*.json) + looks (looks/*.json, later rules win) as IwMaterialBuilder.cs and IwMaterialLooks.cs read them; names the
registry does not know come from the .mat files of the checkout (bike, scooter, trains, stations). The shader maths are ports of Assets/Iwatsuki/Shaders.

The project is a Gamma project: albedo x light happens with the numbers of the picture. Two ways to get that out of a linear renderer:
  day      Cycles calculates with the gamma numbers themselves (sun and shadows exactly as Unity's forward pass); picture = number
  linear   (evening, night: every lamp is baked in linear light and stored as gamma): number ^ 2.2 goes in, ^ (1 / 2.2) comes out
What stands on light probes in the game (kit, vehicles, things that move) gets its light from the spherical harmonics on the object (gamelight.Probe),
as an emission: no ray, no noise, and no shadow the game does not have. What has a lightmap in the game is lit by Cycles."""
import hashlib
import json
import math
import os
import re

import bpy
import numpy as np

import gamelight as L
from nodes import Ex, Tree, dot, exp, lerp, normalize, power, sat, sin, smoothstep, step, vabs, vec, vmax, vmin

CACHE = os.environ.get("AQ_STUDIO_CACHE", os.path.expanduser("~/.cache/aq_studio"))
TOWN_TEX = "Assets/Iwatsuki/Art/Textures/Town/Town_%s.png"
F0, DIFF = 0.2209163, 0.7790837            # unity_ColorSpaceDielectricSpec of a Gamma project
LUM = (0.299, 0.587, 0.114)
ENV_STEPS = (0.0, 0.12, 0.2, 0.3, 0.42, 0.55, 0.7, 0.85, 1.0)      # roughnesses the mirrored pictures are made for
DAY_NO_EMISSION = ("IW_Lamp_LED", "IW_Lamp_Lantern", "IW_Light_", "IW_Window_Lit", "IW_Bldg_Facade", "IW_Bldg_SignSpot")
DAY_DARK_WINDOWS = ("IW_Window_LitWarm", "IW_Window_LitWarmEve", "IW_Window_LitCool", "IW_Window_LitCoolEve", "IW_Window_LitNight")
NIGHT_PROP_NAMES = ("Iwatsuki/Window", "Iwatsuki/Shop Room")


def clean(name):
    base, dot_, tail = name.rpartition(".")
    return base if dot_ and tail.isdigit() else name


# ================================================================================================ registry
class Registry:
    def __init__(self, root):
        self.root = root
        d = os.path.join(root, "Tools", "world", "materials")
        self.reg, self.rules = {}, []
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".json") and not fn.endswith("_ids.json"):
                for k, v in json.load(open(os.path.join(d, fn), encoding="utf-8")).items():
                    if k.startswith("IW_") and isinstance(v, dict):
                        self.reg.setdefault(k, v)                       # a name in two files: the first wins
        ld = os.path.join(d, "looks")
        for fn in sorted(os.listdir(ld)) if os.path.isdir(ld) else []:
            if fn.endswith(".json"):
                self.rules += json.load(open(os.path.join(ld, fn), encoding="utf-8")).get("rules", [])
        self._mats = self._guids = None
        self.memo = {}

    def looked(self, name):
        """The entry with its looks laid over it, or None."""
        e = self.reg.get(name)
        if e is None:
            return None
        e = dict(e)
        for r in self.rules:
            if any(name.startswith(m[:-1]) if m.endswith("*") else name == m for m in r["match"]):
                for k, v in r["set"].items():
                    e[k] = {**e["props"], **v} if k == "props" and isinstance(e.get("props"), dict) else v
        return e

    def spec(self, name, time):
        """What the scene of this time of day shows for the slot `name`: (final name, entry with 'emits' set)."""
        key = (name, time)
        if key not in self.memo:
            self.memo[key] = self._spec(name, time)
        return self.memo[key]

    def _spec(self, name, time):
        if time == "day" and name in DAY_DARK_WINDOWS and "IW_Window_Dark" in self.reg:
            name = "IW_Window_Dark"
        if time == "night" and name + "_Night" in self.reg:
            name += "_Night"
        e = self.looked(name)
        if e is None:
            e = self.from_mat(name, time)
            if e is None:
                return name, None
        else:
            e["emits"] = bool(e.get("emission") or e.get("emissionTex")) and (time == "night" or not e.get("night_only_emission"))
            if time == "night" and e.get("night_emission") is not None and e["emits"]:
                e["emission"] = [c * float(e["night_emission"]) for c in (e.get("emission") or [1, 1, 1])]
        if time == "day" and name.startswith(DAY_NO_EMISSION):
            e["emits"] = False
        return name, e

    # ---- .mat files
    MAT_DIRS = ("Assets/Iwatsuki/Generated/Traffic/Materials", "Assets/Iwatsuki/Generated/Trains/Materials", "Assets/Iwatsuki/Station/Materials", "Assets/Game/Art", "Assets/Iwatsuki/Materials", "Assets/Iwatsuki/Generated")

    def from_mat(self, name, time):
        if self._mats is None:
            self._mats = {}
            for d in self.MAT_DIRS:
                for dp, _, fs in os.walk(os.path.join(self.root, d)):
                    for f in fs:
                        if f.endswith(".mat"):
                            self._mats.setdefault(f[:-4], os.path.join(dp, f))
        short = re.sub(r"^IW_", "", name)
        tries = ["TL_" + name, "BK_" + name, name, short, re.sub(r"^(BK|SH|Train|Veh)_", "", short)] + (["Items"] if name == "IW_Cafe_Item" else [])
        tries = [t + s for t in tries for s in (("_Day", "") if time == "day" else ("_Night", "") if time == "night" else ("",))]
        path = next((self._mats[t] for t in tries if t in self._mats), None)
        return self.read_mat(path) if path else None

    def guid_path(self, guid):
        if self._guids is None:
            self._guids = {}
            for d in ("Assets/Iwatsuki/Art", "Assets/Iwatsuki/Shaders", "Assets/Iwatsuki/Station", "Assets/Game/Art", "Assets/Iwatsuki/Generated"):
                for dp, _, fs in os.walk(os.path.join(self.root, d)):
                    for f in fs:
                        if f.endswith((".png.meta", ".jpg.meta", ".tga.meta", ".shader.meta", ".exr.meta")):
                            with open(os.path.join(dp, f)) as h:
                                m = re.search(r"guid: (\w+)", h.read(200))
                            if m:
                                self._guids[m.group(1)] = os.path.relpath(os.path.join(dp, f[:-5]), self.root)
        return self._guids.get(guid)

    def read_mat(self, path):
        s = open(path, encoding="utf-8").read()
        fl = lambda k, d: float((re.search(r"- %s: (-?[\d.eE+-]+)" % k, s) or [0, d])[1])
        def col(k):
            m = re.search(r"- %s: \{r: ([^,]+), g: ([^,]+), b: ([^,]+), a: ([^}]+)\}" % k, s)
            return [float(x) for x in m.groups()] if m else None
        def tex(k):
            m = re.search(r"- %s:\s+m_Texture: \{fileID: \d+(?:, guid: (\w+))?[^}]*\}\s+m_Scale: \{x: ([^,]+), y: ([^}]+)\}" % k, s)
            return (self.guid_path(m.group(1)) if m and m.group(1) else None, [float(m.group(2)), float(m.group(3))] if m else [1, 1])
        sh = re.search(r"m_Shader: \{fileID: (\d+), guid: (\w+)", s)
        shp = self.guid_path(sh.group(2)) if sh else None
        shader = re.search(r'Shader "([^"]+)"', open(os.path.join(self.root, shp), encoding="utf-8").read()).group(1) if shp and shp.endswith(".shader") else None
        c = col("_Color") or [1, 1, 1, 1]
        alb, til = tex("_MainTex")
        mode = fl("_Mode", 0)
        kw = re.search(r"m_ValidKeywords:((?:\s*- \S+)*)", s)
        kws = re.findall(r"- (\S+)", kw.group(1)) if kw else []
        em = col("_EmissionColor") or [0, 0, 0, 1]
        e = dict(albedo=alb, normal=tex("_BumpMap")[0], emissionTex=tex("_EmissionMap")[0], color=c[:3], tiling=til, smoothness=fl("_Glossiness", 0.1), metallic=fl("_Metallic", 0), bumpScale=fl("_BumpScale", 1),
                 emission=em[:3], cutout=mode == 1, cutoff=fl("_Cutoff", 0.5), shader=shader, keywords=kws, props={}, from_mat=os.path.relpath(path, self.root))
        if mode >= 2:
            e["transparent"] = c[3]
        e["emits"] = max(em[:3]) > 0 and (shader is not None or "_EMISSION" in kws)
        for k, v in re.findall(r"- (_\w+): (-?[\d.eE+-]+)\n", s):
            e["props"][k] = float(v)
        for k in re.findall(r"- (_\w+): \{r:", s):
            e["props"][k] = col(k)
        for k in ("_TownNoise", "_TownMap", "_PackMap", "_MaskMap"):
            if tex(k)[0]:
                e["props"][k] = tex(k)[0]
        return e


# ================================================================================================ textures
class Textures:
    """Pictures as the game holds them: raw numbers, scaled down to the size of the import settings (.meta, else the rule of IwImportRules)."""

    def __init__(self, root, most=0):
        self.root, self.memo, self.missing, self.most = root, {}, set(), most

    def limit(self, path, side):
        if self.most:
            return self.most
        meta = path + ".meta"
        if os.path.exists(meta):
            m = re.search(r"maxTextureSize: (\d+)", open(meta, encoding="utf-8").read())
            if m:
                return int(m.group(1))
        return 4096 if "/Textures/Town/Town_" in path.replace("\\", "/") else 2048 if side >= 2048 else 1024

    def get(self, rel):
        if not rel:
            return None
        if rel in self.memo:
            return self.memo[rel]
        path = rel if os.path.isabs(rel) else os.path.join(self.root, rel)
        img = None
        if not os.path.exists(path):
            self.missing.add(rel)
        else:
            from PIL import Image
            Image.MAX_IMAGE_PIXELS = None
            with Image.open(path) as im:
                side = max(im.size)
                lim = self.limit(path, side)
                use = path
                if side > lim:
                    st = os.stat(path)
                    key = hashlib.sha1(("%s|%d|%d|%d" % (path, st.st_mtime_ns, st.st_size, lim)).encode()).hexdigest()[:20]
                    use = os.path.join(CACHE, "tex", key + ".png")
                    if not os.path.exists(use):
                        os.makedirs(os.path.dirname(use), exist_ok=True)
                        k = lim / side
                        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
                        size = (max(1, round(im.width * k)), max(1, round(im.height * k)))
                        if im.mode == "RGBA":                           # colour and alpha each on its own, as the importer does
                            small = Image.merge("RGBA", [c.resize(size, Image.BOX) for c in im.split()])
                        else:
                            small = im.resize(size, Image.BOX)
                        tmp = "%s.%d.tmp" % (use, os.getpid())
                        small.save(tmp, "PNG", compress_level=1)
                        os.replace(tmp, use)
            img = bpy.data.images.load(use, check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            img.alpha_mode = "CHANNEL_PACKED"
        self.memo[rel] = img
        return img


def float_image(name, a):
    """numpy (rows from the top, columns, 3) -> Blender float picture."""
    h, w = a.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True)
    img["aq_env"] = name                                                 # its name for good: Blender may add .001 to the other one
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], -1).astype(np.float32).ravel())
    img.update()
    img.pack()
    return img


# ================================================================================================ shader groups
class Shaders:
    """Material factory for one checkout, one time of day. `rig` (rigs.Rig) gives numbers of the light: mirror, probe reflection, sun."""

    def __init__(self, root, rig, registry=None, textures=None, style="game"):
        self.root, self.rig, self.style = root, rig, style
        self.reg = registry or Registry(root)
        self.tex = textures or Textures(root)
        self.time = rig.time
        self.gammaspace = rig.gammaspace
        self.groups, self.mats, self.env = {}, {}, {}
        self.missing, self.unknown_shaders, self.used = set(), set(), {}
        self.stored, self.fresh = None, 0
        if style == "game":
            self.load_groups()

    # ---------------------------------------------------------------- node groups on disk: Blender needs a millisecond for a node, a town has ten thousand
    def group_file(self):
        if self.stored is None:
            h = hashlib.sha1()
            d = os.path.dirname(os.path.abspath(__file__))
            for f in ("gamemat.py", "nodes.py", "gamelight.py", "rigs.py"):
                h.update(open(os.path.join(d, f), "rb").read())
            r = self.rig
            h.update(repr((bpy.app.version, self.root, self.time, r.place, sorted((k, v) for k, v in r.__dict__.items() if isinstance(v, (int, float, str, bool)) or k in ("ambient", "map_ambient", "ao_reach")), [float(q) for q in r.sun_dir],
                           [r.env_key(w) for w in ("sky", "probe", "room")])).encode())
            for w in ("Noise", "WearMap", "PlotMap"):
                f = os.path.join(self.root, TOWN_TEX % w)
                h.update(str(os.stat(f).st_mtime_ns if os.path.exists(f) else 0).encode())
            self.stored = os.path.join(CACHE, "groups", h.hexdigest()[:20] + ".blend")
        return self.stored

    def load_groups(self):
        f = self.group_file()
        if not os.path.exists(f):
            return
        try:
            with bpy.data.libraries.load(f, link=False) as (src, dst):
                dst.node_groups = [n for n in src.node_groups if n.startswith("aq_")]
        except OSError:
            return
        for g in dst.node_groups:
            if g is not None and g.get("aq_key"):
                self.groups[g["aq_key"]] = g
        first = {}
        for i in list(bpy.data.images):                                   # one copy of each picture
            k = i.get("aq_env")
            if k and first.setdefault(k, i) is not i:
                i.user_remap(first[k])
                bpy.data.images.remove(i)

    def save_groups(self):
        """After the pictures: keep what this run has built (whole file or nothing)."""
        if not self.fresh:
            return
        f = self.group_file()
        os.makedirs(os.path.dirname(f), exist_ok=True)
        tmp = "%s.%d.blend" % (f[:-6], os.getpid())
        bpy.data.libraries.write(tmp, set(self.groups.values()), fake_user=True)
        os.replace(tmp, f)
        self.fresh = 0

    # ---------------------------------------------------------------- pieces every group uses
    def enc(self, e):
        return e if self.gammaspace else power(e, L.G)

    def env_image(self, which, rough):
        r = min(ENV_STEPS, key=lambda q: abs(q - rough))
        k = (which, r)
        if k not in self.env:
            name = "%s_%s_%s_%.2f" % (which, self.time, self.rig.env_key(which), r)
            have = next((i for i in bpy.data.images if i.get("aq_env") == name), None)       # made for another place, or read with the stored groups
            if have:
                self.env[k] = have
                return have
            f = os.path.join(CACHE, "env", name + ".npy")
            if os.path.exists(f):
                a = np.load(f)
            else:
                a = L.blurred(self.rig.env_source(which), r)
                os.makedirs(os.path.dirname(f), exist_ok=True)
                tmp = "%s.%d.npy" % (f, os.getpid())
                np.save(tmp, a.astype(np.float32))
                os.replace(tmp, f)
            self.env[k] = float_image(name, a)
        return self.env[k]

    def look_up(self, t, which, d, rough):
        """The mirrored picture `which` in direction d (Unity axes): north in its middle, east to the right."""
        n = t.node("ShaderNodeTexEnvironment", image=self.env_image(which, rough), interpolation="Linear")
        t.put(n.inputs[0], vec(d.z, -d.x, d.y))                     # Blender's lat-long: +X in the middle, -Y to the right
        return Ex(t, n.outputs[0], "v")

    def attr(self, t, name, kind="v", where="OBJECT"):
        def make():
            n = t.node("ShaderNodeAttribute", attribute_type=where, attribute_name=name)
            return n
        n = t.once(("attr", name), make)
        return Ex(t, n.outputs["Vector" if kind == "v" else "Fac"], kind)

    def vertex_colour(self, t):
        """rgb and alpha of the vertex colours; white where the mesh has none."""
        n = t.once("vcol", lambda: t.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="Col"))
        has = self.attr(t, "iw_vc", "f")
        return lerp(1.0, Ex(t, n.outputs["Color"], "v"), has), lerp(1.0, Ex(t, n.outputs["Alpha"], "f"), has)

    def geometry(self, t, normal=None):
        """dict of P, N, V, R (Unity axes), nv, back."""
        g = t.once("geo", lambda: t.node("ShaderNodeNewGeometry"))
        sw = lambda e: vec(e.x, e.z, e.y)
        nb = normal if normal is not None else Ex(t, g.outputs["Normal"], "v")
        o = dict(Nb=nb, P=sw(Ex(t, g.outputs["Position"], "v")), N=sw(nb), V=sw(Ex(t, g.outputs["Incoming"], "v")), back=Ex(t, g.outputs["Backfacing"], "f"), Ng=sw(Ex(t, g.outputs["Normal"], "v")))
        o["nv"] = sat(dot(o["N"], o["V"]))
        o["R"] = o["N"] * (2.0 * dot(o["N"], o["V"])) - o["V"]
        return o

    def probe(self, t, n):
        """Light of the probes for normal n, gamma numbers."""
        x, y, z = n.x, n.y, n.z
        c = [self.attr(t, "iw_sh%d" % i) for i in range(9)]
        e = c[0] + c[1] * x + c[2] * y + c[3] * z + c[4] * (x * y) + c[5] * (y * z) + c[6] * (z * z) + c[7] * (z * x) + c[8] * (x * x - y * y)
        return power(vmax(e, 0.0), 1 / L.G)

    def normal(self, t, colour, scale):
        """Normal map (OpenGL green, tangents of the first UV layer) -> world normal in Blender's axes."""
        n = t.node("ShaderNodeNormalMap", space="TANGENT")
        c = colour * 2.0 - 1.0
        c = c * vec(scale, scale, 1.0)
        t.put(n.inputs["Color"], c * 0.5 + 0.5)
        n.inputs["Strength"].default_value = 1.0
        return Ex(t, n.outputs[0], "v")

    # ---------------------------------------------------------------- light on a surface
    def sun_lobe(self, t, g, diff, spec, smooth, town=False):
        """What a surface throws back of the sun of the day, without n.l: BRDF1_Unity_PBS of a Gamma project (Disney diffuse, square root of the GGX lobe), or
        TownLobe of IwTown.shader. The sun is one direction, so the whole BRDF is a colour; Cycles only adds n.l and the shadow."""
        l = t.const(tuple(float(q) for q in self.rig.sun_dir))
        n, v = g["N"], g["V"]
        h = normalize(v + l)
        nh, lh = sat(dot(n, h)), sat(dot(l, h))
        pr = 1.0 - smooth
        if town:
            r = pr * pr
            return diff + spec * (r / (vmax(lh, 0.32) * (r + 1.5) * (nh * nh * (r * r - 1.0) + 1.00001)))
        nl, nv = sat(dot(n, l)), g["nv"]
        f = lh * lh * pr * 2.0 - 0.5
        disney = (f * power(1.0 - nl, 5.0) + 1.0) * (f * power(1.0 - nv, 5.0) + 1.0)
        a = vmax(pr * pr, 0.002)
        q = 1.0 - a
        vis = 0.5 / (nl * (nv * q + a) + nv * (nl * q + a) + 1e-5)
        d = nh * nh * (a * a - 1.0) + 1.0
        lobe = power(vmax(vis * a * a / (d * d + 1e-7), 1e-4), 0.5) * sat(nl * 100.0)     # Cycles bends normals at silhouettes: nothing where n.l is 0
        return diff * disney + (spec + (1.0 - spec) * power(1.0 - lh, 5.0)) * lobe

    def bounce(self, t, glows=False):
        """1 for the eye; for a ray that collects bounced light the bake's share of it. What glows has a lamp of its own in the bake and gives no light itself."""
        lp = Ex(t, t.once("lightpath", lambda: t.node("ShaderNodeLightPath")).outputs["Is Diffuse Ray"], "f")
        return 1.0 - lp * (1.0 if glows else 1.0 - self.rig.indirect)

    def sky_seen(self, t):
        """Gamma number of the light that a place with a lightmap gets from the sky of the day, 1 in the open: the sky (40 m) x the baked occlusion (1.5 m)."""
        def make():
            r = None
            for i, reach in enumerate(self.rig.ao_reach):
                n = t.node("ShaderNodeAmbientOcclusion")
                n.samples = 2
                n.inputs["Distance"].default_value = reach
                q = Ex(t, n.outputs["AO"], "f") * (0.96, 0.9)[i] + (0.04, 0.1)[i]
                r = q if r is None else r * q
            return r
        return power(t.once("ao", make), 1 / L.G)

    def shade(self, t, g, alb, metal, smooth, occ, emit, lit, mirror=None, rough=0.5, spec_scale=1.0, town=False):
        """Unity's Standard lighting, plus the mirrored sky of IwSkyMirror.cginc. rough: the constant roughness of the material (chooses the blurred
        picture); lit: probe | map. Returns emission (gamma numbers), closures [(kind, colour, roughness)] and the light of the probe."""
        rig = self.rig
        omr = (1.0 - metal) * DIFF
        diff, spec = alb * omr, lerp((F0,) * 3, alb, metal)
        closures, E = [], None
        if lit == "probe":
            E = self.probe(t, g["N"])
            base = diff * E * occ
            seen = sat(dot(E, LUM) * (1.0 / max(rig.mirror_full, 1e-3)))
        elif rig.gammaspace:                                             # the baked light of the day comes from the sky; the sun is drawn at run time
            base = diff * tuple(rig.map_ambient) * (occ * self.sky_seen(t))
            seen = t.const(1.0)
        else:
            base = t.const((0.0, 0.0, 0.0))
            seen = t.const(rig.map_mirror)
            closures.append(("diffuse", diff * power(occ, L.G) * power(self.bounce(t), 1 / L.G), 1.0))
        if rig.sun:
            closures.append(("diffuse", self.sun_lobe(t, g, diff, spec, smooth, town), 1.0))
        if rig.refl_i > 0 and spec_scale > 0:
            pr = 1.0 - smooth
            graze = sat(smooth + (1.0 - omr))
            env = self.look_up(t, "probe", g["R"], rough) * (rig.refl_i * spec_scale)
            base = base + env * occ * (1.0 - pr * pr * pr * 0.28) * lerp(spec, vec(graze, graze, graze), power(1.0 - g["nv"], 4.0 if town else 5.0))
        if mirror is not None:
            share = (mirror["front"] + (mirror["edge"] - mirror["front"]) * power(1.0 - g["nv"], mirror["power"])) * mirror["m"]
            m = self.look_up(t, "sky", g["R"], rough) * (seen * rig.mirror)
            if mirror.get("metal"):
                m = m * alb
            if lit == "probe" and mirror.get("streak") is not None:
                d, ln, around = self.attr(t, "iw_dom"), self.attr(t, "iw_len", "f"), self.attr(t, "iw_around")
                m = m + around * (power(sat(dot(g["R"], d)), 28.0) * sat(ln * 6.0) * mirror["streak"])
                if mirror.get("line") is not None and not rig.sun:
                    ny = g["N"].y
                    up = g["R"].y - vmin(vmax(d.y, 0.1), 0.45)
                    up = up * up
                    r2, d2 = normalize(g["R"] * (1.0, 0.0, 1.0) + 1e-3), normalize(d * (1.0, 0.0, 1.0) + 1e-3)
                    edge = (exp(up * -70.0) + 0.2 * exp(up * -7.0)) * (1.0 - ny * ny) * sat(0.55 + 0.45 * dot(r2, d2))
                    emit = emit + around * (edge * mirror["line"] * ln / vmax(dot(around, LUM), 1e-3) * (min(rig.mirror * 0.5, 1.0)) * (0.3 + share) * mirror["m"])
            keep = 1.0 - share * 0.5
            base = base * keep
            closures = [(k, c * (keep if rig.gammaspace else power(keep, L.G)), r) for k, c, r in closures]
            add = m * share
            if lit != "probe" and not rig.gammaspace:                     # a + b in gamma numbers on top of light that Cycles adds in linear: as if a were rig.map_typical
                a0 = alb * rig.map_typical
                emit = emit + power(power(a0 + add, L.G) - power(a0, L.G), 1 / L.G)
            else:
                base = base + add
        return base + emit, closures, E

    def output(self, t, g, emis, closures, trans=None, cover=None, cull=True, keep=None, thin=0.0):
        """Shader socket. trans: how much of what is behind shows (gamma number, 0-1); cover: alpha test 0 / 1."""
        nt = t.nt
        out = t.node("ShaderNodeEmission")
        t.put(out.inputs[0], self.enc(vmax(emis, 0.0)))
        t.put(out.inputs[1], self.bounce(t, self.glows) if self.rig.bounces else 1.0)
        sh = out.outputs[0]

        def add(a, b):
            n = t.node("ShaderNodeAddShader")
            nt.links.new(a, n.inputs[0])
            nt.links.new(b, n.inputs[1])
            return n.outputs[0]
        for kind, col, rough in closures:
            n = t.node("ShaderNodeBsdfDiffuse" if kind == "diffuse" else "ShaderNodeBsdfTranslucent" if kind == "through" else "ShaderNodeBsdfGlossy")
            t.put(n.inputs[0], self.enc(vmax(col, 0.0)))
            if kind == "glossy":
                n.distribution = "GGX"
                t.put(n.inputs["Roughness"], rough)
            t.put(n.inputs["Normal"], g["Nb"])
            sh = add(sh, n.outputs[0])
        if trans is not None:
            n = t.node("ShaderNodeBsdfTransparent")
            t.put(n.inputs[0], self.enc(vec(trans, trans, trans) if trans.k == "f" else trans))
            sh = add(sh, n.outputs[0])
        hide = None
        if cull:
            hide = g["back"]
        if cover is not None:
            hide = 1.0 - cover if hide is None else vmax(hide, 1.0 - cover)
        if hide is not None:
            tr, mx = t.node("ShaderNodeBsdfTransparent"), t.node("ShaderNodeMixShader")
            t.put(mx.inputs[0], hide)
            nt.links.new(sh, mx.inputs[1])
            nt.links.new(tr.outputs[0], mx.inputs[2])
            sh = mx.outputs[0]
        return sh

    # ---------------------------------------------------------------- the shaders of the game: fn(self, t, p, k) -> shader socket. p: values by name, k: switches
    def surface(self, t, p, k):
        """Geometry with the normal map, mask map values, emission: the head of every surf()."""
        nb = self.normal(t, p["Nrm"], p["Bump"]) if k["normal"] else None
        g = self.geometry(t, nb)
        metal, smooth, occ, dirt = p["Metal"], p["Smooth"], t.const(1.0), t.const(0.0)
        if k["mask"]:                                                    # R metallic, G occlusion, B dirt, A smoothness
            metal, occ, dirt, smooth = p["Mask"].x, p["Mask"].y, p["Mask"].z, p["MaskA"]
        emit = p["Emis"] if k["emits"] else t.const((0.0, 0.0, 0.0))
        return g, metal, smooth, occ, dirt, emit

    def fade(self, alb, a):
        """Exponent that makes a see-through dark thing cover as it does with gamma numbers (black over a road: exactly; a colour like the one below: exactly)."""
        return a if self.gammaspace else a

    def standard(self, t, p, k):
        g, metal, smooth, occ, dirt, emit = self.surface(t, p, k)
        alb, a = p["Tex"] * p["Color"], p["TexA"] * p["Alpha"]
        if k["shader"] in ("Iwatsuki/Cabin", "Iwatsuki/Person"):
            vc, _ = self.vertex_colour(t)
            occ = vc.x
            if k["shader"] == "Iwatsuki/Person":
                alb = alb * lerp((1.0, 1.0, 1.0), p["_TopColor"], vc.y)
                emit = emit + alb * p["_CabinLight"] * vc.z
                alb = alb * (0.55 + 0.45 * occ)
            else:
                emit = emit + alb * p["_CabinLight"] * vc.z
        elif k["shader"] == "Iwatsuki/Shop Room":
            vc, va = self.vertex_colour(t)
            e, _, _ = self.shade(t, g, alb, metal, smooth, occ, emit, "none", rough=k["rough"]) if False else (None, None, None)
            return self.output(t, g, alb * (vc * p["_Light"] + p["_LampLeft"] * va), [])
        elif k["shader"] in ("IW/Interior", "IW/InteriorGlass"):
            vc, _ = self.vertex_colour(t)
            alb = vmin(alb * vc, 0.95)
            emit = emit * vc
            if k.get("vary"):
                smooth = vmin(vmax(p["Smooth"] + p["_GlossVary"] * (dot(p["Tex"], (0.3, 0.59, 0.11)) - p["_GlossMiddle"]), 0.05), 0.96)
        lit = k["lit"]
        emis, cl, E = self.shade(t, g, alb, metal, smooth, occ, emit, lit, rough=k["rough"])
        if k["shader"] == "IW/Interior" and lit == "probe":
            emis = emis + self.room(t, g, p, k, alb, metal, smooth, E)
        cover = step(p["Cutoff"], a) if k["cutout"] else None
        if k["glass"] == "clear":                                        # premultiplied: what is mirrored stays, the rest by alpha
            cov = 1.0 - DIFF + a * DIFF
            thin = lambda c: c * a
            emis2, cl2, _ = self.shade(t, g, alb * a, metal, smooth, occ, emit, lit, rough=k["rough"])
            return self.output(t, g, emis2, cl2, trans=1.0 - cov, cull=k["cull"])
        if k["glass"] == "fade":
            return self.output(t, g, self.over(emis, a), [(kk, self.over(c, a), r) for kk, c, r in cl], trans=self.through(alb, a), cull=k["cull"])
        return self.output(t, g, emis, cl, cover=cover, cull=k["cull"])

    def over(self, col, a):
        """Colour x cover so that enc(result) = enc(colour) x cover."""
        return col * a if self.gammaspace else col * power(a, 1 / L.G)

    def through(self, alb, a):
        """What is left of the ground under a decal of cover a. In linear light a black one must darken by (1 - a) ^ 2.2, one of the ground's own colour by 1 - a."""
        if self.gammaspace:
            return 1.0 - a
        bright = sat(dot(alb, LUM) * 4.0)
        return power(1.0 - a, lerp(1.0, 1 / L.G, bright))

    def room(self, t, g, p, k, alb, metal, smooth, E):
        """IW/Interior: highlight of the baked lamps and the room itself in polished things."""
        rig = self.rig
        spec = lerp((F0,) * 3, alb, metal)
        omr = (1.0 - metal) * DIFF
        graze = sat(smooth + (1.0 - omr))
        fr = lerp(spec, vec(graze, graze, graze), power(1.0 - g["nv"], 5.0))
        lit = sat(dot(E, LUM) / p["_MirrorFullAt"])
        out = t.const((0.0, 0.0, 0.0))
        if rig.room_i > 0:
            out = self.look_up(t, "room", g["R"], k["rough"]) * (p["_Mirror"] * lit * rig.room_i)
        d, ln, around = self.attr(t, "iw_dom"), self.attr(t, "iw_len", "f"), self.attr(t, "iw_around")
        focus = sat(ln / vmax(dot(around, LUM) + ln, 1e-3))
        r = vmax(1.0 - smooth, 0.12)
        r = lerp(sat(r + 0.35), r, focus)
        r = r * r
        h = normalize(d + g["V"])
        nh, lh = sat(dot(g["N"], h)), sat(dot(d, h))
        s = r / (power(vmax(lh * lh, 0.1) * (r * 4.0 + 2.0), 0.5) * (nh * nh * (r * r - 1.0) + 1.00001))
        out = out + around * (1.6 * p["_BakedSpec"] * vmin(s, 6.0) * sat(dot(g["N"], d)) * focus)
        return out * fr

    def prop(self, t, p, k):
        """Iwatsuki/Prop."""
        g, metal, smooth, occ, dirt0, emit = self.surface(t, p, k)
        vc, _ = self.vertex_colour(t)
        open_, edge, up = lerp(1.0, vc.x, p["_Ao"]), 1.0 - vc.y, g["Ng"].y
        c = p["Tex"] * p["Color"]
        P = g["P"]
        qx = P.x + P.z * 0.83
        a = self.noise(t, vec(qx * 0.83, P.y * 0.83, 0.0))[0]
        b = self.noise(t, vec(qx * 0.61 + 0.37, P.y * 0.27, 0.0))[0]
        level, side = sat(up * 1.6 - 0.5), sat(1.2 - 1.6 * vabs(up))
        wear, chip_, rust_ = p["_Wear"], p["_Chip"], p["_Rust"]
        c = c * (1.0 + wear * (0.7 * a.y + 0.5 * b.x - 0.62))
        c = c * (1.0 - wear * 0.75 * side * sat(b.z * 1.5 - 0.35))
        rust = sat((a.x * 0.6 + b.y * 0.6 + (1.0 - open_) * 0.35 + edge * 0.35 - 1.15 + rust_ * 0.6) * 5.0) * step(0.001, rust_)
        chip = sat((edge + a.y * 0.9 - 1.7 + chip_ * 0.45) * 5.0) * sat(edge * 3.0) * step(0.001, chip_)
        worn = vmax(rust, chip)
        c = lerp(c, p["_ChipColor"] * (0.6 + 0.9 * a.x), worn)
        foot = sat(1.0 - vmax(P.y, 0.0) / (p["_Foot"] * (0.45 + 1.1 * a.x)))
        foot = foot * foot
        dirt = sat(vmax(foot * 0.85, level * (0.18 + 0.6 * b.x)) + (1.0 - open_) * 0.35) * p["_Dust"]
        c = lerp(c, p["_DustColor"] * (0.55 + 0.6 * a.y), dirt * 0.8)
        alb = vmax(c * lerp(1.0, open_, 0.3), 0.0)
        dull = sat(vmax(worn, dirt))
        mirror = dict(front=p["_MirrorFront"], edge=p["_MirrorEdge"], power=p["_MirrorPower"], m=open_ * (1.0 - 0.85 * dull), metal=k["metal"], streak=p["_LampStreak"])
        emis, cl, _ = self.shade(t, g, alb, metal * (1.0 - dull), smooth * (1.0 - 0.7 * dull) * (0.8 + 0.3 * a.y), occ * open_, emit, k["lit"], mirror, k["rough"])
        return self.output(t, g, emis, cl, cull=k["cull"])

    def paint(self, t, p, k):
        """Iwatsuki/Paint."""
        g, metal, smooth, occ, dirt0, emit = self.surface(t, p, k)
        alb = p["Tex"] * p["Color"]
        px, py = p["UV"].x * 4.0 + dot(p["Color"], (13.0, 7.0, 29.0)), p["UV"].y * 2.0 + dot(p["Color"], (13.0, 7.0, 29.0))
        n = 0.5 + 0.25 * sin(px * 6.1 + 2.0 * sin(py * 5.3)) + 0.25 * sin(px * 15.7 + 1.7 * sin(px * 2.9 + py * 4.0))
        h = 1.0 - vmax(g["P"].y, 0.0) / vmax(p["_DirtHeight"], 0.01)
        d = p["_Dirt"] * sat(1.6 * h - 0.6 * n * (1.0 - h))
        alb = lerp(alb, (0.235, 0.21, 0.175), d)
        mirror = dict(front=p["_MirrorFront"], edge=p["_MirrorEdge"], power=p["_MirrorPower"], m=1.0 - 0.85 * d, metal=k["metal"], streak=p["_LampStreak"], line=p["_LampLine"] if k.get("line") else None)
        emis, cl, _ = self.shade(t, g, alb, metal * (1.0 - d), lerp(smooth, 0.25, d), occ, emit, k["lit"], mirror, k["rough"])
        return self.output(t, g, emis, cl, cull=k["cull"])

    def clear_glass(self, t, p, k):
        """Iwatsuki/Clear Glass and Iwatsuki/Shop Pane: tint, premultiplied, the sky mirrored at full strength."""
        g, metal, smooth, occ, dirt0, emit = self.surface(t, p, k)
        a = p["TexA"] * p["Alpha"]
        alb = p["Tex"] * p["Color"]
        mirror = dict(front=p["_MirrorFront"], edge=p["_MirrorEdge"], power=p["_MirrorPower"], m=t.const(1.0), streak=p["_LampStreak"])
        share = p["_MirrorFront"] + (p["_MirrorEdge"] - p["_MirrorFront"]) * power(1.0 - g["nv"], p["_MirrorPower"])
        # measured on the drinks machines (gr_vending, evening and night, 2026-12-25: engine = 0.78 x what lies behind + the full diffuse light of the pane): alpha
        # covers, it does not thin the pane's own colour. A pane of a pale colour looks milky in the game
        emis, cl, _ = self.shade(t, g, alb, metal, smooth, occ, emit if k["shader"] != "Iwatsuki/Shop Pane" else t.const((0.0, 0.0, 0.0)), k["lit"], mirror, k["rough"])
        return self.output(t, g, emis, cl, trans=(1.0 - a) * (1.0 - share), cull=k["cull"])

    def noise(self, t, uv, which="Noise"):
        """Town_Noise / Town_WearMap / Town_PlotMap at uv (a vector): (rgb, alpha)."""
        img = self.tex.get(TOWN_TEX % which)
        if img is None:
            return t.const((0.5, 0.5, 0.5)), t.const(0.5)
        n = t.node("ShaderNodeTexImage", image=img, extension="REPEAT" if which == "Noise" else "EXTEND")
        t.put(n.inputs[0], uv)
        return Ex(t, n.outputs[0], "v"), Ex(t, n.outputs[1], "f")

    def town(self, t, p, k):
        """IW/Town: ground, asphalt, road paint, walls."""
        g, metal, smooth, occ, dirt0, emit = self.surface(t, p, k)
        kw = k["keywords"]
        off = self.attr(t, "iw_town")                                    # the studio's stage lies at the origin and reads the wear of a real place
        P = g["P"] + off
        c, ca = p["Tex"] * p["Color"], p["TexA"]
        rect = (-90.0, -95.0, 512.0, 256.0)
        gloss = smooth
        sheen = 0.0
        if "_TOWN_WALL" in kw:
            N = g["Ng"]
            ln = power(N.x * N.x + N.z * N.z + 1e-6, 0.5)
            fx, fz = N.x / ln, N.z / ln
            along = P.x * -fz + P.z * fx
            upright = sat(1.6 - 2.0 * vabs(N.y))
            plot, pa = self.noise(t, vec((P.x - fx * 0.35 - rect[0]) / rect[2], (P.z - fz * 0.35 - rect[1]) / rect[3], 0.0), "PlotMap")
            a = self.noise(t, vec(along * 0.31, P.y * 0.31, 0.0))[0]
            cloud = self.noise(t, vec(along * 0.071 + plot.y, P.y * 0.071 + pa, 0.0))[0].x
            run = self.noise(t, vec(along * 0.16 + plot.x * 7.0, P.y * 0.115 + pa, 0.0))[0].z
            c = c * ((1.0 + p["_Tone"] * (plot.x * 2.0 - 1.0)) * (1.0 + p["_Mottle"] * (0.6 * a.x + 0.8 * cloud - 0.7)) * (1.0 - p["_Streak"] * pa * upright * (run - 0.14)))
            high = P.y / p["_SplashHeight"]
            splash = sat(1.0 - high / (0.35 + 1.1 * a.x))
            splash = splash * splash * (0.55 + 0.9 * a.y) * upright * (0.35 + 0.65 * plot.y)
            c = c * lerp((1.0, 1.0, 1.0), p["_DustColor"] * 0.95, sat(splash * p["_Dust"] * 1.05))
            damp = sat(plot.z * 1.7 + a.x * 0.68 + a.y * 0.85 + cloud * 2.89 - 3.145 - vmin(high * 1.889, 2.295)) * upright
            c = lerp(c, p["_MossColor"] * (0.75 + 0.5 * a.y), damp * p["_Moss"])
        else:
            w, wa = self.noise(t, vec((P.x - rect[0]) / rect[2], (P.z - rect[1]) / rect[3], 0.0), "WearMap")
            n = self.noise(t, vec(P.z * 0.059 + 0.37, P.x * 0.059 + 0.37, 0.0))[0].x
            a, aa = self.noise(t, vec(P.x * 0.37, P.z * 0.37, 0.0))
            tone = w.x * 2.0 - 1.0
            c = c * (vmax(1.0 + p["_Tone"] * tone, 0.3) * (1.0 + p["_Mottle"] * (n * 0.8 + a.x * 0.7 + a.y * 0.3 - 0.9)))
            if "_TOWN_ASPHALT" in kw:
                c = c * (1.0 - p["_Crack"] * sat(aa * 1.6 * sat(w.x * 6.0 - 2.95 + n * 0.6)))
            if "_TOWN_PAINT" in kw:
                gone = sat(n * 0.35 + a.x * 0.35 + wa * 0.9 + p["_Fade"] - 1.0)
                hold = ca * 2.0 - 1.0 if k["cutout"] else ca
                gone = sat(gone + (4.0 - 8.0 * hold) * gone * (1.0 - gone))
                c = lerp(c, p["_FadeColor"] * vmax(1.0 + 1.6 * tone, 0.3), gone)
            moss = sat(w.z * 3.25 + a.x * 1.04 + a.y * 1.56 - 2.236) * p["_Moss"]
            c = lerp(c, p["_MossColor"] * (0.65 + 0.7 * a.y), moss)
            dust = sat(w.y * 3.78 + a.x * 0.98 + a.y * 1.82 - 2.66) * p["_Dust"]
            c = lerp(c, p["_DustColor"] * (n * 0.14 + a.y * 0.42 + 0.72), dust)
            gloss = sat(gloss + p["_Gloss"] * wa * ((0.6 + 0.9 * ca) if "_TOWN_ASPHALT" in kw else 1.0) - 0.08 * dust)
            sheen = (0.06 + 0.5 * gloss) if ("_TOWN_ASPHALT" in kw or "_TOWN_PAINT" in kw) else (0.03 + 0.24 * gloss)
        alb = vmin(c, 0.92)
        emis, cl, _ = self.shade(t, g, alb, metal, gloss, occ, emit, "map", rough=k["rough"], spec_scale=0.0 if k.get("norefl") else 1.0, town="_TOWN_WALL" not in kw)
        if "_TOWN_WALL" not in kw:
            graze = power(1.0 - g["nv"], 4.0)
            down = g["V"] * -1.0
            d = vec(down.x, vabs(down.y) + 0.06 * power(down.x * down.x + down.z * down.z, 0.5), down.z)
            sky = self.look_up(t, "sky", d, 0.42) * (self.rig.mirror * p["_SkySheen"]) * (sheen * graze * self.rig.map_sheen)
            if not self.rig.gammaspace:                                   # highlight of the baked lamps on the ground (FR-300): GGX in linear light, as strong as a dielectric
                cl.append(("glossy", t.const((0.30, 0.30, 0.30)), 1.0 - gloss))
                a0 = alb * self.rig.map_typical
                sky = power(power(a0 + sky, L.G) - power(a0, L.G), 1 / L.G)
            emis = emis + sky
        cover = step(p["Cutoff"], ca) if k["cutout"] else None
        return self.output(t, g, emis, cl, cover=cover, cull=k["cull"])

    def leaves(self, t, p, k):
        """IW/Foliage and Iwatsuki/Cloth: light on the near side and through the leaf or cloth from the far one."""
        g, metal, smooth, occ, dirt0, emit = self.surface(t, p, k)
        g["N"] = g["Ng"]
        c = p["Tex"] * p["Color"]
        vc, _ = self.vertex_colour(t)
        P = g["P"]
        if k["shader"] == "IW/Foliage":
            n = sin(P.x * 0.23 + sin(P.z * 0.11) * 2.0) + sin(P.z * 0.29 + sin(P.x * 0.13) * 2.0)
            c = c * (t.const((0.11, 0.05, -0.10)) * (n * p["_Variation"]) + 1.0) * lerp((1.22, 1.02, 0.55), (1.0, 1.0, 1.0), vc.z)
            open_, tint = vc.x, p["_TransTint"]
            ao = lerp(p["_Inside"], 1.0, open_)
            thr = tint * (p["_Trans"] * 0.5 * open_)
            sun_k = 1.3
        else:
            c = c * vc
            ao, thr, sun_k = t.const(1.0), vec(p["_Trans"], p["_Trans"], p["_Trans"]) / (1.0 + 0.5 * p["_Trans"]), 1.0
        if k["lit"] == "probe":
            side = g["N"]
            back = side * -1.0
            E = power(power(self.probe(t, side), L.G) * ao + power(self.probe(t, back), L.G) * thr, 1 / L.G)
            emis, cl = c * E + emit, []
            if self.rig.sun:
                cl = [("diffuse", c * (ao * sun_k), 1.0), ("through", c * thr * (2.0 * sun_k * 0.5), 1.0)]
        else:
            emis = c * tuple(self.rig.map_ambient) * (ao * (self.sky_seen(t) if self.rig.gammaspace else 0.0)) + emit
            cl = [("diffuse", c * power(ao, 0.5) * (1.15 if self.rig.sun else 1.0), 1.0), ("through", c * thr, 1.0)]
        cover = step(p["Cutoff"], p["TexA"] * p["Alpha"]) if k["cutout"] or k["shader"] == "IW/Foliage" else None
        return self.output(t, g, emis, cl, cover=cover, cull=k["shader"] == "Iwatsuki/Cloth" and k["cull"])

    def window(self, t, p, k):
        """Iwatsuki/Window without its rooms: the flat picture of the atlas, lit, and the sky in the pane."""
        g, metal, smooth, occ, dirt0, emit = self.surface(t, p, k)
        alb = p["Tex"] * p["Color"]
        if not k["keywords"]:
            alb = vmin(alb * lerp(0.8, 1.9, smoothstep(0.16, 0.42, dot(alb, (0.333, 0.333, 0.333)))), 0.7)
        mirror = dict(front=p["_MirrorFront"], edge=p["_MirrorEdge"], power=p["_MirrorPower"], m=t.const(0.8))
        emis, cl, _ = self.shade(t, g, alb, metal, smooth, occ, emit, "map", mirror, k["rough"])
        return self.output(t, g, emis, cl, cull=k["cull"])

    def rim(self, t, p, k):
        """Iwatsuki/Window Rim: light of a window added to the wall."""
        g = self.geometry(t)
        vc, va = self.vertex_colour(t)
        r = sat(power(p["UV"].x * p["UV"].x + p["UV"].y * p["UV"].y, 0.5))
        q = 1.0 - r
        m = 0.55 * q * q * exp(r * -1.2) + 0.45 * (1.0 - r * r) * (1.0 - r * r)
        on = 0.0 if self.time == "day" else step(0.25, va) if self.time == "evening" else 1.0 - step(0.75, va)
        return self.output(t, g, p["Tex"] * vc * p["EmisColor"] * (p["_Strength"] * m * on), [], trans=t.const(1.0), cull=True)

    def hidden(self, t, p, k):
        n = t.node("ShaderNodeBsdfTransparent")
        return n.outputs[0]

    KINDS = {"Iwatsuki/Prop": "prop", "Iwatsuki/Paint": "paint", "Iwatsuki/Clear Glass": "clear_glass", "Iwatsuki/Shop Pane": "clear_glass", "IW/Town": "town", "IW/Foliage": "leaves", "Iwatsuki/Cloth": "leaves",
             "Iwatsuki/Window": "window", "Iwatsuki/Window Rim": "rim", "Iwatsuki/Hidden": "hidden"}
    PROPS = {                                                             # defaults of the Properties blocks
        "prop": dict(_MirrorFront=0.02, _MirrorEdge=0.3, _MirrorPower=3.0, _LampStreak=0.6, _Wear=0.5, _Foot=0.3, _DustColor=(0.34, 0.31, 0.26), _Dust=0.5, _ChipColor=(0.30, 0.20, 0.14), _Chip=0.5, _Rust=0.0, _Ao=1.0),
        "paint": dict(_MirrorFront=0.06, _MirrorEdge=0.7, _MirrorPower=4.0, _LampStreak=1.0, _LampLine=0.0, _DirtHeight=0.55, _Dirt=0.0),
        "clear_glass": dict(_MirrorFront=0.1, _MirrorEdge=0.85, _MirrorPower=3.5, _LampStreak=1.0),
        "town": dict(_Tone=1.0, _Mottle=0.2, _DustColor=(0.40, 0.355, 0.28), _Dust=0.8, _MossColor=(0.15, 0.17, 0.085), _Moss=0.8, _Crack=0.0, _FadeColor=(0.30, 0.30, 0.305), _Fade=0.77, _Gloss=0.4, _SkySheen=1.0, _Streak=0.24, _SplashHeight=0.75),
        "leaves": dict(_Trans=0.6, _TransTint=(0.95, 1.0, 0.60), _Inside=0.35, _Variation=0.5),
        "window": dict(_MirrorFront=0.12, _MirrorEdge=0.9, _MirrorPower=3.0),
        "rim": dict(_Strength=0.55),
        "standard": dict(_CabinLight=(0.0, 0.0, 0.0), _TopColor=(1.0, 1.0, 1.0), _Light=2.0, _LampLeft=(0.0, 0.0, 0.0), _GlossVary=0.0, _GlossMiddle=0.5, _BakedSpec=1.0, _Mirror=1.0, _MirrorFullAt=0.25),
        "hidden": {},
    }
    BASE = dict(UV=(0.0, 0.0, 0.0), Tex=(1.0, 1.0, 1.0), TexA=1.0, Color=(1.0, 1.0, 1.0), Alpha=1.0, Nrm=(0.5, 0.5, 1.0), Bump=1.0, Metal=0.0, Smooth=0.1, Emis=(0.0, 0.0, 0.0), EmisColor=(1.0, 1.0, 1.0), Mask=(0.0, 1.0, 0.0), MaskA=0.1, Cutoff=0.5)

    def group(self, kind, k):
        key = repr((kind, sorted((a, list(b) if isinstance(b, (list, tuple)) else b) for a, b in k.items())))
        ng = self.groups.get(key)
        if ng is None:
            ng = bpy.data.node_groups.new("aq_%s_%s_%d" % (kind, self.time, len(self.groups)), "ShaderNodeTree")
            t = Tree(ng)
            gi = ng.nodes.new("NodeGroupInput")
            for name, d in {**self.BASE, **self.PROPS[kind]}.items():
                ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocketFloat" if isinstance(d, float) else "NodeSocketVector")
            ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
            p = {n: Ex(t, gi.outputs[n], "f" if isinstance(d, float) else "v") for n, d in {**self.BASE, **self.PROPS[kind]}.items()}
            self.glows = k["emits"] or kind in ("rim", "window")
            sh = getattr(self, kind)(t, p, dict(k))
            go = ng.nodes.new("NodeGroupOutput")
            ng.links.new(sh, go.inputs[0])
            ng["aq_key"] = key
            self.groups[key] = ng
            self.fresh += 1
        return ng

    # ---------------------------------------------------------------- materials
    def get(self, slot, lit="probe"):
        """Blender material for the slot name of a mesh. lit: how the object gets its light in the game, 'probe' or 'map'."""
        slot = clean(slot)
        key = (slot, lit)
        if key not in self.mats:
            self.mats[key] = self._make(slot, lit)
        return self.mats[key]

    def _make(self, slot, lit):
        if self.style in ("clay", "uv"):
            return self._plain(slot)
        name, e = self.reg.spec(slot, self.time)
        m = bpy.data.materials.new("AQ_%s_%s" % (self.time, name))
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        t = Tree(nt)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        m.cycles.emission_sampling = "NONE"
        if e is None:
            self.missing.add(slot)
            n = t.node("ShaderNodeEmission")
            n.inputs[0].default_value = (1.0, 0.0, 1.0, 1.0)
            nt.links.new(n.outputs[0], out.inputs[0])
            return m
        shader = e.get("shader") or "Standard"
        kind = self.KINDS.get(shader, "standard")
        if kind == "standard" and shader not in ("Standard", "IW/Interior", "IW/InteriorGlass", "Iwatsuki/Cabin", "Iwatsuki/Person", "Iwatsuki/Shop Room", "Iwatsuki/WallMark", "Iwatsuki/Asset"):
            self.unknown_shaders.add(shader)
        props = e.get("props") or {}
        kws = e.get("keywords") or []
        smooth, tr = float(e.get("smoothness", 0.1)), e.get("transparent")
        see = isinstance(tr, (int, float)) and not isinstance(tr, bool) and tr >= 0 and not e.get("cutout")
        used = {**self.PROPS[kind]}
        for a, b in props.items():
            if a in used:
                used[a] = tuple(float(q) for q in b[:3]) if isinstance(b, list) else float(b)
        # ---- pictures
        til = e.get("tiling") or [1.0, 1.0]
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UV0"
        src = uv.outputs[0]
        def mapped(u):
            if abs(til[0] - 1) < 1e-6 and abs(til[1] - 1) < 1e-6:
                return u
            n = t.node("ShaderNodeVectorMath", operation="MULTIPLY")
            nt.links.new(u, n.inputs[0])
            n.inputs[1].default_value = (til[0], til[1], 1.0)
            return n.outputs[0]
        if kind == "rim":
            u1 = nt.nodes.new("ShaderNodeUVMap")
            u1.uv_map = "UV1"
            tuv = mapped(u1.outputs[0])
        else:
            tuv = mapped(src)
        def picture(rel):
            img = self.tex.get(rel)
            if img is None:
                return None
            n = t.node("ShaderNodeTexImage", image=img)
            nt.links.new(tuv, n.inputs[0])
            return n
        val = dict(Color=tuple(float(q) for q in (e.get("color") or [1, 1, 1])[:3]), Alpha=min(max(float(tr), 0.0), 1.0) if see else 1.0, Bump=float(e.get("bumpScale", 1.0)), Smooth=smooth, Metal=float(e.get("metallic", 0.0)),
                   Cutoff=float(e.get("cutoff", 0.5) if not isinstance(e.get("cutout"), float) else e["cutout"]), EmisColor=tuple(float(q) for q in (e.get("emission") or [1, 1, 1])[:3]), **used)
        link = {"UV": src if kind != "paint" else tuv}
        ta = picture(e.get("albedo"))
        if ta:
            link["Tex"], link["TexA"] = ta.outputs[0], ta.outputs[1]
        tn = picture(e.get("normal"))
        if tn:
            link["Nrm"] = tn.outputs[0]
        pack = props.get("_PackMap")
        if pack and shader == "Iwatsuki/Person":
            tp = picture(pack)
            if tp:                                                        # r, g = normal, alpha = cut-out
                q = Ex(t, tp.outputs[0], "v")
                nx, ny = q.x * 2.0 - 1.0, q.y * 2.0 - 1.0
                nz = power(1.0 - sat(nx * nx + ny * ny), 0.5)
                link["Nrm"] = vec(q.x, q.y, nz * 0.5 + 0.5).v
                link["TexA"] = tp.outputs[1]
                val["Cutoff"] = 0.45
                tn = tp
        mask = e.get("mask") or props.get("_MaskMap") or props.get("_Mask")
        tm = picture(mask) if isinstance(mask, str) else None
        if tm:
            link["Mask"], link["MaskA"] = tm.outputs[0], tm.outputs[1]
        elif isinstance(props.get("_MetallicGlossMap"), str) and "_METALLICGLOSSMAP" in kws:
            tm = picture(props["_MetallicGlossMap"])
            if tm:
                q = Ex(t, tm.outputs[0], "v")
                link["Mask"], link["MaskA"] = vec(q.x, 1.0, 0.0).v, tm.outputs[1]
        emits = bool(e.get("emits"))
        if emits and kind != "rim":
            te = picture(e.get("emissionTex"))
            ec = val["EmisColor"]
            if te:
                n = t.node("ShaderNodeVectorMath", operation="MULTIPLY")
                nt.links.new(te.outputs[0], n.inputs[0])
                n.inputs[1].default_value = ec
                link["Emis"] = n.outputs[0]
            else:
                val["Emis"] = ec
        k = dict(shader=shader, lit=lit, normal=bool(tn), mask=bool(tm), emits=emits, cutout=bool(e.get("cutout")) or (pack is not None and shader == "Iwatsuki/Person"), cull=shader != "Iwatsuki/Person",
                 glass="" if not see else "fade" if e.get("albedo") or shader == "Iwatsuki/WallMark" else "clear", rough=min(ENV_STEPS, key=lambda q: abs(q - (1 - smooth))), keywords=sorted(q for q in kws if q.startswith(("_TOWN", "IW_"))),
                 metal="IW_METAL" in kws, norefl=e.get("reflections") is False)
        if used.get("_LampLine"):
            k["line"] = True
        if used.get("_GlossVary"):
            k["vary"] = True
        g = nt.nodes.new("ShaderNodeGroup")
        g.node_tree = self.group(kind, k)
        for a, b in {**self.BASE, **val}.items():
            if a in g.inputs:
                g.inputs[a].default_value = b
        for a, b in link.items():
            nt.links.new(b, g.inputs[a])
        nt.links.new(g.outputs[0], out.inputs[0])
        if not (k["cutout"] or k["glass"] or kind in ("clear_glass", "rim", "hidden") or shader == "IW/Foliage"):
            m.use_transparent_shadow = False                              # back faces are see-through for the eye only
        self.used[name] = dict(shader=shader, src=e.get("from_mat", "registry"))
        m["aq_emits"] = emits
        return m

    def flat(self, colour):
        """Standard material of one colour (the post)."""
        key = ("flat", tuple(colour))
        if key not in self.mats:
            m = bpy.data.materials.new("AQ_flat")
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            g, out = nt.nodes.new("ShaderNodeGroup"), nt.nodes.new("ShaderNodeOutputMaterial")
            g.node_tree = self.group("standard", dict(shader="Standard", lit="probe", normal=False, mask=False, emits=False, cutout=False, cull=True, glass="", rough=0.85, keywords=[], metal=False, norefl=False))
            for a, b in {**self.BASE, **self.PROPS["standard"], "Color": colour}.items():
                g.inputs[a].default_value = b
            nt.links.new(g.outputs[0], out.inputs[0])
            m.cycles.emission_sampling = "NONE"
            self.mats[key] = m
        return self.mats[key]

    def _plain(self, slot):
        """clay: grey, bevels and normals show under a raking light. uv: a checker of 10 cm squares on the first UV layer, coloured by texel density when the material has a picture."""
        name, e = self.reg.spec(slot, self.time if self.time in L.TIMES else "day")
        e = e or {}
        m = bpy.data.materials.new("AQ_%s_%s" % (self.style, name))
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        t = Tree(nt)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        g = nt.nodes.new("ShaderNodeBsdfPrincipled")
        g.inputs["Base Color"].default_value = (0.42, 0.41, 0.40, 1.0)
        g.inputs["Roughness"].default_value = 0.42
        til = e.get("tiling") or [1.0, 1.0]
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UV0"
        mp = t.node("ShaderNodeVectorMath", operation="MULTIPLY")
        mp.inputs[1].default_value = (til[0], til[1], 1.0)
        nt.links.new(uv.outputs[0], mp.inputs[0])
        tr = e.get("transparent")
        alpha = 0.35 if isinstance(tr, (int, float)) and not isinstance(tr, bool) and tr < 0.9 else 1.0
        if self.style == "clay":
            img = self.tex.get(e.get("normal"))
            if img:
                n, nm = t.node("ShaderNodeTexImage", image=img), t.node("ShaderNodeNormalMap")
                nt.links.new(mp.outputs[0], n.inputs[0])
                nt.links.new(n.outputs[0], nm.inputs["Color"])
                nm.inputs["Strength"].default_value = float(e.get("bumpScale", 1.0))
                nt.links.new(nm.outputs[0], g.inputs["Normal"])
        else:
            # squares of 64 texels of the picture the material really has; without a picture 1 / 16 of the UV square
            img = self.tex.get(e.get("albedo")) or self.tex.get(e.get("normal"))
            w, h = tuple(img.size) if img else (1024, 1024)
            ck = t.node("ShaderNodeTexChecker")
            ck.inputs["Scale"].default_value = 1.0
            s = t.node("ShaderNodeVectorMath", operation="MULTIPLY")
            s.inputs[1].default_value = (w / 64.0, h / 64.0, 1.0)
            nt.links.new(mp.outputs[0], s.inputs[0])
            nt.links.new(s.outputs[0], ck.inputs["Vector"])
            dens = t.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="aq_texels")
            f = Ex(t, dens.outputs["Fac"], "f")                             # texels per metre on this face / (w or h) already in it
            ramp = t.node("ShaderNodeValToRGB")
            cr = ramp.color_ramp
            cr.elements[0].position, cr.elements[0].color = 0.0, (0.55, 0.03, 0.03, 1)
            cr.elements[1].position, cr.elements[1].color = 1.0, (0.10, 0.10, 0.6, 1)
            for pos, col in ((0.35, (0.65, 0.35, 0.03, 1)), (0.5, (0.12, 0.45, 0.10, 1)), (0.7, (0.05, 0.45, 0.5, 1))):
                q = cr.elements.new(pos)
                q.color = col
            t.put(ramp.inputs[0], f)
            t.put(ck.inputs["Color1"], Ex(t, ramp.outputs[0], "v"))
            ck.inputs["Color2"].default_value = (0.75, 0.75, 0.75, 1) if img else (0.35, 0.35, 0.35, 1)
            nt.links.new(ck.outputs[0], g.inputs["Base Color"])
            g.inputs["Roughness"].default_value = 0.9
        g.inputs["Alpha"].default_value = alpha
        nt.links.new(g.outputs[0], out.inputs[0])
        return m

    def dress(self, ob, lit="probe", swaps=None):
        """Every slot of the object -> the material of the game (object-level slots: shared meshes stay as they are)."""
        for ms in ob.material_slots:
            src = ob.data.get("aq_slots") and ob.data["aq_slots"].split("|")[ms.slot_index] or (ms.material.name if ms.material else None)
            if not src:
                continue
            src = clean(src)
            ms.link = "OBJECT"
            ms.material = self.get((swaps or {}).get(src, src), lit)
