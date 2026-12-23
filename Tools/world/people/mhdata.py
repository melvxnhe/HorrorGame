"""mhdata.py - reader of the MakeHuman CC0 data (base mesh hm08, targets, game_engine rig + weights, .mhclo clothes) for people_prepare.py.

Sources (all CC0, CREDITS.md "MakeHuman ..."): the data folder of the MPFB 2.0.18 archive (only its data, none of its program) and the asset packs
makehuman_system_assets, shirts01, pants01 of files.makehumancommunity.org. Folder layout expected below --mh: mpfb/x/data, sys/x, shirts/x, pants/x.
MakeHuman units are decimetres, y up, face to +z, the person's left = +x; to_blender() gives metres, z up, face to -Y (the world's front)."""
import gzip
import json
import math
import os
import re

import numpy as np

D = ""          # set by init()


def init(folder):
    global D, V0, VT0, F0, FT0, BONES, BI, PARENT, JC, WM, NBODY
    D = folder
    m = D + "/mpfb/x/data"
    V0, VT0, F0, FT0, grp = load_obj(m + "/3dobjs/base.obj")
    keep = [i for i, g in enumerate(grp) if g == "body"]
    F0, FT0 = [F0[i] for i in keep], [FT0[i] for i in keep]
    NBODY = max(max(f) for f in F0) + 1
    w = json.load(open(m + "/rigs/standard/weights.game_engine.json"))["weights"]
    rig = json.load(open(m + "/rigs/standard/rig.game_engine.json"))
    BONES = list(rig)
    BI = {b: i for i, b in enumerate(BONES)}
    PARENT = {b: rig[b]["parent"] for b in BONES}
    a = np.zeros((len(V0), len(BONES)))
    for b, lst in w.items():
        if lst:
            q = np.array(lst)
            a[q[:, 0].astype(int), BI[b]] = q[:, 1]
    s = a.sum(1)
    a[s < 1e-6, BI["pelvis"]] = 1
    WM = a / a.sum(1, keepdims=True)
    vg = json.load(open(m + "/mesh_metadata/basemesh_vertex_groups.json"))
    cubes = {k: np.concatenate([np.arange(x, y + 1) for x, y in r]) for k, r in vg.items() if k.startswith("joint-")}
    JC = {b: cubes[rig[b]["head"]["cube_name"]] for b in BONES}
    for sd in "lr":
        for k, n in (("thumb", 1), ("index", 2), ("middle", 3), ("ring", 4), ("pinky", 5)):
            JC["tip_%s_%s" % (k, sd)] = cubes["joint-%s-finger-%d-4" % (sd, n)]


def to_blender(a):
    a = np.asarray(a, float)
    return np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1) * 0.1


def load_obj(path):
    v, vt, f, ft, grp, g = [], [], [], [], [], ""
    for ln in open(path, encoding="utf-8", errors="replace"):
        s = ln.split()
        if not s:
            continue
        if s[0] == "v":
            v.append([float(x) for x in s[1:4]])
        elif s[0] == "vt":
            vt.append([float(x) for x in s[1:3]])
        elif s[0] == "g":
            g = s[1] if len(s) > 1 else ""
        elif s[0] == "f":
            a = [q.split("/") for q in s[1:]]
            f.append([int(q[0]) - 1 for q in a])
            ft.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in a])
            grp.append(g)
    return np.array(v), np.array(vt) if vt else np.zeros((1, 2)), f, ft, grp


def target(name):
    ix, d = [], []
    for ln in gzip.open(os.path.join(D, "mpfb/x/data/targets", name + ".target.gz"), "rt"):
        if ln.startswith("#") or not ln.strip():
            continue
        s = ln.split()
        ix.append(int(s[0]))
        d.append([float(x) for x in s[1:4]])
    return np.array(ix, int), np.array(d, float).reshape(-1, 3)


def human(sex, age, fat=0.0, height=0.0, extra=()):
    """Morphed base mesh (MakeHuman space). fat / height -1..1, age in years (25..90), extra = [(target, weight)]. A general body, nobody's likeness."""
    b = V0.copy()
    t = float(np.clip((age - 25) / 65, 0, 1))
    for a, wa in (("young", 1 - t), ("old", t)):
        if wa <= 0:
            continue
        i, d = target("macrodetails/asian-%s-%s" % (sex, a))
        b[i] += d * wa
        for nm, wf in (("maxweight" if fat > 0 else "minweight", abs(fat)), ("averageweight", 1 - abs(fat))):
            if wf > 0:
                i, d = target("macrodetails/universal-%s-%s-averagemuscle-%s" % (sex, a, nm))
                b[i] += d * wa * wf
        if height:
            i, d = target("macrodetails/height/%s-%s-averagemuscle-averageweight-%sheight" % (sex, a, "max" if height > 0 else "min"))
            b[i] += d * wa * abs(height)
    for nm, w in extra:
        i, d = target(nm)
        b[i] += d * w
    return b


def load_clo(path):
    idx, w, off, dele, sc, mode, obj = [], [], [], [], {}, None, None
    for ln in open(path, encoding="utf-8", errors="replace"):
        s = ln.split()
        if not s or s[0].startswith("#"):
            continue
        if s[0] == "obj_file":
            obj = " ".join(s[1:])
        elif s[0] in ("x_scale", "y_scale", "z_scale"):
            sc[s[0][0]] = (int(s[1]), int(s[2]), float(s[3]))
        elif s[0] == "verts":
            mode = "v"
        elif s[0] == "delete_verts":
            mode = "d"
        elif not re.match(r"^-?\d", s[0]):
            mode = None if s[0] == "weights" else mode              # e.g. "material" may stand between "verts" and the numbers
        elif mode == "v":
            if len(s) == 1:
                idx.append([int(s[0])] * 3), w.append([1, 0, 0]), off.append([0, 0, 0])
            else:
                idx.append([int(x) for x in s[:3]]), w.append([float(x) for x in s[3:6]])
                off.append([float(x) for x in s[6:9]] if len(s) >= 9 else [0, 0, 0])
        elif mode == "d":
            t = " ".join(s).replace("-", " - ").split()
            i = 0
            while i < len(t):
                if i + 2 < len(t) and t[i + 1] == "-":
                    dele += list(range(int(t[i]), int(t[i + 2]) + 1))
                    i += 3
                else:
                    dele.append(int(t[i]))
                    i += 1
    v, vt, f, ft, _ = load_obj(os.path.join(os.path.dirname(path), obj))
    return dict(v=v, vt=vt, f=f, ft=ft, idx=np.array(idx), w=np.array(w), off=np.array(off), scale=sc, delete=np.array(sorted(set(dele)), int),
                dir=os.path.dirname(path))


def fit(clo, b):
    s = np.ones(3)
    for k, ax in (("x", 0), ("y", 1), ("z", 2)):
        if k in clo["scale"]:
            i, j, den = clo["scale"][k]
            s[ax] = abs(b[i][ax] - b[j][ax]) / den
    return (b[clo["idx"]] * clo["w"][:, :, None]).sum(1) + clo["off"] * s


def clo_weights(clo):
    w = np.clip(clo["w"], 0, None)
    s = w.sum(1, keepdims=True)
    s[s < 1e-6] = 1
    return (WM[clo["idx"]] * (w / s)[:, :, None]).sum(1)


# ------------------------------------------------------------------------------------------------ posing (linear blend skinning)
def rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(x, z):
    x = unit(x)
    z = np.asarray(z, float)
    z = unit(z - x * (z @ x))
    return np.stack([x, np.cross(z, x), z], 1)


class Rig:
    """World rotation per bone (R, None = as the parent) and joint positions."""

    def __init__(self, b):
        p = to_blender(b)
        self.J = {k: p[i].mean(0) for k, i in JC.items()}
        self.R = {k: None for k in BONES}
        self.root = np.zeros(3)
        self.order = []

        def walk(k):
            self.order.append(k)
            for c in BONES:
                if PARENT[c] == k:
                    walk(c)
        walk("Root")
        self.solve()

    def solve(self):
        self.X, self.Q = {}, {}
        for b in self.order:
            p = PARENT[b]
            if not p:
                self.X[b] = self.J[b] + self.root
                self.Q[b] = np.eye(3) if self.R[b] is None else self.R[b]
            else:
                self.X[b] = self.X[p] + self.Q[p] @ (self.J[b] - self.J[p])
                self.Q[b] = self.Q[p] if self.R[b] is None else self.R[b]
        return self

    def limb(self, a, b, c, goal, pole, pole0):
        """Two-bone IK: joint c (wrist, ankle) to `goal`, the middle joint towards `pole`; pole0 = the middle joint's direction in the rest pose."""
        self.solve()
        s, g = self.X[a], np.asarray(goal, float)
        l1, l2 = np.linalg.norm(self.J[b] - self.J[a]), np.linalg.norm(self.J[c] - self.J[b])
        d = np.linalg.norm(g - s)
        dm = float(np.clip(d, abs(l1 - l2) + 0.01, (l1 + l2) * 0.995))
        u = (g - s) / d
        p = np.asarray(pole, float)
        p = unit(p - u * (p @ u))
        ca = float(np.clip((l1 * l1 + dm * dm - l2 * l2) / (2 * l1 * dm), -1, 1))
        e = s + (u * ca + p * math.sqrt(1 - ca * ca)) * l1
        g2 = s + u * dm
        self.R[a] = frame(e - s, p) @ frame(self.J[b] - self.J[a], pole0).T
        self.R[b] = frame(g2 - e, p) @ frame(self.J[c] - self.J[b], pole0).T
        self.solve()
        return d - dm

    # ---- hands
    def palm(self, s):
        """rest frame of a hand: direction wrist -> knuckles, palm normal (out of the palm), length"""
        d = self.J["middle_01_" + s] - self.J["hand_" + s]
        side = self.J["index_01_" + s] - self.J["pinky_01_" + s]
        n = np.cross(d, side) * (1 if s == "l" else -1)
        return d, n, float(np.linalg.norm(d))

    def hand(self, s, point, d, n, curl=(45, 95, 130), pole=None, reach=0.75, off=0.030, thumb=0.0, spread=0.0):
        """Puts the palm of hand s on `point` with the fingers along d and the palm facing n; curl = summed bend of the three finger joints."""
        d0, n0, ln = self.palm(s)
        d = unit(d)
        n = unit(np.asarray(n, float) - d * (np.asarray(n, float) @ d))
        wrist = np.asarray(point, float) - d * ln * reach - n * off
        sg = 1 if s == "l" else -1
        miss = self.limb("upperarm_" + s, "lowerarm_" + s, "hand_" + s, wrist, pole if pole is not None else (sg * 0.45, 0.25, -1), (0, 1, 0))
        rh = frame(d, n) @ frame(d0, n0).T
        # half of the forearm twist goes into the forearm (the rig has no twist bones)
        ax = unit(self.X["hand_" + s] - self.X["lowerarm_" + s])
        rel = rh @ self.Q["lowerarm_" + s].T
        tw = 2 * math.degrees(math.atan2(np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]) @ ax / 2, (1 + np.trace(rel)) / 2))
        tw = (tw + 180) % 360 - 180
        self.R["lowerarm_" + s] = rot(ax, 0.55 * tw) @ self.R["lowerarm_" + s]
        self.R["hand_" + s] = rh
        axis = np.cross(d, n)            # bending axis: turns d towards n
        for f, k in (("index", 0.92), ("middle", 1.0), ("ring", 1.04), ("pinky", 1.08)):
            for j, a in enumerate(curl):
                self.R["%s_0%d_%s" % (f, j + 1, s)] = rot(axis, a * k) @ rh
        for j, a in enumerate((0.4, 0.8, 1.2)):
            self.R["thumb_0%d_%s" % (j + 1, s)] = rot(axis, thumb * a) @ rh
        self.solve()
        return miss

    def skin(self, p, w):
        self.solve()
        m = np.stack([self.Q[b] for b in BONES])
        t = np.stack([self.X[b] - self.Q[b] @ self.J[b] for b in BONES])
        return np.einsum("vb,bij,vj->vi", w, m, p) + w @ t
