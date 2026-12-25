#!/usr/bin/env python3
"""bench_world.py - the fixed views of the built town, without Unity: called by `bench.py --world <view>` (the manual is there).

What stands in the picture: every chunk of Art/World, the props and plants of the layout and the plants of Layout/plants/*.json, placed as IwWorldBuilder does it (ground snap, kind_to_kit,
variants.json, Prop_Instances.json with its material swaps, levels by distance). People, traffic, trains and small life are not there.
Light: plants and props take the light probes of the baked town at their middle, as in the game, and the plants with uneven light a volume (plant_light.py). Walls and ground have lightmaps in the game; here they take the same probes from a grid of
1.4 m round the view, so pools of lamps are softer than in the game. By day the sun with two shadow maps; the few lamps that shine at run time (layout
`mixed`: rail road, plaza lanterns, willow) throw no shadows here. Probes come from the last bake: a plant moved to a place without probes takes what the neighbours have.
"""
import glob
import json
import math
import os
import sys
import time

import bench_gl as G
import numpy as np
import plant_light
import variants

LAYOUT = "Assets/Iwatsuki/Layout/iwatsuki_layout.json"
PLACES = "Assets/Iwatsuki/Layout/plants"
TIMES = ("evening", "night", "day")
VIEWS = os.path.join(G.REPO, "Design/FullReview/graphics/views")
NO_COLLIDER = ("wire", "cable", "leaves", "leaf", "foliage", "canopy", "decal", "marking", "weed", "trees", "detail")                    # IwWorldConfig.NoColliderTokens
DAY_OFF = ("IW_Lamp_LED", "IW_Lamp_Lantern", "IW_Light_", "IW_Window_Lit", "IW_Bldg_Facade", "IW_Bldg_SignSpot")                          # IwWorldConfig.DayNoEmissionPrefixes
DARK = ("IW_Window_LitWarm", "IW_Window_LitWarmEve", "IW_Window_LitCool", "IW_Window_LitCoolEve", "IW_Window_LitNight")                  # IwWorldConfig.DayDarkWindows
OVERLAYS = ("Iwatsuki/Window Rim", "Iwatsuki/WallMark")                                                                                   # light and stains laid over a wall: left out
METRES = (9.0, 24.0, 70.0)
LEVELS = ("_near", "_mid", "_away")                                                                                                       # IwWorldBuilder.PlantLods.cs
VOLUMES = True                                                                                                                            # plants with uneven light have a volume of their own
FAR = {"kit": 130.0, "small": 45.0}                                                                                                       # metres: kit pieces, those under 1.2 m


def views(spec, when):
    """[(name, Camera)] of a name (with *), "all", x,y,z,yaw,pitch or a JSON entry; several with ; between them (the town is read once)."""
    if ";" in spec:
        return [v for q in spec.split(";") if q.strip() for v in views(q.strip(), when)]
    if spec.lstrip().startswith("{"):
        rows = [json.loads(spec)]
    elif spec.count(",") >= 3:
        v = [float(q) for q in spec.split(",")]
        rows = [{"name": "at %g %g" % (v[0], v[2]), "pos": v[:3], "yaw": v[3], "pitch": v[4] if len(v) > 4 else 0.0}]
    else:
        import fnmatch
        rows = []
        for f in sorted(glob.glob(os.path.join(VIEWS, "*_%s.json" % when))):
            with open(f, encoding="utf-8") as h:
                rows += [r for r in json.load(h) if "pos" in r and fnmatch.fnmatch(r["name"], "gr_*" if spec == "all" else spec) and r["name"] not in {q["name"] for q in rows}]
    return [(r.get("name", "view"), G.Camera(r["pos"], r.get("yaw", 0.0), r.get("pitch", 0.0), r.get("fov", 60.0))) for r in rows]


class Town:
    def __init__(self, source, swap=None):
        self.source, self.swap = source, swap or {}
        self.L = json.loads(source.read(LAYOUT))
        nat = json.loads(source.read(G.MAT_DIR + "/nature_baked_ids.json"))
        self.kinds, self.kit, self.cells = dict(nat["kind_to_kit"]), dict(nat["kit"]), dict(nat.get("chunks", {}))
        for f in source.listdir("Tools/world/plants/kit"):
            if f.endswith(".json"):
                d = json.loads(source.read("Tools/world/plants/kit/" + f))
                self.kinds.update(d.get("kind_to_kit", {}))
                self.kit.update(d.get("kit", {}))
                self.cells.update(d.get("chunks", {}))
        self.baked = set(nat["baked_ids"])
        self.files = {f[:-4] for f in source.listdir(G.KIT_DIR) if f.endswith(".fbx")}
        self.chunks, self.have = [], {}
        for f in source.listdir(G.WORLD_DIR):
            if f.endswith(".fbx"):
                for m in G.load_fbx(source, G.WORLD_DIR + "/" + f):
                    m.file, m.level = f[:-4], next((k for k, e in enumerate(LEVELS) if m.name.endswith(e)), None)
                    m.cell = m.name if m.level is None else m.name[:-len(LEVELS[m.level])]
                    self.chunks.append(m)
                    if m.level is not None:
                        self.have.setdefault((m.file, m.cell), []).append(m.level)
        for q in self.have.values():
            q.sort()
        self._pieces, self._ground = {}, None
        p = G.KIT_DIR + "/Prop_Instances.json"
        self.own = json.loads(source.read(p)).get("instances", {}) if source.exists(p) else {}
        self.lost = set()

    def ends(self, m):
        """{level: metres from the edge of the cell at which it ends, 0 = never} of the cell of this mesh; a level that is missing is bridged by the one before it (IwWorldBuilder.PlantLods.cs, SetPlantLevel)."""
        far, have = (self.cells.get(m.file) or {}).get("lod_metres") or METRES, self.have[m.file, m.cell]
        return dict(zip(have, [far[min(k - 1, len(far) - 1)] for k in have[1:]] + [far[-1]]))

    def piece(self, name):
        if name not in self._pieces:
            self._pieces[name] = G.load_piece(self.source, name)
        return self._pieces[name]

    def find(self, kit, variant):
        """IwWorldBuilder.FindKit"""
        if kit in self.files:
            return kit
        vs = sorted(k for k in self.files if k.startswith(kit + "_"))
        return vs[abs(int(variant)) % len(vs)] if vs else None

    def placed(self):
        """[(id, piece, x, y or None, z, facing, scale, swaps, snap)] of everything in the layout and the places files. What stands at one time of day only (Layout/plants/night/*.json)
        has it in front of its id: "night/Plant_GourdFlowers_000" (at_time)."""
        out = []
        for p in self.L["props"]:
            own = self.own.get(p["id"]) or {}
            k = os.path.splitext(os.path.basename(own["fbx"]))[0] if own.get("fbx") else None
            k = k if k in self.files else self.find(p["kit"], p.get("variant", 0))
            if k is None:
                self.lost.add(p["kit"])
                continue
            out.append((p["id"], k, *p["pos"], p.get("facing", 0.0), 1.0, own.get("materials") or {}, True))
        varied = variants.table(self.source.read, self.source.exists)                      # no twins side by side; main has no such file
        for v in self.L["vegetation"]:
            k = self.kinds.get(v["kind"])
            if v["id"] in self.baked or not k or not k.get("pieces"):
                continue
            n, turn, size = varied.get(v["id"], ("", 0.0, 1.0))
            if n not in k["pieces"]:
                n, turn, size = k["pieces"][int(v.get("variant", 0)) % len(k["pieces"])], 0.0, 1.0
            s = v["height"] * size / self.kit[n]["model_height"] if v.get("height") and n in self.kit else 1.0
            if "scale_clamp" in k:
                s = min(max(s, k["scale_clamp"][0]), k["scale_clamp"][1])
            out.append((v["id"], self.swap.get(n, n), v["pos"][0], 0.0, v["pos"][1], v.get("facing", 0.0) + turn, s, {}, True))
        for f in self.source.listdir(PLACES) + [t + "/" + f for t in TIMES for f in self.source.listdir(PLACES + "/" + t)]:
            if f.endswith(".json") and f != variants.NAME:
                only = f[:f.rfind("/") + 1]
                for p in json.loads(self.source.read(PLACES + "/" + f)).get("pieces", []):
                    for k, row in enumerate(p["at"]):
                        x, y, z, yaw, s = (list(row) + [0.0, 1.0][len(row) - 3:])[:5]
                        out.append(("%s%s_%03d" % (only, p["piece"], k), self.swap.get(p["piece"], p["piece"]), x, 0.0 if y is None else y, z, yaw, s, {}, y is None))
        return out

    def ground(self, x, z, y, wide=False):
        """IwWorldBuilder.SnapY: the highest upward face of the chunks within -0.15 / +0.25 m of y; wide (plants of the places files) also the mound."""
        if self._ground is None:
            t = []
            for m in self.chunks:
                low = m.name.lower()
                if any(q in low for q in NO_COLLIDER):
                    continue
                p = m.v["pos"][m.i.reshape(-1, 3)]
                n = np.cross(p[:, 2] - p[:, 0], p[:, 1] - p[:, 0])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                q = (np.abs(n[:, 1]) > 0.5) & (p[:, :, 1].min(1) < (14.0 if low.startswith("nature_mound") else 0.8)) & (p[:, :, 1].max(1) > -0.3)
                t.append(np.concatenate([p[q], np.full((int(q.sum()), 1, 3), 1.0 if low.startswith("nature_mound") else 0.0)], 1))
            self._ground = np.concatenate(t).astype(float)
            self._box = self._ground[:, :3, [0, 2]].min(1), self._ground[:, :3, [0, 2]].max(1)
        a, b = self._box
        q = self._ground[(a[:, 0] <= x) & (b[:, 0] >= x) & (a[:, 1] <= z) & (b[:, 1] >= z)]
        if not len(q):
            return y
        e0, e1, d = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], np.array((x, 0, z)) - q[:, 0]
        det = e0[:, 0] * e1[:, 2] - e0[:, 2] * e1[:, 0]
        det = np.where(np.abs(det) < 1e-12, 1e-12, det)
        u, v = (d[:, 0] * e1[:, 2] - d[:, 2] * e1[:, 0]) / det, (e0[:, 0] * d[:, 2] - e0[:, 2] * d[:, 0]) / det
        ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        h, mound = (q[:, 0, 1] + u * e0[:, 1] + v * e1[:, 1])[ok], q[ok, 3, 0] > 0
        if wide and mound.any() and h[mound].max() > 0.25:
            return float(h[mound].max())
        h = h[(h >= y - 0.15) & (h <= y + 0.25)]
        return float(h.max()) if len(h) else y


def at_time(pid, when):
    """Does the thing with this id (Town.placed) stand in the scene of this time of day?"""
    return "/" not in pid or pid.split("/")[0] == when


def day_names(when):
    """The materials of the time of day: night windows; by day lamps and windows without light."""
    def rename(name, reg):
        if when == "night" and name + "_Night" in reg:
            return name + "_Night"
        if when == "day" and name.startswith(DAY_OFF):
            if name in DARK and "IW_Window_Dark" in reg:
                return "IW_Window_Dark"
            if name + "_dayoff" not in reg and name in reg:
                reg[name + "_dayoff"] = {**reg[name], "emission": None, "emissionTex": None}
            return name + "_dayoff"
        return name
    return rename


def in_view(cam, aspect, lo, hi, reach=900.0):
    """Can a box be in the picture? (planes of the picture against the corner that lies furthest inside)"""
    r, u, f = cam.axes()
    t = math.tan(math.radians(cam.fov) / 2)
    for n in (f, r + f * t * aspect, -r + f * t * aspect, u + f * t, -u + f * t):
        if np.where(n > 0, hi, lo) @ n - cam.pos @ n < 0:
            return False
    return float(np.linalg.norm(np.maximum(0, np.maximum(lo - cam.pos, cam.pos - hi)))) < reach


def light_volume(R, P, lo, hi, n):
    """The LightProbeProxyVolume of one plant."""
    g = np.stack(np.meshgrid(*[(np.arange(k) + 0.5) / k for k in n], indexing="ij"), -1).reshape(-1, 3) * (hi - lo) + lo
    return pictures(R, P.at(g).reshape(*n, 3, 9), n), lo, hi - lo


def pictures(R, sh, n):
    tx = []
    for k in range(3):
        a = np.stack([sh[..., k, 3], sh[..., k, 1], sh[..., k, 2], sh[..., k, 0] - sh[..., k, 6]], -1).transpose(2, 1, 0, 3).astype("f4")
        t = R.ctx.texture3d(n, 4, a.tobytes(), dtype="f4")
        t.filter = (R.gl.LINEAR, R.gl.LINEAR)
        t.repeat_x = t.repeat_y = t.repeat_z = False
        tx.append(t)
    return tx


def volume(R, P, cam, size=(90.0, 22.0, 90.0), step=1.4):
    """Probe light of the air round the view as three pictures with depth (the L2 part of the probes is left out, as in a LightProbeProxyVolume)."""
    _, _, f = cam.axes()
    n = [int(math.ceil(s / step)) for s in size]
    c = cam.pos + np.array((f[0], 0, f[2])) * 30.0
    lo = np.array((c[0] - n[0] * step / 2, cam.pos[1] - 1.9, c[2] - n[2] * step / 2))
    g = np.stack(np.meshgrid(*[(np.arange(k) + 0.5) * step for k in n], indexing="ij"), -1).reshape(-1, 3) + lo
    return pictures(R, P.at(g).reshape(*n, 3, 9), n), lo, np.array(n) * step


def lamps(town, cam, when):
    """The few lamps that shine at run time (layout `mixed`; the others are in the probes): IwWorldBuilder.LampKind, BuildLamps."""
    if when == "day":
        return []
    scale = {"pole": (2.3, 1.0), "lane": (2.5, 1.0), "lantern": (1.7, 1.05), "small": (1.1, 0.6)}                       # IwWorldConfig Evening, Night
    out = []
    for q in town.L["lamps"]:
        pos = np.array(q["pos"], float)
        if not q.get("mixed") or math.hypot(pos[0] - cam.pos[0], pos[2] - cam.pos[2]) > 70.0:
            continue
        a = math.radians(q["facing"])
        f, col = np.array((math.sin(a), 0.0, math.cos(a))), (0.91, 0.55, 0.35) if q["color"] == "warm" else (0.86, 0.93, 1.00)
        if q["kind"] == "ground_spot":
            kind, angle, tilt, col = "small", 124.0, 90.0 + q.get("aim", 62.0), (1.00, 0.66, 0.38)
        elif q["kind"] in ("pole_arm", "plain_pole", "wall"):
            kind, angle, tilt = ("lane", 96.0, 10.0) if pos[1] < 6.0 else ("pole", 74.0, 10.0)
            pos = pos - (0.0, 0.12, 0.0)
        else:
            kind, angle, tilt = "lantern", 86.0, 0.0
            pos = pos + f * 0.55 - (0.0, 0.32, 0.0)
        h = 2166136261                                                                                                   # Hash01, LampVariation
        for c in q["id"].encode():
            h = ((h ^ c) * 16777619) & 0xFFFFFFFF
        h ^= h >> 15
        h = (h * 0x2C1B3C6D) & 0xFFFFFFFF
        h ^= h >> 12
        power = q["intensity"] * scale[kind][when == "night"] * (0.88 + 0.24 * (h & 0xFFFFFF) / 0x1000000) * 1.8        # MixedCoreBoost
        t = math.radians(tilt)
        out.append((math.hypot(pos[0] - cam.pos[0], pos[2] - cam.pos[2]), pos, q["range"], f * math.sin(t) - np.array((0.0, math.cos(t), 0.0)), math.cos(math.radians(angle / 2)),
                    [c * power for c in col], math.cos(math.radians(angle * 0.15))))
    return [q[1:] for q in sorted(out, key=lambda q: q[0])[:4]]


def scene(town, cam, aspect, when, P, R):
    """(items, light, [(id, piece, item)] of the plants whose mask is its number / 255)."""
    L = G.Light(P.at([cam.pos])[0], when, sun=when == "day", volume=volume(R, P, cam))
    L.lamps = lamps(town, cam, when)
    near = np.array((60.0, 40.0, 60.0))
    items, plants = [], []
    for m in town.chunks:
        if m.level is not None:                                                 # cells of plants with up to three levels
            d = float(np.linalg.norm((np.maximum(m.lo, np.minimum(m.hi, cam.pos)) - cam.pos)[[0, 2]]))
            if m.level != next((k for k, e in town.ends(m).items() if d <= e or e <= 0), None):
                continue
        seen = in_view(cam, aspect, m.lo, m.hi)
        cast = when == "day" and bool((m.lo < cam.pos + near).all() and (m.hi > cam.pos - near).all())
        if seen or cast:
            low = m.name.startswith(("Streets_Ground", "Streets_Roads", "Nature_Ground"))
            items.append(G.Item(m, town.source, [[0, 0, 0, 180, 1]], mask=0.0, ground=low, seen=seen, shadow=cast and not low))
    rows = []
    for row in town.placed():
        d = math.hypot(row[2] - cam.pos[0], row[4] - cam.pos[2])
        if d < FAR["kit"] and at_time(row[0], when):
            rows.append((d, row))
    for d, (pid, name, x, y, z, facing, s, swaps, snap) in sorted(rows, key=lambda q: q[0]):
        if name not in town.files:
            town.lost.add(name)
            continue
        lv = town.piece(name)
        if d > FAR["small"] and lv[0].hi[1] * s < 1.2:
            continue
        metres = (town.kit.get(name) or {}).get("lod_metres") or [lv[0].hi[1] / (2 * math.tan(math.radians(30)) * 0.11)] * (len(lv) - 1)
        if len(metres) >= len(lv) and 0 < metres[len(lv) - 1] * s < d:
            continue
        k = sum(1 for q in metres[:len(lv) - 1] if d > q * s > 0)
        it = G.Item(lv[k], town.source, [[x, y, z, facing, s]], swaps=swaps, shadow=when == "day" and d < 60.0)
        lo, hi = it.bounds()
        it.seen = in_view(cam, aspect, lo - 0.3, hi + 0.3)
        if not it.seen and (when != "day" or d > 40.0):
            continue
        if snap:
            up = town.ground(x, z, y, wide=not pid.startswith(("pr_", "v_"))) - y
            it.inst[0, 1] += up
            lo[1] += up
            hi[1] += up
        it.light = (lo + hi) / 2
        it.mask = 0.0
        if name.startswith(("Tree_", "Plant_")) and it.seen:
            plants.append((pid, name, it))
            it.mask = min(len(plants), 254) / 255
        items.append(it)
    own, many = [it for it in items if it.light is not None], {}
    if VOLUMES and town.source.ref is None and plants:
        boxes = [q[2].bounds() for q in plants]
        middle = [(lo + hi) / 2 for lo, hi in boxes]
        for m, (_, _, it) in zip(middle, plants):
            m[1] = max(m[1], it.inst[0, 1] + 0.45 * it.inst[0, 3])                                    # LightAnchor
        judged = plant_light.judge(P, boxes, middle, [it.inst[0, 1] for _, _, it in plants])
        for (_, _, it), e in zip(plants, judged):
            it.light = e["anchor"]
            if e["volume"]:
                many[id(it)] = light_volume(R, P, *e["volume"])
    if own:
        for it, sh in zip(own, P.at([it.light for it in own])):
            it.light = G.Light(sh, when, sun=when == "day", volume=many.get(id(it)))
            it.light.lamps = L.lamps
    return items, L, plants


def cascades(cam):
    """Two of the four shadow cascades of the game (150 m, a fifteenth and a fifth of it), each a ball round its part of the view."""
    f = cam.axes()[2]
    return [(cam.pos + f * 10.0, 11.8, 2048), (cam.pos + f * 30.0, 55.0, 4096)]


def engine_picture(name, when):
    p = glob.glob(os.path.join(G.REPO, "Captures/world/unity/Iwatsuki_%s/views/*_%s_960x540.png" % (when.capitalize(), name)))
    if not p:
        return None
    from PIL import Image
    return np.asarray(Image.open(p[0]).convert("RGB"))


def compare(eng, img, idx, plants, leaf):
    """Brightness and colour of the same pixels of the same plants in the engine's picture and in this one."""
    from scipy.ndimage import binary_erosion, gaussian_filter
    w = np.array((0.299, 0.587, 0.114))
    E, O, out = eng.astype(float), img.astype(float), []
    el, ol = gaussian_filter(E @ w, 1.5), gaussian_filter(O @ w, 1.5)
    for k, (pid, name, _) in enumerate(plants[:253], 1):
        q = binary_erosion((idx == k) & (leaf > 0.9))
        if q.sum() < 500:
            continue
        c = float(np.corrcoef(el[q], ol[q])[0, 1])
        e, o = E[q].mean(0), O[q].mean(0)
        out.append((int(q.sum()), pid, name, c, e, o, float(o @ w / max(e @ w, 0.5))))
    for n, pid, name, c, e, o, r in sorted(out, key=lambda q: -q[0])[:16]:
        print("  %-26s %-20s %6d px  alike %.2f  engine %3.0f %3.0f %3.0f  bench %3.0f %3.0f %3.0f  brightness %.2f%s" % (pid, name, n, c, *e, *o, r, "" if c > 0.35 else "  (something else stands there)"))
    return [q[-1] for q in out if q[3] > 0.35]


def main(a, lights):
    import bench as B
    when = [t for t in lights if t in G.SKY] or ["evening"]
    if a.light == "day,evening,lamp":                                           # not given
        when = ["evening"]
    size = tuple(int(v) for v in a.res.lower().split("x"))
    R = G.Renderer(size, msaa=a.msaa)
    R.limit, R.skip = 512, OVERLAYS
    t = time.time()
    swap = dict(q.split("=") for q in a.swap.split(",")) if a.swap else {}
    towns = [("", Town(G.Source(), swap))] + ([(a.ref, Town(G.Source(B.ref_name(a.ref))))] if a.ref else [])
    print("bench: town read in %.1f s" % (time.time() - t))
    rows, ratios = [], {}
    for tm in when:
        P = G.Probes(tm)
        for name, cam in views(a.world, tm):
            row = []
            eng = engine_picture(name, tm) if a.engine else None
            if a.engine and eng is None:
                print("bench: the engine has no picture of %s at %s" % (name, tm))
                continue
            for tag, town in towns:
                t = time.time()
                R.rename = day_names(tm)
                items, L, plants = scene(town, cam, size[0] / size[1], tm, P, R)
                rgb, mask, leaf = R.render(items, cam, L, wind=B.wind_at(a.wind) if a.wind is not None else None, push=(cam.pos[0], cam.pos[1] - 1.56, cam.pos[2], 1.0) if a.push is not None else None,
                                           focus=cascades(cam))
                img = B.finish(rgb, L, not a.no_filter)
                for x in [x for v in [L.volume] + [it.light.volume for it in items if it.light is not None] if v for x in v[0]]:
                    x.release()
                tris = sum(it.mesh.tris for it in items if it.seen)
                print("%s %s%s: %d plants, %d things, %.0f k triangles, mean brightness %.1f%s, pictures %.0f MB, %.1f s" % (name, tm, " " + tag if tag else "", len(plants), len(items), tris / 1000, float((img @ B.W).mean()),
                                                                                                         "" if eng is None else " (engine %.1f)" % float((eng @ B.W).mean()), R.bytes / 1e6, time.time() - t))
                row.append(B.label(img, "%s  %s%s" % (name, tm, "  " + tag if tag else "")))
                if eng is not None and eng.shape == img.shape and town is towns[-1][1]:            # the pictures show main: with --ref main its town is compared, not this one
                    ratios.setdefault(tm, []).extend(compare(eng, img, np.round(mask * 255).astype(int), plants, leaf))
                if a.tiles:
                    os.makedirs(a.tiles, exist_ok=True)
                    from PIL import Image
                    Image.fromarray(img).save(os.path.join(a.tiles, "%s_%s%s.png" % (name, tm, "_" + tag.replace("/", "-") if tag else "")))
            if eng is not None:
                row.append(B.label(eng, "%s  %s  engine" % (name, tm)))
            rows.append(row)
        for town in (q[1] for q in towns):
            if town.lost:
                print("bench: no model for " + ", ".join(sorted(town.lost)), file=sys.stderr)
    for tm, q in ratios.items():
        if q:
            print("bench: %s, %d plants: brightness here / engine: median %.2f, middle half %.2f to %.2f" % (tm, len(q), np.median(q), *np.percentile(q, (25, 75))))
    if rows:
        B.sheet(rows, a.out or os.path.join(B.WORK, "out", "world_%s_%s.png" % ("".join(c if c.isalnum() else "_" for c in a.world)[:40], "_".join(when))), a.sheet_width)
