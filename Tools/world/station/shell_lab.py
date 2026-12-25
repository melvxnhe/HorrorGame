#!/usr/bin/env python3
"""shell_lab.py - pictures of the two stations without Unity: the committed station scenes (every mesh, material and lamp, read from the .unity and .asset files)
drawn by the house lab's renderer (Tools/world/lab), with the Blender shells (shell_iwatsuki.py, shell_higashi.py) in the place of the walls and roofs made in C#.

    slot.sh /home/user/bpyvenv/bin/python Tools/world/station/shell_lab.py iwatsuki [views] [--time evening|night|both] [--old] [--side] [--filter]
        views     names of shots.json, cam:x,y,z,yaw,pitch[,fov], or a name of VIEWS below; several with commas; default: all of the station
        --old     the shell of today instead of the new one           --side    the engine's picture of today left of the new one
        --oldlamps  keeps the hall's area lights of today (else the spots under the round lamps, see relight)
        --count   triangles and draw calls of today and of the new shell per view, no picture
Pictures go to $BQ_HOME/out/p11/ (default /home/user/bq/out/p11). The scenes come from the first checkout of this repository, a worktree of the team has none.
What it cannot show: the train (a prefab), the letters of the live boards (TextMesh Pro), the moving parts. The light is traced, not baked by Unity.
"""
import argparse
import glob
import hashlib
import json
import math
import os
import pickle
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(REPO, "Tools/world/lab"), os.path.join(REPO, "Tools/world/blender")]
import scene as S  # noqa: E402  (the lab's)

OUT = os.path.join(S.HOME, "out", "p11")
SCENES = "Assets/Iwatsuki/Scenes/Station"
# what the Blender shell replaces: the mesh batches of StationBuilder.*.cs that hold walls, roofs, ceilings and columns (StationBuilder.Shell.cs: ShellBatches)
VIEWS = {
    "iwatsuki": {"plaza_left": (-14, 1.6, -70, 10, -8, 60), "plaza_right": (20, 1.6, -72, 335, -8, 60), "front_8m": (6, 1.6, -57, 345, -14, 60), "front_near": (-6.6, 1.6, -51.5, 20, -6, 60), "wall_2m": (-7.4, 1.6, -49.6, 335, 2, 60), "hall_mid": (-1.5, 9.1, -14, 10, -2, 60),
                 "hall_wall": (0.5, 9.1, -8.5, 285, 2, 60), "hall_ceiling": (0, 9.1, -20, 15, -30, 60), "hall_foot": (-2.9, 9.0, -13, 250, 25, 60), "paid_up": (9, 9.1, 3.5, 115, -14, 60), "stair_down": (18.5, 9.1, -11.1, 90, 18, 60), "canopy_up": (4.5, 2.7, -12.6, 70, -26, 60), "canopy_joint": (-6.2, 2.7, -10.2, 100, -38, 45),
                 "column_foot": (-9.3, 2.6, -9.6, 215, 32, 50), "from_track": (-30, 2.7, 5.5, 130, -10, 60), "aerial": (-55, 34, -105, 32, 17, 55), "stair_side": (9.5, 1.6, -50, 320, -12, 60), "west_foot": (0.5, 1.6, 35.2, 180, -16, 60)},
    "higashi": {"north_far": (17, 1.6, 73, 175, -8, 60), "north_side": (36, 1.6, 52, 215, -10, 60), "south_far": (45, 1.6, -45, 12, -10, 60), "gates_paid": (14, 9.1, 2, 90, 0, 60), "glassblock": (19, 9.1, 7.2, 60, 2, 60), "wing": (36, 9.1, -4, 95, 0, 60), "south_deck": (55, 9.1, -17, 330, 0, 60),
                "hall_ceiling": (12, 9.1, 6, 100, -25, 60), "canopy_up": (22, 2.7, 2.8, 250, -24, 60), "canopy_joint": (-14, 2.7, 1.0, 60, -36, 45), "column_foot": (-21.5, 2.6, 1.8, 200, 30, 50), "stair_top": (27.5, 9.1, 25.5, 0, 14, 60), "plaza_shops": (4, 1.6, 58, 330, 0, 60), "south_shops": (8, 1.6, -30, 255, 0, 60),
                "aerial_n": (50, 30, 95, 205, 18, 55), "aerial_s": (15, 28, -78, 25, 16, 55), "from_track": (-40, 2.7, 1.5, 85, -6, 60), "exit_north": (27, 1.6, 58, 180, -10, 60), "exit_near": (29.8, 1.6, 47.5, 200, -8, 60)},
}


# ------------------------------------------------------------------------------------------------ Unity's files
def first_checkout():
    import subprocess
    d = subprocess.run(["git", "-C", REPO, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip(); return os.path.dirname(d)


def guids(root):
    """guid -> path for everything a station scene can point to."""
    out = {}
    for d in ("Assets/Iwatsuki/Station", "Assets/Iwatsuki/Generated", "Assets/Iwatsuki/Art", "Assets/Game/Art", "Assets/Iwatsuki/Shaders", "Assets/Iwatsuki/Materials", "Assets/Game/Content"):
        for b, _, fs in os.walk(os.path.join(root, d)):
            for f in fs:
                if f.endswith(".meta"):
                    m = re.search(r"^guid: (\w+)", open(os.path.join(b, f), encoding="utf-8", errors="ignore").read(400), re.M)
                    if m:
                        out[m.group(1)] = os.path.join(b, f[:-5])
    return out


def mesh(path):
    """Mesh asset -> (vertices p n t c, [(first, count) of the index list per submesh], indices)"""
    s = open(path, encoding="utf-8").read(); n = int(re.search(r"m_VertexCount: (\d+)", s).group(1)); vd = s[s.index("m_VertexData:"):]; ch = re.findall(r"- stream: (\d+)\n\s+offset: (\d+)\n\s+format: (\d+)\n\s+dimension: (\d+)", vd[:3000]); raw = np.frombuffer(bytes.fromhex(re.search(r"_typelessdata: (\w*)", vd).group(1)), np.uint8)
    size = {0: 4, 1: 2, 2: 1, 3: 1}; strides = {}
    for st, o, f, d in ch:
        d = int(d) & 15
        if d:
            strides[int(st)] = max(strides.get(int(st), 0), int(o) + size.get(int(f), 4) * d)
    base, at = {}, 0
    for st in sorted(strides):
        strides[st] = (strides[st] + 3) // 4 * 4; base[st] = at; at += (strides[st] * n + 15) // 16 * 16

    def get(k):
        st, o, f, d = (int(q) for q in ch[k]); d &= 15
        if not d:
            return None
        a = raw[base[st]:base[st] + strides[st] * n].reshape(n, strides[st])[:, o:o + size[f] * d]; a = np.ascontiguousarray(a)
        return a.view("<f4").reshape(n, d).astype(np.float32) if f == 0 else a.view("<f2").reshape(n, d).astype(np.float32) if f == 1 else a.reshape(n, d).astype(np.float32) / 255
    idx = np.frombuffer(bytes.fromhex(re.search(r"m_IndexBuffer: (\w*)", s).group(1)), "<u4" if "m_IndexFormat: 1" in s else "<u2").astype(np.int64); w = 4 if "m_IndexFormat: 1" in s else 2
    subs = [(int(a) // w, int(b), int(c)) for a, b, c in re.findall(r"firstByte: (\d+)\n\s+indexCount: (\d+)\n\s+topology: \d+\n\s+baseVertex: (\d+)", s)]
    return get(0), get(1), get(4), get(3), subs, idx


def material(path, g):
    """.mat -> an entry as the registry of the lab has it."""
    s = open(path, encoding="utf-8").read(); r = {"shader": "Standard", "props": {}}; f = lambda k, d=0.0: float((re.search(r"- %s: ([-\d.e]+)" % k, s) or [0, d])[1]); col = lambda k: [float(x) for x in re.findall(r"[rgba]: ([-\d.e]+)", (re.search(r"- %s: \{([^}]*)\}" % k, s) or ["", "r: 1, g: 1, b: 1, a: 1"])[1])]

    def tex(k):
        m = re.search(r"- %s:\n\s+m_Texture: \{fileID: \d+(?:, guid: (\w+))?.*?\}\n\s+m_Scale: \{x: ([-\d.e]+), y: ([-\d.e]+)\}\n\s+m_Offset: \{x: ([-\d.e]+), y: ([-\d.e]+)\}" % k, s); return (g.get(m.group(1)), [float(m.group(i)) for i in (2, 3, 4, 5)]) if m and m.group(1) else (None, [1, 1, 0, 0])
    r["color"] = col("_Color"); a, st = tex("_MainTex"); r["albedo"] = a; r["tiling"] = st[:2]; r["offset"] = st[2:]; r["normal"] = tex("_BumpMap")[0]; r["bumpScale"] = f("_BumpScale", 1); r["metallic"] = f("_Metallic"); r["smoothness"] = f("_Glossiness"); mode = f("_Mode")
    if "_EMISSION" in s:
        r["emission"] = col("_EmissionColor")[:3]; r["emissionTex"] = tex("_EmissionMap")[0]
    if mode == 1:
        r["cutout"] = True; r["cutoff"] = f("_Cutoff", 0.5)
    elif mode >= 2:
        r["transparent"] = r["color"][3]
    m = tex("_MetallicGlossMap")[0]
    if m:
        r["props"]["_MetallicGlossMap"] = m; r["smoothness"] = f("_GlossMapScale", 1)
    elif "_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A" in s:
        r["smoothness"] = 0.6 * f("_GlossMapScale", 1)
    return r


def load_scene(root, name):
    """-> [(object path, material names, vertex and index arrays in the world)], {material: entry}, lamps [dict], render settings"""
    p = os.path.join(root, SCENES, name + ".unity"); mt = sorted(glob.glob(os.path.join(root, "Assets/Iwatsuki/Station/M*/**/*.*"), recursive=True)); key = hashlib.sha1((S.sha(p) + str(sum(os.path.getsize(f) for f in mt if os.path.isfile(f))) + "s5").encode()).hexdigest()[:16]

    def make(d):
        S.log("reading", name); g = guids(root); s = open(p, encoding="utf-8").read(); q = re.split(r"^--- !u!(\d+) &(-?\d+)( stripped)?\n", s, flags=re.M); O = {int(q[i + 1]): (int(q[i]), q[i + 3]) for i in range(1, len(q), 4)}
        ref = lambda t, k: int((re.search(k + r": \{fileID: (-?\d+)", t) or [0, 0])[1]); num = lambda t, k: [float(x) for x in re.findall(r"[xyzwrgba]: ([-\d.e]+)", (re.search(k + r": \{([^}]*)\}", t) or ["", ""])[1])]
        go = {}; tr = {}
        for i, (c, t) in O.items():
            if c in (4, 224):
                tr[i] = t
            if c in (4, 224, 23, 33, 108):
                go.setdefault(ref(t, "m_GameObject"), {})[c if c != 224 else 4] = i
        W = {}; act = {}

        def world(i):
            if i not in tr:
                return np.eye(4), True, ""
            if i not in W:
                t = tr[i]; P = num(t, "m_LocalPosition"); Q = num(t, "m_LocalRotation"); C = num(t, "m_LocalScale")
                if len(P) < 3 or len(Q) < 4:
                    W[i] = np.eye(4); act[i] = (True, ""); return np.eye(4), True, ""
                x, y, z, w = Q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); M = np.eye(4); M[:3, :3] = R * np.array(C); M[:3, 3] = P
                A, on, nm = world(ref(t, "m_Father")); o = O.get(ref(t, "m_GameObject"), (0, ""))[1]; n = (re.search(r"m_Name: (.*)", o) or ["", "?"])[1]; W[i] = A @ M; act[i] = (on and "m_IsActive: 0" not in o, nm + "/" + n)
            return (W[i], *act[i])
        meshes, objs, mats, lamps = {}, [], {}, []
        for o, c in go.items():
            if 4 not in c:
                continue
            M, on, nm = world(c[4])
            if 108 in c:
                t = O[c[108]][1]; v = lambda k: float(re.search(k + r": ([-\d.e]+)", t).group(1))
                if v("m_Enabled"):
                    lamps.append(dict(name=nm, on=on, type=int(v("m_Type")), baked=int(v("m_Lightmapping")), col=num(t, "m_Color")[:3], i=v("m_Intensity"), range=v("m_Range"), angle=v("m_SpotAngle"), inner=v("m_InnerSpotAngle"), area=num(t, "m_AreaSize"), M=M))
            if 23 in c and 33 in c and on and "m_Enabled: 1" in O[c[23]][1]:
                u = re.search(r"m_Mesh: \{fileID: -?\d+, guid: (\w+)", O[c[33]][1]); f = g.get(u.group(1)) if u else None
                if not f or not f.endswith(".asset"):
                    continue
                if f not in meshes:
                    meshes[f] = mesh(f)
                pos, nrm, uv, colr, subs, idx = meshes[f]; names = []
                for u in re.findall(r"guid: (\w+)", re.search(r"m_Materials:\n((?:  - .*\n)*)", O[c[23]][1]).group(1)):
                    f2 = g.get(u); n = os.path.basename(f2)[:-4] if f2 else "IW_None"; names.append(n)
                    if f2 and n not in mats:
                        mats[n] = material(f2, g)
                vs, ms = [], []
                for k, (a, b, base) in enumerate(subs):
                    if b and names:
                        vs.append(idx[a:a + b] + base); ms.append(np.full(b // 3, min(k, len(names) - 1), np.uint16))
                if not vs:
                    continue
                vi = np.concatenate(vs); v = np.zeros(len(vi), S.VTX); v["p"] = pos[vi] @ M[:3, :3].T.astype(np.float32) + M[:3, 3].astype(np.float32); nr = nrm[vi] @ np.linalg.inv(M[:3, :3]).astype(np.float32); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9); v["n"][:, :3] = np.round(nr * 127); v["c"] = 255
                if uv is not None:
                    v["t"] = uv[vi]
                if np.linalg.det(M[:3, :3]) < 0:
                    v = v.reshape(-1, 3)[:, ::-1].reshape(-1)
                objs.append((nm + "|" + os.path.basename(f)[:-6], names, v, np.concatenate(ms)))
        with open(d + "/scene.pkl", "wb") as f:
            pickle.dump((objs, mats, lamps), f, 4)
    with open(S.once("station_%s_%s" % (name, key), make) + "/scene.pkl", "rb") as f:
        return pickle.load(f)


def soup_of(objs, keep=lambda n: True):
    parts = []
    for n, names, v, m in objs:
        if keep(n):
            parts.append(S.Soup(v, m, np.zeros(len(m), np.int32), names, [n]))
    return S.Soup.join(parts)


def draw_calls(objs, keep=lambda n: True):
    return sum(len(set(m.tolist())) for n, names, v, m in objs if keep(n))


# ------------------------------------------------------------------------------------------------ what the new shell replaces
GONE = {"iwatsuki": {"Station_DeckShell", "Station_DeckGlass", "Station_DeckColumns", "Station_Floor_Passage", "Station_Floor_Paid", "Station_Sign_front_iwatsuki", "Station_PlazaPower_N", "Station_PlazaWires_N"},
        "higashi": {"Station_Hi_DeckShell", "Station_Hi_DeckGlass", "Station_Hi_DeckColumns", "Station_Hi_Floor_Paid", "Station_Hi_Floor_Passage", "Station_Hi_Floor_EastWing", "Station_Hi_Floor_SouthDeck", "Station_Hi_Sign_front_higashi"}}
SHELL_MATS = {"Station_WallWhite", "Station_WallInner", "Station_RoofTile", "Station_Ceiling", "Station_RoofFlat", "Station_DeckUnder", "Station_CanopyUnder", "Station_FloorTile"}
SHELL_KEYS = {"WallBand", "SteelWhite", "WinFrame", "Skirting", "SignPlate", "ColumnGreen", "ColumnBlue", "Hi_ColumnLightBlue", "Hi_TrimGold"}


def art_ids(root):
    d = next(a for a in json.load(open(os.path.join(root, "Assets/Iwatsuki/Station/Art/art.json"), encoding="utf-8")) if a["atlas"] == "StationArt"); w, h = d["w"], d["h"]; return [(i["id"], i["x"] / w, 1 - (i["y"] + i["h"]) / h, (i["x"] + i["w"]) / w, 1 - i["y"] / h) for i in d["items"]]


def keys_of(o, ids):
    """Per triangle of an old batch: its material, for the picture atlas the name of the picture or of the plain colour."""
    n, names, v, m = o; k = np.array(names, dtype=object)[m]; t = v["t"].reshape(-1, 3, 2).mean(1)
    for a in np.nonzero(np.char.startswith(k.astype(str), "Station_Art"))[0]:
        k[a] = next((i[3:] if i.startswith("sw_") else i for i, x0, y0, x1, y1 in ids if x0 <= t[a, 0] <= x1 and y0 <= t[a, 1] <= y1), "?")
    return k


def stays(station, o, ids):
    """True per triangle of today's scene that the C# code keeps when the Blender shell is on (StationBuilder.Shell.cs does the same with the batches)."""
    b = re.sub("_Night$", "", o[0].split("|")[1]); v = o[2]["p"].reshape(-1, 3, 3); c = v.mean(1)
    if b in GONE[station]:
        return np.zeros(len(c), bool)
    k = keys_of(o, ids); shell = np.array([q in SHELL_MATS or q.replace("Station_", "") in SHELL_KEYS for q in k]); bare = b.replace("Station_", "").replace("Hi_", "")
    if bare == "DeckInterior":
        return ~((shell & (k != "SignPlate")) | ((k == "led") & (station == "iwatsuki")))
    if bare == "Elevator":
        return ~shell
    if bare.startswith("Stair_"):
        steps = np.isin(k, ("Station_FloorTile",)); return ~(shell & ~steps)
    if bare in ("Canopy", "Canopy_P1", "Canopy_Island"):
        return ~shell | ((c[:, 1] > 4.44) & (c[:, 1] < 4.605) & (k == "SteelWhite") & (np.ptp(v[:, :, 0], axis=1) < 1.4) & (np.ptp(v[:, :, 2], axis=1) < 0.2))
    if bare == "PlazaProps" and station == "iwatsuki":
        lo, hi = v.min(1), v.max(1); box = (lo[:, 0] > -16.6) & (hi[:, 0] < -10.4) & (lo[:, 2] > -52) & (hi[:, 2] < -41.5); lamp = (np.abs(c[:, 0] + 13.6) < 0.35) & (hi[:, 1] < 3.45) & (lo[:, 1] > 2.75) & (c[:, 2] < -47.0); return ~box | lamp
    return np.ones(len(c), bool)


def cut(o, keep):
    return (o[0], o[1], o[2].reshape(-1, 3)[keep].reshape(-1), o[3][keep])


# ------------------------------------------------------------------------------------------------ the lab's renderer with a station in it
def png_of(path):
    """Unity's own picture files (.asset, RGBA32: made by StationBuilder.Tex) as a PNG in the lab's cache."""
    if not path or not path.endswith(".asset"):
        return path

    def make(d):
        from PIL import Image
        s = open(path, encoding="utf-8").read(); w, h = (int(re.search(r"m_%s: (\d+)" % k, s).group(1)) for k in ("Width", "Height")); a = np.frombuffer(bytes.fromhex(re.search(r"_typelessdata: (\w*)", s).group(1)), np.uint8)[:w * h * 4].reshape(h, w, 4); Image.fromarray(np.ascontiguousarray(a[::-1])).save(d + "/t.png")
    return S.once("asset_png_" + S.sha(path)[:16], make) + "/t.png"


def registry(mats, station_root):
    import materials as MT, shell_kit as K
    own = {k: dict(m, albedo=png_of(m["albedo"]), normal=png_of(m["normal"]), emissionTex=png_of(m.get("emissionTex"))) for k, m in mats.items()}
    for k, m in K.MATS.items():
        t = m["tile"]; p = lambda q: os.path.join(REPO, K.art(q)) if q else None
        own[k] = dict(shader="Standard", color=list(m.get("color", (1, 1, 1))), albedo=p(m.get("tex")), normal=p(m.get("normal")), bumpScale=m.get("bump", 1.0), metallic=m.get("metal", 0.0), smoothness=m["smooth"] * (0.45 if m.get("alpha_smooth") or m.get("gloss") else 1), tiling=[1 / t, 1 / t], props={},
                      **(dict(emission=list(m["emission"]), emissionTex=p(m["glow"])) if "glow" in m else {}))
    for k in ("GlassDark", "Glass", "GlassBalustrade", "DeckUnder"):
        if "Station_" + k in own:
            own[k] = own["Station_" + k]
    return MT.Registry(REPO, own=own)


def relight(station, lamps, spot=0.62, warm=(1.0, 0.90, 0.78)):
    """The hall lamps as the new ceiling has them (an idea for later, --relight): every area light under a panel of 0.6 x 1.72 m becomes two baked spots under two round lamps."""
    if station != "iwatsuki":
        return lamps
    out = []
    for l in lamps:
        if l["name"].split("/")[-1].startswith("Area_"):
            side = l["M"][:3, 0] / np.linalg.norm(l["M"][:3, 0]); s = 1.05 if abs(side[0]) > 0.5 else 1.18
            for q in (-1, 1):
                M = l["M"].copy(); M[:3, 3] += side * s * q; out.append(dict(l, type=0, M=M, i=spot, angle=140.0, inner=30.0, range=9.0, col=list(warm), name=l["name"] + "_%d" % q))
        elif "Bounce_" in l["name"]:
            out.append(dict(l, col=[1.0, 0.93, 0.84]))
        else:
            out.append(l)
    return out


def lamps_of(lamps):
    import lights as LG
    out = LG.Lamps(); sky = []
    for l in lamps:
        if not l["on"]:
            continue
        M = l["M"]; f = M[:3, 2] / np.linalg.norm(M[:3, 2]); r = M[:3, 0]; u = M[:3, 1]; col = LG.power(l["col"], l["i"])
        if l["type"] == 1:
            sky.append((-f, math.cos(math.radians(20)), col, 6)); continue
        if l["type"] == 3:
            out.add(2, M[:3, 3], col, l["range"], d=f, size=0, right=r, up=u, hx=l["area"][0] / 2, hy=l["area"][1] / 2, name=l["name"])
        else:
            out.add(1 if l["type"] == 0 else 0, M[:3, 3], col, l["range"], d=f, angle=l["angle"], inner=l["inner"], size=0.06, name=l["name"])
    a = np.zeros(len(sky), S.SKY)
    for i, (d, c, col, k) in enumerate(sky):
        a[i]["dir"], a[i]["cosA"], a[i]["col"], a[i]["n"] = d, c, col, k
    return out, a


def scene_class():
    import gl as GLM, lights as LG

    class Station(GLM.Scene):
        def __init__(self, G, soup, reg, time_, lamps, mode="", quality=1.0, texel=0.25):
            self.G, self.soup, self.reg, self.time, self.mode, self.cap, self.quality = G, soup, reg, time_, mode, 2048, quality; self.ts = LG.time_set(time_, reg.repo); self.ts["ambient"] = (0.158, 0.162, 0.165)
            self.lamps, self.skies = lamps_of(lamps); self.m = [self._material(n) for n in soup.mats]; layer = np.array([m["layer"] for m in self.m] or [0]); self.layer = layer[soup.mat]; self.tr = S.Tracer(soup, *self._tracer_mats(), threads=G.threads)
            self.vbo = G.ctx.buffer(np.ascontiguousarray(soup.v)); self.sky, self.refl = G.skies(reg.repo, self.ts["sky"]); self.par = np.zeros(1, S.PAR); self.par["ambient"] = LG.power(self.ts["ambient"], 1.0); self.par["indirect"] = 1.0; self.par["nEnv"] = max(2, int(4 * quality)); self.par["filter"] = 1; self.par["ao"] = 1.0; self.par["texel"] = texel
            self.room = None; self.back = [m["back"] for m in self.m]; S.log("scene %s: %d triangles, %d materials, %d lamps" % (time_, len(soup), len(soup.mats), len(self.lamps)))
    return Station


def cameras(station, names):
    P = os.path.join(HERE, "shots.json"); sc = {"iwatsuki": "Iwatsuki_Station", "higashi": "Higashi_Station"}[station]; J = json.load(open(P, encoding="utf-8")); J = J["shots"] if isinstance(J, dict) else J; E = {}
    for q in J:
        if q["scene"].startswith(sc):
            E.setdefault(q["name"], (*q["pos"], q["yaw"], q["pitch"], 60.0))
    if not names:
        return list(E.items())
    out = []
    for n in names.split(";" if "cam:" in names else ","):
        if n.startswith("cam:"):
            c = [float(x) for x in n[4:].split(",")]; out.append(("cam_%d" % len(out), tuple(c + [60.0] * (6 - len(c)))))
        elif n in E:
            out.append((n, E[n]))
        elif n in VIEWS[station]:
            out.append((n, VIEWS[station][n]))
        else:
            raise SystemExit("no view %s; there are: %s | %s" % (n, " ".join(E), " ".join(VIEWS[station])))
    return out


def engine(root, station, time_, name):
    f = glob.glob(os.path.join(root, "Captures/rail", {"iwatsuki": "Iwatsuki_Station", "higashi": "Higashi_Station"}[station] + "_" + time_.capitalize(), "*", "*_%s_960x540.png" % name)); return max(f, key=os.path.getmtime) if f else None


def main():
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument("station", choices=("iwatsuki", "higashi")); A.add_argument("views", nargs="?", default=""); A.add_argument("--time", default="evening"); A.add_argument("--old", action="store_true"); A.add_argument("--side", action="store_true")
    A.add_argument("--filter", action="store_true"); A.add_argument("--count", action="store_true"); A.add_argument("--mode", default=""); A.add_argument("--res", default="960x540"); A.add_argument("--out", default=OUT); A.add_argument("--tag", default=""); A.add_argument("--relight", action="store_true", help="Iwatsuki: two spots under the round lamps instead of every area light (an idea, not what the C# code does)"); A.add_argument("--spot", type=float, default=0.62); a = A.parse_args(); a.station = a.station.lower(); root = first_checkout()
    name = {"iwatsuki": "Iwatsuki_Station", "higashi": "Higashi_Station"}[a.station]; ids = art_ids(root); cams = cameras(a.station, a.views); res = tuple(int(x) for x in a.res.split("x")); os.makedirs(a.out, exist_ok=True)
    import shell_kit as K
    gen = __import__("shell_" + a.station)
    G = None
    for t in ("evening", "night") if a.time == "both" else (a.time,):
        objs, mats, lamps = load_scene(root, name + "_" + {"day": "evening"}.get(t, t).capitalize())      # there is no day scene of the stations: the evening one under the day sky
        old = objs; new = None
        if not a.old or a.count:
            B = gen.build(); new = K.soup(B); keep = [cut(o, stays(a.station, o, ids)) for o in objs]; keep = [o for o in keep if len(o[3])]
        if a.count:
            count(old, keep, B, cams, res); continue
        soup = soup_of(old) if a.old else S.Soup.join([soup_of(keep), new]); reg = registry(mats, root)
        import gl as GLM, post
        G = G or GLM.Context(threads=3); sc = scene_class()(G, soup, reg, t, relight(a.station, lamps, a.spot) if a.relight else lamps, a.mode)
        for n, c in cams:
            img = sc.picture(c, res); f = os.path.join(a.out, "%s_%s_%s%s%s" % (a.station[:3], t[:3], n, "_old" if a.old else "", a.tag)); from PIL import Image
            pic = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8) if a.mode else post.clean(img, t); out = [pic]
            if a.filter:
                out = [post.filtered(img, t)]
            if a.side:
                e = engine(root, a.station, t, n)
                if e:
                    out.insert(0, np.asarray(Image.open(e).convert("RGB").resize(res)))
            out = [np.asarray(q)[..., :3] if np.asarray(q).dtype == np.uint8 else (np.clip(q, 0, 1) * 255).astype(np.uint8) for q in out]; Image.fromarray(np.concatenate(out, 1)).save(f + ".png"); S.log(f + ".png", "mean %.1f" % (out[-1] @ np.array([.299, .587, .114])).mean())
        sc.close()


def count(old, keep, B, cams, res):
    """Triangles and draw calls (renderer x material) of the renderers in the frustum, today and new; no occlusion, both with the same measure."""
    from gl import camera
    new = [(b.name, sorted(set(b.m)), None, None, b) for b in B if len(b)]; sums = lambda L: sum(len(o[3]) for o in L); print("whole scene: %d -> %d triangles (%d stay)" % (sums(old), sums(keep) + sum(len(b) for b in B), sums(keep)))

    def seen(P, vp):                                                 # as Unity culls: the box round the whole renderer against the six planes
        P = P.reshape(-1, 3); lo, hi = P.min(0), P.max(0); P = np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)], P.dtype); w = np.concatenate([P, np.ones((8, 1), P.dtype)], 1) @ vp.T; w, q = w[:, 3], w
        return np.array([not any(o.all() for o in (q[:, 0] > w, q[:, 0] < -w, q[:, 1] > w, q[:, 1] < -w, w < 0.05))])

    kn = {re.sub("_Night$", "", o[0].split("|")[1].replace("Station_", "")): o for o in keep}
    for n, c in cams:
        vp = camera(c, res)[0]; r = [0, 0, 0, 0]
        for o in old:
            if len(o[3]):
                s = seen(o[2]["p"].reshape(-1, 3, 3), vp)
                if s.any():
                    r[0] += len(o[3]); r[1] += len(set(o[3].tolist()))
        done = set()
        for b in B:
            if len(b):
                P = np.array(b.p, np.float32); k = kn.get(b.name); P = P if k is None else np.concatenate([P, k[2]["p"]]); s = seen(P, vp); done.add(b.name)
                if s.any():
                    r[2] += len(b) + (len(k[3]) if k else 0); r[3] += len(set(b.m)) + (len(set(k[3].tolist())) if k else 0)
        for q, k in kn.items():
            if q not in done and seen(k[2]["p"].reshape(-1, 3, 3), vp).any():
                r[2] += len(k[3]); r[3] += len(set(k[3].tolist()))
        print("  %-18s triangles %6d -> %6d (%+5.1f %%)   draw calls (renderer x material) %4d -> %4d (%+5.1f %%)" % (n, r[0], r[2], 100 * (r[2] / max(r[0], 1) - 1), r[1], r[3], 100 * (r[3] / max(r[1], 1) - 1)))


if __name__ == "__main__":
    main()
