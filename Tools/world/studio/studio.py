#!/usr/bin/env python3
"""studio.py - pictures of single assets with the materials and the light of the game, without Unity. How to use it, what it can and cannot: README.md.

    /home/user/bpyvenv/bin/python Tools/world/studio/studio.py --shots Tools/world/studio/shots/<id>.json --out <folder> --tag new
    ... --shots Prop_Bench,Prop_KeiCar --lights day --cams near,threeq --out <folder>        (no file: names of models)"""
import argparse
import fnmatch
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy                                                              # noqa: E402
import numpy as np                                                      # noqa: E402
from mathutils import Matrix, Vector                                    # noqa: E402

import gamelight as L                                                   # noqa: E402
import gamemat                                                          # noqa: E402
import rigs                                                             # noqa: E402
import scene as S                                                       # noqa: E402

FLOORS = {"asphalt": "IW_Road_Asphalt", "lane": "IW_Road_AsphaltLane", "pavement": "IW_Pave_Concrete", "redpave": "IW_Pave_RedBrown", "plaza": "IW_Pave_PlazaStone", "concrete": "IW_Lot_Concrete", "gravel": "IW_Ground_Base",
          "cafe": "IW_Cafe_TileGrey", "wood": "IW_Cafe_PlankDark", "none": None}
WALLS = {"mortar": "IW_Bldg_Mortar", "concrete": "IW_Bldg_Concrete", "block": "IW_Wall_Block", "siding": "IW_Bldg_Siding", "cafe": "IW_Cafe_PlasterCream"}
CAMS = ("near", "close", "mid", "far", "threeq", "threeq_back")
PLACE_CAMS = {"train": ("near", "close", "threeq", "aisle"), "hand": ("held", "held_near", "held_turn", "held_back")}      # what a shot shows when it names no cameras
TRAIN = {"AQ_Train_Floor": dict(color=[0.50, 0.49, 0.475], smoothness=0.60, metallic=0.0), "AQ_Train_Wall": dict(color=[0.86, 0.855, 0.83], smoothness=0.50, metallic=0.0),      # mean colours of CarArt.png
         "AQ_Train_Ceiling": dict(color=[0.93, 0.95, 0.93], smoothness=0.30, metallic=0.0), "AQ_Train_Led": dict(color=[1.0, 1.0, 1.0], smoothness=0.5, metallic=0.0, emission=[0.80, 0.84, 0.82])}
CAR_W, CAR_H, HELD_R = 2.60, 2.30, 0.09                                 # carriage: RailLayout.cs, CarriageBuilder.Cruise.cs; radius of an inspected thing: InspectView.cs
WEAR_AT = (322.0, 0.0, -33.0)                                           # the place of the town whose wear the stage floor shows


# ================================================================================================ shot file
def read_shots(arg, root):
    if arg.endswith(".json") and os.path.exists(arg):
        d = json.load(open(arg, encoding="utf-8"))
        d = d if isinstance(d, dict) else {"shots": d}
    else:
        d = {"shots": arg.split(",")}
    base = d.get("defaults", {})
    out = []
    for s in d["shots"]:
        s = {"name": s, "assets": [s]} if isinstance(s, str) else dict(s)
        s = {**base, **s}
        if "assets" not in s:
            s["assets"] = [s.get("fbx") or s.get("prop") and {"prop": s["prop"]} or s["name"]]
        s["assets"] = [dict(fbx=a) if isinstance(a, str) else dict(a) for a in s["assets"]]
        s.setdefault("name", os.path.basename(s["assets"][0].get("fbx") or s["assets"][0].get("prop")).replace(".fbx", ""))
        out.append(s)
    return out


class Variants:
    """Prop_Instances.json: what a prop id of the town looks like (model and material swaps)."""

    def __init__(self, root):
        f = os.path.join(root, "Assets/Iwatsuki/Art/Kit/Prop_Instances.json")
        d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        self.d = d.get("instances", d)

    def apply(self, a):
        v = self.d.get(a["prop"]) if isinstance(self.d, dict) else next((q for q in self.d if q.get("id") == a["prop"]), None)
        if v is None:
            raise KeyError("prop '%s' is not in Prop_Instances.json" % a["prop"])
        a.setdefault("fbx", v.get("fbx") or v.get("model"))
        a["swap"] = {**(v.get("materials") or v.get("swap") or {}), **a.get("swap", {})}


def pick(parts, a):
    """The meshes of an asset that show: LOD of the shot (0), then hide, then show."""
    lod = a.get("lod", 0)
    out = []
    lods = {p.lod for p in parts if p.lod is not None}
    lod = min(lods, key=lambda q: abs(q - lod)) if lods else None
    for p in parts:
        on = p.lod is None or p.lod == lod
        if "_COL" in p.name.upper().split(".")[0][-5:] or p.name.lower().startswith("ucx_"):
            on = False
        if any(fnmatch.fnmatch(p.name, h) for h in a.get("hide", [])):
            on = False
        if any(fnmatch.fnmatch(p.name, h) for h in a.get("show", [])):
            on = True
        if on:
            out.append(p)
    return out


def matrix_of(a):
    return S.placed(a.get("pos", (0, 0, 0)), a.get("facing", 180.0), a.get("pitch", 0.0), a.get("roll", 0.0), a.get("scale", 1.0))


def body_of(parts, m, facing, collider=None):
    """Box that a thing fills, turned with it: its collider (centre, size in Unity axes) or its bounds."""
    q0, q1 = S.bounds(parts)
    mid = m @ ((Vector(q0) + Vector(q1)) / 2)
    c, h = mid, (q1 - q0) / 2
    if collider:
        x, y, z = collider["center"]
        c, h = m @ Vector((x, z, y)), np.array(collider["size"])[[0, 2, 1]] / 2
    k = m.to_scale()
    return L.Body((c.x, c.z, c.y), (h[0] * k.x, h[2] * k.z, h[1] * k.y), facing, (mid.x, mid.z, mid.y))


def frame_box(shot, libs):
    """Bounding box (Unity axes) that the standard cameras are made from: the asset as it is in the checkout of the tool, so old and new get the same cameras."""
    if "size" in shot:
        w, h, d = shot["size"]
        return np.array([-w / 2, 0, -d / 2]), np.array([w / 2, h, d / 2])
    lo, hi = [], []
    for a in shot["assets"]:
        if a.get("frame", True) is False:
            continue
        for lib in libs:
            try:
                parts = pick(lib.load(a["fbx"]), a)
            except FileNotFoundError:
                continue
            q0, q1 = S.bounds(parts, matrix_of(a))
            lo.append(q0[[0, 2, 1]])
            hi.append(q1[[0, 2, 1]])
            break
    if not lo:
        raise FileNotFoundError("shot '%s': none of its models exists" % shot["name"])
    return np.min(lo, 0), np.max(hi, 0)


def held(name, c):
    """Inspect view: the thing 40 cm before the eye (22 cm: as near as the player gets it), turned with the mouse. The camera goes round it, which is the same but for the light."""
    d, az, el = {"held": (0.40, 0, 0), "held_near": (0.22, 0, 0), "held_turn": (0.36, 48, 22), "held_back": (0.40, 180, 0), "held_flat": (0.34, 12, -64)}[name]
    a, e = math.radians(az), math.radians(el)
    return dict(name=name, pos=(c + d * np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)])).tolist(), target=c.tolist(), fov=60)


def seats(lib, name):
    """{seat: (eye in vehicle space, yaw)} of a vehicle, from the JSON that its generator writes beside the FBX."""
    path = lib.path(name)
    if path is None:
        return {}
    folder, base = os.path.split(path)
    d, own = None, path[:-4] + ".json"
    for f in [own] if os.path.exists(own) else sorted(os.path.join(folder, q) for q in os.listdir(folder) if q.endswith(".json")):
        try:
            q = json.load(open(f, encoding="utf-8"))
        except ValueError:
            continue
        if f == own or isinstance(q, dict) and os.path.basename(str(q.get("fbx", ""))) == base:
            d = q
            break
    if d is None:
        return {}
    out = {"saddle": (d["eye"], 0.0)} if "eye" in d else {}
    s = (d.get("cabin") or {}).get("seats") or d.get("seats") or {}
    for k, v in s.items() if isinstance(s, dict) else ((q["id"], q) for q in s):
        if isinstance(v, dict) and "eye" in v:
            out[k] = (v["eye"], float(v.get("yaw", v.get("restYaw", 0.0))))
    return out


def seated(cam, shot, libs):
    """Camera at the eye of who rides it. "saddle" (first seat), "seat:front_left", "seat:bus_3"; as an object {"name", "seat", "yaw": right +, "pitch": up +, "fov", "asset": number in the shot}."""
    c = dict(cam) if isinstance(cam, dict) else {"name": cam, "seat": cam[5:] if cam.startswith("seat:") else ""}
    a = shot["assets"][c.get("asset", 0)]
    for lib in libs:                                                    # the tool's own checkout first: old and new get the same eye
        s = seats(lib, a["fbx"])
        if s:
            break
    else:
        raise KeyError("no JSON with an eye point beside %s" % a["fbx"])
    want = c.get("seat") or next(iter(s))
    if want not in s:
        raise KeyError("seat '%s': one of %s" % (want, ", ".join(s)))
    (x, y, z), yaw = s[want]
    f, k = a.get("facing", 180.0), a.get("scale", 1.0)
    q, p = math.radians(f), a.get("pos", (0, 0, 0))
    c.update(name=c.get("name", want).replace(":", "_"), pos=[p[0] + k * (x * math.cos(q) + z * math.sin(q)), p[1] + k * y, p[2] + k * (z * math.cos(q) - x * math.sin(q))], heading=f + yaw + c.get("yaw", 0.0),
             pitch=c.get("pitch", -8.0), fov=c.get("fov", 60.0))
    return c


def is_seat(c):
    return c.get("seat") is not None if isinstance(c, dict) else c == "saddle" or c.startswith("seat:")


def standard(name, lo, hi, res):
    """Standard camera for a box: distances are from the eye to the nearest face of the box, eye height 1.6 m."""
    c, eye = (lo + hi) / 2, 1.6
    if name.startswith("held"):
        return held(name, c)
    if name == "aisle":                                                 # standing in the carriage, two metres further along
        return dict(name=name, pos=[c[0] + 2.0, eye, hi[2] - CAR_W / 2 - 0.1], target=[c[0], float(np.clip(c[1], 0.5, 1.9)), c[2]], fov=60)
    w, h = hi[0] - lo[0], hi[1] - lo[1]
    ty = float(np.clip(1.4, lo[1] + 0.35 * h, lo[1] + 0.85 * h))
    front = lo[2]
    if name in ("near", "close"):
        dist = 0.5 if name == "near" else 1.5
        side = math.radians(18)
        t = np.array([c[0] + min(0.12 * w, 0.4) * (1 if name == "close" else 1), ty, front])
        up = math.radians(np.clip(math.degrees(math.atan2(eye - ty, 1.3)), -20, 45))
        if name == "close":
            up = math.asin(np.clip((eye - ty) / dist, -0.9, 0.9))
        d = np.array([math.sin(side) * math.cos(up), math.sin(up), -math.cos(side) * math.cos(up)])
        return dict(name=name, pos=(t + d * dist).tolist(), target=t.tolist(), fov=60)
    if name in ("mid", "far"):
        dist = 5.0 if name == "mid" else 25.0
        az = math.radians(20)
        p = np.array([c[0] + math.sin(az) * dist, eye, front - math.cos(az) * dist])
        t = np.array([c[0], np.clip(c[1], 0.4, eye + dist * 0.25), c[2]])
        return dict(name=name, pos=p.tolist(), target=t.tolist(), fov=60)
    if name in ("threeq", "threeq_back", "front", "side", "back"):
        az = math.radians({"threeq": 38, "threeq_back": 180 - 38, "front": 0, "side": 90, "back": 180}[name])
        fov, asp = 50.0, res[0] / res[1]
        ty_, tx = math.tan(math.radians(fov / 2)) * 0.86, math.tan(math.radians(fov / 2)) * asp * 0.86
        pts = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        d = 0.6
        while d < 80:
            p = np.array([c[0] + math.sin(az) * d, max(eye, 0.0), c[2] - math.cos(az) * d])
            f = c - p
            f = f / np.linalg.norm(f)
            r = np.cross([0, 1, 0], f)
            r = r / np.linalg.norm(r)
            u = np.cross(f, r)
            q = pts - p
            z = q @ f
            if z.min() > 0.05 and (np.abs(q @ r) / z).max() < tx and (np.abs(q @ u) / z).max() < ty_:
                break
            d *= 1.04
        return dict(name=name, pos=p.tolist(), target=c.tolist(), fov=fov)
    raise KeyError("camera '%s': one of %s, front, side, back, aisle, held, held_near, held_turn, held_back, held_flat, saddle, seat:<name>, or an object with pos and target" % (name, ", ".join(CAMS)))


def in_hand(shot, sets, lo, hi):
    """Where InspectView.cs puts a thing: its box round the middle of the picture, scaled to 9 cm radius (x0.15 to x4; "true_size": true leaves it), flat things turned to the eye. Eye
    height 1.6 m. Returns (matrix, lo, hi)."""
    c, e = (lo + hi) / 2, (hi - lo) / 2
    k = 1.0 if shot.get("true_size") else float(np.clip(HELD_R / max(np.linalg.norm(e), 1e-3), 0.15, 4.0))
    lies = e.min() < 0.25 * e.max() and e.argmin() == 1
    turn = Matrix.Rotation(math.radians(90 if lies else 0), 4, "X")       # its upper side to the south, its top edge (away from who reads it) up
    m = Matrix.Translation((0, 0, 1.6)) @ turn @ Matrix.Diagonal((k, k, k, 1.0)) @ Matrix.Translation((-c[0], -c[2], -c[1]))
    q = [S.bounds(parts, m @ matrix_of(a)) for a, parts in sets]
    q0, q1 = np.min([a for a, _ in q], 0), np.max([b for _, b in q], 0)
    return m, q0[[0, 2, 1]], q1[[0, 2, 1]]


# ================================================================================================ stage
def grid(name, x0, x1, z0, z1, upright=None, step=2.0):
    """Floor (or a wall at z = upright, facing south) in Unity metres, UV = metres."""
    nx, nz = max(1, int((x1 - x0) / step)), max(1, int((z1 - z0) / step))
    xs, zs = np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1)
    v = [(x, upright, z) if upright is not None else (x, z, 0.0) for z in zs for x in xs]
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new(name="UV0")
    a = np.array([(xs[0] + (i % (nx + 1)) * (x1 - x0) / nx, zs[0] + (i // (nx + 1)) * (z1 - z0) / nz) for p in f for i in p], np.float32)
    uv.uv.foreach_set("vector", a.ravel())
    return me


def post():
    """1.7 m: a man's height, bands of 10 cm, a head."""
    import bmesh
    bm = bmesh.new()
    for i in range(15):
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.05, radius2=0.05, depth=0.1, matrix=Matrix.Translation((0, 0, 0.05 + i * 0.1)))
        for f in {f for q in g["verts"] for f in q.link_faces}:
            f.material_index = i % 2
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.1, matrix=Matrix.Translation((0, 0, 1.6)))
    me = bpy.data.meshes.new("aq_post")
    bm.to_mesh(me)
    me.uv_layers.new(name="UV0")
    for i in range(2):
        me.materials.append(None)
    return me


class Stage:
    """Floor, wall, post and lamps of one shot; what a probe at p sees."""

    def __init__(self, shot, lo, hi, place):
        self.shot, self.lo, self.hi, self.place = shot, lo, hi, place
        w = shot.get("wall")
        self.held = shot.get("place") == "hand"
        if place == "train":                                            # wall: true = it stands or hangs at the side wall (seats, doors), else in the middle of the aisle
            self.wall, self.floor, self.wall_h = None if self.held else "AQ_Train_Wall", None if self.held else "AQ_Train_Floor", CAR_H
            self.wall_z = float(hi[2]) + float(shot.get("wall_gap", 0.0)) if w else float(lo[2] + hi[2]) / 2 + CAR_W / 2
            return
        self.wall = None if not w else WALLS.get(w, w) if isinstance(w, str) else WALLS["cafe" if place == "cafe" else "mortar"]
        self.wall_z = float(hi[2]) + float(shot.get("wall_gap", 0.03))
        self.wall_h = 3.0 if place == "cafe" else 4.2
        f = shot.get("floor", "none" if self.held else "cafe" if place == "cafe" else "asphalt")
        self.floor = FLOORS.get(f, f)

    def ray(self, p, d, dist):
        """Walls of the stage for the light probes: floor, wall, and in the open a row of houses all round, 15 degrees high, as in any street of the town."""
        best = None
        def take(t, n):
            nonlocal best
            if 1e-3 < t < dist and (best is None or t < best[0]):
                best = (t, np.array(n, float))
        if d[1] < -1e-6:
            take(-p[1] / d[1], (0, 1, 0))
        if self.place == "train":
            if d[1] > 1e-6:
                take((CAR_H - p[1]) / d[1], (0, -1, 0))
            if abs(d[2]) > 1e-6:
                take(((self.wall_z if d[2] > 0 else self.wall_z - CAR_W) - p[2]) / d[2], (0, 0, -np.sign(d[2])))
            return best
        if self.wall and d[2] > 1e-6 and p[2] < self.wall_z:
            t = (self.wall_z - p[2]) / d[2]
            if p[1] + d[1] * t < self.wall_h + (3 if self.place != "cafe" else 0):
                take(t, (0, 0, -1))
        if self.place != "cafe" and dist > 30:
            flat = math.hypot(d[0], d[2])
            if d[1] < flat * 0.27:
                take(25 / max(flat, 1e-6), (-d[0] / flat, 0, -d[2] / flat))
        return best

    def solid(self, p):
        """No probe stands in the wall or between it and something less than 1.1 m from it (the thing itself: its depth counts)."""
        return self.wall is not None and (p[2] > self.wall_z - 0.1 or self.place == "train" and (p[2] < self.wall_z - CAR_W + 0.1 or p[1] > CAR_H))

    def lamps(self, rig):
        """Lamps of the stage, Unity metres."""
        lo, hi, t = self.lo, self.hi, rig.time
        cx, fz = float(lo[0] + hi[0]) / 2, float(lo[2])
        s = self.shot
        out = []
        if self.place == "train":                                       # CarriageBuilder.Cruise.cs BuildCruiseLights
            k, z = 0.65 if t == "night" else 1.0, self.wall_z - CAR_W / 2
            for i in range(-2, 3):
                x = cx + i * 2.41
                for q in (-0.62, 0.62):
                    out.append(L.Lamp("area", (x, CAR_H - 0.035, z + q), (0.94, 1.0, 0.94), 0.95 * k, 10.0, (0, -1, 0), wh=(1.72, 0.75), name="ceiling"))
                out.append(L.Lamp("area", (x, 0.5, z), (0.94, 1.0, 0.94), 0.45 * k, 10.0, (0, 1, 0), wh=(1.72, 1.2), name="bounce"))
            out.append(L.Lamp("point", (cx + 2.41, CAR_H - 0.2, z), (0.72, 0.84, 1.0), 0.45 * k, 4.6, name="mixed"))
        elif self.place == "cafe":
            k = {"day": 0.6, "evening": 1.0, "night": 0.65}[t]
            for x, z in ((cx + 0.75, fz - 0.7), (cx - 1.55, fz - 0.9), (cx + 0.9, float(hi[2]) + 1.0), (cx - 1.4, float(hi[2]) + 1.2)):
                if self.wall is None or z < self.wall_z:
                    out.append(L.Lamp("spot", (x, 3.1, z), (1, 0.78, 0.55), 1.35 * k, 4.5, (0, -1, 0), 77, 23, 0.03, name="down"))
            if t == "day":
                out.append(L.Lamp("area", (cx - 4.5, 1.6, fz - 1.0), (0.85, 0.92, 1.0), 0.75, 12, (0.95, -0.1, 0.25), wh=(3.0, 1.8), name="window"))
        elif rig.ts["lamps"]:
            r = 0.5 * float(hi[0] - lo[0])
            at = s.get("lamp_at") or (cx + min(r * 0.55, 3.0) + 1.3, 7.2, fz - 2.3)
            if at:
                out += L.street_lamp(dict(id="aq_studio", kind="pole_arm", pos=list(at), facing=20.0, color=s.get("lamp", "cool"), range=12.0), rig.ts)
            if s.get("window", True):
                out.append(L.Lamp("area", (cx - r - 3.2, 1.5, float(hi[2]) + 0.4), (1.0, 0.72, 0.45), 0.9 * rig.ts["scale"]["shopLight"], 9.0, (0.75, -0.12, -0.65), wh=(2.4, 1.6), name="window"))
        if rig.ts["lamps"] and self.place == "street":
            for a in s["assets"]:                                       # a drinks machine lights the road in front of it (IwWorldBuilder.LightSources.cs)
                if "VendingMachine" in a["fbx"] and a.get("glow", True):
                    x, y, z = a.get("pos", (0, 0, 0))
                    f = L.from_bearing(a.get("facing", 180.0), 0)
                    v = 1.7 * rig.ts["scale"]["vendingLight"] * (0.77 if t == "night" else 1.0)
                    q = math.radians(16)
                    at = np.array([x, y + 1.25, z]) + f * 0.59
                    out.append(L.Lamp("area", at, (0.72, 0.84, 1.0), v, 8.0, f * math.cos(q) - np.array([0, math.sin(q), 0]), wh=(0.82, 0.88), name="vending"))
                    out.append(L.Lamp("point", at + f * 0.45 + np.array([0, 0.1, 0]), (0.72, 0.84, 1.0), v * 0.5, 4.5, size=0.1, name="vending_fill"))
        for q in s.get("lamps", []):
            out.append(L.Lamp(q.get("kind", "point"), q["pos"], q.get("color", (1, 0.62, 0.36)), q.get("intensity", 1.0) * (1 if q.get("raw") else rig.ts["scale"].get(q.get("scale", ""), 1.0)), q.get("range", 5.0), q.get("aim", (0, -1, 0)), q.get("angle", 90),
                              q.get("inner", 20), q.get("size", 0.08), q.get("wh")))
        return out

    def build(self, coll, shaders, rig, style):
        cx = float(self.lo[0] + self.hi[0]) / 2
        far = 5.5 if self.place != "street" else 90.0
        def put(me, slot, lit="map"):
            ob = bpy.data.objects.new(me.name, me)
            me.materials.clear()
            me.materials.append(shaders.get(slot, lit) if style == "game" else plain(style))
            ob["iw_vc"] = 0.0
            ob["iw_town"] = [WEAR_AT[0], 0.0, WEAR_AT[2]]
            coll.objects.link(ob)
            return ob
        if self.place == "train":
            if self.wall:
                z0, z1, x0, x1 = self.wall_z - CAR_W, self.wall_z, cx - 6.0, cx + 6.0
                put(grid("aq_floor", x0, x1, z0, z1, step=0.5), "AQ_Train_Floor")
                put(grid("aq_wall", x0, x1, 0.0, CAR_H, upright=z1, step=0.5), "AQ_Train_Wall")
                m = grid("aq_front", x0, x1, 0.0, CAR_H, upright=z0, step=0.5)       # behind the camera, or between it and the thing: it gives light and is not seen
                m.flip_normals()
                put(m, "AQ_Train_Wall").visible_camera = False
                for name, a, b, y, mat in [("aq_ceiling", z0, z1, CAR_H, "AQ_Train_Ceiling")] + [("aq_led", (z0 + z1) / 2 + q - 0.06, (z0 + z1) / 2 + q + 0.06, CAR_H - 0.012, "AQ_Train_Led") for q in (-0.62, 0.62)]:
                    m = grid(name, x0, x1, a, b, step=0.5)
                    m.flip_normals()
                    ob = put(m, mat)
                    ob.location.z = y
                    if name == "aq_led":
                        ob.visible_shadow = ob.visible_diffuse = False
            return
        back = self.wall_z if self.wall else far
        if self.floor:
            put(grid("aq_floor", cx - far, cx + far, -far, back if self.wall else far, step=2.0 if far > 10 else 1.0), self.floor)
        if self.wall:
            put(grid("aq_wall", cx - (7 if far > 10 else far), cx + (7 if far > 10 else far), 0.0, self.wall_h, upright=self.wall_z), self.wall)
        if self.place == "cafe" and style == "game":
            for m in (grid("aq_ceiling", cx - far, cx + far, -far, back),):
                m.flip_normals()
                ob = put(m, "IW_Cafe_SlabConcrete")
                ob.location.z = 3.3
        if self.shot.get("post"):
            me = post()
            ob = bpy.data.objects.new("aq_post", me)
            ob.location = (float(self.hi[0]) + 0.45, float(self.lo[2]) + 0.2, 0)
            for i, c in enumerate(((0.75, 0.75, 0.72), (0.15, 0.25, 0.5))):
                me.materials[i] = shaders.flat(c) if style == "game" else plain(style)
            ob["iw_vc"] = 0.0
            rigs.tag_probe(ob, rig.probe(L.Body((ob.location.x, 0.85, ob.location.y), (0.05, 0.85, 0.05)), self.ray)) if style == "game" else None
            coll.objects.link(ob)


def plain(style):
    m = bpy.data.materials.get("aq_plain_" + style)
    if m is None:
        m = bpy.data.materials.new("aq_plain_" + style)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.16, 0.16, 0.165, 1)
        b.inputs["Roughness"].default_value = 0.9
    return m


class PlainRig:
    """clay: raking key light from the left, weak sky. uv: even light."""
    gammaspace, sun, bounces, room_i, time = False, False, 1, 0.0, "day"

    def __init__(self, style):
        self.style = style

    def build(self, sc):
        w = bpy.data.worlds.get("aq_world") or bpy.data.worlds.new("aq_world")
        sc.world = w
        w.use_nodes = True
        nt = w.node_tree
        nt.nodes.clear()
        o, b = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        k = 0.16 if self.style == "clay" else 0.75
        b.inputs[0].default_value = (k, k, k * 1.04, 1)
        nt.links.new(b.outputs[0], o.inputs[0])
        v = w.cycles_visibility
        v.diffuse = v.glossy = v.transmission = True
        w.cycles.sampling_method = "NONE"
        coll = bpy.data.collections.get("aq_lights") or bpy.data.collections.new("aq_lights")
        for ob in list(coll.objects):
            data = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.lights.remove(data)
        if coll.name not in sc.collection.children:
            sc.collection.children.link(coll)
        from mathutils import Vector
        for az, el, e, ang in (((252, 24, 2.3, 4), (120, 35, 0.45, 40)) if self.style == "clay" else ((200, 50, 0.9, 60),)):
            l = bpy.data.lights.new("key", "SUN")
            l.energy, l.angle = e, math.radians(ang)
            ob = bpy.data.objects.new("key", l)
            d = L.from_bearing(az, el)
            ob.rotation_euler = Vector((d[0], d[2], d[1])).to_track_quat("Z", "Y").to_euler()
            coll.objects.link(ob)


# ================================================================================================ run
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", required=True, help="shot file, or names of models with commas")
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default=S.REPO, help="checkout the models, textures and registries come from (old version); the cameras always come from the tool's own checkout")
    ap.add_argument("--tag", default="", help="sub-folder of --out, e.g. old / new")
    ap.add_argument("--lights", default="", help="day,evening,night,clay,uv")
    ap.add_argument("--cams", default="", help="only these cameras")
    ap.add_argument("--only", default="", help="only shots whose name matches (wildcards, commas)")
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--raw", action="store_true", help="only the picture without the filter")
    ap.add_argument("--filter", action="store_true", help="only the picture through the game's filter")
    ap.add_argument("--threads", type=int, default=0)
    a = ap.parse_args(argv)
    t0 = time.time()
    if os.nice(0) < 10:
        os.nice(10 - os.nice(0))
    root = os.path.abspath(a.root)
    res = tuple(int(x) for x in a.res.lower().split("x"))
    out = os.path.join(os.path.abspath(a.out), a.tag) if a.tag else os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    S.reset()
    lib = S.Library(root)
    own = lib if root == S.REPO else S.Library(S.REPO)
    var = Variants(root)
    shots = [s for s in read_shots(a.shots, root) if not a.only or any(fnmatch.fnmatch(s["name"], q) for q in a.only.split(","))]
    cfg = L.Config(root)
    reg, tex = gamemat.Registry(root), gamemat.Textures(root)
    reg.reg.update(TRAIN)
    sc = bpy.context.scene
    shaders, notes, count, bad = {}, {}, 0, []
    order = [q for q in a.lights.split(",") if q]
    lights = order or [q for q in ("day", "evening", "night", "clay", "uv") if any(q in s.get("lights", ("day", "evening", "night")) for s in shots)]
    coll = bpy.data.collections.new("aq_set")
    sc.collection.children.link(coll)
    info = {}
    for light in lights:
        for shot in shots:
            if not order and light not in shot.get("lights", ("day", "evening", "night")):
                continue
            try:
                for q in shot["assets"]:
                    if "prop" in q and "fbx" not in q:
                        var.apply(q)
                lo, hi = frame_box(shot, (own, lib))
                sets = [(q, pick(lib.load(q["fbx"]), q)) for q in shot["assets"]]
                cams = shot.get("cameras") or PLACE_CAMS.get(shot.get("place"), CAMS)
                if a.cams:
                    cams = [next((c for c in cams if isinstance(c, dict) and c.get("name") == n), n) for n in a.cams.split(",")]
                cams = [seated(c, shot, (own, lib)) if is_seat(c) else c for c in cams]
            except (FileNotFoundError, KeyError) as e:
                if shot["name"] not in bad:
                    bad.append(shot["name"])
                    print("SKIP %s: %s" % (shot["name"], e), flush=True)
                continue
            style = light if light in ("clay", "uv") else "game"
            hand = shot.get("place") == "hand"
            place = shot.get("in", "cafe") if hand else shot.get("place") or ("cafe" if all(os.path.basename(q["fbx"]).startswith("Cafe_") for q in shot["assets"]) or shot.get("floor") in ("cafe", "wood") else "street")
            grip = in_hand(shot, sets, lo, hi) if hand else None
            if hand:
                lo, hi = grip[1:]
            stage = Stage(shot, lo, hi, place)
            rig = PlainRig(style) if style != "game" else rigs.Rig(cfg, light, root, place, hand)
            if style == "game":
                rig.lamps = stage.lamps(rig)
            key = (light, place)
            if key not in shaders:
                shaders[key] = gamemat.Shaders(root, rig, reg, tex, style)
            sh = shaders[key]
            sh.rig = rig
            for ob in list(coll.objects):
                bpy.data.objects.remove(ob)
            stage.build(coll, sh, rig, style)
            for q, parts in sets:
                m = grip[0] @ matrix_of(q) if hand else matrix_of(q)
                q0, q1 = S.bounds(parts, m)
                pr = rig.probe(body_of(parts, m, q.get("facing", 180.0), None if hand else lib.collider(q["fbx"])), stage.ray, stage.solid) if style == "game" else None
                for p in parts:
                    if style == "uv":
                        S.texel_layer(p, sh, q.get("swap"))
                    S.add_part(coll, p, m, sh, "probe", pr, q.get("swap"))
                n = info.setdefault(shot["name"], {}).setdefault(os.path.basename(q["fbx"]), {})
                if not n:
                    fs = lib.load(q["fbx"])
                    n.update(triangles={str(l): sum(len(p.mesh.loops) - 2 * len(p.mesh.polygons) for p in fs if p.lod == l) for l in sorted({p.lod for p in fs}, key=str)},
                             size=[round(float(x), 3) for x in (q1 - q0)[[0, 2, 1]]], materials=sorted({s for p in parts for s in p.slots if s}))
                if style == "uv":
                    n["texels_per_metre"] = {p.name: round(p.mesh.get("aq_density", 0)) for p in parts}
            rig.build(sc)
            S.setup(sc, res, a.samples or {"day": 16, "evening": 24, "night": 24, "clay": 16, "uv": 16}[light], rig, a.threads)
            cams = [standard(c, lo, hi, res) if isinstance(c, str) else dict(c) for c in cams]
            for c in cams:
                t1 = time.time()
                S.camera(sc, c["pos"], c.get("target"), c.get("fov", 60.0), c.get("heading"), c.get("pitch", 0.0))
                pic = S.decode(S.render(sc, os.path.join(out, ".aq_%d.exr" % os.getpid())), None if style == "x" else rig)
                base = os.path.join(out, "%s.%s.%s" % (shot["name"], c["name"], light))
                names = []
                if style != "game" or a.raw or not a.filter:
                    S.save_png(pic, base + ".raw.png")
                    names.append(base + ".raw.png")
                if style == "game" and (a.filter or not a.raw):
                    S.save_png(S.filtered(pic, rig), base + ".game.png")
                    names.append(base + ".game.png")
                count += 1
                print("%s  %.1f s%s" % (names[0], time.time() - t1, "  + .game.png" if len(names) > 1 else ""), flush=True)
                info[shot["name"]].setdefault("cameras", {})[c["name"]] = {k: c[k] for k in c if k != "name"}
    for s in shaders.values():
        s.save_groups()
    miss = sorted({m for s in shaders.values() for m in s.missing})
    if miss:
        print("NO MATERIAL (magenta in the picture): " + ", ".join(miss))
    if tex.missing:
        print("NO TEXTURE: " + ", ".join(sorted(tex.missing)))
    un = sorted({m for s in shaders.values() for m in s.unknown_shaders})
    if un:
        print("shaders shown as Standard: " + ", ".join(un))
    tmp = os.path.join(out, "studio.json.%d.tmp" % os.getpid())
    old = {}
    if os.path.exists(os.path.join(out, "studio.json")):
        try:
            old = json.load(open(os.path.join(out, "studio.json"), encoding="utf-8"))
        except ValueError:
            pass
    json.dump({**old, **info}, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=float)
    os.replace(tmp, os.path.join(out, "studio.json"))
    print("%d pictures in %.0f s, peak memory %.0f MB, root %s" % (count, time.time() - t0, S.peak_mb(), root))
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)                                                       # Blender's own clean-up at exit costs seconds and may crash
