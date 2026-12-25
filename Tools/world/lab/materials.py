"""materials.py - what IwMaterialBuilder.cs, IwMaterialLooks.cs and IwNightEmissives make of the registries, and the pictures, for the house lab (../blender/bldg_lab.py)."""
import glob
import hashlib
import json
import os
import re

import numpy as np

from scene import CACHE, FORMAT, REPO, log, once, sha

DAY_OFF = ("IW_Lamp_LED", "IW_Lamp_Lantern", "IW_Light_", "IW_Window_Lit", "IW_Bldg_Facade", "IW_Bldg_SignSpot")                                   # IwWorldConfig.DayNoEmissionPrefixes
DAY_DARK = {"IW_Window_LitWarm", "IW_Window_LitWarmEve", "IW_Window_LitCool", "IW_Window_LitCoolEve", "IW_Window_LitNight"}                          # .DayDarkWindows
LIT = "!lit"            # suffix of a door lamp that burns in the evening (IwWorldBuilder.LightSources.cs: WearNight)
SEE_THROUGH = ("Iwatsuki/Shop Pane", "Iwatsuki/Clear Glass", "Iwatsuki/PaintGlass", "Iwatsuki/Paint Glass", "Iwatsuki/WallMark", "Iwatsuki/Window Rim", "IW/Interior Glass", "Iwatsuki/Interior Glass", "Iwatsuki/Water Sheet", "Iwatsuki/Drip")


class Registry:
    """All materials by name. `own` = MATERIALS of a generator (they win over its json, which is only written at the end of a full run)."""

    def __init__(self, repo=REPO, own=None, parts=None):
        self.repo = repo; self.parts = parts or {}; self.raw = {}; d = os.path.join(repo, "Tools/world/materials")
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
        self._done = {}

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
        if time == "night" and n + "_Night" in self.raw:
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
        r["em"] = em; r["see"] = (r.get("transparent") is not None and not r.get("cutout")) or r.get("shader") in SEE_THROUGH
        self._done[key] = r
        return r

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
