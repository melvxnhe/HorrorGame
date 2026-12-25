"""gamelight.py - the light of the game scenes for the picture studio: numbers from IwWorldConfig.cs, lamps as the baker sees them, light probes
(spherical harmonics) and what the surfaces mirror. All vectors here are Unity's: x east, y up, z north. Owner: picture studio (README.md)."""
import math
import os
import re

import numpy as np

TIMES = ("day", "evening", "night")
G = 2.2                                                  # gamma number <-> linear light, everywhere in the studio (Unity: intensity ^ 2.2)


def lin(c):
    return np.maximum(np.asarray(c, float), 0.0) ** G


def gam(c):
    return np.maximum(np.asarray(c, float), 0.0) ** (1 / G)


def luma(c):
    return float(np.dot(np.asarray(c, float), (0.299, 0.587, 0.114)))


# ---------------------------------------------------------------- IwWorldConfig.cs
class Config:
    """Every number of IwWorldConfig.cs of one checkout that the studio uses. A number that cannot be found keeps the value of 2026-12-25."""

    def __init__(self, root):
        path = os.path.join(root, "Assets", "Iwatsuki", "Editor", "IwWorldConfig.cs")
        self.src = re.sub(r"//[^\n]*", "", open(path, encoding="utf-8").read())
        self.amb = self.color(self.src, "Ambient", (0.158, 0.162, 0.165))
        self.sets = {t: self._set(t) for t in TIMES}

    @staticmethod
    def num(s, key, default):
        m = re.search(r"\b%s = (-?[\d.]+)f?\b" % key, s)
        return float(m.group(1)) if m else default

    @staticmethod
    def color(s, key, default):
        m = re.search(r"\b%s = new Color\(([^)]*)\)" % key, s)
        return tuple(float(x.strip().rstrip("f")) for x in m.group(1).split(",")[:3]) if m else default

    def _set(self, t):
        name = t.capitalize()
        i = self.src.find("IwTimeSet %s = new" % name)
        s = self.src[i:self.src.find("};", i)] if i >= 0 else ""
        d = {"evening": dict(refl=2.05, full=0.06, sky=0.65), "night": dict(refl=2.0, full=0.03, sky=0.55), "day": dict(refl=0.5, full=0.25, sky=0.8)}[t]
        tag = {"evening": "Dusk", "night": "Night", "day": "Day"}[t]
        n = lambda k, v: self.num(s, k, v)
        return dict(
            name=t, night=t == "night", day=t == "day", lamps=t != "day",
            ambient=self.color(s, "ambient", self.amb), sun=self.color(s, "sunColor", (1, 1, 1)), sun_i=n("sunIntensity", 0.48), sun_az=n("sunAzimuth", 245), sun_el=n("sunElevation", 42),
            sky_angle=n("skyAngle", 0), sky_el=n("skyElevation", 13), sky_i=n("skyIntensity", 0.0),
            glow=self.color(s, "glowColor", (0, 0, 0)), glow_i=n("glowIntensity", 0.0), glow_az=n("glowAzimuth", 300), glow_el=n("glowElevation", 38), glow_angle=n("glowAngle", 80),
            refl_i=n("reflectionIntensity", 0.0), indirect=n("indirectIntensity", 1.0),
            scale={k: n(k, 1.0) for k in ("poleLampScale", "laneLampScale", "securityLampScale", "lanternLampScale", "portLampScale", "lampFillScale", "smallLampScale", "parkLampScale",
                                          "shopLight", "signLight", "vendingLight", "boothLight", "porchLight")},
            mirror=self.num(self.src, "Refl" + tag, d["refl"]), mirror_full=self.num(self.src, "ReflFullAt" + tag, d["full"]), sky_exposure=self.num(self.src, "Sky%sExposure" % tag, d["sky"]))


# ---------------------------------------------------------------- directions
def from_bearing(az, el):
    """Unit vector towards a light that stands at compass bearing az, el degrees high (Unity axes)."""
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])


# ---------------------------------------------------------------- probe: E(n) = c0 + c1 x + c2 y + c3 z + c4 xy + c5 yz + c6 zz + c7 zx + c8 (xx - yy), rgb, linear light
class Probe:
    """Spherical harmonics up to the second order, laid out as Unity's unity_SHA / SHB / SHC (Unity axes). `out = albedo x gamma(E(n))`."""

    def __init__(self):
        self.c = np.zeros((9, 3))

    def flat(self, col):
        self.c[0] += np.asarray(col)
        return self

    def half(self, up, col):
        """Light from the whole half space around `up` (the sky, the lit ground)."""
        col = np.asarray(col, float)
        self.c[0] += col * 0.5
        for i in range(3):
            self.c[1 + i] += col * 0.5 * up[i]
        return self

    def light(self, d, col, width=0.0):
        """Light from direction d; width = full angle of the source in degrees."""
        d = np.asarray(d, float) / max(np.linalg.norm(d), 1e-9)
        ch = math.cos(math.radians(min(width, 180.0) / 2))
        a1, a2 = (1 + ch) / 2, ch * (1 + ch) / 2
        col = np.asarray(col, float)
        self.c[0] += col * (0.25 - 0.15625 * a2)
        for i in range(3):
            self.c[1 + i] += col * 0.5 * a1 * d[i]
        q = 0.15625 * 3 * a2 * col                              # q (n.d)^2, with xx + yy + zz = 1
        x, y, z = d
        self.c[4] += q * 2 * x * y
        self.c[5] += q * 2 * y * z
        self.c[7] += q * 2 * z * x
        self.c[0] += q * (x * x + y * y) / 2
        self.c[6] += q * (z * z - (x * x + y * y) / 2)
        self.c[8] += q * (x * x - y * y) / 2
        return self

    def at(self, n):
        x, y, z = n
        return np.maximum(np.dot((1, x, y, z, x * y, y * z, z * z, z * x, x * x - y * y), self.c), 0.0)

    def streak(self):
        """What IwSkyMirror.cginc makes of it: main direction of the light x how directed it is, and the light around."""
        v = np.array([np.dot(self.c[1 + i], (0.3, 0.59, 0.11)) for i in range(3)])
        ln = float(np.linalg.norm(v))
        return v / max(ln, 1e-4), min(max(ln * 6, 0.0), 1.0), ln, self.c[0]


# ---------------------------------------------------------------- lamps (LIGHTING.md section 14.2, FR-623: strength^2.2 cos / (1 + 25 d2 / range2), 0 from the range on)
class Lamp:
    """A baked lamp. kind: spot (cone angles in degrees), point, area (w x h m). strength = the number of the Light component."""

    def __init__(self, kind, pos, color, strength, rng, aim=(0, -1, 0), angle=0.0, inner=0.0, size=0.15, wh=None, name="lamp"):
        self.kind, self.pos, self.color, self.strength, self.range = kind, np.asarray(pos, float), tuple(color), float(strength), float(rng)
        self.probe_gain = 2.2 if "vending" in name else 1.0                # measured on the engine's machines (gr_vending, li_vending): their own fronts get this much more
        self.aim, self.angle, self.inner, self.size, self.wh, self.name = np.asarray(aim, float) / np.linalg.norm(aim), angle, inner, size, wh, name

    @property
    def linear(self):
        return lin(self.color) * self.strength ** G

    def pieces(self, p):
        """A lit window or sign near p: small panels in its place, so that p sees each in its own direction."""
        if self.kind != "area" or max(self.wh) < 0.5 * float(np.linalg.norm(self.pos - np.asarray(p, float))):
            return [self]
        side = np.cross((0, 1.0, 0), self.aim)
        side = side / max(np.linalg.norm(side), 1e-9)
        up = np.cross(self.aim, side)
        nx, ny = (max(1, min(8, round(q / 0.4))) for q in self.wh)
        w, h = self.wh[0] / nx, self.wh[1] / ny
        return [Lamp("area", self.pos + side * w * (i - (nx - 1) / 2) + up * h * (j - (ny - 1) / 2), self.color, self.strength, self.range, self.aim, wh=(w, h), name=self.name) for i in range(nx) for j in range(ny)]

    def seen_from(self, p):
        """(direction to the lamp, light that arrives) at point p without any shadow."""
        v = self.pos - np.asarray(p, float)
        d = float(np.linalg.norm(v))
        d = max(d, 0.05)
        t = v / d
        q = d / self.range
        fall = 1 / (1 + 25 * q * q) * (1 - min(max((q - 0.8) / 0.2, 0), 1))
        if self.kind == "spot":
            c, co, ci = float(np.dot(-t, self.aim)), math.cos(math.radians(self.angle / 2)), math.cos(math.radians(self.inner / 2))
            fall *= min(max((c - co) / max(ci - co, 1e-4), 0), 1) ** 2
        elif self.kind == "area":
            w, h = self.wh
            fall = max(float(np.dot(-t, self.aim)), 0) * w * h / (math.pi * d * d + w * h) * (1 - min(max((q - 0.8) / 0.2, 0), 1))
        return t, self.linear * fall


def hash01(s):
    """IwWorldBuilder.Hash01 (FNV-1a)."""
    h = 2166136261
    for c in s:
        h = ((h ^ ord(c)) * 16777619) & 0xffffffff
    h ^= h >> 15
    h = (h * 0x2c1b3c6d) & 0xffffffff
    h ^= h >> 12
    return (h & 0xffffff) / float(0x1000000)


WARM, COOL = (0.91, 0.55, 0.35), (0.86, 0.93, 1.0)
PAPER, BULB, CANOPY = (1.0, 0.60, 0.30), (1.0, 0.66, 0.38), (0.95, 0.96, 0.92)
SECURITY, SECURITY_GREEN = (0.86, 0.95, 0.92), (0.80, 1.0, 0.82)


def street_lamp(lp, ts):
    """IwWorldBuilder.LampKind + BuildLamps: one lamp of layout.lamps -> the baked lights it is made of."""
    sc, kind = ts["scale"], lp.get("kind", "pole_arm")
    s = dict(angle=74.0, inner=0.3, tilt=10.0, scale=sc["poleLampScale"], fill=2.5, fill_range=7.5, drop=0.12, reach=0.0, size=0.15, color=WARM if lp.get("color") == "warm" else COOL, lantern=False, area=None)
    small = lambda **k: s.update(dict(scale=sc["smallLampScale"], fill=0.0, tilt=0.0), **k)
    if kind == "security":
        s.update(angle=100.0, tilt=8.0, scale=sc["securityLampScale"], fill=0.6, fill_range=5.5, color=SECURITY_GREEN if lp.get("color") == "green" else SECURITY)
    elif kind == "port_post":
        s.update(angle=100.0, tilt=12.0, scale=sc["portLampScale"], fill=0.5, fill_range=4.0)
    elif kind == "votive":
        small(angle=0.0, drop=0.0, size=0.1, color=PAPER)
    elif kind == "eave_bulb":
        small(angle=142.0, inner=0.35, drop=0.03, size=0.05, color=BULB)
    elif kind in ("wall_arm", "board_arm"):
        small(angle=146.0, drop=0.03, size=0.06, color=BULB)
    elif kind == "soffit_row":
        small(area=lp["size"], drop=0.1, color=CANOPY, scale=sc["shopLight"])
    elif kind == "wall_box":
        small(angle=0.0, drop=0.0, reach=lp.get("reach", 0) or 0.24, size=0.06, color=BULB if lp.get("color") == "warm" else CANOPY)
    elif kind == "ground_spot":
        small(angle=124.0, tilt=90.0 + lp.get("aim", 45), drop=0.0, size=0.05, color=BULB)
    elif kind in ("canopy", "canopy_eve"):
        small(angle=118.0, inner=0.25, drop=0.02, size=0.08, color=CANOPY)
        if kind == "canopy_eve" and ts["night"]:
            return []
    elif kind == "park_post":
        small(angle=136.0, inner=0.2, drop=0.03, size=0.2, color=CANOPY, scale=sc["parkLampScale"])
    elif kind == "relay_mast":
        small(angle=124.0, inner=0.2, tilt=14.0, drop=0.03, size=0.08, color=SECURITY, scale=sc["parkLampScale"])
    elif kind in ("pole_arm", "plain_pole", "wall"):
        if lp["pos"][1] < 6.0:
            s.update(angle=96.0, scale=sc["laneLampScale"], fill=1.0, fill_range=7.0)
    else:
        s.update(lantern=True, angle=86.0, tilt=0.0, scale=sc["lanternLampScale"], fill=1.0, fill_range=8.0)
    f = from_bearing(lp.get("facing", 0.0), 0.0)
    pos = np.array(lp["pos"], float)
    pos = pos + f * 0.55 - np.array([0, 0.32, 0]) if s["lantern"] else pos - np.array([0, s["drop"], 0])
    pos = pos + f * s["reach"]
    t = math.radians(s["tilt"])
    aim = np.array([0, -1.0, 0]) * math.cos(t) + f * math.sin(t)
    vary = 0.72 if lp["id"] in ("lamp_r122_R04", "lamp_pref2_lantern_L02") else 0.88 + 0.24 * hash01(lp["id"])
    core = float(lp.get("intensity", 1.0)) * s["scale"] * vary
    rng = float(lp.get("range", 10.0))
    kind_ = "area" if s["area"] else "spot" if s["angle"] > 0 else "point"
    out = [Lamp(kind_, pos, s["color"], core, rng, aim, s["angle"], s["angle"] * s["inner"], s["size"], tuple(s["area"]) if s["area"] else None, lp["id"])]
    fill = s["fill"] * float(lp.get("fill", 1.0))
    if fill > 0:
        out.append(Lamp("point", pos, s["color"], core * sc["lampFillScale"] * fill, s["fill_range"], name=lp["id"] + "/Fill"))
    th = lp.get("throw")
    if isinstance(th, dict):
        aim2 = from_bearing(th.get("to", 0.0), -th.get("down", 30.0))
        out.append(Lamp("spot", pos, s["color"], core * sc["lampFillScale"] * th.get("strength", 1.0), th.get("range", 10.0), aim2, th.get("cone", 60.0), th.get("cone", 60.0) * 0.1, s["size"], name=lp["id"] + "/Throw"))
    return out


# ---------------------------------------------------------------- the light probe of one thing
GROUND = 0.12                                            # linear reflectance of what a probe sees below it and around (asphalt 0.11, pavement 0.24)
BOUNCE = 0.2                                             # the same for lamp light, which falls on pavements and walls
GOLDEN = 2.399963


def even_directions(n):
    y = 1 - 2 * (np.arange(n) + 0.5) / n
    r, a = np.sqrt(1 - y * y), np.arange(n) * GOLDEN
    return np.stack([np.cos(a) * r, y, np.sin(a) * r], 1)


class Body:
    """Box of a thing (its collider): centre and half size (Unity metres), bearing of its front. It shades the probes beside it (kit pieces are part of the
    bake). mid: where the renderer asks for its light, the middle of its bounds."""

    def __init__(self, c, half, facing=180.0, mid=None):
        self.c, self.h = np.asarray(c, float), np.maximum(np.asarray(half, float), 0.01)
        self.mid = self.c if mid is None else np.asarray(mid, float)
        f = from_bearing(facing, 0)
        self.axes = np.stack([np.cross((0, 1, 0), f), (0, 1.0, 0), f])

    def reach(self, p, d):
        """Distance at which the ray p + t d enters the box, 1e9 = never."""
        o, v = self.axes @ (np.asarray(p) - self.c), self.axes @ np.asarray(d)
        v = np.where(np.abs(v) < 1e-9, 1e-9, v)
        t0, t1 = (-self.h * 0.96 - o) / v, (self.h * 0.96 - o) / v
        near, far = np.minimum(t0, t1).max(), np.maximum(t0, t1).min()
        return float(near) if far > max(near, 0.0) and near > 1e-3 else 1e9

    def hit(self, p, d, dist=1e9):
        """Does the ray p + t d meet the box before dist?"""
        return self.reach(p, d) < dist

    def holds(self, p, more=0.1):
        return bool((np.abs(self.axes @ (np.asarray(p) - self.c)) < self.h + more).all())

    def places(self, air=lambda p: True):
        """[(point, weight)]: the probes that IwWorldBuilder.Probes.cs puts 0.35 m from the four sides of a prop, as they count at its middle. Unity joins probes
        to the shortest edges, so a middle between two opposite probes gets those two and nothing else; air(p) says whether a probe may stand there."""
        base, top = self.c[1] - self.h[1], 2 * self.h[1]
        wide = 2 * max(self.h[0], self.h[2])
        if wide < 0.3 and top < 0.5 or base > 1.5:
            return [(self.mid, 1.0)]
        hs = (0.1, 0.9, 2.2) if top > 1.6 and wide > 0.6 else (0.1, 0.9) if top > 0.6 else (0.3,)
        y = min(max(self.mid[1] - base, hs[0]), hs[-1])
        w = [1.0]
        if len(hs) > 1:
            j = max(i for i, q in enumerate(hs[:-1]) if q <= y + 1e-9)
            f = (y - hs[j]) / (hs[j + 1] - hs[j])
            w = [1 - f if i == j else f if i == j + 1 else 0.0 for i in range(len(hs))]
        pairs = []
        for ax, half in sorted(((self.axes[0], self.h[0]), (self.axes[2], self.h[2])), key=lambda q: q[1]):
            col = []
            for sg in (1, -1):
                p = self.c + ax * sg * (half + 0.35)
                col.append([(np.array([p[0], base + q, p[2]]), k) for q, k in zip(hs, w) if k > 0.02 and air(np.array([p[0], base + q, p[2]]))])
            pairs.append(col)
        use = next((col for col in pairs if col[0] and col[1]), None) or [c for col in pairs for c in col if c]
        total = sum(k for c in use for _, k in c)
        return [(p, k / total) for c in use for p, k in c] or [(self.mid + np.array([0, self.h[1] + 0.3, 0]), 1.0)]


def place_probe(ts, body, ray, lamps, solid=None, n=32):
    """Light probe at the middle of a thing. ray(p, d, distance) -> (distance, normal) of the first wall or None (Unity axes); solid(p): no probe may stand here (IwWorldBuilder.InSolid)."""
    pr, amb, dirs = Probe(), lin(ts["ambient"]) * ts["indirect"], even_directions(n)
    pts = body.places((lambda p: not solid(p)) if solid else (lambda p: True))
    single = len(pts) == 1 and body.holds(pts[0][0])
    total = 1.0
    s = from_bearing(ts["sun_az"], ts["sun_el"])
    wide = [(col, i, from_bearing(az, el), w) for col, i, az, el, w in ((ts["sun"], ts["sky_i"], ts["sun_az"], ts["sky_el"], ts["sky_angle"]), (ts["glow"], ts["glow_i"], ts["glow_az"], ts["glow_el"], ts["glow_angle"])) if i > 0 and not ts["day"]]
    cones = []
    for col, i, m, w in wide:
        rt = np.cross(m, (0, 1, 0))
        rt /= np.linalg.norm(rt)
        up = np.cross(rt, m)
        k = 6
        for q in range(k):
            r = math.tan(math.radians(min(w, 150) / 2)) * math.sqrt((q + 0.5) / k)
            d = m + (rt * math.cos(q * GOLDEN) + up * math.sin(q * GOLDEN)) * r
            d /= np.linalg.norm(d)
            if d[1] > 0:
                cones.append((d, lin(col) * i ** G / k))
    for p, w in pts:
        w = w / total
        own = (lambda d, dist=1e9: False) if single else (lambda d, dist=1e9: body.hit(p, d, dist))
        near = sorted(((q, float(q.linear.max()) / (1 + 25 * float((q.pos - p) @ (q.pos - p)) / q.range ** 2)) for q in lamps if np.linalg.norm(q.pos - p) < q.range + 6), key=lambda q: -q[1])[:8]
        for d in dirs:
            if own(d):
                continue
            hit = ray(p, d, 60.0) if d[1] > -0.9 else (max(p[1], 0.1), np.array([0, 1.0, 0]))
            k = amb if hit is None and d[1] > 0 else amb * 0.08
            if hit is None and d[1] < 0:
                hit = (p[1] / -d[1], np.array([0, 1.0, 0]))
            if hit is not None:                                            # one bounce: what the lamps throw on the place that this ray meets
                q, nn = p + d * max(hit[0] - 0.05, 0.0), hit[1] if hit[1] @ d < 0 else -hit[1]
                if ts["day"]:                                              # the sun of the day is in the bake with its bounced light only
                    if nn @ s > 0 and ray(q, s, 80.0) is None:
                        k = k + lin(ts["sun"]) * ts["sun_i"] ** G * float(nn @ s) * GROUND * 0.6
                else:
                    for lp, _ in near:
                        v, e = lp.seen_from(q)
                        c = float(nn @ v)
                        if c > 0 and e.max() * c > 0.01 and ray(q, v, float(np.linalg.norm(lp.pos - q)) - 0.12) is None:
                            k = k + e * (c * BOUNCE * ts["indirect"])
            pr.light(d, k * (4.0 * w / n), 0)
        for d, k in cones:
            if not own(d) and ray(p, d, 80.0) is None:
                pr.light(d, k * w, 0)
        for lp in [q for lp in lamps for q in lp.pieces(p)]:
            d, e = lp.seen_from(p)
            if e.max() > 1e-6:
                dist = float(np.linalg.norm(lp.pos - p))
                if not own(d, dist) and ray(p, d, dist - 0.12) is None:
                    pr.light(d, e * (w * lp.probe_gain), 2 * math.degrees(math.atan2(max(lp.size, max(lp.wh or (0,)) / 2), max(dist, 0.1))))
    return pr


# ---------------------------------------------------------------- pictures that surfaces mirror
def read_exr(path):
    """Colour of an EXR file as Unity's Gamma project sees it: (rows from the top, columns, 3), gamma numbers."""
    import bpy
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * img.channels, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    a = a.reshape(h, w, -1)[::-1, :, :3]
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055).astype(np.float32)


def _dirs(h, w):
    az = ((np.arange(w) + 0.5) / w * 2 - 1) * np.pi
    el = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    c = np.cos(el)[:, None]
    return np.stack([np.sin(az)[None] * c, np.repeat(np.sin(el)[:, None], w, 1), np.cos(az)[None] * c], -1), c


def blurred(src, rough):
    """The picture as a cube map gives it for a surface of this (perceptual) roughness: GGX-weighted, as Unity's specular convolution. The weight of two
    rows depends only on the difference of their azimuths, so a row pair is a circular convolution (FFT)."""
    if rough <= 0.07:
        return src
    a = max(rough, 0.05) ** 2
    h = 128 if rough < 0.35 else 64
    f = max(1, src.shape[0] // h)
    h = src.shape[0] // f
    s = src[: h * f, : src.shape[1] // f * f].reshape(h, f, src.shape[1] // f, f, 3).mean((1, 3))
    w = s.shape[1]
    el = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    c, z = np.cos(el), np.sin(el)
    da = np.arange(w) / w * 2 * np.pi
    fs = np.fft.rfft(s, axis=1)                                           # src rows, freq, rgb
    out = np.empty((h, w, 3), np.float32)
    for i in range(h):
        lv = np.clip(z[i] * z[:, None] + c[i] * c[:, None] * np.cos(da)[None], -1, 1)      # n = v = r; src rows, azimuth difference
        nh2 = (1 + lv) / 2                                                # cosine of half the angle, squared
        wt = np.where(lv > 0, lv, 0) * c[:, None] / (nh2 * (a * a - 1) + 1.0001) ** 2
        fw = np.fft.rfft(wt, axis=1)                                      # symmetric in the difference: convolution = correlation
        out[i] = np.fft.irfft((fw[..., None] * fs).sum(0), n=w, axis=0) / wt.sum()
    return np.maximum(out, 0)
