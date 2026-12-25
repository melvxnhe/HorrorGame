"""shots.py - where the house lab stands: the engine's own views by name, and cameras for a building that find a free place to stand (eye 1.6 m) by asking with rays what one sees from there."""
import glob
import json
import math
import os
import re
import subprocess

import numpy as np

from scene import REPO, log

EYE = 1.6
ALL = ("front", "quarter", "walk", "back", "side", "roofedge", "door", "window", "eaves", "base", "fittings", "balcony")
SETS = {"auto": ALL[:-1], "wide": ("front", "quarter", "walk", "side", "back"), "close": ("door", "window", "eaves", "base", "fittings"), "street": ("front", "quarter", "walk")}


class Shot:
    def __init__(self, name, cam, note="", near=0.08, id=None, time=None, engine=None):
        self.q = 0.0; self.name, self.cam, self.note, self.near, self.id, self.time, self.engine = name, tuple(float(c) for c in cam), note, near, id, time, engine


def main_repo():
    """The first checkout of this repository: a worktree of the team has no Captures folder."""
    try:
        d = subprocess.run(["git", "-C", REPO, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip(); return os.path.dirname(d)
    except OSError:
        return REPO


def engine_views():
    """{name: {time: (camera, picture of the engine or None)}} from the view lists of the graphics loop and the captures."""
    out = preview_views()
    for root in {main_repo(): 1, REPO: 1}:
        for f in sorted(glob.glob(os.path.join(root, "Design/FullReview/graphics/views/*.json"))):
            m = re.search(r"_(day|evening|night)\.json$", f); d = json.load(open(f, encoding="utf-8")) if m else []
            for v in d if isinstance(d, list) else []:
                if "pos" in v and not str(f).endswith("rail"):
                    out.setdefault(v["name"], {}).setdefault(m.group(1), ((*v["pos"], v.get("yaw", 0), v.get("pitch", 0), v.get("fov", 60)), None))
        for f in sorted(glob.glob(os.path.join(root, "Captures/world/unity/Iwatsuki_*/*/*_960x540.json"))):
            m = re.match(r"Iwatsuki_(?:Day|Evening|Night)_(day|evening|night)_[A-Za-z]+_(.+)_960x540\.json$", os.path.basename(f)); d = json.load(open(f, encoding="utf-8")) if m else {}; c = d.get("camera")
            if c and "euler" in c:
                p = f[:-5] + ".png"; out.setdefault(m.group(2), {})[m.group(1)] = ((*c["pos"], c["euler"][1], c["euler"][0], c.get("fov", 60)), p if os.path.exists(p) and os.path.getsize(p) > 1000 else None)
    return out


def preview_views():
    """The cameras of buildings_preview.py (u1_facade, r2_lane ...), which the earlier rounds used."""
    f = os.path.join(REPO, "Tools/world/blender/buildings_preview.py"); s = open(f, encoding="utf-8").read() if os.path.exists(f) else ""; s = s[s.find("VIEWS = {"):]; s = s[:s.find("\n}")]; out = {}
    for n, v in re.findall(r'"(\w+)": \(([^)]*)\)', s):
        x, z, e, h, p, fov = (float(q) for q in v.split(",")); out[n] = {"day": ((x, e, z, h, -p, fov), None)}
    return out


def look(eye, at, fov, lift=0.0):
    d = np.asarray(at, float) - np.asarray(eye, float); return (*eye, math.degrees(math.atan2(d[0], d[2])) % 360, -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2]))) - lift, fov)


class House:
    """One building: its triangles, its sides, and the questions the cameras ask."""

    def __init__(self, b, soup, tracer, town):
        self.b, self.tr, self.town = b, tracer, town; T = soup.v["p"].reshape(-1, 3, 3).astype(np.float64); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); self.area = np.linalg.norm(n, axis=1) / 2; self.n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        if (self.n * soup.v["n"].reshape(-1, 3, 4)[:, 0, :3]).sum() < 0:
            self.n = -self.n
        self.T, self.c = T, T.mean(1); self.mat = np.array(soup.mats)[soup.mat]; self.obj = np.array(soup.objs)[soup.obj]; f = math.radians(b["facing"]); self.F = np.array([math.sin(f), 0, math.cos(f)]); self.R = np.array([-math.cos(f), 0, math.sin(f)])
        self.W, self.D = b["size"]; self.C = np.array([b["center"][0], 0, b["center"][1]]); solid = self.c[self.mat != "IW_None"] if len(self.c) else self.C[None]; self.H = float(np.percentile(T[:, :, 1], 99.5)) if len(T) else 6.0; self.rng = np.random.default_rng(1)
        self.solid = solid

    def points(self, n, k=90, mask=None, low=0.1):
        """Places on the faces that look towards n, each a little in front of its face."""
        m = (self.n @ n > 0.6) & (self.c[:, 1] > low); m &= mask if mask is not None else True; i = np.nonzero(m)[0]
        if not len(i):
            return np.zeros((0, 3))
        # only the outermost layer: rooms and back faces of walls do not count
        p = self.area[i] / self.area[i].sum(); j = self.rng.choice(i, k, p=p); u = self.rng.dirichlet((1, 1, 1), k); return np.einsum("kj,kjc->kc", u, self.T[j]) + self.n[j] * 0.03

    def seen(self, eye, pts):
        """Share of the points one sees from the eye."""
        if not len(pts):
            return 0.0
        d = pts - eye; l = np.linalg.norm(d, axis=1); t, _, _ = self.tr.hits(np.repeat(np.asarray(eye, np.float32)[None], len(pts), 0), d / l[:, None], l - 0.05); return float((t < 0).mean())

    def free(self, p):
        """Room to stand: not in a building, nothing within 0.35 m, the ground below."""
        ids, c, h, co, si = self.town.rects; d = np.array([p[0], p[2]]) - c; x = np.abs(d[:, 0] * co + d[:, 1] * si); y = np.abs(-d[:, 0] * si + d[:, 1] * co)
        if ((x < h[:, 0] + 0.25) & (y < h[:, 1] + 0.25)).any():
            return False
        if p[1] > EYE + 0.45:       # on a car, a wall, a machine
            return False
        a = np.arange(8) * math.pi / 4; D = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); o = np.repeat(np.asarray([p, p - np.array([0, 0.75, 0])], np.float32), 8, 0); t, _, _ = self.tr.hits(o, np.concatenate([D, D]), 0.35); return bool((t < 0).all())

    def ground(self, p):
        """Eye height over the ground or pavement at p."""
        t, _, _ = self.tr.hits(np.array([[p[0], 2.2, p[2]]]), np.array([[0, -1, 0.0]]), 4.0); g = 2.2 - t[0] if t[0] >= 0 else 0.0; return np.array([p[0], (g if g < 1.2 else 0.0) + EYE, p[2]])

    # ---------------------------------------------------------------- the whole house
    def _wide(self, n, w, lateral, want=None, fov=60, cone=None):
        """Best place to see the side that looks towards n (w metres wide): distance and sidestep are tried, what counts is how much one sees and how well it fills the picture."""
        t = np.cross(n, [0, 1, 0]); half = abs(self.F @ n) * self.D / 2 + abs(self.R @ n) * self.W / 2; at = self.C + n * half; H = max(3.0, self.H); th = math.tan(math.radians(fov / 2)); need = max(w * 0.56 / (th * 16 / 9), (H * 0.62) / th * 0.85); best = (-1, None, 0, 0); pts = self.points(n)
        for d in need * np.array([1.0, 1.25, 0.8, 0.62, 1.6, 0.45, 0.3, 0.2]):
            for s in lateral:
                p = self.ground(at + n * d + t * (s * max(w, 4)))
                if not self.free(p):
                    continue
                v = self.seen(p, pts) + (0.6 * self.seen(p, want) if want is not None else 0); fit = math.exp(-1.1 * math.log(d / need) ** 2); q = v * fit
                if q > best[0]:
                    best = (q, p, d, v / (1.6 if want is not None else 1))
        return best, at, t, need

    def _aim(self, p, at, fov):
        """Look at the middle of the wall, up so far that the ridge is in the picture and the foot of the wall too."""
        d = max(0.5, math.hypot(*(at - p)[[0, 2]])); top = math.degrees(math.atan2(self.H + 0.4 - p[1], d)); low = -math.degrees(math.atan2(p[1], d)); mid = (max(low, -fov * 0.42) + top) / 2 if top - low < fov else top - fov * 0.47 if top - fov * 0.47 < fov * 0.36 else fov * 0.36
        return (*p, math.degrees(math.atan2(at[0] - p[0], at[2] - p[2])) % 360, -mid, fov)

    def _cut(self, n, w, name):
        """Nobody can stand there: from where one could if the neighbour were not in the way (near plane before the wall, the light stays as it is)."""
        half = abs(self.F @ n) * self.D / 2 + abs(self.R @ n) * self.W / 2; at = self.C + n * half; d = max(w * 0.62, self.H * 0.95, 4.0); p = at + n * d; p[1] = min(self.H * 0.5, 3.2); return Shot(name, self._aim(p, at, 60), "neighbours cut away", near=max(0.1, d - 1.3), id=self.b["id"])

    def front(self):
        (q, p, d, v), at, t, need = self._wide(self.F, self.W, (0, 0.15, -0.15, 0.35, -0.35)); return self._cut(self.F, self.W, "front") if p is None or v < 0.2 else Shot("front", self._aim(p, at, 60), "%.0f %% seen" % (100 * v), id=self.b["id"])

    def back(self):
        (q, p, d, v), at, t, need = self._wide(-self.F, self.W, (0, 0.3, -0.3, 0.6, -0.6)); return self._cut(-self.F, self.W, "back") if p is None or v < 0.3 else Shot("back", self._aim(p, at, 60), "%.0f %% seen" % (100 * v), id=self.b["id"])

    def side(self):
        r = [(self._wide(n, self.D, (0, 0.3, -0.3, 0.7, -0.7)), n) for n in (self.R, -self.R)]; (b, at, t, need), n = max(r, key=lambda x: x[0][0][0]); return self._cut(n, self.D, "side") if b[1] is None or b[3] < 0.3 else Shot("side", self._aim(b[1], at, 60), "%.0f %% seen" % (100 * b[3]), id=self.b["id"])

    def quarter(self):
        best = (-1, None, None); F, R = self.F, self.R
        for s in (1, -1):
            n = R * s; side = self.points(n, 50); front = self.points(F, 70); corner = self.C + F * self.D / 2 + n * self.W / 2
            for a in (40, 28, 55, 18):
                u = F * math.cos(math.radians(a)) + n * math.sin(math.radians(a))
                for d in (max(self.H * 1.15, self.W * 0.8) * np.array([1.0, 0.75, 1.3, 0.55, 0.4])):
                    p = self.ground(corner + u * d)
                    if not self.free(p):
                        continue
                    q = self.seen(p, front) + 0.7 * self.seen(p, side); q *= math.exp(-0.8 * math.log(d / max(self.H * 1.15, self.W * 0.8)) ** 2)
                    if q > best[0]:
                        best = (q, p, corner - F * self.D * 0.12 - n * self.W * 0.2)
        return self.front() if best[1] is None else Shot("quarter", self._aim(best[1], best[2], 60), id=self.b["id"])

    def walk(self):
        """Passing at 2 to 3 m, the house ahead on one side: what a player sees most."""
        best = (-1, None, 1); F, R = self.F, self.R; at = self.C + F * self.D / 2; pts = self.points(F, 70)
        for d in (2.4, 3.0, 3.8, 5.0, 1.7):
            for s in (1, -1):
                for back in (0.55, 0.3, 0.8):
                    p = self.ground(at + F * d + R * s * (self.W * back + 0.6))
                    if self.free(p):
                        q = self.seen(p, pts) * math.exp(-0.5 * abs(d - 2.6))
                        if q > best[0]:
                            best = (q, p, s)
        if best[1] is None:
            return self.front()
        a = -R * best[2] - F * 0.62; return Shot("walk", (*best[1], math.degrees(math.atan2(a[0], a[2])) % 360, -7, 60), id=self.b["id"])

    # ---------------------------------------------------------------- close
    def _close(self, name, at, size, n, eye=(1.6,), fov=30, side=(0.25, -0.25, 0.6, -0.6, 0), note="", up=0.0):
        """`size` metres round `at` fill the picture; from as far as the place allows with a long lens, else nearer and wider."""
        n = n / max(np.linalg.norm(n), 1e-9); t = np.cross(n, [0, 1, 0]); at = np.asarray(at, float); best = (-1, None)
        for s in side:
            for e in eye:
                u = n + t * s; u /= np.linalg.norm(u); want = size / 1.7 / math.tan(math.radians(fov / 2))
                for d in want * np.array([1.0, 0.75, 0.55, 0.4, 0.28, 0.2]):
                    if d < 0.7:
                        continue
                    p = at + u * d; g = self.ground(p); p[1] = g[1] - EYE + e; dd = np.linalg.norm(at - p); f = 2 * math.degrees(math.atan(size / 1.7 / dd))
                    if f > 68 or not self.free(p):
                        continue
                    r = at + n * 0.06 + np.stack([t * a + np.array([0, 1, 0]) * b for a in (-0.35, 0, 0.35) for b in (-0.35, 0, 0.35)]) * size * 0.8; v = self.seen(p, r); q = v * (0.55 + 0.45 * d / want) * (1 - 0.12 * abs(abs(s) - 0.25))
                    if q > best[0]:
                        best = (q, look(p, at, max(f, 20.0)))
        if best[1] is None or best[0] < 0.12:       # nowhere to stand: stand where one could without the things in the way
            u = n + t * 0.25; u /= np.linalg.norm(u); d = size / 1.7 / math.tan(math.radians(fov / 2)); p = at + u * d; return Shot(name, look(p, at, fov), "cut away", near=max(0.1, d - 0.9), id=self.b["id"])      # .q stays 0
        r = Shot(name, best[1], note, id=self.b["id"]); r.q = best[0]; return r

    def _groups(self, mask, gap=0.12):
        """Boxes of connected things among the masked triangles: [(lo, hi, mean normal, triangles)]"""
        i = np.nonzero(mask)[0]
        if not len(i):
            return []
        lo, hi = self.T[i].min(1) - gap / 2, self.T[i].max(1) + gap / 2; o = np.argsort(lo[:, 0]); lo, hi, i = lo[o], hi[o], i[o]; par = np.arange(len(i))

        def root(a):
            while par[a] != a:
                par[a] = par[par[a]]; a = par[a]
            return a
        for a in range(len(i)):
            b = np.arange(a + 1, a + 1 + np.searchsorted(lo[a + 1:, 0], hi[a, 0], "right")); m = ((lo[b, 1:] <= hi[a, 1:]) & (hi[b, 1:] >= lo[a, 1:])).all(1)
            for c in b[m]:
                ra, rc = root(a), root(c)
                if ra != rc:
                    par[rc] = ra
        g = np.array([root(a) for a in range(len(i))]); out = []
        for r in np.unique(g):
            j = i[g == r]; n = (self.n[j] * self.area[j][:, None]).sum(0); n[1] = 0; l = np.linalg.norm(n); out.append((self.T[j].min((0, 1)), self.T[j].max((0, 1)), n / l if l > 1e-6 else self.F, len(j)))
        return out

    def _pick(self, groups, score):
        return max(groups, key=score) if groups else None

    def door(self):
        m = np.char.startswith(self.mat, "IW_Bldg_Door") | np.char.startswith(self.mat, "IW_Window_LitDoor") | np.isin(self.mat, ["IW_Bldg_Shutter", "IW_Bldg_ShutterPaint"]) | np.char.startswith(self.mat, "IW_Bldg_ShopGlass") | np.char.startswith(self.mat, "IW_Bldg_StoreGlass"); own = np.char.startswith(self.mat, "IW_Bldg_Door") | np.char.startswith(self.mat, "IW_Window_LitDoor")
        g = [q for q in self._groups(own if own.any() else m) if q[1][1] - q[0][1] > 1.2 and q[0][1] < 1.4]
        q = self._pick(g, lambda q: 2 * (q[2] @ self.F) - 0.2 * (q[0][1]) + 0.3 * min(2, q[1][1] - q[0][1]))
        if q is None:
            return None
        c = (q[0] + q[1]) / 2; c[1] = min(c[1], q[0][1] + 1.25); return self._close("door", c, 3.0, q[2] if abs(q[2] @ self.F) > 0.5 or abs(q[2] @ self.R) > 0.5 else self.F, note="entrance")

    def window(self):
        m = np.char.startswith(self.mat, "IW_Window_") & ~np.char.startswith(self.mat, "IW_Window_LitRim") & ~np.char.startswith(self.mat, "IW_Window_LitDoor") | (self.mat == "IW_Bldg_CivicGlass"); g = [q for q in self._groups(m, 0.3) if q[1][1] - q[0][1] > 0.5]
        g.sort(key=lambda q: -(1.5 * max(q[2] @ self.F, 0.4 * abs(q[2] @ self.R)) - 0.25 * max(0, (q[0][1] + q[1][1]) / 2 - 1.7) + 0.2 * min(3, np.linalg.norm(q[1] - q[0])) - 0.12 * np.linalg.norm(((q[0] + q[1]) / 2 - self.C)[[0, 2]])))
        return self._best([self._close("window", (q[0] + q[1]) / 2, float(np.clip(np.linalg.norm(q[1] - q[0]) * 1.15, 2.0, 3.4)), q[2]) for q in g[:5]])

    def _best(self, shots):
        """The first that one can really stand before, in the order given; a seen one before a cut away one."""
        r = [(-(0.0 if s.note == "cut away" else s.q) + 0.08 * k, k, s) for k, s in enumerate(shots) if s]; return min(r)[2] if r else None

    def _corner(self):
        """The front corner of the house from which one sees more: +1 / -1 along R."""
        a = [self.seen(self.ground(self.C + self.F * (self.D / 2 + 3.5) + self.R * s * self.W * 0.4), self.points(self.F, 40)) for s in (1, -1)]; return 1 if a[0] >= a[1] else -1

    def _edge(self):
        """Lowest edge of the roof over the front."""
        roof = (np.char.startswith(self.mat, "IW_Roof")); d = (self.c - self.C) @ self.F; m = roof & (d > self.D / 2 - 0.8) & (self.c[:, 1] > 2.2)
        if not m.any():
            m = (d > self.D / 2 - 0.5) & (self.c[:, 1] > self.H * 0.75)
        y = float(np.percentile(self.T[m][:, :, 1].min(1), 10)) if m.any() else self.H; return y

    def roofedge(self):
        s = self._corner(); y = self._edge(); at = self.C + self.F * (self.D / 2 + 0.2) + self.R * s * self.W * 0.28; at[1] = y; best = None
        for d in np.array([1.0, 0.8, 1.3, 0.6, 1.7]) * max(3.0, (y - 1.6) * 0.75):
            p = self.ground(self.C + self.F * (self.D / 2 + d) + self.R * s * (self.W * 0.5 + 0.4))
            if self.free(p):
                best = p; break
        return None if best is None else Shot("roofedge", look(best, at, 50), "roof edge from below, eaves at %.1f m" % y, id=self.b["id"])

    def eaves(self):
        s = self._corner(); y = self._edge(); at = self.C + self.F * (self.D / 2 + 0.25) + self.R * s * (self.W * 0.5 - 0.5); at[1] = y - 0.1; return self._close("eaves", at, 2.4, self.F, side=(0.5 * s, 0.2 * s, -0.3 * s), note="roof edge, %.1f m up" % y)

    def _own(self, o, d, far):
        """First triangle of this house on each ray (distance, triangle; -1 = none): needs no other tracer, there are only a few rays."""
        e1, e2 = self.T[:, 1] - self.T[:, 0], self.T[:, 2] - self.T[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-9; inv = 1 / np.where(ok, det, 1); out = []
        for p in np.atleast_2d(o):
            s = p - self.T[:, 0]; u = (s * h).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < far); out.append((float(t[m].min()), int(np.nonzero(m)[0][t[m].argmin()])) if m.any() else (-1.0, -1))
        return out

    def base(self):
        """Foot of a wall: where most of it can be seen (no crates, pots and poles before it), rather near a corner and at the front."""
        out = []
        for n, w, d, k in ((self.F, self.W, self.D, 1.0), (self.R, self.D, self.W, 0.85), (-self.R, self.D, self.W, 0.85)):
            t = np.cross(n, [0, 1, 0]); xs = np.arange(-w / 2 + 0.8, w / 2 - 0.7, 0.9); o = self.C + n * (d / 2 + 0.6) + t * xs[:, None] + np.array([0, 0.5, 0])
            for x, p, (far, i) in zip(xs, o, self._own(o, -n, 2.2)):
                if i >= 0 and self.mat[i].startswith("IW_Bldg_") and not any(q in self.mat[i] for q in ("Door", "Glass", "Shutter", "Cloth", "Metal")) and abs(self.n[i] @ n) > 0.8:
                    side = 1 if x > 0 else -1; c = self._close("base", p - n * far, 2.0, n, side=(0.5 * side, 0.2 * side, -0.4 * side), note="foot of the wall"); c.q *= k * (1.0 if w / 2 - abs(x) < 1.6 else 0.85); out.append(c)
        out.sort(key=lambda c: -c.q); return out[0] if out else None

    def fittings(self):
        """The place on a wall below 2.8 m with the most things on it: machines, meters, boxes, lamps (not pipes, not washing)."""
        m = np.array(["_detail" in o and "shop_detail" not in o and "roofkit" not in o for o in self.obj]) & (self.c[:, 1] < 2.8) & (self.c[:, 1] > 0.02) & ~np.char.startswith(self.mat, "IW_Bldg_Cloth"); g = []
        for lo, hi, n, k in self._groups(m, 0.02):
            s = np.sort(hi - lo)
            if s[0] > 0.05 and s[1] > 0.1 and 0.15 < s[2] < 1.7 and k > 20:
                c = (lo + hi) / 2; q = c - self.C; w = max(((self.F, self.D), (self.R, self.W), (-self.R, self.W), (-self.F, self.D)), key=lambda x: q @ x[0] - x[1] / 2); g.append((c, w[0], float(s[1] * s[2]) ** 0.5 + 0.2))
        if not g:
            return None
        P = np.array([x[0] for x in g]); V = np.array([x[2] for x in g]); N = np.array([x[1] for x in g]); r = []
        for k in range(len(g)):
            near = (np.linalg.norm(P - P[k], axis=1) < 1.3) & (N @ N[k] > 0.9); r.append((V[near].sum() * (1.0 if N[k] @ self.F > 0.9 else 0.8), k, (P[near] * V[near][:, None]).sum(0) / V[near].sum()))
        r.sort(key=lambda x: -x[0]); done = []; out = []
        for q, k, at in r:
            if len(out) < 4 and all(np.linalg.norm(at - d) > 1.0 for d in done):
                done.append(at); at = at.copy(); at[1] = max(at[1], 0.9); out.append(self._close("fittings", at, 2.3, N[k], note="things on the wall"))
        return self._best(out)

    def balcony(self):
        """The widest balcony of the front (or of any side)."""
        m = np.array(["shop_detail" not in o and "@" not in o for o in self.obj]) & (self.c[:, 1] > 2.3) & (self.c[:, 1] < 6.5) & ~np.char.startswith(self.mat, "IW_Roof"); r = []
        for n, w, d in ((self.F, self.W, self.D), (self.R, self.D, self.W), (-self.R, self.D, self.W), (-self.F, self.W, self.D)):
            t = np.cross(n, [0, 1, 0]); q = self.c - self.C; k = m & (q @ n > d / 2 + 0.45) & (q @ n < d / 2 + 2.0) & (np.abs(q @ t) < w / 2 + 0.3)
            if k.sum() < 40:
                continue
            x = q[k] @ t; y = self.c[k, 1]; a, b = np.percentile(x, [2, 98]); at = self.C + n * (d / 2 + 0.9) + t * (a + b) / 2; at[1] = min(np.percentile(y, 30) + 0.5, 4.2); r.append(self._close("balcony", at, float(np.clip((b - a) * 0.75, 2.4, 4.0)), n, note="balcony"))
        return self._best(r)

    def shots(self, names):
        out = []
        for n in names:
            s = getattr(self, n)()
            if s is None:
                log("%s has no %s" % (self.b["id"], n)); continue
            out.append(s)
        return out
