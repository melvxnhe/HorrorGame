"""rigs.py - light rigs of the picture studio: what Cycles, the probes and the mirrors get for one time of day. Owner: picture studio (README.md)."""
import hashlib
import math
import os

import bpy
import numpy as np

import gamelight as L

SKY_DIR = "Assets/Iwatsuki/Art/Skies"
TAG = {"day": "day", "evening": "dusk", "night": "night"}


class Rig:
    """time: day | evening | night; place: street | cafe | train. Attributes with map_ are about surfaces that have a lightmap in the game (ground, walls).
    dark = the thing is held before the eye (InspectView.cs): the scene behind it is dimmed."""

    def __init__(self, cfg, time, root, place="street", dark=False):
        ts = cfg.sets[time]
        self.cfg, self.ts, self.time, self.root, self.place, self.dark = cfg, ts, time, root, place, dark
        train = place == "train"
        cafe = place == "cafe" or train                                    # indoors: lamps and no sky
        self.gammaspace = time == "day" and not cafe
        self.sun = self.gammaspace
        self.refl_i = 1.0 if train else 0.0 if cafe else ts["refl_i"]     # the carriage has a reflection probe of its own
        self.mirror, self.mirror_full = ts["mirror"], ts["mirror_full"]
        amb = np.asarray(ts["ambient"])
        self.ambient = tuple(amb * (1.0 if self.gammaspace else 0.15 if train else 0.55 if cafe else 1.0))
        self.map_ambient = self.ambient
        self.sun_dir = L.from_bearing(ts["sun_az"], ts["sun_el"])
        self.ao_reach = (40.0, 1.5)
        self.map_mirror = {"day": 1.0, "evening": 1.0, "night": 0.75}[time]
        self.map_sheen = {"day": 1.0, "evening": 1.0, "night": 0.8}[time]
        self.map_typical = {"day": 0.6, "evening": 0.22, "night": 0.13}[time]     # light number of a wall or road between two lamps
        self.room_i = 1.0 if train else 0.5 if cafe else 0.0
        self.indirect = 1.0 if cafe else ts["indirect"]    # how much of the light goes on after the first bounce
        self.lamps = []
        self.bounces = 2 if train else 1 if time != "day" or cafe else 0
        self.has_dir = not cafe

    # ---- pictures
    def env_file(self, which):
        kind = "refl" if which in ("sky", "probe") else "sky"
        return os.path.join(self.root, SKY_DIR, "iw_%s_%s.exr" % (TAG[self.time], kind))

    def env_key(self, which):
        if self.place == "train" and which in ("room", "probe"):
            return "train1"
        if which == "room":
            return "v2"
        f = self.env_file(which)
        st = os.stat(f)
        return hashlib.sha1(("%s|%d|v3" % (os.path.basename(f), st.st_size)).encode() + open(f, "rb").read(65536)).hexdigest()[:10]

    def env_source(self, which):
        if self.place == "train" and which in ("room", "probe"):
            return self.train_picture()
        if which == "room":
            return self.room_picture()
        a = L.read_exr(self.env_file(which))
        return self.street_probe(a) if which == "probe" and self.time == "day" else a

    @staticmethod
    def street_probe(a):
        """What a reflection probe in a street of the day scene holds, roughly: sky above the roofs, shaded and sunlit house fronts, asphalt. Gamma numbers."""
        h, w = a.shape[:2]
        d, _ = L._dirs(h, w)
        el, az = np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1))), np.degrees(np.arctan2(d[..., 0], d[..., 2]))
        roof = 17 + 6 * np.sign(np.sin(np.radians(az * 5 + 20))) + 4 * np.sign(np.sin(np.radians(az * 13)))
        lit = np.clip(np.cos(np.radians(az - 65)), 0, 1)[..., None]                     # fronts opposite the sun
        front = np.array([0.20, 0.19, 0.18]) + lit * np.array([0.24, 0.21, 0.17])
        k = np.clip((roof - el) / 1.5, 0, 1)[..., None]
        a = a * (1 - k) + front * k
        k = np.clip((-1 - el) / 1.5, 0, 1)[..., None]
        return (a * (1 - k) + np.array([0.33, 0.32, 0.31]) * k).astype(np.float32)

    @staticmethod
    def room_picture():
        """The cafe as its reflection probe shows it, roughly: dark ceiling with warm down-lights, brown walls, lit counter, grey floor. Gamma numbers."""
        h, w = 128, 256
        d, _ = L._dirs(h, w)
        a = np.zeros((h, w, 3), np.float32)
        up = d[..., 1]
        a[:] = (0.13, 0.09, 0.06)
        a[up > 0.42] = (0.035, 0.033, 0.03)
        a[up < -0.25] = (0.24, 0.20, 0.16)
        az = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
        a[(np.abs(up) < 0.12) & (np.abs(az - 20) < 40)] = (0.42, 0.30, 0.18)
        win = (up > -0.12) & (up < 0.35) & (np.abs(np.abs(az) - 170) < 32)
        a[win] = (0.10, 0.12, 0.15)
        for x in (-3, -1, 1, 3):
            for z in (-3, -1, 1, 3):
                v = np.array([x, 1.9, z]) / math.sqrt(x * x + z * z + 1.9 * 1.9)
                a[(d @ v) > 0.9985] = (3.0, 2.3, 1.6)
        return a

    def train_picture(self):
        """The carriage as its reflection probe shows it from the middle of the aisle, roughly: white walls and ceiling with two strips of light, a band of windows with
        the hour in them, blue seats, grey floor. Gamma numbers."""
        h, w = 128, 256
        d, _ = L._dirs(h, w)
        t = np.minimum(1.30 / np.maximum(np.abs(d[..., 2]), 1e-3), 9.0 / np.maximum(np.abs(d[..., 0]), 1e-3))      # how far the side walls or the ends are
        y, x = 1.2 + d[..., 1] * t, d[..., 0] * t
        dim = {"day": 1.0, "evening": 1.0, "night": 0.7}[self.time]
        a = np.zeros((h, w, 3), np.float32)
        a[:] = np.array((0.62, 0.64, 0.61)) * dim
        a[(y > 0.85) & (y < 1.72) & (np.abs(x) < 8.7)] = {"day": (0.62, 0.68, 0.74), "evening": (0.24, 0.16, 0.14), "night": (0.05, 0.055, 0.06)}[self.time]
        a[y < 0.80] = np.array((0.09, 0.17, 0.30)) * dim
        up, down = y > 2.30, y < 0.0
        k = 1.10 / np.maximum(d[..., 1], 1e-3)
        z = np.abs(d[..., 2] * k)
        a[up] = np.array((0.50, 0.52, 0.50)) * dim
        a[up & (np.abs(z - 0.62) < 0.09) & (np.abs(d[..., 0] * k) < 9)] = np.array((1.6, 1.7, 1.62)) * dim
        a[down] = np.array((0.27, 0.265, 0.26)) * dim
        return a

    # ---- lights of Cycles
    def build(self, scene):
        """World and lights."""
        w = bpy.data.worlds.get("aq_world") or bpy.data.worlds.new("aq_world")
        scene.world = w
        w.use_nodes = True
        nt = w.node_tree
        nt.nodes.clear()
        out, mix, lp = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath")
        amb, cam = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground")
        amb.inputs[0].default_value = (0, 0, 0, 1) if self.gammaspace else (*(L.lin(self.ambient) * self.indirect), 1)     # the baker's indirect scale is on the sky colour too (measured)
        if self.place != "street" or self.dark:
            back = np.array((0.05, 0.04, 0.035) if self.place == "cafe" else (0.045, 0.045, 0.05))
            cam.inputs[0].default_value = (*(back * (0.5 if self.dark else 1.0) if self.gammaspace else L.lin(back * (0.5 if self.dark else 1.0))), 1)
        else:
            co, mp, env = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
            img = bpy.data.images.load(os.path.join(self.root, SKY_DIR, "iw_%s_sky.exr" % TAG[self.time]), check_existing=True)
            img.colorspace_settings.name = "Non-Color"
            env.image = img
            neg = nt.nodes.new("ShaderNodeVectorMath")
            neg.operation = "SCALE"
            neg.inputs["Scale"].default_value = -1.0
            nt.links.new(co.outputs["Incoming"], neg.inputs[0])
            mp.vector_type = "VECTOR"
            mp.inputs["Rotation"].default_value = (0, 0, -math.pi / 2)            # north into the middle of the picture
            nt.links.new(neg.outputs[0], mp.inputs[0])
            nt.links.new(mp.outputs[0], env.inputs[0])
            sc = nt.nodes.new("ShaderNodeVectorMath")
            sc.operation = "SCALE"
            sc.inputs["Scale"].default_value = 1.0
            g = nt.nodes.new("ShaderNodeGamma")                                     # file: linear; the picture: sRGB curve of it x exposure
            g.inputs[1].default_value = 1 / 2.2 if self.gammaspace else 1.0
            nt.links.new(env.outputs[0], g.inputs[0])
            nt.links.new(g.outputs[0], sc.inputs[0])
            e = self.ts["sky_exposure"]
            sc.inputs["Scale"].default_value = e if self.gammaspace else e ** L.G
            nt.links.new(sc.outputs[0], cam.inputs[0])
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(amb.outputs[0], mix.inputs[1])
        nt.links.new(cam.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        w.cycles.sampling_method = "NONE"
        v = w.cycles_visibility
        v.diffuse, v.glossy, v.transmission, v.scatter = not self.gammaspace, False, False, False
        coll = bpy.data.collections.get("aq_lights") or bpy.data.collections.new("aq_lights")
        for ob in list(coll.objects):
            data = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.lights.remove(data)
        if coll.name not in scene.collection.children:
            scene.collection.children.link(coll)
        ts = self.ts

        def sun(name, col, energy, az, el, angle):
            l = bpy.data.lights.new(name, "SUN")
            l.color, l.energy, l.angle = tuple(float(c) for c in col), float(energy) * math.pi, math.radians(min(angle, 179.0))
            ob = bpy.data.objects.new(name, l)
            d = L.from_bearing(az, el)
            from mathutils import Vector
            ob.rotation_euler = Vector((d[0], d[2], d[1])).to_track_quat("Z", "Y").to_euler()
            coll.objects.link(ob)
        if self.gammaspace:
            sun("Sun", ts["sun"], ts["sun_i"], ts["sun_az"], ts["sun_el"], 0.9)
        elif self.has_dir:
            sun("Sky sun", L.lin(ts["sun"]), ts["sky_i"] ** L.G, ts["sun_az"], ts["sky_el"], ts["sky_angle"])
            if ts["glow_i"] > 0:
                sun("Sky glow", L.lin(ts["glow"]), ts["glow_i"] ** L.G, ts["glow_az"], ts["glow_el"], ts["glow_angle"])
        for lamp in self.lamps:
            self.lamp(coll, lamp)

    @staticmethod
    def lamp(coll, q):
        """Lamp -> Cycles light with the fall-off of Unity's baker."""
        kind = {"spot": "SPOT", "point": "POINT", "area": "AREA"}[q.kind]
        l = bpy.data.lights.new(q.name, kind)
        c = q.linear
        m = max(float(c.max()), 1e-9)
        l.color = tuple(float(x) / m for x in c)
        ob = bpy.data.objects.new(q.name, l)
        ob.location = (q.pos[0], q.pos[2], q.pos[1])
        from mathutils import Vector
        if q.kind != "point":
            a = Vector((q.aim[0], q.aim[2], q.aim[1]))
            ob.rotation_euler = (-a).to_track_quat("Z", "Y" if abs(a.z) < 0.99 else "X").to_euler()
        if q.kind == "area":
            l.shape = "RECTANGLE"
            l.size, l.size_y = q.wh
            l.energy = m * math.pi * q.wh[0] * q.wh[1]
        else:
            l.shadow_soft_size = max(q.size, 0.02)
            r2 = q.range * q.range
            l.energy = 4 * math.pi ** 2 * m * r2 / 25
            if q.kind == "spot":
                l.spot_size = math.radians(min(q.angle, 179))
                l.spot_blend = 1 - q.inner / max(q.angle, 1e-3)
            l.use_nodes = True
            nt = l.node_tree
            em = next(n for n in nt.nodes if n.type == "EMISSION")
            f, lp = nt.nodes.new("ShaderNodeLightFalloff"), nt.nodes.new("ShaderNodeLightPath")
            f.inputs["Strength"].default_value, f.inputs["Smooth"].default_value = 1.0, r2 / 25
            cut = nt.nodes.new("ShaderNodeMapRange")                       # nothing from the range on
            cut.inputs["From Min"].default_value, cut.inputs["From Max"].default_value = q.range, q.range * 0.8
            nt.links.new(lp.outputs["Ray Length"], cut.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(f.outputs["Quadratic"], mul.inputs[0])
            nt.links.new(cut.outputs["Result"], mul.inputs[1])
            nt.links.new(mul.outputs[0], em.inputs["Strength"])
        l.use_shadow = True
        ob.visible_camera = False
        coll.objects.link(ob)
        return ob

    # ---- probes
    def open_probe(self, open_sky=0.6):
        """For things far away: nobody sees where their light comes from."""
        ts, pr = self.ts, L.Probe()
        a = L.lin(ts["ambient"]) * (ts["indirect"] * open_sky)
        pr.half((0, 1, 0), a)
        pr.half((0, -1, 0), a * 0.15)
        for col, i, az, el, w in ((ts["sun"], ts["sky_i"], ts["sun_az"], ts["sky_el"], ts["sky_angle"]), (ts["glow"], ts["glow_i"], ts["glow_az"], ts["glow_el"], ts["glow_angle"])):
            if i > 0 and not ts["day"]:
                pr.light(L.from_bearing(az, el), L.lin(col) * i ** L.G * open_sky, w)
        return pr

    def probe(self, body, ray, solid=None):
        if self.place == "street":
            return L.place_probe(self.ts, body, ray, self.lamps, solid)
        pr, pts = L.Probe(), body.places((lambda p: not solid(p)) if solid else (lambda p: True))
        a, total = L.lin(self.ambient), sum(w for _, w in pts)
        for p, w in pts:
            w, g = w / total, np.zeros(3)
            pr.flat(a * w * (1.0 if len(pts) == 1 else 0.7))
            for lp in self.lamps:
                t, e = lp.seen_from(p)
                dist = float(np.linalg.norm(lp.pos - p))
                if not (len(pts) > 1 and body.hit(p, t, dist)) and ray(p, t, dist - 0.1) is None:
                    pr.light(t, e * w, 8)
                t, e = lp.seen_from((p[0], 0, p[2]))
                g += e * max(t[1], 0)
            pr.half((0, -1, 0), g * 0.2 * w)
            pr.flat(g * (0.35 if self.place == "train" else 0.05) * w)               # white walls and ceiling close by throw much back
        return pr


def tag_probe(ob, pr):
    """The probe on an object, as the materials read it."""
    for i in range(9):
        ob["iw_sh%d" % i] = [float(x) for x in pr.c[i]]
    d, on, ln, around = pr.streak()
    ob["iw_dom"] = [float(x) for x in d]
    ob["iw_len"] = float(ln)
    ob["iw_around"] = [float(x) for x in np.maximum(around, 0)]
