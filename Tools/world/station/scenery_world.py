"""scenery_world.py - the world beside the line, rendered for the strips of scenery.py (Blender 5 Cycles; runs in /home/user/bpyvenv, never alone).

Until graphics round 3 the strips were drawn shapes. Now they are pictures of the town's own models: the back sides of its houses, sheds, laundry,
cars, trees, poles, the crossing, placed along three long lines beside the track (Lines below) and lit by the town's own sky and by lamps.

The camera is a slit (OSL custom camera): along the track every column looks straight out, so the pictures join and slide past the window without a
bend; up and down it is the true perspective of a passenger (eye 2.4 m over the rail) for a strip that stands `dist` metres away: ground rises towards
the horizon, roofs are seen from below. x = metres along the track (picture left to right), y = metres away from the car's middle, z = metres over the rail."""
import json
import math
import os
import random
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender"))
import numpy as np  # noqa: E402
import wlib  # noqa: E402
import bpy  # noqa: E402
import mathutils  # noqa: E402
import preview  # noqa: E402  (material registry -> Cycles materials)

GROUND = -0.20
EYE = 2.40
SKY = {"evening": "iw_dusk_sky.exr", "night": "iw_night_sky.exr"}
LINE_BEARING = 47.0         # compass bearing of the car's +x (RailScenes.AddSky)
CHUNKS = ("Bldg_RailRoad", "Bldg_BackLanes", "Bldg_BackLanes_2", "Bldg_BackLanes_3", "Bldg_MoundLane", "Bldg_R122_North", "Bldg_R122_South", "Bldg_Pref2")

SLIT = """shader slit(output point position = 0.0, output vector direction = 0.0, output color throughput = 1.0)
{
  point r = camera_shader_raster_position();
  position = point((%(x0)f + r.x * %(w)f) * %(sx)f, %(eye)f, 0.0);
  direction = normalize(vector(0.0, %(top)f - (1.0 - r.y) * %(h)f - %(eye)f, %(dist)f));
}
"""


def lin(c):
    return tuple(wlib.srgb_to_linear(c))


# ---------------------------------------------------------------------------------------------------- models of the town

class Models:
    """Houses by their id in the layout (centre at the origin, front towards the camera) and kit pieces by file name."""

    def __init__(self, night):
        self.night = night
        self.mats = preview.Materials(night)
        self.layout = {b["id"]: b for b in wlib.load_layout()["buildings"]}
        self.houses, self.kit, self.sizes = {}, {}, {}
        self.coll = bpy.data.collections.new("strip")
        bpy.context.scene.collection.children.link(self.coll)
        ids = sorted(self.layout, key=len, reverse=True)
        for fn in CHUNKS:
            for o in self._import(os.path.join(wlib.WORLD_DIR, fn + ".fbx")):
                hid = next((i for i in ids if o.name == i or o.name.startswith(i + "_")), None)
                if hid is None or o.name.endswith(("_decal", "_shop_detail")):
                    continue
                b = self.layout[hid]
                m = mathutils.Matrix.Rotation(math.radians(b["facing"] - 180.0), 4, "Z") @ mathutils.Matrix.Translation((-b["center"][0], -b["center"][1], 0.0))
                self.houses.setdefault(hid, []).append((o.data, m @ o.matrix_world))
            self._drop()

    def _import(self, path):
        self._before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path)
        new = [o for o in bpy.data.objects if o not in self._before and o.type == "MESH"]
        bpy.context.view_layer.update()
        for o in new:
            self.dress(o.data)
        return new

    def _drop(self):
        for o in list(bpy.data.objects):
            if o not in self._before:
                bpy.data.objects.remove(o)

    def dress(self, me):
        for i, m in enumerate(me.materials):
            if m is not None and not m.name.startswith("PV_"):
                me.materials[i] = self.material(m.name)

    def material(self, name):
        return self.mats.get(name)

    def _place(self, parts, x, y, z, turn, scale=1.0, swap=None):
        m = mathutils.Matrix.Translation((x, y, z)) @ mathutils.Matrix.Rotation(math.radians(-turn), 4, "Z") @ mathutils.Matrix.Diagonal((scale, scale, scale, 1.0))
        out = []
        for me, mw in parts:
            o = bpy.data.objects.new(me.name, me)
            o.matrix_world = m @ mw
            self.coll.objects.link(o)
            for s in o.material_slots:
                n = preview.clean(s.material.name[3:]) if s.material else ""
                if swap and n in swap:
                    s.link = "OBJECT"; s.material = self.material(swap[n])
            out.append(o)
        return out

    def house(self, hid, x, y, turn, z=GROUND):
        """turn 0 = its front looks at the train, 180 = its back."""
        return self._place(self.houses[hid], x, y, z, turn)

    def outline(self, hid, turn):
        """(x0, x1, y0, y1) of a turned house with its yard about its centre."""
        k = (hid, turn)
        if k not in self.sizes:
            m = mathutils.Matrix.Rotation(math.radians(-turn), 4, "Z")
            pts = [m @ mw @ mathutils.Vector(c) for me, mw in self.houses[hid] for c in self._corners(me)]
            self.sizes[k] = (min(q.x for q in pts), max(q.x for q in pts), min(q.y for q in pts), max(q.y for q in pts))
        return self.sizes[k]

    def _corners(self, me):
        """The corners of a mesh's box (in its own axes)."""
        n = len(me.vertices); a = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", a); a = a.reshape(n, 3); lo, hi = a.min(0), a.max(0)
        return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]

    def prop(self, name, x, y, turn=0.0, scale=1.0, z=GROUND, swap=None):
        if name not in self.kit:
            self.kit[name] = [(o.data, o.matrix_world.copy()) for o in self._import(os.path.join(wlib.KIT_DIR, name + ".fbx"))]
            self._drop()
        return self._place(self.kit[name], x, y, z, turn, scale, swap)


# ---------------------------------------------------------------------------------------------------- own simple shapes

class Shapes:
    """Boxes, planes and rods of one strip, one mesh per material; UV in metres like the town's models."""

    def __init__(self, models):
        self.M = models
        self.d = {}

    def quad(self, mat, p, uv=None):
        v, f, u = self.d.setdefault(mat, ([], [], []))
        i = len(v)
        v += [tuple(q) for q in p]
        f.append((i, i + 1, i + 2, i + 3))
        if uv is None:
            a = max((0, 1), key=lambda k: abs(p[1][k] - p[0][k]) + abs(p[2][k] - p[1][k]))
            flat = max(q[2] for q in p) - min(q[2] for q in p) < 0.3 * (max(q[1] for q in p) - min(q[1] for q in p))
            uv = [(q[0], q[1]) if flat else (q[a], q[2]) for q in p]
        u += uv

    def box(self, mat, x0, x1, y0, y1, z0, z1):
        P = lambda *q: q
        self.quad(mat, [P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)])
        self.quad(mat, [P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1)])
        self.quad(mat, [P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)])
        self.quad(mat, [P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1)])
        self.quad(mat, [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)])
        self.quad(mat, [P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0)])

    def ground(self, mat, x0, x1, y0, y1, z=0.0):
        z += GROUND
        self.quad(mat, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])

    def rod(self, mat, p0, p1, r, sides=6):
        a, b = mathutils.Vector(p0), mathutils.Vector(p1)
        d = (b - a).normalized()
        u = d.cross((0, 0, 1) if abs(d.z) < 0.9 else (1, 0, 0)).normalized(); w = d.cross(u)
        c = [u * math.cos(math.tau * k / sides) + w * math.sin(math.tau * k / sides) for k in range(sides)]
        r0, r1 = r if isinstance(r, tuple) else (r, r)
        for k in range(sides):
            n = (k + 1) % sides
            self.quad(mat, [a + c[n] * r0, a + c[k] * r0, b + c[k] * r1, b + c[n] * r1], [(n * 0.1, 0), (k * 0.1, 0), (k * 0.1, (b - a).length), (n * 0.1, (b - a).length)])

    def hang(self, mat, p0, p1, sag, r, n=14):
        """A wire between two points."""
        a, b = mathutils.Vector(p0), mathutils.Vector(p1)
        pts = [a.lerp(b, i / n) - mathutils.Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
        for q0, q1 in zip(pts, pts[1:]):
            self.rod(mat, q0, q1, r, 3)

    def build(self):
        for mat, (v, f, u) in self.d.items():
            me = bpy.data.meshes.new("shape_" + (mat if isinstance(mat, str) else mat.name))
            me.from_pydata(v, [], f)
            uv = me.uv_layers.new(name="UVMap")
            uv.data.foreach_set("uv", [c for q in u for c in q])
            me.materials.append(self.M.material(mat) if isinstance(mat, str) else mat)
            o = bpy.data.objects.new(me.name, me)
            self.M.coll.objects.link(o)


def glow_material(name, rgb, strength):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = (*lin(rgb), 1.0); e.inputs["Strength"].default_value = strength
        nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


def plain(name, rgb, rough=0.8):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*lin(rgb), 1.0); b.inputs["Roughness"].default_value = rough
    return m


# ---------------------------------------------------------------------------------------------------- the stage of one strip

class Stage:
    """Everything a line places, in metres; what lies outside the window of the present tile is left out, what crosses the end of the loop comes twice."""

    def __init__(self, models, loop, x0, x1, reach, tod):
        self.M, self.S = models, Shapes(models)
        self.loop, self.x0, self.x1, self.reach, self.tod = loop, x0, x1, reach, tod
        self.night = tod == "night"

    def at(self, x, half):
        """The places of x (metres along the loop) that can be seen or throw light into the window."""
        for k in (-1, 0, 1):
            q = x + k * self.loop
            if q + half > self.x0 - self.reach and q - half < self.x1 + self.reach:
                yield q

    # -- models
    def house(self, hid, x, y, turn):
        for q in self.at(x, 8):
            self.M.house(hid, q, y, turn)

    def plot(self, hid, x0, y0, turn):
        """A house with its yard from x0 on, its nearest part y0 away. Returns its width along the track."""
        a, b, c, _ = self.M.outline(hid, turn)
        self.house(hid, x0 - a, y0 - c, turn)
        return b - a

    def prop(self, name, x, y, turn=0.0, scale=1.0, z=GROUND, swap=None, half=4):
        for q in self.at(x, half):
            self.M.prop(name, q, y, turn, scale, z, swap)

    # -- own shapes
    def box(self, mat, x0, x1, y0, y1, z0, z1):
        for q in self.at((x0 + x1) / 2, (x1 - x0) / 2):
            d = q - (x0 + x1) / 2
            self.S.box(mat, x0 + d, x1 + d, y0, y1, GROUND + z0, GROUND + z1)

    def ground(self, mat, x0, x1, y0, y1, z=0.0):
        for q in self.at((x0 + x1) / 2, (x1 - x0) / 2):
            d = q - (x0 + x1) / 2
            self.S.ground(mat, x0 + d, x1 + d, y0, y1, z)

    def rod(self, mat, p0, p1, r, sides=6):
        for q in self.at(p0[0], abs(p1[0] - p0[0]) + 1):
            d = q - p0[0]
            self.S.rod(mat, (p0[0] + d, p0[1], p0[2] + GROUND), (p1[0] + d, p1[1], p1[2] + GROUND), r, sides)

    def hang(self, mat, p0, p1, sag, r):
        for q in self.at(p0[0], abs(p1[0] - p0[0]) + 1):
            d = q - p0[0]
            self.S.hang(mat, (p0[0] + d, p0[1], p0[2] + GROUND), (p1[0] + d, p1[1], p1[2] + GROUND), sag, r)

    def quad(self, mat, pts, uv=None):
        xs = [p[0] for p in pts]; c = (min(xs) + max(xs)) / 2
        for q in self.at(c, (max(xs) - min(xs)) / 2):
            self.S.quad(mat, [(p[0] + q - c, p[1], p[2] + GROUND) for p in pts], uv)

    def light(self, x, y, z, watts, rgb, size=0.12, spot=None, tilt=(0, 0, -1), reach=40):
        for q in self.at(x, reach):
            l = bpy.data.lights.new("l", "SPOT" if spot else "POINT")
            l.energy = watts; l.color = lin(rgb); l.shadow_soft_size = size
            o = bpy.data.objects.new("l", l); o.location = (q, y, z + GROUND)
            if spot:
                l.spot_size = math.radians(spot); l.spot_blend = 0.6
                o.rotation_euler = mathutils.Vector(tilt).to_track_quat("-Z", "Y").to_euler()
            self.M.coll.objects.link(o)

    # -- things of several parts
    def pole(self, x, y, h=9.0, lamp=None, can=False, arm=1.5):
        """Concrete pole with crossarms; lamp: -1 or 1 = a lit LED head on an arm to the left or right."""
        self.rod("IW_Pole_Concrete", (x, y, 0), (x, y, h), (0.17, 0.11), 10)
        for z, w in ((h - 0.4, arm), (h - 1.2, arm * 0.8)):
            self.box("IW_Steel_Galv", x - w / 2, x + w / 2, y - 0.04, y + 0.04, z - 0.04, z + 0.04)
            for i in (-0.46, -0.16, 0.16, 0.46):
                self.box("IW_Pole_Porcelain", x + i * w - 0.035, x + i * w + 0.035, y - 0.04, y + 0.04, z + 0.04, z + 0.2)
        if can:
            self.rod("IW_Pole_Transformer", (x + 0.42, y, h - 3.1), (x + 0.42, y, h - 2.2), 0.24, 10)
            self.box("IW_Steel_Galv", x, x + 0.5, y - 0.05, y + 0.05, h - 2.75, h - 2.65)
        if lamp:
            self.street_lamp(x, y, 5.2, lamp)

    def street_lamp(self, x, y, z, side, power=1.0, warm=False):
        """side 0 = towards the train."""
        dx, dy = (side * 1.1, -0.2) if side else (0.0, -1.1)
        rgb = (1.0, 0.72, 0.42) if warm else (0.80, 0.92, 1.0)
        self.rod("IW_Steel_Galv", (x, y, z), (x + dx, y + dy, z + 0.25), 0.03)
        hx, hy = x + dx, y + dy
        self.box("IW_Lamp_Housing", hx - 0.22, hx + 0.22, hy - 0.1, hy + 0.1, z + 0.2, z + 0.3)
        self.box(glow_material("Q5_lamp_warm" if warm else "Q5_lamp", rgb, 6.0), hx - 0.19, hx + 0.19, hy - 0.09, hy + 0.09, z + 0.14, z + 0.2)
        self.light(hx, hy, z + 0.05, 34.0 * power, rgb, spot=150)

    def car(self, kind, x, y, turn, colour="White", lights=False):
        self.prop(kind, x, y, turn, swap={"IW_Car_Body": "IW_Car_Body_" + colour})

    def rice(self, x0, x1, y0, y1, tone=0):
        """A paddy in August: a flat green top at knee height with fine rows, a dark edge towards the train, a wet ditch in front."""
        g = plain("Q5_rice%d" % tone, ((0.40, 0.47, 0.22), (0.48, 0.49, 0.25))[tone], 0.9)
        d = plain("Q5_riceside", (0.22, 0.27, 0.13), 0.95)
        rng = random.Random(int(x0 * 13 + y0 * 7))
        n = max(1, int((y1 - y0) / 0.9))
        for i in range(n):                      # rows of tufts: a ragged edge against the next one, higher and lower
            a = y0 + (y1 - y0) * i / n; x = x0; step = 0.16 if y0 < 30 else 0.30
            z = 0.62 + rng.uniform(-0.05, 0.05)
            self.quad(d, [(x0, a + 0.02, 0.02), (x1, a + 0.02, 0.02), (x1, a + 0.02, z - 0.16), (x0, a + 0.02, z - 0.16)])
            self.quad(g, [(x0, a, z - 0.14), (x1, a, z - 0.14), (x1, a + 0.75, z - 0.2), (x0, a + 0.75, z - 0.2)])
            if i > 10: continue
            while x < x1:
                h = rng.uniform(0.7, 1.12) * z; t = rng.uniform(-0.08, 0.08)
                self.quad(g if rng.random() < 0.7 else d, [(x, a, z - 0.35), (x + step * 1.3, a, z - 0.35), (x + step * 0.8 + t, a - 0.04, h), (x + step * 0.5 + t, a - 0.04, h)])
                x += step

    def grass(self, x0, x1, y0, y1, rng, density=0.5, tall=True):
        for _ in range(int((x1 - x0) * density)):
            self.prop("Tree_TallWeeds" if tall and rng.random() < 0.5 else "Tree_TallWeeds_B" if tall else "Tree_GrassPatch",
                      rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, 360), rng.uniform(0.7, 1.35), half=2)

    def greenhouse(self, x0, x1, y0, y1, h=2.6):
        """A tunnel of foil on hoops, along the track; dull white, one end dirty."""
        foil = plain("Q5_foil", (0.62, 0.64, 0.62), 0.35); hoop = "IW_Steel_Galv"
        n = 8; c = (y0 + y1) / 2; r = (y1 - y0) / 2
        pts = [(c - r * math.cos(math.pi * i / n), h * math.sin(math.pi * i / n) ** 0.8) for i in range(n + 1)]
        for (a, z0), (b, z1) in zip(pts, pts[1:]):
            self.quad(foil, [(x0, a, z0), (x1, a, z0), (x1, b, z1), (x0, b, z1)])
        for x in (x0, x1):
            for i in range(1, n // 2):
                self.quad(foil, [(x, pts[i - 1][0], 0), (x, pts[n - i + 1][0], 0), (x, pts[n - i][0], pts[i][1]), (x, pts[i][0], pts[i][1])])
        k = x0
        while k <= x1:
            for (a, z0), (b, z1) in zip(pts[:n // 2 + 1], pts[1:n // 2 + 1]):
                self.rod(hoop, (k, a - 0.02, z0 + 0.02), (k, b - 0.02, z1 + 0.02), 0.02, 4)
            k += 1.5

    def shed_hall(self, x0, x1, y0, y1, h, rise=1.4, wall="IW_Bldg_SidingMetal", roof="IW_Roof_Galvalume", doors=1, lit=0, seed=0):
        """A small factory or store: corrugated sheet, a low gable along the track, high strip windows, roller doors, a lamp over the door."""
        self.box(wall, x0, x1, y0, y1, 0, h)
        c = (y0 + y1) / 2
        self.quad(roof, [(x0 - 0.3, y0 - 0.35, h - 0.05), (x1 + 0.3, y0 - 0.35, h - 0.05), (x1 + 0.3, c, h + rise), (x0 - 0.3, c, h + rise)])
        self.box("IW_Bldg_SteelDark", x0 - 0.3, x1 + 0.3, y0 - 0.4, y0 - 0.33, h - 0.22, h - 0.04)
        for x in (x0, x1):
            s = 1 if x == x1 else -1
            p = [(x, y0, h), (x, y1, h), (x, c, h + rise), (x, c, h + rise)]
            self.quad(wall, p if s > 0 else [p[1], p[0], p[3], p[2]])
        rng = random.Random(seed); n = max(2, int((x1 - x0) / 4.5)); step = (x1 - x0) / n
        on = set(rng.sample(range(n), min(n, lit)))
        door = set(rng.sample(range(n), doors))
        for i in range(n):
            a = x0 + (i + 0.5) * step
            m = glow_material("Q5_tube", (0.80, 0.93, 0.88), 0.55 if not self.night else 0.42) if i in on else "IW_Bldg_CivicGlass"
            self.box("IW_Steel_Galv", a - 1.16, a + 1.16, y0 - 0.05, y0, h - 1.62, h - 0.68)
            for k in range(4):
                self.box(m, a - 1.1 + k * 0.56, a - 0.58 + k * 0.56, y0 - 0.07, y0 - 0.02, h - 1.55, h - 0.75)
            if i in door:
                self.box("IW_Bldg_ShutterPaint", a - 1.5, a + 1.5, y0 - 0.06, y0, 0.05, min(3.0, h - 1.8))
        self.rod("IW_Bldg_PipeGrey", (x0 + 0.15, y0 - 0.08, 0), (x0 + 0.15, y0 - 0.08, h), 0.05)
        a = x0 + (sorted(door)[0] + 0.5) * step
        self.box(glow_material("Q5_lamp", (0.80, 0.92, 1.0), 6.0), a + 1.7, a + 1.95, y0 - 0.35, y0 - 0.1, min(3.2, h - 1.7), min(3.3, h - 1.6))
        self.light(a + 1.8, y0 - 0.4, min(3.1, h - 1.75), 10.0, (0.80, 0.92, 1.0), spot=160, tilt=(0, -0.3, -1))

    def fence(self, x0, x1, y, kind):
        """Railway boundary: chain-link on posts, old sleepers with wire, or sheet metal."""
        if kind == "link":
            x = x0
            while x <= x1 + 0.01:
                self.rod("IW_Steel_Galv", (x, y, 0), (x, y, 1.55), 0.03, 6); x += 2.0
            self.rod("IW_Steel_Galv", (x0, y, 1.5), (x1, y, 1.5), 0.02, 6)
            self.quad("IW_Fence_ChainLink", [(x0, y, 0.05), (x1, y, 0.05), (x1, y, 1.5), (x0, y, 1.5)])
        elif kind == "sleepers":
            rng = random.Random(int(x0)); x = x0; last = None
            while x <= x1:
                t = rng.uniform(-0.05, 0.05); h = rng.uniform(1.25, 1.45)
                self.rod("IW_Bldg_TimberDark", (x, y, 0), (x + t, y, h), 0.08, 4)
                if last:
                    for z in (0.45, 0.8, 1.15): self.hang("IW_Rail_Wire", (last, y - 0.08, z), (x, y - 0.08, z), 0.03, 0.012)
                last = x; x += rng.uniform(1.7, 2.1)
        else:
            self.quad("IW_Bldg_Galvalume", [(x0, y, 0.0), (x1, y, 0.0), (x1, y, 1.9), (x0, y, 1.9)])
            self.rod("IW_Steel_Galv", (x0, y, 1.9), (x1, y, 1.9), 0.03, 6)


# ---------------------------------------------------------------------------------------------------- rendering

def set_world(tod, look):
    """The painted sky of the town as the light; look = scene bearing of the picture's depth (0 = +z of the car)."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment"); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
    img = bpy.data.images.load(os.path.join(wlib.REPO, "Assets/Iwatsuki/Art/Skies", SKY[tod]), check_existing=True)
    img.colorspace_settings.name = "Non-Color"      # linear values are stored in it (make_skies.write_exr)
    env.image = img
    # the picture: north in the middle, bearings grow to the right. Blender puts +x in the middle and +y a quarter to the left.
    world_bearing = look + LINE_BEARING - 90.0       # compass bearing of +y here
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(-world_bearing - 90.0))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs["Vector"])
    nt.links.new(env.outputs[0], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs["Surface"])


def set_camera(spec, tile, extra=0.0, n=1):
    """The slit in front of n tiles from `tile` on; extra = metres of strip drawn beyond both ends."""
    import cycles.osl as cosl
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("slit"); o = bpy.data.objects.new("slit", cam); sc.collection.objects.link(o); sc.camera = o
    o.rotation_euler = (math.pi / 2, 0, 0)
    cam.clip_start, cam.clip_end = 0.1, 5000.0
    t = bpy.data.texts.new("slit.osl")
    t.write(SLIT % dict(x0=tile * spec["tile"] - extra, w=n * spec["tile"] + 2 * extra, sx=spec.get("sx", 1.0), eye=EYE, top=spec["y0"] + spec["height"], h=spec["height"], dist=spec["dist"]))
    cam.type = "CUSTOM"; cam.custom_mode = "INTERNAL"; cam.custom_shader = t
    ok, _, code, digest = cosl.update_internal_script(lambda a, b: print("OSL", a, b), t)
    assert ok, "slit camera does not compile"
    cam.custom_bytecode, cam.custom_bytecode_hash = code, digest


def setup(samples, w, h):
    sys.modules.setdefault("oslquery", type(sys)("oslquery")); sys.modules["oslquery"].OSLQuery = lambda p: None     # the wheel lacks it; the slit has no parameters
    preview.setup_render(samples, (w, h))
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.sample_clamp_indirect = 4.0
    sc.cycles.seed = 1
    sc.render.use_persistent_data = False
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "16"


def shoot(path):
    """Renders the scene; returns linear RGBA (premultiplied), top row first."""
    sc = bpy.context.scene
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy(); bpy.data.images.remove(im)
    print("  rendered in %.0f s" % (time.time() - t), flush=True)
    return a


# ---------------------------------------------------------------------------------------------------- the three lines

# houses of the town without a shop sign, by what they show: tiled or slated family houses, plain modern boxes, small stores and garages
FAMILY = ("b_lal_00", "b_u2_a_005", "b_lar_03", "b_eastr_00", "b_p6l_04", "b_u2_a_002", "b_mlse_01", "b_u2_a_009", "b_lbl_00", "b_p1sr_00", "b_u2_a_016", "b_rrd_03", "b_southl_03", "b_lar_07",
          "b_u2_a_015", "b_mlse_08", "b_p6l_02", "b_u2_a_013", "b_southr_00", "b_u2_a_026", "b_lbr_01", "b_u2_a_003", "b_p6r_02", "b_r122n_13", "b_u2_a_012", "b_mlse_05", "b_lar_06", "b_r122s_06",
          "b_u2_a_006", "b_southl_02", "b_lal_01", "b_p2se_10", "b_u2_a_011", "b_p6l_05", "b_u2_a_022", "b_mlnw_01", "b_r122n_16", "b_u2_a_017")
BOXES = ("b_rrd_01", "b_u2_b_024", "b_p6l_03", "b_mlnw_00", "b_u2_b_020", "b_rrd_04", "b_mlnw_03", "b_p6l_06", "b_u2_b_018", "b_rrd_02", "b_lbl_01", "b_mlse_00", "b_southl_00")
SMALL = ("b_u2_j_030", "b_u2_j_028", "b_u2_j_023", "b_u2_j_031", "b_u2_j_025", "b_u2_j_032", "b_u2_j_035", "b_u2_j_033")
FLATS = ("b_mlse_03", "b_mlse_07", "b_lbr_00", "b_r122wl_01")          # rented flats, three floors
PAINT = ("White", "Silver", "DarkBlue", "Grey", "Black", "PaleBlue", "Cream", "Red")
CARS = ("Prop_KeiCar", "Prop_Minivan", "Prop_Car_Hatch", "Prop_KeiCar_B", "Prop_KeiCar_Van", "Prop_Car_Hatch2")


class Deck:
    """Draws from a list without the same one again until all are used."""

    def __init__(self, items, rng):
        self.items, self.rng, self.left = list(items), rng, []

    def __call__(self):
        if not self.left:
            self.left = self.items[:]; self.rng.shuffle(self.left)
        return self.left.pop()


def pole_line(s, rng, y, xs, h, lamps=(), skip=()):
    """Poles with four wires and a thick telephone cable; lamps = indices with a lit street lamp; skip = spans without wires."""
    n = len(xs)
    for i, x in enumerate(xs):
        s.pole(x, y, h, lamp=(1 if rng.random() < 0.5 else -1) if i in lamps else None, can=rng.random() < 0.3)
    for i in range(n):
        a, b = xs[i], xs[(i + 1) % n] + (s.loop if i == n - 1 else 0)
        if i in skip:
            continue
        for z, w in ((h - 0.2, 0.0), (h - 0.98, 0.0), (h - 3.3, 0.3), (h - 3.75, 0.5)):
            s.hang("IW_Wire" if z > h - 2 else "IW_Wire_Telecom", (a, y, z), (b, y, z), 0.35 + w, 0.018 if z > h - 2 else 0.035)


def row_of_houses(s, rng, fam, box, small, x0, x1, y, second=None, gap=(0.6, 4.0)):
    """A row with its nearest parts about y away; second = a row behind it, seen through the gaps and over the roofs."""
    x = x0
    while x + 8 < x1:
        r = rng.random(); hid = fam() if r < 0.66 else box() if r < 0.88 else small()
        x += s.plot(hid, x, y + rng.uniform(-0.6, 2.4), rng.choice((180, 180, 0, 0, 90, 270))) + rng.uniform(*gap)
        if second and rng.random() < 0.7:
            s.plot(fam(), x - rng.uniform(4, 12), second + rng.uniform(0, 5), rng.choice((0, 180, 90)))


def line_near(s, side, phase):
    """The back yards beside the fence. side r: 6.5 m from the car's middle, the last sun of the west on the walls. side l: beyond the other track, against the sky."""
    rng = random.Random({"r": 71, "l": 72}[side]); fam, box, small = Deck(FAMILY, rng), Deck(BOXES, rng), Deck(SMALL, rng); paint = Deck(PAINT, rng); cars = Deck(CARS, rng)
    y = {"r": 6.6, "l": 9.1}[side]                              # the fence
    wall = y + 0.7; back = y + 1.7                             # block walls; the back walls of the houses

    def yards(x0, x1, seed):
        """Houses with their backs to the line: wall or sheet metal, laundry, a shed, weeds."""
        r = random.Random(seed); x = x0
        while x + 7 < x1:
            k = r.random(); hid = fam() if k < 0.62 else box() if k < 0.86 else small()
            deep = r.uniform(0.2, 2.6)
            t = r.choice((180, 180, 180, 90, 270)) if side == "r" else r.choice((0, 0, 0, 0, 90, 180))      # houses turn their balconies to the south: we see backs on the right, fronts on the left
            w = s.plot(hid, x, back + deep, t)
            if side == "r":
                e = r.random()
                if e < 0.40: s.box("IW_Wall_Block", x - 0.6, x + w + 0.6, wall, wall + 0.12, 0, r.choice((1.2, 1.6)))
                elif e < 0.58: s.quad("IW_Bldg_Galvalume", [(x - 0.5, wall, 0), (x + w + 0.3, wall, 0), (x + w + 0.3, wall, 1.9), (x - 0.5, wall, 1.9)])
                elif e < 0.80: [s.prop(h, x + 1.2 + 1.7 * i, wall + 0.3, 180 * (i % 2), 1.15) for i, h in enumerate(("Tree_Hedge", "Tree_Hedge_B", "Tree_Hedge_C", "Tree_Hedge", "Tree_Hedge_B")) if 1.2 + 1.7 * i < w]
                elif deep > 1.0: s.prop(r.choice(("Prop_LaundryPole", "Prop_LaundryPole_B")), x + r.uniform(2, max(2.1, w - 2)), back + deep - 0.6, 0, 1.15)
            elif r.random() < 0.5: s.prop(r.choice(("Prop_LaundryPole", "Prop_LaundryPole_B")), x + r.uniform(2, max(2.1, w - 2)), y + 1.0, 0, 1.15)
            x += w; g = r.uniform(0.6, 4.6)
            if g > 3.2:
                if r.random() < 0.45: s.prop("Prop_Shed_B", x + g / 2, back + 1.0, 180)
                else: s.car(cars(), x + g / 2, back + 3.0, r.choice((0, 180)), paint())
            x += g

    def car_park(x0, x1, lamp_at):
        """Rented parking: gravel, stop blocks, cars with their backs to the line, one lamp."""
        s.ground("IW_Lot_Dirt", x0, x1, y + 0.3, y + 13, 0.01)
        x = x0 + 1.6
        while x < x1 - 1.4:
            if rng.random() < 0.7: s.car(cars(), x, y + 4.0, rng.choice((0, 0, 180)), paint())
            s.prop("Prop_WheelStop", x, y + 1.3, 0)
            x += 2.6
        s.rod("IW_Pole_Steel", (lamp_at, y + 7.0, 0), (lamp_at, y + 7.0, 5.0), 0.06); s.street_lamp(lamp_at, y + 7.0, 4.9, 0, 1.6)
        s.box("IW_Fill_BoardWhite", x1 - 2.6, x1 - 1.2, y + 0.5, y + 0.55, 1.2, 2.1); s.rod("IW_Pole_Steel", (x1 - 1.9, y + 0.6, 0), (x1 - 1.9, y + 0.6, 1.2), 0.04)

    def garden(x0, x1):
        """Plots with beans on sticks, taro, sunflowers, a barrel, a small shed."""
        x = x0
        while x < x1:
            s.prop(rng.choice(("Tree_CropRow", "Tree_CropRow_B", "Tree_CropRow_C", "Tree_CropRow_Taro")), x, y + rng.uniform(1.5, 5), rng.choice((0, 90)), 1.0)
            if rng.random() < 0.18: s.prop("Tree_Sunflower", x + 1.5, y + 1.8, rng.uniform(0, 360))
            x += rng.uniform(2.2, 4.5)
        s.prop("Prop_Shed", x0 + (x1 - x0) * 0.62, y + 4.0, 180); s.prop("Prop_WaterBarrel", x0 + (x1 - x0) * 0.62 + 1.8, y + 3.8, 0)

    s.ground("IW_Nature_DirtGrass", 0, s.loop, y - 0.4, y + 4.2, 0.005)
    if side == "r":
        s.fence(0, 62, y, "link"); yards(1, 61, 3)
        s.fence(64, 100, y, "link"); car_park(64, 98, 84)
        s.fence(102, 228, y, "sleepers"); s.rice(104, 150, y + 3.5, y + 16); s.rice(152, 226, y + 3.5, y + 16, 1)
        s.prop("Tree_Broadleaf_1", 176, y + 9, 40, 0.62, half=6); s.prop("Prop_Shed_B", 181.5, y + 5.0, 170)
        s.fence(230, 329, y, "link"); yards(231, 326, 8)
        crossing(s, 336.0, y, phase, rng)
        s.fence(343, 418, y, "link"); yards(352, 416, 15)
        s.prop("Prop_VendingMachine", 346.0, y + 2.6, 20); s.light(346.0, y + 1.6, 1.3, 5.0, (0.86, 0.93, 1.0), 0.3)
        s.fence(420, 520, y, "sheet"); s.shed_hall(428, 470, y + 3.0, y + 16, 5.6, seed=5, lit=4); s.shed_hall(476, 500, y + 4.5, y + 15, 4.4, 1.0, "IW_Bldg_Galvalume", "IW_Roof_MetalDark", seed=6, lit=1)
        s.prop("Prop_Pallets", 473, y + 3.0, 10); s.prop("Prop_KeiCar_Truck", 507, y + 4, 80); s.prop("Prop_BlueSheet", 513, y + 2.2, 20)
        s.fence(522, 640, y, "sleepers"); garden(524, 562); s.greenhouse(566, 604, y + 3.2, y + 8.4); s.rice(608, 638, y + 3.5, y + 16)
        s.fence(642, 768, y, "link"); yards(644, 700, 21); car_park(702, 728, 716); yards(730, 764, 25)
        poles = [14, 47, 81, 113, 146, 178, 209, 241, 274, 305, 328, 344, 377, 409, 441, 474, 506, 538, 571, 603, 634, 667, 699, 732]
        pole_line(s, rng, y + 0.9, [p + rng.uniform(-1.5, 1.5) if p not in (328, 344) else p for p in poles], 8.6, lamps=(1, 7, 11, 17, 21))
        weeds = ((0, 330), (342, 768))
    else:
        s.fence(0, 118, y, "sleepers"); s.rice(2, 58, y + 3, y + 16, 1); s.rice(60, 116, y + 3, y + 16)
        s.fence(120, 262, y, "link"); yards(121, 196, 31); s.prop("Tree_GardenTree_B", 199, y + 2.5, 0, 1.1); yards(203, 260, 36)
        s.fence(264, 300, y, "link"); car_park(264, 298, 279)
        s.fence(302, 420, y, "sleepers"); garden(304, 338); s.greenhouse(342, 372, y + 3.2, y + 8.4)
        for k, (x, d) in enumerate(((388, 4.0), (391, 5.5), (394, 3.6), (397.5, 5.0), (400, 4.2))): s.prop("Tree_Bamboo", x, y + d, 70 * k, 1.1)
        s.fence(422, 545, y, "link"); yards(423, 543, 44)
        s.fence(547, 660, y, "sheet"); s.shed_hall(596, 640, y + 3.5, y + 17, 6.0, seed=9, lit=3, wall="IW_Bldg_Galvalume"); s.prop("Prop_TireStack", 590, y + 2.4, 0); s.prop("Prop_Pallets", 586, y + 2.8, 30)
        s.prop("Prop_KeiCar_Truck", 648, y + 4, 95); s.prop("Prop_BlueSheet", 654, y + 2.4, 0)
        signal(s, 576.0, y - 0.1)
        s.fence(662, 768, y, "sleepers"); s.rice(664, 764, y + 3, y + 16); s.prop("Tree_Cherry", 712, y + 8, 0, 0.8, half=6)
        poles = [8, 41, 75, 107, 140, 173, 205, 238, 271, 303, 336, 368, 401, 434, 466, 499, 531, 562, 596, 628, 661, 693, 726]
        pole_line(s, rng, y + 0.9, [p + rng.uniform(-1.5, 1.5) for p in poles], 8.6, lamps=(4, 8, 14, 20))
        weeds = ((0, 768),)
    for a, b in weeds: s.grass(a, b, y - 0.3, y + 0.5, rng, 0.42)


def crossing(s, x, y, phase, rng):
    """The closed level crossing: a lane that runs away from the line, flashing lamps, arms, a car that waits, a lamp over it. phase = the lamp that is lit."""
    s.ground("IW_Road_AsphaltLane", x - 3.2, x + 3.2, y - 1.0, y + 26, 0.02)
    s.ground("IW_Mark_White", x + 0.1, x + 2.9, y + 1.9, y + 2.3, 0.03)
    on = {"IW_Crossing_LampL_Off": "IW_Crossing_LampL_On"} if phase == 0 else {"IW_Crossing_LampR_Off": "IW_Crossing_LampR_On"}
    for px, turn in ((x - 4.1, 0), (x + 4.1, 0)):
        s.prop("Prop_CrossingLights", px, y + 0.7, turn, swap=on)
        lx = px + (-0.32 if phase == 0 else 0.32)
        s.rod(glow_material("Q5_red", (1.0, 0.10, 0.05), 5.0), (lx, y + 0.44, 2.75), (lx, y + 0.47, 2.75), 0.12, 12)
        s.light(lx, y + 0.1, 2.5, 5.0, (1.0, 0.12, 0.06), 0.1, reach=20)
    s.prop("Prop_CrossingBarrier", x - 3.3, y + 1.3, 0); s.prop("Prop_CrossingBarrier_M", x + 3.3, y + 1.3, 0)
    s.car("Prop_KeiCar_B", x + 1.5, y + 5.2, 0, "PaleBlue")
    for h in (-0.55, 0.55):                                      # its head lamps: small, warm, light on the lane
        s.box(glow_material("Q5_head", (1.0, 0.93, 0.80), 7.0), x + 1.5 + h - 0.09, x + 1.5 + h + 0.09, y + 3.38, y + 3.42, 0.66, 0.78)
        s.light(x + 1.5 + h, y + 3.2, 0.72, 16.0, (1.0, 0.93, 0.80), 0.05, spot=80, tilt=(0, -1, -0.16), reach=20)
    s.rod("IW_Pole_Concrete", (x - 4.4, y + 9.0, 0), (x - 4.4, y + 9.0, 8.4), (0.16, 0.11), 10); s.street_lamp(x - 4.4, y + 9.0, 5.2, 1, 1.4)
    s.house("b_u2_a_005", x - 10.0, y + 8.5, 90); s.house("b_rrd_01", x + 10.5, y + 14.0, 270)
    s.prop("Prop_CurveMirror", x + 3.7, y + 8.5, 0)


def signal(s, x, y):
    """Block signal with its box; green."""
    s.rod("IW_Steel_Galv", (x, y, 0), (x, y, 4.6), 0.07, 8); s.box("IW_Prop_PlasticBlack", x - 0.28, x + 0.28, y - 0.10, y + 0.10, 3.2, 4.8)
    for z, c, k in ((4.5, (0.16, 0.95, 0.62), 5.0), (4.0, (0.24, 0.12, 0.02), 0.05), (3.5, (0.20, 0.02, 0.02), 0.05)):
        s.rod(glow_material("Q5_sig%d" % int(z * 10), c, k), (x, y - 0.13, z), (x, y - 0.10, z), 0.10, 12)
        s.rod("IW_Prop_PlasticBlack", (x - 0.13, y - 0.22, z + 0.13), (x + 0.13, y - 0.22, z + 0.13), 0.02)
    s.light(x, y - 0.4, 4.5, 2.0, (0.16, 0.95, 0.62), 0.1, reach=8)
    s.box("IW_Prop_Beige", x + 0.8, x + 1.6, y + 0.2, y + 0.7, 0.15, 1.35)


def line_mid(s):
    """What stands behind the first yards, 27 to 80 m away: rows of houses, rented flats, a works, rice; street lamps and lit windows."""
    rng = random.Random(73); fam, box, small = Deck(FAMILY, rng), Deck(BOXES, rng), Deck(SMALL, rng); paint = Deck(PAINT, rng); cars = Deck(CARS, rng)
    y = 27.2
    s.ground("IW_Lot_Dirt", 0, s.loop, y - 1, 90, 0.0)
    s.ground("IW_Nature_DirtGrass", 150, 268, y - 1, 90, 0.01); s.ground("IW_Nature_DirtGrass", 440, 520, y - 1, 90, 0.01)
    row_of_houses(s, rng, fam, box, small, 2, 108, y + 2.6, second=y + 21)
    s.house(FLATS[0], 122, y + 9, 0); s.house(FLATS[1], 141, y + 14, 180)
    s.ground("IW_Road_AsphaltLane", 110, 152, y + 0.2, y + 4, 0.02); s.car(cars(), 118, y + 2.4, 90, paint()); s.car(cars(), 131, y + 2.4, 270, paint())
    for a, b, t in ((152, 178, 0), (180, 206, 1), (208, 238, 0), (240, 264, 1)): s.rice(a, b, y + 2, y + 26, t)
    s.ground("IW_Road_AsphaltLane", 150, 268, y + 27, y + 30, 0.02)
    s.house("b_mound_blueroof", 199, y + 38, 180); s.house("b_u2_j_030", 209, y + 36, 180); s.prop("Tree_Broadleaf_0", 189, y + 41, 0, 0.8, half=8); s.prop("Tree_Broadleaf_1", 214, y + 45, 90, 0.7, half=8)
    s.shed_hall(272, 318, y + 4, y + 22, 7.0, 1.6, seed=3, lit=6, doors=2); s.shed_hall(322, 340, y + 9, y + 22, 5.0, 1.0, "IW_Bldg_Galvalume", "IW_Roof_MetalDark", seed=4, lit=0)
    s.prop("Prop_KeiCar_Truck", 327, y + 4, 100); s.prop("Prop_Pallets", 320, y + 3.4, 20); s.prop("Prop_BlueSheet", 333, y + 3.6, 0)
    s.rod("IW_Steel_Galv", (346, y + 9, 0), (346, y + 9, 9.0), 0.16, 10); s.rod("IW_Bldg_WhitePanel", (346, y + 9, 9.0), (346, y + 9, 11.2), 1.3, 16)      # the water tank of the works on its mast
    row_of_houses(s, rng, fam, box, small, 352, 438, y + 2.6, second=y + 22)
    s.greenhouse(444, 476, y + 2.5, y + 8.0); s.greenhouse(444, 476, y + 9.5, y + 15); s.rice(480, 518, y + 2, y + 24, 1)
    s.prop("Prop_Shed_B", 479, y + 5, 180); s.prop("Tree_Cherry", 500, y + 29, 0, 1.0, half=6)
    row_of_houses(s, rng, fam, box, small, 522, 602, y + 2.6, second=y + 20)
    s.prop("Tree_Broadleaf_0", 607, y + 14, 200, 0.75, half=8)
    pole_line(s, rng, y + 1.6, [12 + rng.uniform(-2, 2) + k * s.loop / 18 for k in range(18)], 9.6, lamps=(1, 3, 5, 7, 11, 13, 16))
    for x, yy in ((56, y + 19), (164, y + 28.5), (250, y + 28.5), (398, y + 20), (570, y + 18)):     # lamps in the lanes behind: a pool on the ground, light on the walls
        s.rod("IW_Pole_Concrete", (x, yy, 0), (x, yy, 8.5), (0.16, 0.11), 8); s.street_lamp(x, yy, 5.2, rng.choice((-1, 1)), 1.8)


def line_far(s):
    """The plain, 90 to 700 m away: rice to the horizon, hamlets with trees, blocks of flats, a pylon line, single lights."""
    rng = random.Random(74); fam, box = Deck(FAMILY, rng), Deck(BOXES, rng); L = s.loop
    green = plain("Q5_plain", (0.22, 0.27, 0.15), 0.95); wood = plain("Q5_wood", (0.10, 0.13, 0.08), 0.95)
    s.ground(green, 0, L, 60, 2500, 0.0)
    for k in range(26):                                             # farm tracks and field borders
        yy = 95 + 14 * k ** 1.35; s.ground("IW_Lot_Dirt" if k % 3 else "IW_Road_AsphaltLane", 0, L, yy, yy + 2.2 + yy * 0.004, 0.05)
    x = 0.0                                                         # tree lines at the horizon: lumpy, with gaps
    while x < L:
        w = rng.uniform(25, 90); yy = rng.uniform(520, 760)
        for _ in range(int(w / 7)):
            s.rod(wood, (x + rng.uniform(0, w), yy, 0), (x + rng.uniform(0, w), yy + 0.1, rng.uniform(7, 15)), (rng.uniform(5, 9), rng.uniform(1.5, 4)), 7)
        x += w + rng.uniform(10, 70)
    for x0, x1, yy, n in ((20, 170, 150, 2), (260, 330, 210, 2), (420, 640, 135, 3), (760, 850, 190, 2), (930, 1120, 160, 3)):       # hamlets and edges of the towns
        for r in range(n):
            x = x0
            while x < x1:
                s.house(fam() if rng.random() < 0.8 else box(), x, yy + r * 22 + rng.uniform(-4, 6), rng.choice((0, 180, 90, 270))); x += rng.uniform(10, 19)
        for _ in range(int((x1 - x0) / 16)):
            s.prop(rng.choice(("Tree_Broadleaf_0", "Tree_Broadleaf_1", "Tree_Ginkgo")), rng.uniform(x0, x1), yy + rng.uniform(-14, 40), rng.uniform(0, 360), rng.uniform(0.45, 0.95), half=8)
    for k, (x, yy, w, floors) in enumerate(((210, 330, 46, 11), (505, 300, 34, 8), (560, 420, 60, 14), (700, 380, 30, 7), (1010, 340, 52, 10), (1165, 450, 40, 12))):      # blocks of flats: a window of light here and there, the lit stairs
        h = floors * 2.95 + 1
        s.box(plain("Q5_flat%d" % (k % 3), ((0.62, 0.60, 0.57), (0.52, 0.50, 0.49), (0.66, 0.62, 0.55))[k % 3]), x, x + w, yy, yy + 13, 0, h); s.box("IW_Bldg_Concrete", x + w * 0.3, x + w * 0.45, yy + 2, yy + 9, h, h + 3.4)
        for f in range(floors):
            z = 1.2 + f * 2.95; s.box("IW_Bldg_SteelDark", x + 0.5, x + w - 0.5, yy - 0.06, yy, z + 1.05, z + 2.35)
            u = x + 1.0
            while u < x + w - 5:
                if rng.random() < (0.10 if not s.night else 0.17):
                    c = rng.choice(((1.0, 0.76, 0.46), (1.0, 0.82, 0.56), (0.86, 0.94, 1.0))); s.box(glow_material("Q5_win%d" % int(c[2] * 100), c, 0.22 if not s.night else 0.17), u, u + 2.6, yy - 0.14, yy - 0.08, z + 0.95, z + 2.3)
                u += 4.6
            s.box(glow_material("Q5_stairs", (0.90, 0.96, 1.0), 0.22 if not s.night else 0.14), x + w - 2.4, x + w - 0.9, yy - 0.12, yy - 0.06, z + 1.75, z + 2.0)
    s.rod("IW_Bldg_WhitePanel", (390, 260, 0), (390, 260, 24), 2.2, 14); s.rod("IW_Bldg_WhitePanel", (390, 260, 24), (390, 260, 32), (2.2, 7.0), 18); s.rod("IW_Bldg_WhitePanel", (390, 260, 32), (390, 260, 36), 7.0, 18)      # water tower
    pts = [(L / 4 * k + d, 290 + e) for k, (d, e) in enumerate(((60, 0), (30, 25), (75, 5), (40, 20)))]
    tops = []
    for x, yy in pts:                                             # the pylon line: thin steel against the sky
        h, b = 46.0, 3.6; m = "IW_Bldg_SteelDark"; r = 0.20
        lv = [0, 9, 17, 24, 30, 35, 40, h]; wd = [b * (1 - 0.80 * (z / 35)) if z < 35 else b * 0.2 for z in lv]
        for (z0, w0), (z1, w1) in zip(zip(lv, wd), zip(lv[1:], wd[1:])):
            for q in (-1, 1):
                s.rod(m, (x + q * w0, yy, z0), (x + q * w1, yy, z1), r, 4); s.rod(m, (x + q * w0, yy, z0), (x - q * w1, yy, z1), r * 0.55, 4)
        for z, a in ((31, 6.6), (36.5, 5.6), (42, 4.6)): s.rod(m, (x - a, yy, z), (x + a, yy, z + 0.4), r, 4)
        tops.append((x, yy))
    for (x, yy), (x2, y2) in zip(tops, tops[1:] + [(tops[0][0] + L, tops[0][1])]):
        for z in (31, 36.5, 42):
            s.hang("IW_Wire", (x, yy, z), (x2, y2, z), 9.0, 0.09)
    for k in range(34):                                             # single lamps along the roads
        x, yy = rng.uniform(0, L), rng.choice((128, 142, 168, 205, 246, 300, 380)); s.rod("IW_Pole_Steel", (x, yy, 0), (x, yy, 5.4), 0.10, 4)
        c = (0.82, 0.93, 1.0) if rng.random() < 0.7 else (1.0, 0.74, 0.42)
        s.box(glow_material("Q5_lamp" if c[2] > 0.9 else "Q5_lamp_warm", c, 6.0), x - 0.45, x + 0.45, yy - 0.3, yy + 0.3, 5.3, 5.55); s.light(x, yy, 5.2, 300.0, c, 0.2, reach=30)
