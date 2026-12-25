#!/usr/bin/env python3
"""bench.py - shows a plant as the game would, without Unity: the game's leaf shader, its probe light, its ambient obscurance and bloom, its picture filter.
Asset quality update, plants (Design/AssetQuality/plants/BRIEF.md). How well it matches the engine: Design/AssetQuality/plants/results/bench.md.

  PY=/home/user/bpyvenv/bin/python; cd /home/user/HorrorGame
  $PY Tools/world/plants/bench.py --pieces Tree_Weeds                                    day / evening / lamp at 1.5, 4 and 12 m -> work/bench/out/Tree_Weeds.png
  $PY Tools/world/plants/bench.py --pieces Tree_Weeds,Tree_Shrub --light day,shade,evening,lamp,lantern,night,nightlamp --dist 0.6,1.5,4,12,30 --out /tmp/a.png
  $PY Tools/world/plants/bench.py --pieces Tree_Weeds --ref main                         the piece of origin/main under it: same camera, same light, main's materials and shader
  $PY Tools/world/plants/bench.py --pieces Plant_Zinnia --ref main --ref-piece Tree_FlowerBed      beside another piece of main
  $PY Tools/world/plants/bench.py --pieces Tree_Hedge --turn 4 --top --both              four sides, from above, with and without the filter
  $PY Tools/world/plants/bench.py --pieces Tree_StreetTree --lods                        every change of level at its distance; prints brightness, coverage and overlap
  $PY Tools/world/plants/bench.py --pieces Tree_StreetTree --stats --dist 1.5,4          triangles, texture pixels per screen pixel, layers of leaves (no picture)
  $PY Tools/world/plants/bench.py --pieces Tree_GrassPatch --grid 6 4 0.9 --ground soil  24 pieces, 0.9 m apart, each turned
  $PY Tools/world/plants/bench.py --scene bed.json --light day,lamp --dist 2,6           a group (format below)
  $PY Tools/world/plants/bench.py --pieces Tree_Weeds --blind /tmp/vote 7                unlabelled pairs new | main in random order, key in /home/user/pw/work/bench/keys/
  $PY Tools/world/plants/bench.py --pieces Tree_VineWall --wall 0 --wind 12 --push 0.5   on a wall; still of the wind at 12 s; the player's feet 0.5 m before the plant
  $PY Tools/world/plants/bench.py --world gr_lane_lot --light day,evening                a fixed view of the built town with everything that lies in this tree now (bench_world.py)
  $PY Tools/world/plants/bench.py --world gr_lane_lot --ref main                         the same beside the town of origin/main
  $PY Tools/world/plants/bench.py --world 38,1.56,76.6,290,0 --swap Tree_TallWeeds=Plant_Yomogi       any place (x, eye, z, bearing, degrees down); a new piece in the places of an old one
  $PY Tools/world/plants/bench.py --world all --light day,evening,night --ref main --engine --msaa 0  all views beside the engine's pictures of main, main's plants measured one by one (the calibration)

Views   --dist   metres from the eye to the nearest part of the plant that is lower than 2 m (--axis: to its middle), seen from the south
        --height eye height (1.56 = the player), --fov 60 (the game), --yaw turn of the plant (0 = its front to the eye), --turn n sides, --top 45 degrees from above
        (with a wall: n places of the eye on an arc of 120 degrees before it); --zoom cuts every tile to the plant and enlarges it by a whole number
        --lod    0..3, or auto (default) = the level the game shows at that distance (plants/kit/*.json lod_metres; older trees: 0.11 of the screen height)
Light   day (sun from the left behind the eye, 42 degrees high), shade, evening (dusk between two lamps), lamp (evening, lane lamp 4 m away, 4.8 m high, left behind the eye),
        lantern (evening, warm post light 2 m away), night, nightlamp. These are light probes of the baked town, at typical plants. `evening@33.8,77.8` = the probes of the
        built town at x, z (day, evening, night). --light-turn 180 turns sun and lamp behind the plant. In the evening and at night the game has no other light on plants.
Ground  --ground asphalt | concrete | soil | grass | gravel | litter | none, --wall [metres behind the middle]
Picture --res 960x540 as in the committed captures. The smear of the look is 43 pixels long at every size: --res 1920x1080 shows what a player sees.
        --msaa 4 (the captures of the engine have none: 0; the game has 2). --no-filter keeps the gain but leaves grain, jitter and smear out.
        Lines printed per tile: mean brightness (0-255, after the gain) and colour of the plant's own pixels; with --ref also new : old.
Scene   {"pieces": [{"piece": "Tree_FlowerBed", "x": 0, "z": 0, "y": 0, "yaw": 180, "scale": 1}, ...], "ground": "soil", "wall": 0.4, "cams": [{"pos": [0, 1.56, -3], "yaw": 0, "pitch": 10}]}
        x to the right, z away from the eye, yaw = compass bearing of the front as in Layout/plants/*.json (180 = to the eye), "source": "main" takes a piece from main.
        Without "cams" the eye stands --dist before the group. A plain list of pieces works too.
New material sets need no import: Plant_* pictures are read at full size (up to 4096) with mips that keep the coverage of their _Color picture.
Gloss: _Gloss x the gloss of the picture above 0.4 burns white by day; in lamp light relief and gloss hardly show at all (probe light has no hard direction): paint form into the colour.
Speed: about 0.5 s a tile (960x540) when the cache is warm (/home/user/pw/work/bench/cache, may be deleted), a view of the town 1 to 5 s. Two processor cores. Same input = same picture.
"""
import argparse
import fnmatch
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_gl as G  # noqa: E402
import numpy as np  # noqa: E402

WORK = "/home/user/pw/work/bench"
W = np.array([0.299, 0.587, 0.114])

# Light probes (linear, Unity's order of the 27 numbers) at plants of the baked town of 2026-12-24. The place with the median light of all 900 plants of the scene; `shade`: a
# dark one of the day; lamps turned to bearing 225. The numbers are copied so that a new bake does not change the bench under a builder.
LIGHTS = {
    # v_weeds_516 at (100.45, -81.99)
    "day": ("day", True, ((0.04560, 0.01743, 0.00300, 0.00311, 0.00008, -0.00037, -0.00100, 0.00051, -0.00142), (0.04795, 0.02404, 0.00199, 0.00356, 0.00039, -0.00043, -0.00123, 0.00055, -0.00171),
                          (0.05096, 0.03281, 0.00048, 0.00433, 0.00078, -0.00057, -0.00161, 0.00064, -0.00218))),
    # v_weeds_141 at (60.1, 49.12)
    "shade": ("day", False, ((0.03437, 0.01675, 0.00212, 0.00445, 0.00081, 0.00021, -0.00056, 0.00049, -0.00105), (0.03525, 0.01996, 0.00152, 0.00386, 0.00058, 0.00009, -0.00066, 0.00040, -0.00147),
                             (0.03507, 0.02530, 0.00059, 0.00167, 0.00056, -0.00023, -0.00075, 0.00026, -0.00209))),
    # v_weeds_231 at (135.99, -57.02)
    "evening": ("evening", False, ((0.00625, 0.00402, 0.00043, -0.00146, -0.00035, 0.00011, -0.00010, -0.00009, -0.00011), (0.00417, 0.00293, 0.00011, -0.00033, -0.00007, 0.00002, -0.00007, -0.00002, -0.00014),
                                   (0.00435, 0.00328, 0.00016, -0.00046, -0.00011, 0.00004, -0.00009, -0.00004, -0.00017))),
    # 4 m before lamp_p6_cross_L00 (4.8 m high, cool), at (15.7, 153.05)
    "lamp": ("evening", False, ((0.07334, 0.04892, -0.03076, -0.02975, -0.00882, -0.00901, -0.00101, 0.00574, -0.00260), (0.08418, 0.05709, -0.03583, -0.03626, -0.01063, -0.01056, -0.00118, 0.00698, -0.00306),
                                (0.09724, 0.06738, -0.04200, -0.04242, -0.01243, -0.01239, -0.00138, 0.00812, -0.00360))),
    # v_tall_weeds_018 beside the post light of the lane lot, at (33.84, 77.81)
    "lantern": ("evening", False, ((0.50955, 0.26595, -0.29609, -0.29587, -0.06385, -0.06288, -0.00095, 0.07453, -0.00113), (0.18052, 0.09471, -0.10336, -0.10346, -0.02233, -0.02192, -0.00040, 0.02602, -0.00050),
                                   (0.05679, 0.03143, -0.03098, -0.03106, -0.00663, -0.00663, -0.00020, 0.00766, -0.00034))),
    # v_weeds_118 at (143.52, -70.53)
    "night": ("night", False, ((0.00101, 0.00078, -0.00023, 0.00008, 0.00000, -0.00010, -0.00002, -0.00003, -0.00006), (0.00102, 0.00080, -0.00024, 0.00011, -0.00000, -0.00009, -0.00002, -0.00004, -0.00007),
                               (0.00108, 0.00086, -0.00028, 0.00015, -0.00001, -0.00010, -0.00002, -0.00005, -0.00007))),
    "nightlamp": ("night", False, ((0.00998, 0.00742, -0.00420, -0.00395, -0.00116, -0.00136, -0.00010, 0.00068, -0.00040), (0.01203, 0.00889, -0.00493, -0.00499, -0.00144, -0.00161, -0.00012, 0.00077, -0.00045),
                                   (0.01424, 0.01050, -0.00570, -0.00608, -0.00173, -0.00187, -0.00015, 0.00087, -0.00051))),
}
GROUNDS = {"asphalt": ("IW_Road_AsphaltLane", 1.0), "concrete": ("IW_Kerb_Concrete", 1.0), "soil": ("IW_Nature_SoilDry", 1.0), "grass": ("IW_Nature_DirtGrass", 1.0),
           "gravel": ("IW_Nature_Gravel", 1.0), "litter": ("IW_Nature_LeafLitter", 1.0)}
WALL = "IW_Wall_Block"
AUTO_WALL = {"Tree_VineWall": 0.0, "Tree_GreenCurtain": 0.25, "Tree_GreenCurtain_B": 0.25}


# ---------------------------------------------------------------- pieces

def kit_data(source):
    """Kit entries of a tree or commit: nature_baked_ids.json, and over it plants/kit/*.json."""
    kit = dict(json.loads(source.read(G.MAT_DIR + "/nature_baked_ids.json"))["kit"])
    for f in source.listdir("Tools/world/plants/kit"):
        if f.endswith(".json"):
            kit.update(json.loads(source.read("Tools/world/plants/kit/" + f)).get("kit", {}))
    return kit


class Piece:
    def __init__(self, source, name):
        self.source, self.name = source, name
        self.levels = G.load_piece(source, name)
        e = kit_data(source).get(name) or {}
        h = float(self.levels[0].hi[1])
        old = [h / (2 * math.tan(math.radians(30)) * 0.11)] * (len(self.levels) - 1)              # IwWorldConfig.KitLod0ScreenHeight
        self.change = [float(d) for d in (e.get("lod_metres") or old)][:max(0, len(self.levels) - 1)]
        self.change += [1e9] * (len(self.levels) - 1 - len(self.change))

    def level(self, want, metres):
        if want != "auto":
            return min(int(want), len(self.levels) - 1)
        return sum(1 for d in self.change if metres > d > 0)

    def edge(self, yaw=0.0):
        """How far the plant reaches towards the eye (metres from its middle), its parts under 2 m."""
        p = self.levels[0].v["pos"]
        a = math.radians(-yaw)
        z = p[:, 0] * math.sin(a) + p[:, 2] * math.cos(a)
        low = p[:, 1] < 2.0
        return max(0.0, float(np.quantile(-z[low], 0.995))) if low.any() else 0.0


# ---------------------------------------------------------------- light, ground, camera

def make_light(name, turn=0.0):
    base, _, place = name.partition("@")
    if place:
        x, z = (float(v) for v in place.split(",")[:2])
        L = G.Light(G.Probes(base).at([[x, 0.5, z]])[0], base, sun=base == "day")
    else:
        t, sun, sh = LIGHTS[base]
        L = G.Light(sh, t, sun=sun)
        if t == "day" and not sun:
            L.sun_col = (0.0, 0.0, 0.0)
    if turn:
        L.sh = G.sh_turn(L.sh, turn)
        a = math.radians(turn)
        x, y, z = L.sun_dir
        L.sun_dir = (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))
    return L


def quad_mesh(name, corners, material, uv):
    v = np.zeros(4, G.VDTYPE)
    v["pos"], v["uv"], v["col"] = corners, uv, 255
    n = np.cross(v["pos"][2] - v["pos"][0], v["pos"][1] - v["pos"][0])                          # left-handed frame, corners against the clock as seen
    v["nor"][:, :3] = n / np.linalg.norm(n)
    return G.Mesh(name, v, np.array([0, 1, 2, 0, 2, 3]), [(material, 0, 6)])


def surroundings(ground, wall, source):
    out = []
    if ground != "none":
        mat, tone = GROUNDS[ground]
        s = 150.0
        c = [(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)]
        out.append(G.Item(quad_mesh("ground", c, mat, [(x, z) for x, _, z in c]), source, [[0, 0, 0, 180, 1]], mask=0.0, ground=True, tone=tone, shadow=False))
    if wall is not None:
        c = [(-6, 0, wall), (6, 0, wall), (6, 2.6, wall), (-6, 2.6, wall)]
        out.append(G.Item(quad_mesh("wall", c, WALL, [(x, y) for x, y, _ in c]), source, [[0, 0, 0, 180, 1]], mask=0.0))
    return out


def contact(R, items, strength=0.5):
    """The soft dark patch under and between the plants: share of the ground's light that the leaves up to 0.4 m over it take away."""
    pts, area = [], []
    for it in items:
        m = it.mesh
        t = m.v["pos"][m.i.reshape(-1, 3)]
        a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        q = np.concatenate([t.mean(1), t[:, 0] * 0.6 + t[:, 1] * 0.2 + t[:, 2] * 0.2, t[:, 0] * 0.2 + t[:, 1] * 0.6 + t[:, 2] * 0.2, t[:, 0] * 0.2 + t[:, 1] * 0.2 + t[:, 2] * 0.6])
        for x, y, z, s, c, sn in it.inst[:600]:
            low = (q[:, 1] * s + y < 0.4) & (q[:, 1] * s + y > 0.005)
            pts.append(np.stack([(q[low, 0] * c - q[low, 2] * sn) * s + x, (q[low, 0] * sn + q[low, 2] * c) * s + z], 1))
            area.append(np.tile(a, 4)[low] * s * s / 4)
    pts, area = np.concatenate(pts), np.concatenate(area)
    if not len(pts):
        return None
    lo, hi = pts.min(0) - 0.5, pts.max(0) + 0.5
    n = 256
    from scipy.ndimage import gaussian_filter
    d, _, _ = np.histogram2d(pts[:, 1], pts[:, 0], bins=n, range=((lo[1], hi[1]), (lo[0], hi[0])), weights=area)
    cell = (hi - lo) / n
    d = gaussian_filter(d / (cell[0] * cell[1]), (0.10 / cell[1], 0.10 / cell[0]))
    a = (strength * (1 - np.exp(-d * 0.8)) * 255).astype(np.uint8)
    t = R.ctx.texture((n, n), 1, a.tobytes())
    t.repeat_x = t.repeat_y = False
    return t, (lo[0], lo[1], hi[0] - lo[0], hi[1] - lo[1])


def look_at(lo, hi, dist, height, fov, edge, look=0.0):
    """A person looking at a plant: at its middle, the eyes no steeper than 60 degrees down and 28 up."""
    z = -(edge + dist)
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    at = np.array((cx, cy, min((lo[2] + hi[2]) / 2, z + max(dist + 0.35, 0.3 * (hi[2] - lo[2])))))
    cam = G.Camera.looking((cx, height, z), at, fov)
    cam.pitch = min(60.0, max(-28.0, cam.pitch))
    return cam


def look_from_above(lo, hi, fov):
    """45 degrees from above, as near as the whole box fits into the picture."""
    c, t = (lo + hi) / 2, math.tan(math.radians(fov) / 2) * 0.88
    q = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - c
    k = math.sqrt(0.5)
    depth, up, right = (q[:, 2] - q[:, 1]) * k, (q[:, 1] + q[:, 2]) * k, q[:, 0]
    d = max(0.7, float(np.max(np.maximum(np.abs(up) / t, np.abs(right) / (t * 16 / 9)) - depth)))
    return G.Camera.looking(c + np.array((0, d * k, -d * k)), c, fov)


# ---------------------------------------------------------------- pictures

def font(size):
    from PIL import ImageFont
    return ImageFont.load_default(size)


def label(img, text, size=15):
    """uint8 picture -> PIL image with a small line of text on it."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = d.textbbox((6, 4), text, font=font(size))
    d.rectangle((0, 0, x1 + 6, y1 + 5), fill=(0, 0, 0))
    d.text((6, 4), text, font=font(size), fill=(230, 230, 230))
    return im


def sheet(rows, path, width):
    """rows of PIL images -> one picture not wider than `width`."""
    from PIL import Image
    n = max(len(r) for r in rows)
    w, h = rows[0][0].size
    k = min(1.0, width / (n * w))
    tw, th = int(w * k), int(h * k)
    out = Image.new("RGB", (n * tw + (n - 1) * 4, len(rows) * th + (len(rows) - 1) * 4), (40, 40, 40))
    for j, r in enumerate(rows):
        for i, im in enumerate(r):
            out.paste(im if k == 1.0 else im.resize((tw, th), Image.LANCZOS), (i * (tw + 4), j * (th + 4)))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.save(path)
    print("bench: %s  %d x %d" % (path, *out.size))


def crop(masks, size, limit=6):
    """(x, y, w, h, enlargement) of the part of a tile that holds the plant, in the shape of the tile."""
    w, h = size
    q = np.zeros((h, w), bool)
    for m in masks:
        q |= m > 0.5
    ys, xs = np.nonzero(q)
    if not len(ys):
        return 0, 0, w, h, 1
    f = max(1, min(limit, int(min(w / (np.ptp(xs) + 60.0), h / (np.ptp(ys) + 40.0)))))
    cw, ch = w // f, h // f
    return int(np.clip((xs.min() + xs.max()) // 2 - cw // 2, 0, w - cw)), int(np.clip((ys.min() + ys.max()) // 2 - ch // 2, 0, h - ch)), cw, ch, f


def cut(img, c):
    x, y, w, h, f = c
    if f == 1:
        return img
    part = np.repeat(np.repeat(img[y:y + h, x:x + w], f, 0), f, 1)
    out = np.zeros_like(img)
    out[:part.shape[0], :part.shape[1]] = part
    return out


def finish(rgb, L, filtered):
    return G.look(rgb, L.state) if filtered else G.plain(rgb, L.state)


def measure(img, mask):
    q = mask > 0.6
    if q.sum() < 20:
        return None
    c = img[q].astype(float).mean(0)
    return float(c @ W), c, float(mask.mean())


class Bench:
    def __init__(self, a):
        self.a = a
        self.size = tuple(int(v) for v in a.res.lower().split("x"))
        self.R = G.Renderer(self.size, msaa=a.msaa)
        self.new, self.old = G.Source(), G.Source(ref_name(a.ref)) if a.ref else None
        self.filters = [True, False] if a.both else [not a.no_filter]
        self.pieces = {}
        self.wind = wind_at(a.wind) if a.wind is not None else None

    def piece(self, name, source=None):
        source = source or self.new
        k = (source.ref, name)
        if k not in self.pieces:
            self.pieces[k] = Piece(source, name)
        return self.pieces[k]

    def shot(self, items, cam, L, wall=None, ground=None, push=None):
        c = contact(self.R, items) if (ground or self.a.ground) != "none" else None
        rgb, mask, leaf = self.R.render(items + surroundings(ground or self.a.ground, wall, self.new), cam, L, contact=c, wind=self.wind, push=push)
        if c:
            c[0].release()
        return rgb, mask

    def tiles(self, name, L, source=None, like=None):
        """[(label, camera distance, rgb, mask)] of one piece in one light: distances, then sides, then from above. like = the piece whose size sets the cameras."""
        a, p = self.a, self.piece(name, source)
        q = like or p
        wall = a.wall if a.wall is not None else AUTO_WALL.get(q.name)
        if wall is not None and wall < 0:                                        # --wall without a number: behind the plant
            wall = float(q.levels[0].hi[2]) + 0.15
        jobs = [(d, a.yaw, 0.0, False) for d in a.dist]
        if wall is None:
            jobs += [(a.dist[0], a.yaw + 360.0 * k / a.turn, 0.0, False) for k in range(1, a.turn)]
        else:
            jobs += [(a.dist[0], a.yaw, -60.0 + 120.0 * k / max(1, a.turn - 2), False) for k in range(a.turn - 1)]
        jobs += [(0, a.yaw, 0.0, True)] if a.top else []
        lo, hi = q.levels[0].lo, q.levels[0].hi
        for d, yaw, side, top in jobs:
            edge = 0.0 if a.axis else q.edge(yaw)
            cam = look_from_above(lo, hi, a.fov) if top else look_at(lo, hi, d, a.height, a.fov, edge)
            if side:
                cam = G.Camera((-math.sin(math.radians(side)) * (edge + d), a.height, -math.cos(math.radians(side)) * (edge + d)), side, cam.pitch, a.fov)
            lod = 0 if top and a.lod == "auto" else p.level(a.lod, d + edge)
            it = G.Item(p.levels[lod], p.source, [[0, 0, 0, 180 + yaw, 1]])
            push = (0.0, 0.0, -(q.edge(yaw) + a.push), 1.0) if a.push is not None else None
            rgb, mask = self.shot([it], cam, L, wall, push=push)
            what = "from above" if top else "%g m" % d + (", turned %g" % yaw if yaw else "") + (", %g from the side" % side if side else "")
            yield "%s LOD%d" % (what, lod), d, rgb, mask, p.levels[lod].tris


def ref_name(r):
    return "origin/main" if r == "main" else r


def wind_at(t, strength=1.0):
    """IwWind.At"""
    b = 0.5 + 0.32 * math.sin(t * 0.27) + 0.18 * math.sin(t * 0.61 + 1.7)
    a = 0.6 + 0.35 * math.sin(t * 0.05)
    return -math.cos(a), math.sin(a), strength * (0.25 + 0.75 * b * b), t


# ---------------------------------------------------------------- what to do

def do_sheet(B, names, lights, out):
    a, rows = B.a, []
    for name in names:
        new = B.piece(name)
        for ln in lights:
            L = make_light(ln, a.light_turn)
            sides = [("new" if a.ref else "", list(B.tiles(name, L)))]
            old_name = a.ref_piece or name
            if a.ref:
                if B.old.exists("%s/%s.fbx" % (G.KIT_DIR, old_name)):
                    sides.append((a.ref, list(B.tiles(old_name, L, B.old, like=new))))
                else:
                    print("bench: %s has no %s (use --ref-piece)" % (a.ref, old_name))
            means = {}
            crops = [crop([t[k][3] for _, t in sides], B.size) if a.zoom else (0, 0, *B.size, 1) for k in range(len(sides[0][1]))]
            for tag, tiles in sides:
                for f in B.filters:
                    row = []
                    for k, (what, d, rgb, mask, tris) in enumerate(tiles):
                        img = finish(rgb, L, f)
                        m = measure(img, mask)
                        n = old_name if tag == a.ref and tag else name
                        row.append(label(cut(img, crops[k]), "%s%s  %s  %s  %d tris%s%s" % (n, " " + tag if tag else "", ln, what, tris, "" if f else "  no filter", "  x%d" % crops[k][4] if crops[k][4] > 1 else "")))
                        if m:
                            note = ""
                            if tag == "new":
                                means[(k, f)] = m
                            elif tag and (k, f) in means:
                                note = "  new : old brightness %.2f, area %.2f" % (means[(k, f)][0] / max(m[0], 0.1), means[(k, f)][2] / max(m[2], 1e-6))
                            print("%-24s %-6s %-10s %-22s luma %5.1f  rgb %3.0f %3.0f %3.0f  covers %5.2f %%%s%s" % (n, tag, ln, what, m[0], *m[1], m[2] * 100, "" if f else "  (no filter)", note))
                        if a.tiles:
                            os.makedirs(a.tiles, exist_ok=True)
                            from PIL import Image
                            Image.fromarray(img).save(os.path.join(a.tiles, "%s%s_%s_%02d%s.png" % (n, "_" + tag.replace("/", "-") if tag else "", ln.replace("@", "_").replace(",", "_"), k, "" if f else "_plain")))
                    rows.append(row)
    if all(len(r) == 1 for r in rows):                                          # one view: the lights (and main, and the filter) stand side by side
        n = len(rows) // len(names)
        rows = [[r[0] for r in rows[k:k + n]] for k in range(0, len(rows), n)]
    sheet(rows, out, a.sheet_width)


def do_blind(B, names, lights, folder, seed):
    """One picture per pair: left and right are A and B. Which is which stands only in the key."""
    from PIL import Image
    a, rng, key, n = B.a, random.Random(int(seed)), [], 0
    os.makedirs(folder, exist_ok=True)
    pairs = []
    for name in names:
        old = a.ref_piece or name
        for ln in lights:
            L = make_light(ln, a.light_turn)
            for (what, d, x, _, _), (_, _, y, _, _) in zip(B.tiles(name, L), B.tiles(old, L, B.old, like=B.piece(name))):
                pairs.append((name, ln, what, finish(x, L, B.filters[0]), finish(y, L, B.filters[0])))
    rng.shuffle(pairs)
    for name, ln, what, x, y in pairs:
        n += 1
        new_left = rng.random() < 0.5
        l, r = (x, y) if new_left else (y, x)
        Image.fromarray(np.concatenate([l, np.zeros((l.shape[0], 12, 3), np.uint8), r], 1)).save(os.path.join(folder, "pair_%02d.png" % n))
        key.append({"pair": n, "new_is": "left" if new_left else "right", "piece": name, "light": ln, "view": what})
    p = os.path.join(WORK, "keys", "%s_%s.json" % (os.path.basename(os.path.abspath(folder)), seed))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"seed": int(seed), "ref": a.ref, "pairs": key}, f, indent=1)
    print("bench: %d pairs in %s (each: left | right)" % (n, folder))


def do_lods(B, names, lights, out):
    a, rows = B.a, []
    for name in names:
        p = B.piece(name)
        if len(p.levels) < 2:
            print("%s has one level" % name)
            continue
        lo, hi = p.levels[0].lo, p.levels[0].hi
        for ln in lights:
            L = make_light(ln, a.light_turn)
            for k, d in enumerate(p.change):
                if d <= 0 or d > 1e8:
                    print("%s: no distance for LOD%d -> LOD%d" % (name, k, k + 1))
                    continue
                cam, row, got = look_at(lo, hi, d, a.height, a.fov, 0.0), [], []
                for lod in (k, k + 1):
                    rgb, mask = B.shot([G.Item(p.levels[lod], p.source, [[0, 0, 0, 180 + a.yaw, 1]])], cam, L)
                    img = finish(rgb, L, B.filters[0])
                    got.append((measure(G.plain(rgb, L.state), mask), mask > 0.5, img))
                c = crop([g[1] for g in got], B.size, 20)
                for lod, (m, _, img) in zip((k, k + 1), got):
                    row.append(label(cut(img, c), "%s LOD%d  %d tris  %s  %.0f m%s" % (name, lod, p.levels[lod].tris, ln, d, "  x%d" % c[4] if c[4] > 1 else "")))
                rows.append(row)
                (m0, a0, _), (m1, a1, _) = got
                if m0 and m1:
                    print("%-24s %-10s LOD%d -> LOD%d at %5.1f m  tris %6d -> %5d  luma %5.1f -> %5.1f (%+.0f %%)  covers %.2f -> %.2f %% (%+.0f %%)  outline shared %.0f %%" % (
                        name, ln, k, k + 1, d, p.levels[k].tris, p.levels[k + 1].tris, m0[0], m1[0], 100 * (m1[0] / max(m0[0], 0.1) - 1), 100 * a0.mean(), 100 * a1.mean(),
                        100 * (a1.sum() / max(a0.sum(), 1) - 1), 100 * (a0 & a1).sum() / max((a0 | a1).sum(), 1)))
    if rows:
        sheet(rows, out, a.sheet_width)


def do_stats(B, names):
    a, L = B.a, make_light("evening")
    for name in names:
        for src in [B.new] + ([B.old] if B.old else []):
            n = (a.ref_piece or name) if src.ref else name
            if not src.exists("%s/%s.fbx" % (G.KIT_DIR, n)):
                continue
            p = B.piece(n, src)
            print("%s%s  h %.2f m  r %.2f m" % (n, " (%s)" % a.ref if src.ref else "", p.levels[0].hi[1], float(np.hypot(p.levels[0].v["pos"][:, 0], p.levels[0].v["pos"][:, 2]).max())))
            reg = B.R.registry(src)
            for k, m in enumerate(p.levels):
                print("  LOD%d %6d triangles, %6d vertices%s: %s" % (k, m.tris, len(m.v), "" if k >= len(p.change) or p.change[k] > 1e8 else ", up to %.0f m" % p.change[k],
                                                                    ", ".join("%s %d" % (q[0], q[2] // 3) for q in m.parts)))
            for mat, first, cnt in p.levels[0].parts:
                e = reg.get(mat) or {}
                if not e.get("albedo"):
                    continue
                t = B.R.texture(src, e["albedo"])
                if t is None:
                    continue
                tri = p.levels[0].v[p.levels[0].i[first:first + cnt].reshape(-1, 3)]
                P, U = tri["pos"].astype(float), tri["uv"].astype(float) * np.array(e.get("tiling") or (1, 1), float)
                area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
                ua = np.abs((U[:, 1, 0] - U[:, 0, 0]) * (U[:, 2, 1] - U[:, 0, 1]) - (U[:, 2, 0] - U[:, 0, 0]) * (U[:, 1, 1] - U[:, 0, 1])) / 2 * t.width * t.height
                ok = area > 1e-9
                dens = np.sqrt(ua[ok] / area[ok])
                o = np.argsort(dens)
                cum = np.cumsum(area[ok][o]) / area[ok].sum()
                lo_, mid, hi_ = (dens[o][min(np.searchsorted(cum, q), len(o) - 1)] for q in (0.1, 0.5, 0.9))
                print("  %-28s %5.0f texture pixels per metre (%.0f to %.0f): %s per screen pixel at 1080p" % (mat, mid, lo_, hi_, ", ".join("%.2f at %g m" % (mid * d / 935.0, d) for d in a.dist)))
            for d in a.dist:
                lod = p.level(a.lod, d)
                cam = look_at(p.levels[0].lo, p.levels[0].hi, d, a.height, a.fov, p.edge(a.yaw))
                seen, drawn = B.R.layers([G.Item(p.levels[lod], src, [[0, 0, 0, 180 + a.yaw, 1]])], cam, L)
                q, r = seen > 0, drawn > 0
                if q.any():
                    print("  %5.1f m LOD%d: %.1f layers over a covered pixel, %.1f drawn over a touched one, %.0f %% of the drawn pixels are empty" % (
                        d, lod, seen[q].mean(), drawn[r].mean(), 100 * (1 - seen.sum() / drawn.sum())))


def group_items(B, rows):
    by, lo, hi = {}, np.full(3, np.inf), np.full(3, -np.inf)
    for r in rows:
        src = G.Source(ref_name(r["source"])) if r.get("source") else B.new
        if r.get("source") and B.old and B.old.ref == src.ref:
            src = B.old
        by.setdefault((src.ref, r["piece"]), (src, []))[1].append([r.get("x", 0.0), r.get("y") or 0.0, r.get("z", 0.0), r.get("yaw", 180.0), r.get("scale", 1.0)])
    for (_, name), (src, places) in by.items():
        a, b = G.Item(B.piece(name, src).levels[0], src, places).bounds()
        lo, hi = np.minimum(lo, a), np.maximum(hi, b)
    return by, lo, hi


def do_group(B, rows, lights, out, wall=None, ground=None, cams=None, title="group"):
    a = B.a
    by, lo, hi = group_items(B, rows)
    if wall is not None and wall < 0:
        wall = float(hi[2]) + 0.15
    sheet_rows = []
    views = [("cam %d" % k, G.Camera(c["pos"], c.get("yaw", 0.0), c.get("pitch", 0.0), c.get("fov", a.fov))) for k, c in enumerate(cams or [])]
    if not views:
        views = [("%g m" % d, look_at(lo, hi, d, a.height, a.fov, -float(lo[2]))) for d in a.dist]
        if a.top:
            views.append(("from above", look_from_above(lo, hi, a.fov)))
    for ln in lights:
        L = make_light(ln, a.light_turn)
        rows_ = {f: [] for f in B.filters}
        for what, cam in views:
            items, tris = [], 0
            for (_, name), (src, places) in by.items():
                p, lv = B.piece(name, src), {}
                for q in places:
                    lv.setdefault(p.level(a.lod, float(np.hypot(q[0] - cam.pos[0], q[2] - cam.pos[2]))), []).append(q)
                for k, qs in lv.items():
                    items.append(G.Item(p.levels[k], src, qs))
                    tris += p.levels[k].tris * len(qs)
            t = time.time()
            rgb, mask = B.shot(items, cam, L, wall, ground, push=(cam.pos[0], 0.0, cam.pos[2] + 0.2, 1.0) if a.push is not None else None)
            for f in B.filters:
                img = finish(rgb, L, f)
                m = measure(img, mask)
                rows_[f].append(label(img, "%s  %s  %s  %d tris" % (title, ln, what, tris)))
                if m:
                    print("%-24s %-10s %-12s luma %5.1f  rgb %3.0f %3.0f %3.0f  covers %5.2f %%  %d triangles  %.1f s" % (title, ln, what, m[0], *m[1], m[2] * 100, tris, time.time() - t))
        sheet_rows += [rows_[f] for f in B.filters]
    sheet(sheet_rows, out, a.sheet_width)


def grid_rows(names, nx, nz, pitch):
    rng = random.Random("bench grid")
    return [{"piece": names[(i + j * nx) % len(names)], "x": round((i - (nx - 1) / 2 + rng.uniform(-0.12, 0.12)) * pitch, 3), "z": round((j + rng.uniform(-0.12, 0.12)) * pitch, 3),
             "yaw": rng.uniform(0, 360), "scale": rng.uniform(0.92, 1.08)} for j in range(nz) for i in range(nx)]


def expand(names):
    have = [f[:-4] for f in os.listdir(os.path.join(G.REPO, G.KIT_DIR)) if f.endswith(".fbx")]
    out = []
    for n in names:
        hit = sorted(fnmatch.filter(have, n))
        if not hit:
            raise SystemExit("bench: no kit piece %s" % n)
        out += [h for h in hit if h not in out]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog="The head of the file is the manual.")
    ap.add_argument("--pieces", default="", help="comma list of kit names, wildcards allowed")
    ap.add_argument("--light", default="day,evening,lamp")
    ap.add_argument("--light-turn", type=float, default=0.0)
    ap.add_argument("--dist", default="1.5,4,12")
    ap.add_argument("--axis", action="store_true")
    ap.add_argument("--height", type=float, default=1.56)
    ap.add_argument("--yaw", type=float, default=0.0)
    ap.add_argument("--turn", type=int, default=1)
    ap.add_argument("--top", action="store_true")
    ap.add_argument("--zoom", action="store_true")
    ap.add_argument("--fov", type=float, default=60.0)
    ap.add_argument("--lod", default="auto")
    ap.add_argument("--ground", default="soil", choices=[*GROUNDS, "none"])
    ap.add_argument("--wall", type=float, nargs="?", const=-1.0)
    ap.add_argument("--wind", type=float)
    ap.add_argument("--push", type=float, nargs="?", const=0.4)
    ap.add_argument("--filter", action="store_true", help="on by default")
    ap.add_argument("--no-filter", action="store_true")
    ap.add_argument("--both", action="store_true")
    ap.add_argument("--ref")
    ap.add_argument("--ref-piece")
    ap.add_argument("--blind", nargs=2, metavar=("DIR", "SEED"))
    ap.add_argument("--lods", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--scene")
    ap.add_argument("--grid", nargs=3, type=float, metavar=("NX", "NZ", "PITCH"))
    ap.add_argument("--world", metavar="VIEW")
    ap.add_argument("--swap", help="with --world: Tree_Weeds=Plant_Dokudami,... another piece in the places of a piece")
    ap.add_argument("--engine", action="store_true", help="with --world: the committed picture of the engine beside it")
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--msaa", type=int, default=4)
    ap.add_argument("--sheet-width", type=int, default=1920)
    ap.add_argument("--tiles", metavar="DIR", help="also every tile as a file of its own")
    ap.add_argument("--out")
    a = ap.parse_args()
    a.dist = [float(d) for d in a.dist.split(",")]
    lights = []
    for part in a.light.split(","):                                             # evening@33.8,77.8 holds a comma of its own
        if lights and "@" in lights[-1] and "," not in lights[-1].split("@")[1]:
            lights[-1] += "," + part
        else:
            lights.append(part)
    for ln in lights:
        if ln.partition("@")[0] not in LIGHTS:
            ap.error("no light %s; one of %s" % (ln, ", ".join(LIGHTS)))
    if a.blind and not a.ref:
        a.ref = "main"
    names = expand([p for p in a.pieces.split(",") if p]) if a.pieces else []
    t = time.time()
    if a.world:
        import bench_world
        return bench_world.main(a, lights)
    if not names and not a.scene:
        ap.error("--pieces, --scene or --world")
    B = Bench(a)
    out = a.out or os.path.join(WORK, "out", (names[0] + ("_and_%d" % (len(names) - 1) if len(names) > 1 else "") if names else os.path.splitext(os.path.basename(a.scene))[0]) +
                                ("_lods" if a.lods else "_grid" if a.grid else "") + ".png")
    if a.scene:
        with open(a.scene, encoding="utf-8") as f:
            s = json.load(f)
        s = {"pieces": s} if isinstance(s, list) else s
        do_group(B, s["pieces"], lights, out, s.get("wall", a.wall), s.get("ground"), s.get("cams"), os.path.splitext(os.path.basename(a.scene))[0])
    elif a.grid:
        do_group(B, grid_rows(names, int(a.grid[0]), int(a.grid[1]), a.grid[2]), lights, out, a.wall, title="%d x %d" % (a.grid[0], a.grid[1]))
    elif a.stats:
        do_stats(B, names)
    elif a.lods:
        do_lods(B, names, lights, out)
    elif a.blind:
        do_blind(B, names, lights, *a.blind)
    else:
        do_sheet(B, names, lights, out)
    print("bench: %.1f s" % (time.time() - t))


if __name__ == "__main__":
    main()
