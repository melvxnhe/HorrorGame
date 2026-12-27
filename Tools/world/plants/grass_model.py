"""grass_model.py - the grasses of family G as plants (Design/AssetQuality/plants/BRIEF.md): blades, culms and ears as curved ribbons. numpy only.

One model serves three users: pl_grass.py turns it into meshes (near: the ribbons themselves; far: cards), tex_grass.py photographs the same plants for the pictures of those cards,
so a tuft keeps its form and colour when the level changes.

    import grass_model as M
    P = M.Plant(random.Random(1)); M.crab(P, h=0.22, q=1.0, away=(0, 1)); P.settle(...); soup = P.soup(cells)

Frame: metres, x east, y north, z up, the root at 0, 0, 0 (then moved). Angles: az = compass-free direction (east 0, counter-clockwise), elevation e from the horizontal.
Species (August habit; research/grass_herbs_ground.md 2 and 4):  crab = mehishiba, lying forked stems with short broad leaves, thin fingers | foxtail = enokorogusa, kneed culms, brushes (gold = kin-enokoro)
| goose = ohishiba, flat wheel, comb fingers | kaze = kazekusa, narrow arching leaves, violet panicle | sedge = kayatsurigusa, long bracts | chigaya, upright shoots, red tips | susuki, fountain with a pale midrib, no plume | sorghum = seiban-morokoshi, man-high culms with broad arching leaves and an open panicle: railway sides and verges
| dry = dead annual grass | seedling | thatch = straw lying about.
"""
import math

import numpy as np

# strips of the picture: name -> number of columns (tex_grass.py paints them, foot at the bottom)
STRIPS = {"green": 10, "thin": 8, "half": 4, "straw": 8, "susuki": 4, "stem": 6, "fcrab": 3, "fgoose": 3, "ear": 4, "panicle": 1, "umbel": 1,
          "scrab": 5, "sfox": 3, "sgoose": 2, "sthin": 2, "sstraw": 3,                # sprays: cards as large as a hand with ten leaves
          "schi": 1, "ssus": 1, "wcrab": 2, "wfox": 2, "wdry": 2, "wsorg": 1}                                                       # whole tufts of the far levels as the body behind real blades
ALIAS = {"schi": ("chigaya1",), "ssus": ("susuki1",), "wcrab": ("crab1", "crab2"), "wfox": ("fox1", "fox2"), "wdry": ("dry1", "dry2"), "wsorg": ("sorg1",)}
STEM = {"green": 0, "wine": 1, "straw": 2, "white": 3, "violet": 4, "brown": 5}
EAR = {"green": 0, "pale": 1, "tan": 2, "gold": 3}
SOLID = {"green", "thin", "half", "straw", "susuki", "stem", "fcrab", "fgoose"}      # real geometry: u + 1
PI = math.pi

_FINE = 12


def _curve(p, az, e0, e1, L, ts, daz=0.0, pw=1.0):
    """Points and tangents of an arc from p: elevation e0 at the foot, e1 at the end, the direction turns by daz."""
    t = (np.arange(_FINE) + 0.5) / _FINE
    e = e0 + (e1 - e0) * t ** pw
    a = az + daz * t
    d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1)
    c = np.concatenate([np.zeros((1, 3)), np.cumsum(d, 0) * (L / _FINE)])
    x = np.asarray(ts) * _FINE
    i = np.minimum(x.astype(int), _FINE - 1)
    f = (x - i)[:, None]
    return np.asarray(p) + c[i] * (1 - f) + c[i + 1] * f, d[i]


RINGS = {1: (0.0, 1.0), 2: (0.0, 0.46, 1.0), 3: (0.0, 0.28, 0.66, 1.0), 4: (0.0, 0.2, 0.46, 0.74, 1.0), 5: (0.0, 0.16, 0.36, 0.58, 0.8, 1.0), 6: (0.0, 0.14, 0.3, 0.48, 0.66, 0.84, 1.0)}
WIDTH = {                                                             # share of the full width along the blade
    "broad": ((0.0, 0.25, 0.55, 0.8, 1.0), (0.62, 1.0, 0.86, 0.50, 0.0)),        # crabgrass, foxtail: broadest in the lower third
    "thin": ((0.0, 0.3, 0.7, 0.9, 1.0), (0.85, 1.0, 0.80, 0.45, 0.0)),
    "even": ((0.0, 1.0), (1.0, 1.0)),
    "stem": ((0.0, 1.0), (1.0, 0.62)),
    "culm": ((0.0, 1.0), (1.0, 0.80)),                                            # under an ear: never thinner than a third of a pixel at the end of the near level
    "ear": ((0.0, 0.10, 0.34, 0.70, 0.90, 1.0), (0.46, 0.80, 1.0, 0.84, 0.52, 0.26)),      # the card itself is tapered (its picture is cut, not squeezed): whatever a small mip makes of the alpha, no ear ends square
    "finger": ((0.0, 1.0), (1.0, 0.85)),
}


CAP = {1: 1, 2: 3, 3: 4, 4: 5, 5: 6, 6: 6}


def corners(bend, L, segs):
    """Pieces of a blade: as many as its bend needs (about half a radian a corner), a straight or short one gets fewer. segs = what the caller has to spend."""
    n = 1 + 1.8 * abs(bend) * min(1.35, (L / 0.09) ** 0.5)
    return max(2 if L > 0.045 and segs > 1 else 1, min(CAP[segs] + (2 if L > 0.45 else 1 if L > 0.28 else 0), int(n + 0.5)))


def rings(n, pw=1.0):
    """Where the corners sit: every piece turns by nearly the same angle, also where a blade bends mostly at its end (pw > 1). Else a long blade is a bent wire."""
    x = np.arange(n + 1) / n
    return 0.30 * x + 0.70 * x ** (1.0 / pw)


class Plant:
    """Ribbons: P (n, 3) middle line, S (n, 3) half-width direction, W (n,) width; the rest per ribbon."""

    def __init__(self, rng):
        self.rng = rng
        self.P, self.S, self.W, self.N, self.info = [], [], [], [], []       # info: strip, column, v0, v1, dry, stem number, leaf number, flex, kind
        self.nstem = 0
        self._leaf = 0
        self.whole = True                                                    # False while the atlas photographs it: no pictures of itself as body

    def ribbon(self, P, S, W, N, strip, col, v=(0.0, 1.0), dry=1.0, stem=0, flex=1.0, kind="leaf"):
        self._leaf += 1
        self.P.append(P); self.S.append(S); self.W.append(np.asarray(W, float)); self.N.append(N)
        self.info.append((strip, int(col) % STRIPS[strip], v[0], v[1], dry, stem, self._leaf, flex, kind))

    def leaf(self, p, az, e0, e1, L, w, strip="green", segs=3, twist=0.0, daz=0.0, shape="broad", col=None, v=(0.0, 1.0), dry=1.0, stem=0, flex=1.0, kind="leaf", pw=1.0, roll=0.0):
        r = self.rng
        ts = rings(corners(e1 - e0, L, segs), pw) if shape in ("broad", "thin") else RINGS[segs]
        P, T = _curve(p, az, e0, e1, L, ts, daz, pw)
        a = az + daz * np.asarray(ts)
        s0 = np.stack([np.sin(a), -np.cos(a), np.zeros(len(ts))], 1)          # to the right of somebody who looks along the blade from above
        n0 = np.cross(s0, T)
        k = roll + twist * np.asarray(ts)
        S = s0 * np.cos(k)[:, None] + n0 * np.sin(k)[:, None]
        N = n0 * np.cos(k)[:, None] - s0 * np.sin(k)[:, None]
        W = w * np.interp(ts, *WIDTH[shape])
        self.ribbon(P, S, W, N, strip, r.randrange(STRIPS[strip]) if col is None else col, v, dry, stem, flex, kind)
        return P, T

    def stem(self, p, az, e0, e1, L, w, col, segs=3, daz=0.0, stem=0, flex=1.0, pw=1.0, cross=False, shape="stem"):
        """A stalk: one ribbon broadside to the sky or to the eye; cross = two of them at right angles (culms that stand free)."""
        roll = self.rng.uniform(-0.5, 0.5)
        P, T = self.leaf(p, az, e0, e1, L, w, "stem", segs, 0.0, daz, shape, STEM[col], (0.0, 1.0), 1.0, stem, flex, "stem", pw, roll)
        if cross:
            self.leaf(p, az, e0, e1, L, w, "stem", segs, 0.0, daz, shape, STEM[col], (0.0, 1.0), 1.0, stem, flex, "stem", pw, roll + PI / 2)
        return P, T

    def ear(self, p, T, L, w, strip, col, nod=0.35, segs=2, stem=0, n=2, stretch=1.0):
        """A brush or panicle: n cards through its axis, bent by nod (radians, towards the side it leans to)."""
        r = self.rng
        az = math.atan2(T[1], T[0])
        e = math.asin(max(-1.0, min(1.0, float(T[2]))))
        k0 = r.uniform(0, PI)
        for k in range(n):
            self.leaf(p, az, e, e - nod, L, w, strip, segs, 0.0, 0.0, "ear" if strip == "ear" else "even", col, (0.0, 1.0), 1.0, stem, 1.0, "ear", 1.25, k0 + k * PI / n)

    def spray(self, p, az, e0, e1, L, w, strip, segs=2, fold=0.3, twist=0.0, daz=0.0, col=None, stem=0, flex=0.7, dry=1.0, pw=1.0, roll=0.0):
        """A hand-sized card with a shoot of many leaves: bent along its length, folded along its middle (two halves that rise by `fold`). fold = 0: one card."""
        r = self.rng
        ts = RINGS[segs]
        P, T = _curve(p, az, e0, e1, L, ts, daz, pw)
        a = az + daz * np.asarray(ts)
        s0 = np.stack([np.sin(a), -np.cos(a), np.zeros(len(ts))], 1)
        n0 = np.cross(s0, T)
        k = (roll + twist * np.asarray(ts))[:, None]
        S, N = s0 * np.cos(k) + n0 * np.sin(k), n0 * np.cos(k) - s0 * np.sin(k)
        col = r.randrange(STRIPS[strip]) if col is None else col
        mirror = r.random() < 0.5
        leaf = self._leaf
        if not fold:
            self.ribbon(P, S, np.full(len(ts), w), N, strip, col, (0.0, 1.0), dry, stem, flex, "spray")
            self.info[-1] += ((-1, 1, mirror),)
            return P, T
        for side in (-1, 1):
            d = S * math.cos(fold) + N * (math.sin(fold) * side)                # to the right along this half
            self.ribbon(P + d * (side * w / 4), d, np.full(len(ts), w / 2), N * math.cos(fold) - S * (math.sin(fold) * side), strip, col, (0.0, 1.0), dry, stem, flex, "spray")
            self.info[-1] += ((min(side, 0), max(side, 0), mirror),)
            self._leaf = leaf + 1                                               # both halves are one leaf for the shader
        return P, T

    def add(self, o, d=(0, 0, 0)):
        d = np.asarray(d, float)
        for P in o.P:
            self.P.append(P + d)
        self.S += o.S; self.W += o.W; self.N += o.N
        self.info += [i[:5] + (i[5] + self.nstem, i[6] + self._leaf) + i[7:] for i in o.info]
        self.nstem += o.nstem + 1
        self._leaf += o._leaf
        return self

    def move(self, d):
        d = np.asarray(d, float)
        self.P = [P + d for P in self.P]
        return self

    def age(self, f):
        """f < 1: the whole plant yellower (vertex colour B), as grass is in August: some plants, not all of them."""
        self.info = [i[:4] + (i[4] * f,) + i[5:] for i in self.info]
        return self

    def tris(self):
        return sum(2 * (len(W) - 1) - (1 if W[-1] <= 1e-6 else 0) for W in self.W)

    def height(self):
        return max(float(P[:, 2].max()) for P in self.P)

    def points(self):
        """Samples (x, y, z) and leaf areas for the light inside the plant."""
        q, a = [], []
        for P, W in zip(self.P, self.W):
            d = np.linalg.norm(np.diff(P, axis=0), axis=1)
            q.append((P[1:] + P[:-1]) / 2)
            a.append(d * (W[1:] + W[:-1]) / 2)
        return np.concatenate(q), np.concatenate(a)

    def soup(self, rects, wind=None, up=0.45):
        """dict of arrays per corner point: V, UV, N, C (R = 1 for now), F triangles. rects: strip -> (u0, v0, u1, v1) of the whole strip or list of columns. wind(P, flex) -> weight 0-1."""
        groups = {}
        for i, W in enumerate(self.W):
            groups.setdefault((len(W), bool(W[-1] <= 1e-6)), []).append(i)
        out, base = {"V": [], "UV": [], "N": [], "C": [], "F": []}, 0
        for (n, tip), ids in sorted(groups.items()):
            P, S, N = (np.stack([getattr(self, k)[i] for i in ids]) for k in "PSN")
            W = np.stack([self.W[i] for i in ids])
            inf = [self.info[i] for i in ids]
            R = np.array([rects[q[0]][q[1]] for q in inf])                      # u0 v0 u1 v1
            v = np.array([(q[2], q[3]) for q in inf])
            ts = np.linalg.norm(np.diff(P, axis=1), axis=2)
            ts = np.concatenate([np.zeros((len(ids), 1)), np.cumsum(ts, 1)], 1)
            ts = ts / np.maximum(ts[:, -1:], 1e-9)
            vv = R[:, 1:2] + (R[:, 3:4] - R[:, 1:2]) * (v[:, :1] + (v[:, 1:] - v[:, :1]) * ts)
            off = np.array([1.0 if q[0] in SOLID else 0.0 for q in inf])[:, None]
            card = np.array([q[8] in ("ear", "spray") for q in inf])[:, None]
            inset = np.where(card, 0.004, 0.06) * (R[:, 2:3] - R[:, 0:1])
            u0, u1 = R[:, 0:1] + inset + off, R[:, 2:3] - inset + off
            part = np.array([q[0] == "ear" for q in inf])[:, None]             # tapered cards show the same part of their picture
            if part.any():
                k_ = np.where(part, W / np.maximum(W.max(1, keepdims=True), 1e-9), 1.0)
                mid_, half_ = (u0 + u1) / 2, (u1 - u0) / 2
                u0, u1 = mid_ - half_ * k_, mid_ + half_ * k_
            for j, q in enumerate(inf):
                if len(q) > 9:                                                  # half of a folded spray, or its mirror picture
                    a0, a1, mirror = q[9]
                    a0, a1 = (a0 + 1) / 2, (a1 + 1) / 2
                    if mirror:
                        a0, a1 = 1 - a0, 1 - a1
                    u0[j], u1[j] = u0[j] + (u1[j] - u0[j]) * a0, u0[j] + (u1[j] - u0[j]) * a1
            a, b = P - S * W[..., None] / 2, P + S * W[..., None] / 2
            ear = np.array([q[8] == "ear" for q in inf])[:, None, None]
            flip = np.where(N[..., 2:3] < 0, -1.0, 1.0)
            soft = N * flip * (1 - up) + np.array([0, 0, up])
            soft = soft / np.maximum(np.linalg.norm(soft, axis=2, keepdims=True), 1e-9)
            Na = np.where(ear, _unit(-S * 0.30 + N * flip * 0.30 + [0, 0, 0.55]), soft)      # little roundness: with more of it one half of every ear was black in the sun
            Nb = np.where(ear, _unit(S * 0.30 + N * flip * 0.30 + [0, 0, 0.55]), soft)
            fx = np.array([q[7] for q in inf])[:, None]
            wt = np.clip(P[..., 2] / 0.45, 0, 1) ** 1.3 * fx if wind is None else wind(P, fx)
            C = np.empty(P.shape[:2] + (4,))
            C[..., 0] = 1.0
            C[..., 1] = 1.0 - np.clip(wt, 0, 1)
            C[..., 2] = np.array([q[4] for q in inf])[:, None]
            C[..., 3] = np.array([((q[5] % 16) * 16 + q[6] % 16) / 255.0 for q in inf])[:, None]
            k = len(ids)
            V = np.stack([a, b], 2).reshape(k, 2 * n, 3)
            UV = np.stack([np.stack([np.broadcast_to(u0, vv.shape), vv], 2), np.stack([np.broadcast_to(u1, vv.shape), vv], 2)], 2).reshape(k, 2 * n, 2)
            NN = np.stack([Na, Nb], 2).reshape(k, 2 * n, 3)
            CC = np.repeat(C, 2, 1)
            f = []
            for j in range(n - 1):
                p = 2 * j
                f += [(p, p + 1, p + 3), (p, p + 3, p + 2)]
            m = 2 * n
            if tip:                                                             # one point at the tip
                V[:, m - 2] = P[:, -1]
                UV[:, m - 2, 0] = (UV[:, m - 2, 0] + UV[:, m - 1, 0]) / 2
                NN[:, m - 2] = _unit(NN[:, m - 2] + NN[:, m - 1])
                m -= 1
                V, UV, NN, CC = V[:, :m], UV[:, :m], NN[:, :m], CC[:, :m]
                f = f[:-2] + [(2 * n - 4, 2 * n - 3, 2 * n - 2)]
            F = (np.arange(k)[:, None, None] * m + np.array(f)[None]).reshape(-1, 3) + base
            base += k * m
            for key, x in (("V", V), ("UV", UV), ("N", NN), ("C", CC)):
                out[key].append(x.reshape(-1, x.shape[-1]))
            out["F"].append(F)
        return {k: np.concatenate(x) for k, x in out.items()}

    # ------------------------------------------------------------ into its place

    def settle(self, x, y, z, planes=(), reach=None, ground=None, sink=None):
        """Moves the plant to x, y, z. planes (nx, ny, d): stays on the side x * nx + y * ny >= d. reach(az array) = free metres round the root (0.5 = free). ground(x, y arrays) = height of the ground
        beside the plant (nan = unknown): what lies on the ground follows it over a kerb edge, what stands does not."""
        n = [len(P) for P in self.P]
        A = np.concatenate(self.P)
        if reach is not None:
            r = np.hypot(A[:, 0], A[:, 1])
            lim = reach(np.arctan2(A[:, 1], A[:, 0]))
            lim = np.where(lim >= 0.499, 9.0, np.maximum(lim - 0.012, 0.0))
            f = np.where(r > lim, lim / np.maximum(r, 1e-6), 1.0)
            over = (1 - f) * r
            A[:, :2] *= f[:, None]
            A[:, 2] += np.where(A[:, 2] > 0.02, over * 0.5, 0.0)                    # what finds a wall leans up on it
        A += [x, y, z]
        for nx, ny, d in planes:
            k = np.maximum(0.0, d + 0.012 - (A[:, 0] * nx + A[:, 1] * ny))
            A[:, 0] += nx * k
            A[:, 1] += ny * k
        if ground is not None:
            g = ground(A[:, 0], A[:, 1]) - z
            low = A[:, 2] - z
            g = np.where(np.isnan(g), 0.0, np.clip(g, -0.17, 0.05))
            g = np.where(g > 0.045, 0.0, g)
            A[:, 2] += g * np.exp(-np.maximum(low, 0) / np.where(g < 0, 0.10, 0.05))
        self.P = np.split(A, np.cumsum(n)[:-1])
        return self


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- helpers of the species

def fan(rng, n, away=None, open_=1.45):
    """n directions: all round, or a fan to the free side of a wall or kerb (away = 2D vector)."""
    if away is None:
        a0 = rng.uniform(0, 2 * PI)
        return [a0 + 2 * PI * (k + rng.uniform(-0.35, 0.35)) / n for k in range(n)]
    a0 = math.atan2(away[1], away[0])
    a = [a0 + open_ * (2 * (k + rng.uniform(0.1, 0.9)) / n - 1) for k in range(n)]
    rng.shuffle(a)
    return a


def _n(rng, x, least=0):
    """x rounded by chance: 2.3 is 2 in seven of ten plants."""
    return max(least, int(x) + (rng.random() < x - int(x)))


def _deep(rng):
    return -rng.uniform(0.008, 0.03)                                          # roots sit at uneven depth


def thatch(P, n, r, away=None, strip="straw", z=0.006, size=(0.05, 0.13), w=(0.004, 0.0065), stem=None):
    """Dead blades lying about: they cross the border of the plant."""
    rng = P.rng
    st = P.nstem if stem is None else stem
    for az in fan(rng, max(n, 1), away, 2.0)[:n]:
        q = r * math.sqrt(rng.random())
        p = (math.cos(az) * q, math.sin(az) * q, z + rng.uniform(0, 0.012))
        L = rng.uniform(*size)
        e = rng.uniform(-0.05, 0.22)
        P.leaf(p, az + rng.gauss(0, 0.9), e, -e - rng.uniform(0.0, 0.18), L, rng.uniform(*w), strip, 2, rng.uniform(-0.8, 0.8), rng.uniform(-0.7, 0.7), "thin", dry=1.0, stem=st, flex=0.0)


# ---------------------------------------------------------------- species

def crab(P, h, q=1.0, away=None, dry=0.12, ears=None, spread=None):
    """メヒシバ: stems lie on the ground, root and fork; short broad soft leaves in two rows; only the ends rise."""
    rng = P.rng
    s = spread or min(0.46, 0.10 + 0.95 * h) * rng.uniform(0.85, 1.2)
    big = min(1.25, 0.72 + 1.3 * h)
    n = _n(rng, (3.6 + 7 * s) * min(q, 1.2) ** 0.7, 3)
    segs = 3 if q > 0.7 else 2
    leafw = lambda L: min(0.0115, max(0.0060, L * rng.uniform(0.082, 0.11)))

    def shoot(p, az, e0, e1, L, st, first=0.12, lying=True):
        red = rng.random() < 0.55
        C, T = P.stem(p, az, e0, e1, L, 0.0034, "wine" if red and lying else "green", 3 if L > 0.12 else 2, rng.uniform(-0.5, 0.5), st, 0.25 if lying else 0.7, 1.6 if lying else 1.0)
        m = _n(rng, L / (0.032 if q > 0.7 else 0.042), 2)
        side = rng.choice((-1, 1))
        for k in range(m):
            t = first + (1 - first) * (k + rng.uniform(0.1, 0.6)) / m
            i = min(len(C) - 2, int(t * (len(C) - 1)))
            f = t * (len(C) - 1) - i
            c = C[i] * (1 - f) + C[i + 1] * f
            a = math.atan2(*(C[i + 1] - C[i])[[1, 0]])
            Lk = rng.uniform(0.060, 0.110) * big * (0.75 + 0.5 * math.sin(PI * min(1.0, t + 0.15)))
            old = t < 0.4 and rng.random() < dry * 2.2
            e = rng.uniform(0.15, 0.75) if lying else rng.uniform(0.5, 1.0)
            P.leaf(c + [0, 0, 0.002], a + side * rng.uniform(0.75, 1.25), e if not old else 0.05, e - rng.uniform(0.7, 1.7) if not old else -0.15, Lk, leafw(Lk),
                   "straw" if old and rng.random() < 0.6 else "half" if old else "green", segs, rng.uniform(-0.5, 0.5), rng.uniform(-0.35, 0.35), "broad", stem=st, flex=0.6, dry=rng.uniform(0.88, 1.0))
            side = -side
        if not old and L > 0.05:                                               # the end leaf goes on in the line of the stem
            Lk = rng.uniform(0.07, 0.11) * big
            P.leaf(C[-1], math.atan2(T[-1][1], T[-1][0]), rng.uniform(0.7, 1.2), rng.uniform(-0.4, 0.4), Lk, leafw(Lk), "green", segs, rng.uniform(-0.6, 0.6), 0, "broad", stem=st)
        return C, T
    ends = []
    fold = lambda: rng.uniform(0.22, 0.50) if q > 0.75 else 0
    dirs = fan(rng, n, away)
    real = _n(rng, n * min(0.6, 0.42 * q)) if q > 0.45 else 0                   # so many shoots are modelled leaf by leaf, at the outline; the others are sprays
    for i, az in enumerate(dirs):
        P.nstem += 1
        st = P.nstem
        L = s * rng.uniform(0.6, 1.05)
        p = np.array([math.cos(az) * rng.uniform(0, 0.02), math.sin(az) * rng.uniform(0, 0.02), _deep(rng)])
        Ls = min(0.21, max(0.085, L * rng.uniform(0.75, 1.0))) * rng.uniform(0.9, 1.1)
        r0 = max(0.0, L - Ls) * rng.uniform(0.2, 0.8)
        c = "scrab"
        k = 4 if rng.random() < dry * 1.4 else rng.randrange(4)
        P.spray(p + [math.cos(az) * r0, math.sin(az) * r0, 0.012], az + rng.uniform(-0.25, 0.25), rng.uniform(0.18, 0.65) + 0.9 * max(0.0, h - 0.15), rng.uniform(-0.40, 0.15), Ls, Ls * 0.80, c, 2, fold(),
                rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), k, st, 0.45, rng.uniform(0.8, 1.0), 1.0, rng.uniform(-0.35, 0.35))
        if i < real:
            if rng.random() < 0.7:                                            # lying, the end comes up
                C, T = shoot(p, az, rng.uniform(0.25, 0.6), rng.uniform(-0.05, 0.02), L * 0.62, st)
                C2, T2 = shoot(C[-1], az + rng.uniform(-0.4, 0.4), 0.10, rng.uniform(0.35, 1.0), L * 0.5, st, 0.15, True)
                ends.append((C2[-1], T2[-1], st))
            else:
                C, T = shoot(p, az, rng.uniform(0.8, 1.25), rng.uniform(0.3, 0.9), h * rng.uniform(0.5, 0.85), st, 0.25, False)
                ends.append((C[-1], T[-1], st))
        else:
            ends.append((p + [math.cos(az) * L * 0.4, math.sin(az) * L * 0.4, 0.02], None, st))
    for az in fan(rng, 9, away, 1.8)[:_n(rng, 2.6 + 13 * h, 2)]:                 # the middle stands
        P.nstem += 1
        Ls = min(0.23, max(0.08, h * rng.uniform(0.75, 1.0)))
        d = rng.uniform(0.0, 0.50) * s
        P.spray((math.cos(az) * d, math.sin(az) * d, -0.004), az + rng.uniform(-0.9, 0.9), rng.uniform(0.65, 1.3), rng.uniform(0.0, 0.7), Ls, Ls * 0.80, "scrab", 2, fold(), rng.uniform(-0.5, 0.5), 0.0,
                rng.randrange(4), P.nstem, 0.7, rng.uniform(0.85, 1.0), 1.0, rng.uniform(-0.4, 0.4))
    m = ears if ears is not None else (_n(rng, (0.55 + 7 * h) * min(1.0, q + 0.3)) if h > 0.05 else 0)              # mid August: it flowers, also where it lies
    for k in range(m):
        p, T, st = ends[rng.randrange(len(ends))]
        r = math.hypot(p[0], p[1])
        az = math.atan2(p[1], p[0]) + rng.uniform(-0.8, 0.8) if r > 0.01 else rng.uniform(0, 2 * PI)
        q0 = np.array(p) * rng.uniform(0.2, 1.0)
        L = max(0.075, h * rng.uniform(0.75, 1.15) + 0.03 - q0[2])
        C, T = P.stem(q0, az, rng.uniform(0.80, 1.35), rng.uniform(0.70, 1.35), L, 0.0032, "green", 3 if q > 0.6 else 2, 0.0, st, 1.0, shape="culm")
        fingers(P, C[-1], T[-1], rng.randint(3, 6), rng.uniform(0.055, 0.095) * (0.85 + h), "fcrab", 0.0056, st, (0.25, 0.95), q=q)
    if h > 0.09:
        _body(P, 1 if h < 0.2 else 2, h * 0.95, "wcrab", away, (0.75, 1.15), (0.1, 0.5), s * 0.12, aspect=min(2.2, 2.3 * s / h), q=min(q, 0.7), flex=0.6)
    thatch(P, _n(rng, 5 * q * dry / 0.18), s * 0.6, away)


def runner(P, h, q=1.0, away=None, dry=0.16, ears=None, n=None, length=(0.13, 0.32)):
    """メヒシバ that creeps: two to four stems flat on the soil, forked, rooted at their nodes, short leaves in two rows, soil between the arms; finger ears stand up from the outer nodes.
    It joins patches with each other and lets their edge run out over the soil."""
    rng = P.rng
    m = n or rng.choice((2, 3, 3, 4) if q > 0.6 else (2, 2, 3))
    nodes, step = [], (0.031 if q > 0.6 else 0.038 if q > 0.4 else 0.047)

    def arm(p, az, L, fork, size, st):
        red = rng.random() < 0.65
        daz = rng.uniform(-0.8, 0.8)
        e1 = rng.uniform(0.25, 0.75)                                            # the end comes up
        C, T = _curve(p, az, 0.06, 0.02, L * 0.78, (0.0, 0.5, 1.0), daz)
        P.stem(p, az, 0.06, 0.02, L * 0.78, 0.0034, "wine" if red else "green", 2, daz, st, 0.0)
        D, U = P.stem(C[-1], az + daz, 0.10, e1, L * 0.30, 0.0030, "green", 2 if q > 0.4 else 1, rng.uniform(-0.3, 0.3), st, 0.3)
        k = max(3, int(L / (step * rng.uniform(0.9, 1.15))))
        side = rng.choice((-1, 1))
        for j in range(k):
            t = (j + rng.uniform(0.1, 0.7)) / k
            x = min(1.999, t / 0.78 * 2) if t < 0.78 else None
            c = C[int(x)] + (C[int(x) + 1] - C[int(x)]) * (x - int(x)) if x is not None else D[0] + (D[-1] - D[0]) * (t - 0.78) / 0.22
            a = az + daz * min(1.0, t / 0.78)
            Lk = (1.0 if q > 0.6 else 1.15) * (0.032 + 0.034 * math.sin(PI * min(1.0, 0.15 + 0.85 * t))) * rng.uniform(0.75, 1.25) * size
            old = t < 0.45 and rng.random() < dry * 2.4
            e = rng.uniform(0.20, 0.95) if not old else 0.1
            P.leaf(c + [0, 0, 0.002], a + side * rng.uniform(0.60, 1.25), e, e - rng.uniform(0.5, 1.4) if not old else -0.1, Lk, min(0.0098, max(0.0055, Lk * rng.uniform(0.13, 0.17))),
                   "straw" if old and rng.random() < 0.6 else "half" if old or rng.random() < 0.08 else "green", 2 if q > 0.3 or j % 2 else 1, rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4), "broad", stem=st, flex=0.25, dry=rng.uniform(0.86, 1.0))
            if t > 0.3:
                nodes.append((c, a, st))
            if fork and 0.25 < t < 0.7 and rng.random() < 0.42:
                arm(c, a - side * rng.uniform(0.5, 1.0), L * rng.uniform(0.40, 0.65), False, size * 0.9, st)
                fork = False
            side = -side
        Lk = rng.uniform(0.045, 0.075) * size
        P.leaf(D[-1], az + daz, e1, e1 - rng.uniform(0.4, 1.2), Lk, min(0.0095, Lk * 0.14), "green", 2, rng.uniform(-0.5, 0.5), 0, "broad", stem=st, flex=0.4)
    for az in fan(rng, m, away, 1.25):
        P.nstem += 1
        arm(np.array([math.cos(az) * 0.008, math.sin(az) * 0.008, 0.001]), az, rng.uniform(*length), True, rng.uniform(0.85, 1.15), P.nstem)
    k = ears if ears is not None else _n(rng, 1.35)
    for _ in range(k):
        c, a, st = nodes[rng.randrange(len(nodes))]
        L = max(0.07, h * rng.uniform(0.9, 1.7))
        C, T = P.stem(c, a + rng.uniform(-0.7, 0.7), rng.uniform(0.55, 1.0), rng.uniform(0.95, 1.4), L, 0.0032, "green", 2, 0.0, st, 0.9, shape="culm")
        fingers(P, C[-1], T[-1], rng.randint(3, 6), rng.uniform(0.050, 0.090), "fcrab", 0.0056, st, (0.30, 1.0), q=q)
    thatch(P, _n(rng, 3 * q), length[1] * 0.6, away, z=0.003, size=(0.04, 0.10))


def fingers(P, p, T, n, L, strip, w, st, spread, curl=0.35, lower=0.35, q=1.0):
    """The fingers of メヒシバ (thin, two storeys) and オヒシバ (combs, one point)."""
    rng, n_ = P.rng, 2 if q > 0.6 else 1
    az = math.atan2(T[1], T[0])
    e = math.asin(max(-1, min(1, float(T[2]))))
    T = np.asarray(T, float)
    s = np.array([-math.sin(az), math.cos(az), 0.0])
    b = np.cross(T, s)
    a0 = rng.uniform(0, 2 * PI)
    for k in range(n):
        a = a0 + 2 * PI * k / n + rng.uniform(-0.4, 0.4)
        o = rng.uniform(*spread)
        d = T * math.cos(o) + (s * math.cos(a) + b * math.sin(a)) * math.sin(o)
        low = rng.random() < lower
        q = np.asarray(p) - (T * rng.uniform(0.006, 0.016) if low else 0)
        fa, fe = math.atan2(d[1], d[0]), math.asin(max(-1, min(1, float(d[2]))))
        P.leaf(q, fa, fe, fe - rng.uniform(0.1, curl * 2), L * rng.uniform(0.7, 1.1), w, strip, n_, 0.0, 0.0, "finger", stem=st, flex=1.0, kind="leaf", roll=rng.uniform(-0.7, 0.7))


def foxtail(P, h, q=1.0, away=None, dry=0.12, gold=False, n=None, ripe=0.12):
    """エノコログサ: kneed culms that slant to all sides, leaves that twist, brushes of different age round the rim; the foot is straw."""
    rng = P.rng
    m = n or _n(rng, (3.6 + 9 * h) * min(q, 1.2) ** 0.8, 3)
    segs = 4 if q > 0.9 else 3 if q > 0.3 else 2
    wide = 0.035 + 0.17 * min(h, 0.6)                                           # a stand of several plants, not a fountain out of one point
    roots = [(wide * math.sqrt(rng.random()), rng.uniform(0, 2 * PI)) for _ in range(max(2, int(1.5 + 7 * h)))]
    if away is not None:
        roots = [(d, math.atan2(away[1], away[0]) + (a - PI) * 0.5) for d, a in roots]
    for i, az in enumerate(fan(rng, m, away, 1.7)):
        P.nstem += 1
        st = P.nstem
        H = h * (rng.uniform(0.72, 1.06) if i else 1.0)
        lean = rng.uniform(0.10, 0.75) * (1.0 if i else 0.4)
        rd, ra = roots[i % len(roots)]
        az = az + rng.gauss(0, 0.5)
        p = np.array([math.cos(ra) * rd + rng.gauss(0, 0.006), math.sin(ra) * rd + rng.gauss(0, 0.006), _deep(rng)])
        eared = rng.random() < 0.72 or i == 0
        L = H * rng.uniform(0.82, 0.95) / max(0.55, math.cos(lean)) * (1.0 if eared else 0.62)
        e0 = PI / 2 - min(1.25, lean + rng.uniform(0.15, 0.5))                  # the knee: flat at the foot, then up
        e1 = PI / 2 - lean * rng.uniform(0.5, 1.1)
        C, T = P.stem(p, az, e0, e1, L, 0.0042 if eared else 0.0034, "wine" if rng.random() < 0.22 else "green", 4 if q > 0.6 else 3, rng.uniform(-0.3, 0.3), st, 1.0, 0.7, cross=eared and q > 0.3 and H > 0.2, shape="culm")
        k = _n(rng, (1.2 + 1.7 * H / 0.4) * min(1.0, 0.45 + 0.55 * q), 1)
        side = rng.uniform(0, 2 * PI)
        for j in range(k):
            t = 0.06 + 0.66 * (j + rng.uniform(0, 0.6)) / k
            x = t * (len(C) - 1)
            a = min(len(C) - 2, int(x))
            c = C[a] + (C[a + 1] - C[a]) * (x - a)
            Lk = rng.uniform(0.09, 0.165) * (0.62 + 0.85 * min(1.0, H / 0.45)) * (0.75 + 0.5 * math.sin(PI * min(1, t * 1.3 + 0.1)))
            old = j == 0 and rng.random() < 2.4 * dry
            b = side + j * PI + rng.gauss(0, 0.5)
            e = rng.uniform(0.65, 1.15)
            P.leaf(c, b, e if not old else 0.2, e - rng.uniform(1.0, 2.1) if not old else -0.7, Lk, min(0.0135, max(0.0065, Lk * rng.uniform(0.065, 0.085))),
                   ("straw" if rng.random() < 0.65 else "half") if old else "half" if rng.random() < dry * 0.6 else "green", segs, rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 0.5), "broad",
                   stem=st, flex=0.9, dry=rng.uniform(0.88, 1.0))
        if eared:
            kind = "gold" if gold else "tan" if rng.random() < ripe else rng.choice(("green", "green", "pale"))
            Le = rng.uniform(0.050, 0.095) * (0.72 + 0.42 * min(1.0, h / 0.45))
            P.ear(C[-1] - np.asarray(T[-1]) * 0.004, T[-1], Le, 0.007 + Le * 0.20, "ear", EAR[kind], rng.uniform(0.1, 1.15) if kind != "gold" else 0.12, 3 if q > 0.3 else 2, st, 2)
    for i, az in enumerate(fan(rng, _n(rng, 3.4 + 9 * h, 3), away, 1.8)):        # leaves of the young shoots: the body of the tuft; low ones outside, upright ones in the middle
        P.nstem += 1
        Ls = min(0.42, 0.07 + h * rng.uniform(0.42, 0.72))
        e = rng.uniform(1.05, 1.50) if i % 3 else rng.uniform(0.45, 0.80)
        r0, ra = roots[(i + 1) % len(roots)]
        r0, az = r0 + rng.uniform(0.0, 0.02), az + rng.gauss(0, 0.7)
        z0 = _deep(rng) if h < 0.40 or i % 2 else h * rng.uniform(0.10, 0.36)       # tall plants carry leaves half way up
        P.spray((math.cos(ra) * r0, math.sin(ra) * r0, z0), az, e, e - rng.uniform(0.5, 1.2), Ls, Ls * (0.95 if z0 < 0 else 0.80), "sfox" if z0 < 0 else "scrab", 2, rng.uniform(0.25, 0.5) if q > 0.75 else 0, rng.uniform(-0.3, 0.3), 0.0,
                (rng.randrange(2) if i % 3 else 2) if z0 < 0 else rng.randrange(4), P.nstem, 0.6, rng.uniform(0.88, 1.0), 1.0, rng.uniform(-0.25, 0.25))
    if h > 0.14:
        _body(P, 2 if h < 0.35 else 3, min(0.34, h * 0.70), "sfox", away, (1.05, 1.50), (0.1, 0.6), 0.03 + 0.05 * h, aspect=0.95, q=min(q, 0.7), flex=0.8)        # a picture of a whole tuft reads as a combed slab from 1 m
    thatch(P, _n(rng, 6 * q * dry / 0.2), 0.07 + 0.12 * h, away)


def plume(P, h, q=1.0, away=None, dry=0.15, n=None):
    """A foxtail of rich soil that has shot up over the others: two to four straight culms of 70 to 110 cm, long pale brushes that nod. They make the outline of a patch against a dark wall."""
    rng = P.rng
    m = n or rng.choice((2, 3, 3, 4))
    for i, az in enumerate(fan(rng, m, away, 1.9)):
        P.nstem += 1
        st, lean = P.nstem, rng.uniform(0.04, 0.24) * (1.0 if i else 0.4)
        H = h * (rng.uniform(0.80, 0.97) if i else 1.0)
        r0 = rng.uniform(0.0, 0.05)
        kind = rng.choice(("pale", "pale", "pale", "green", "tan"))
        Le = rng.uniform(0.080, 0.125) * min(1.0, 0.55 + 0.5 * h)
        L = (H - Le * 0.80) / math.cos(lean)
        C, T = P.stem((math.cos(az) * r0, math.sin(az) * r0, _deep(rng)), az, PI / 2 - lean * 0.6, PI / 2 - lean * 1.5, L, 0.0050 if q > 0.4 else 0.0085, "green" if rng.random() < 0.7 else "straw", 4 if q > 0.4 else 3, rng.uniform(-0.2, 0.2), st, 1.0,
                      cross=True, shape="culm")
        k = 4 if q > 0.45 else 2
        side = rng.uniform(0, 2 * PI)
        for j in range(k):
            t = 0.16 + 0.62 * (j + rng.uniform(0, 0.5)) / k
            x = t * (len(C) - 1)
            a = min(len(C) - 2, int(x))
            c = C[a] + (C[a + 1] - C[a]) * (x - a)
            Lk, e = rng.uniform(0.17, 0.27), rng.uniform(0.80, 1.20)
            old = j == 0 and rng.random() < 3 * dry
            P.leaf(c, side + j * PI + rng.gauss(0, 0.5), e, e - rng.uniform(1.2, 2.2), Lk, rng.uniform(0.0105, 0.0140), "half" if old else "green", 4 if q > 0.45 else 3, rng.uniform(-0.8, 0.8), rng.uniform(-0.4, 0.4), "broad", stem=st, flex=0.9,
                   dry=rng.uniform(0.85, 1.0))
        P.ear(C[-1] - np.asarray(T[-1]) * 0.004, T[-1], Le, (0.008 + Le * 0.19) * (1.0 if q > 0.4 else 1.15), "ear", EAR[kind], rng.uniform(0.25, 1.25), 3 if q > 0.4 else 2, st, 2)
    _body(P, 3, min(0.30, h * 0.36), "sfox", away, (0.95, 1.45), (0.2, 0.8), 0.05, aspect=0.95, q=q, flex=0.7)


def goose(P, h, q=1.0, away=None, dry=0.15, ears=None):
    """オヒシバ: a flat, tough wheel of folded leaves with a white foot; thick comb fingers."""
    rng = P.rng
    n = _n(rng, (6 + 14 * min(h, 0.35)) * min(q, 1.2) ** 0.8, 4)
    flat = 0.35 if h < 0.18 else 0.75
    R = min(0.24, 0.085 + 0.40 * h)
    for i, az in enumerate(fan(rng, n, away, 1.75)):
        if i % 4 == 0:
            P.nstem += 1
        out = (i + 0.5) / n
        e = rng.uniform(0.10, 0.45) + flat * (1 - out) * rng.uniform(0.8, 1.6)
        L = R * rng.uniform(0.75, 1.25)
        old = out > 0.6 and rng.random() < dry * 2.2
        c, s = math.cos(az), math.sin(az)
        P.leaf((c * 0.008, s * 0.008, _deep(rng) * 0.6), az, min(1.45, e), min(1.45, e) - rng.uniform(0.25, 0.75), L, rng.uniform(0.0050, 0.0064), "straw" if old else "thin", 3 if q > 0.6 else 2,
               rng.uniform(-0.35, 0.35), rng.uniform(-0.12, 0.12), "thin", stem=P.nstem, flex=0.5, pw=2.2, dry=rng.uniform(0.85, 1.0))
        if i % 3 == 0 and q > 0.5:                                             # the pale, flat fan of the sheaths
            P.leaf((0, 0, -0.01), az, 0.75, 0.55, rng.uniform(0.035, 0.055), 0.008, "stem", 1, 0, 0, "even", STEM["white"], stem=P.nstem, flex=0.1)
    for i, az in enumerate(fan(rng, 3 if h < 0.2 else 4, away, 1.6)):
        P.nstem += 1
        Ls = R * rng.uniform(0.80, 1.15)
        e = rng.uniform(0.15, 0.40) + (flat * 0.7 if i % 2 else 0)
        P.spray((0, 0, _deep(rng) * 0.4), az, e, e - rng.uniform(0.1, 0.5), Ls, Ls * 1.05, "sgoose", 2 if q > 0.6 else 1, rng.uniform(0.2, 0.4) if q > 0.75 else 0, 0.0, 0.0, None, P.nstem, 0.4,
                rng.uniform(0.85, 1.0), 1.5, rng.uniform(-0.2, 0.2))
    m = ears if ears is not None else _n(rng, (1.0 + 9 * h) * min(1.0, q + 0.2))
    for az in fan(rng, max(1, m), away, 1.5)[:m]:
        P.nstem += 1
        L = max(0.07, h * rng.uniform(0.7, 1.05))
        lean = rng.uniform(0.15, 0.8 if h > 0.18 else 1.15)
        C, T = P.stem((0, 0, _deep(rng)), az, PI / 2 - lean - 0.2, PI / 2 - lean * 0.7, L, 0.0038, "green", 3 if q > 0.6 else 2, 0, P.nstem, 0.8)
        fingers(P, C[-1], T[-1], rng.randint(3, 6), rng.uniform(0.045, 0.075), "fgoose", 0.0085, P.nstem, (0.45, 1.05), 0.12, 0.15, q)
    thatch(P, _n(rng, 5 * q * dry / 0.2), R * 0.7, away)


def kaze(P, h, q=1.0, away=None, dry=0.15, ears=None):
    """カゼクサ: a tough tuft of narrow arching leaves, over it the violet haze of open panicles."""
    rng = P.rng
    n = _n(rng, (6 + 10 * h) * min(q, 1.2) ** 0.8, 5)
    for i, az in enumerate(fan(rng, n, away, 1.9)):
        if i % 4 == 0:
            P.nstem += 1
        old = rng.random() < dry
        L = min(0.36, 0.55 * h + 0.06) * rng.uniform(0.7, 1.25)
        e = rng.uniform(0.75, 1.42) if not old else rng.uniform(0.2, 0.9)
        r0 = rng.uniform(0, 0.03)
        P.leaf((math.cos(az) * r0, math.sin(az) * r0, _deep(rng)), az, e, e - rng.uniform(1.1, 2.2), L, rng.uniform(0.0050, 0.0062), "straw" if old else "thin", 4 if q > 0.7 else 3, rng.uniform(-0.8, 0.8),
               rng.uniform(-0.25, 0.25), "thin", stem=P.nstem, pw=1.6)
    for az in fan(rng, 4 if q > 0.6 else 3, away, 1.9):
        P.nstem += 1
        Ls = min(0.34, 0.5 * h + 0.05) * rng.uniform(0.8, 1.1)
        e = rng.uniform(0.85, 1.4)
        P.spray((math.cos(az) * 0.02, math.sin(az) * 0.02, _deep(rng)), az, e, e - rng.uniform(0.7, 1.5), Ls, Ls * 0.78, "sthin", 2, rng.uniform(0.25, 0.5) if q > 0.75 else 0, 0.0, 0.0, None, P.nstem, 0.7,
                rng.uniform(0.8, 1.0), 1.2, rng.uniform(-0.2, 0.2))
    m = ears if ears is not None else _n(rng, (1.2 + 3 * h) * min(1.0, q + 0.2))
    for az in fan(rng, max(1, m), away, 1.6)[:m]:
        P.nstem += 1
        le = rng.uniform(0.1, 0.5)
        L = h * rng.uniform(0.50, 0.62)
        C, T = P.stem((0, 0, 0), az, PI / 2 - le * 0.6, PI / 2 - le, L, 0.0032, "green", 3, 0, P.nstem)
        Le = h * rng.uniform(0.38, 0.46)
        P.ear(C[-1] - np.asarray(T[-1]) * 0.01, T[-1], Le, Le * 0.62, "panicle", 0, rng.uniform(0.1, 0.4), 2, P.nstem, 2)
    thatch(P, _n(rng, 7 * q), 0.10, away)


def sedge(P, h, q=1.0, away=None, dry=0.15):
    """カヤツリグサ: three-edged culms, long bracts like a propeller, yellow-green combs."""
    rng = P.rng
    m = _n(rng, 3.2 * min(1.0, q + 0.15), 2)
    for az in fan(rng, m, away, 1.5):
        P.nstem += 1
        st, le = P.nstem, rng.uniform(0.08, 0.55)
        L = h * rng.uniform(0.7, 1.0)
        C, T = P.stem((math.cos(az) * 0.01, math.sin(az) * 0.01, _deep(rng)), az, PI / 2 - le * 0.7, PI / 2 - le, L, 0.0036, "green", 3, 0, st, cross=q > 0.95)
        a0 = rng.uniform(0, 2 * PI)
        for k in range(3 if q > 0.5 else 2):
            e = rng.uniform(0.1, 0.7)
            P.leaf(C[-1], a0 + k * 2.1 + rng.uniform(-0.3, 0.3), e, e - rng.uniform(0.4, 0.9), rng.uniform(0.07, 0.15) * (0.7 + h), 0.0052, "thin", 2, 0, 0, "thin", stem=st)
        Le = rng.uniform(0.055, 0.080) * (0.8 + 0.6 * h)
        P.ear(C[-1], T[-1], Le, Le * 1.25, "umbel", 0, 0.0, 1, st, 2)
        for k in range(3):
            a = a0 + k * 2.1 + rng.uniform(-0.6, 0.6)
            e = rng.uniform(0.7, 1.3)
            P.leaf((0, 0, _deep(rng)), a, e, e - rng.uniform(0.9, 1.7), h * rng.uniform(0.45, 0.8), 0.0054, "straw" if rng.random() < dry else "thin", 3, rng.uniform(-0.4, 0.4), 0, "thin", stem=st)


def _body(P, n, L, strip, away, e=(0.6, 1.3), drop=(0.5, 1.3), r=0.02, aspect=0.79, fold=(0.22, 0.45), q=1.0, col=None, flex=0.5):
    """n sprays round the foot."""
    rng = P.rng
    if strip in ALIAS and not P.whole:
        return
    for az in fan(rng, max(n, 1), away, 1.9)[:n]:
        P.nstem += 1
        Ls = L * rng.uniform(0.75, 1.15)
        a = rng.uniform(*e)
        P.spray((math.cos(az) * r, math.sin(az) * r, _deep(rng)), az, a, a - rng.uniform(*drop), Ls, Ls * aspect, strip, 2 if q > 0.5 else 1, rng.uniform(*fold) if q > 0.75 else 0, rng.uniform(-0.3, 0.3), 0.0, col, P.nstem, flex,
                rng.uniform(0.8, 1.0), 1.2, rng.uniform(-0.3, 0.3))


def chigaya(P, h, q=1.0, away=None, dry=0.16, r=0.10, n=None):
    """チガヤ: single upright shoots out of a felt of straw, every third tip red-brown; no ears in August."""
    rng = P.rng
    m = n or _n(rng, 13 * min(q, 1.2), 7)
    for i in range(m):
        if i % 3 == 0:
            P.nstem += 1
            a, d = rng.uniform(0, 2 * PI), r * math.sqrt(rng.random())
            c = (math.cos(a) * d, math.sin(a) * d)
        old = rng.random() < dry
        az = rng.uniform(0, 2 * PI) if away is None or rng.random() < 0.5 else math.atan2(away[1], away[0]) + rng.gauss(0, 0.8)
        e = PI / 2 - abs(rng.gauss(0.08, 0.16))
        P.leaf((c[0] + rng.gauss(0, 0.006), c[1] + rng.gauss(0, 0.006), _deep(rng)), az, e, e - rng.uniform(0.15, 0.9), h * rng.uniform(0.55, 1.05) * (0.75 if old else 1), rng.uniform(0.0065, 0.009),
               "straw" if old else "half" if rng.random() < 0.14 else "green", 4 if q > 0.7 else 3, rng.uniform(-1.2, 1.2), rng.uniform(-0.2, 0.2), "thin", stem=P.nstem, pw=2.0, dry=rng.uniform(0.86, 1.0))
    _body(P, 1, 0.22, "sstraw", away, (0.2, 0.8), (0.3, 0.9), r * 0.5, q=q)
    _body(P, 2, h * 0.92, "schi", away, (1.25, 1.50), (0.2, 0.7), r * 0.6, aspect=0.70, q=min(q, 0.7))
    _body(P, 1, h * 0.55, "sthin", away, (0.9, 1.40), (0.4, 0.9), r * 0.5, q=min(q, 0.7))
    thatch(P, _n(rng, 6 * q), r * 1.3, away, z=0.015)


def susuki(P, h, q=1.0, away=None, dry=0.28):
    """ススキ: a fountain of blades with a pale midrib, last year's brown skirt at the foot; no white plume in August."""
    rng = P.rng
    n = _n(rng, 40 * min(q, 1.2), 16)
    r = 0.05 + 0.07 * h
    for i, az in enumerate(fan(rng, n, None)):
        if i % 4 == 0:
            P.nstem += 1
        if away is not None and rng.random() < 0.35:
            az = math.atan2(away[1], away[0]) + rng.gauss(0, 0.8)
        x = (i * 0.61803) % 1.0
        old = x > 0.72 and rng.random() < dry * 2.4
        e = PI / 2 - 0.05 - 0.75 * x ** 1.3 * rng.uniform(0.6, 1.2)
        L = min(1.12 * h + 0.10, h * (1.32 - 0.35 * x) * rng.uniform(0.75, 1.05))
        if old:
            e, L = rng.uniform(0.2, 1.0), h * rng.uniform(0.35, 0.7)
        d = r * math.sqrt(x)
        P.leaf((math.cos(az) * d, math.sin(az) * d, _deep(rng)), az + rng.gauss(0, 0.35), e, e - rng.uniform(1.0, 2.3), L, rng.uniform(0.0085, 0.0135), "straw" if old else "susuki", 6 if q > 0.8 or h > 1.5 else 5,
               rng.uniform(-0.9, 0.9), rng.uniform(-0.4, 0.4), "thin", stem=P.nstem, pw=2.2, dry=rng.uniform(0.85, 1.0))
    _body(P, 4, 0.24 + 0.16 * h, "sstraw", away, (0.35, 1.1), (0.4, 1.2), 0.05, q=q, col=1)
    _body(P, 4 if h > 1.4 else 3, h * 0.98, "ssus", None, (1.32, 1.53), (0.1, 0.4), 0.03, aspect=0.90, q=min(q, 0.7))
    _body(P, 3, 0.30 + 0.20 * h, "sthin", away, (0.9, 1.4), (0.5, 1.2), 0.05, q=q)
    thatch(P, _n(rng, 10 * q), 0.22, away, z=0.02, size=(0.10, 0.28), w=(0.007, 0.010))


def sorghum(P, h, q=1.0, away=None, dry=0.14, n=None):
    """セイバンモロコシ: three to six culms as high as a man, broad arching leaves with a white midrib up to the top, open reddish panicles; grows along every railway of the Kanto plain."""
    rng = P.rng
    m = n or _n(rng, 5.2 * min(1.0, q + 0.25), 3)
    for i, az in enumerate(fan(rng, m, away, 2.2)):
        P.nstem += 1
        st, le = P.nstem, rng.uniform(0.03, 0.22)
        H = h * (rng.uniform(0.66, 0.98) if i else 1.0)
        r0 = rng.uniform(0.01, 0.10)
        eared = rng.random() < (0.34 if i == 0 else 0.10)                     # in August the first panicles only
        L = H * (0.86 if eared else 0.80)
        C, T = P.stem((math.cos(az) * r0, math.sin(az) * r0, _deep(rng)), az, PI / 2 - le * 0.4, PI / 2 - le * 1.6, L, 0.0075, "green", 5 if q > 0.5 else 4, 0, st, 0.9, cross=q > 0.4)
        k = _n(rng, L / (0.17 if q > 0.5 else 0.21), 4)
        side = rng.uniform(0, 2 * PI)
        for j in range(k):
            t = 0.10 + 0.86 * (j + rng.uniform(0.1, 0.6)) / k
            x = t * (len(C) - 1)
            a = min(len(C) - 2, int(x))
            c = C[a] + (C[a + 1] - C[a]) * (x - a)
            old = t < 0.28 and rng.random() < dry * 4
            Lk = rng.uniform(0.38, 0.62) * (0.70 + 0.5 * math.sin(PI * min(1.0, t + 0.2))) * min(1.0, h / 1.4)
            e = rng.uniform(0.95, 1.35)
            P.leaf(c, side + j * PI + rng.gauss(0, 0.45), e if not old else 0.2, e - rng.uniform(1.3, 2.4) if not old else -1.1, Lk, rng.uniform(0.017, 0.024) if not old else 0.012, "straw" if old else "susuki", 5 if q > 0.5 else 4,
                   rng.uniform(-0.7, 0.7), rng.uniform(-0.4, 0.4), "thin", stem=st, flex=0.9, dry=rng.uniform(0.88, 1.0))
        if eared:
            Le = rng.uniform(0.17, 0.25) * min(1.0, h / 1.4)
            P.ear(C[-1] - np.asarray(T[-1]) * 0.02, T[-1], Le, Le * 0.40, "panicle", 0, rng.uniform(0.1, 0.5), 2, st, 2)
    _body(P, 5, h * 1.02, "wsorg", None, (1.42, 1.55), (0.05, 0.25), 0.09, aspect=0.66, q=min(q, 0.7), flex=0.8)
    _body(P, 2, 0.30, "sthin", away, (0.8, 1.35), (0.5, 1.2), 0.06, q=q)
    thatch(P, _n(rng, 6 * q), 0.20, away, z=0.015, size=(0.08, 0.2))


def dry_tuft(P, h, q=1.0, away=None, green=0.18, broken=0.3):
    """Dead annual grass of the spring (スズメノカタビラ, 枯れたメヒシバ): thin curled straw, some broken over, a few new shoots of crabgrass out of it."""
    rng = P.rng
    n = _n(rng, (6 + 10 * min(h, 0.5)) * min(q, 1.2) ** 0.8, 4)
    _body(P, _n(rng, 2.6 + 3 * h, 2), min(0.32, 0.05 + 0.75 * h), "sstraw", away, (0.45, 1.35), (0.4, 1.4), 0.015, q=q)
    for i, az in enumerate(fan(rng, n, away, 2.1)):
        if i % 4 == 0:
            P.nstem += 1
        L = h * rng.uniform(0.45, 1.1)
        e = rng.uniform(0.35, 1.45)
        r0 = rng.uniform(0, 0.03)
        p = (math.cos(az) * r0, math.sin(az) * r0, _deep(rng))
        fresh = rng.random() < green
        if rng.random() < broken and not fresh:                                 # a broken stalk: up, then a sharp knee
            C, T = P.leaf(p, az, e, e - 0.2, L * 0.55, 0.0050, "straw", 2, rng.uniform(-0.5, 0.5), 0, "even", v=(0.0, 0.5), stem=P.nstem, flex=0.4)
            P.leaf(C[-1], az + rng.uniform(-0.6, 0.6), rng.uniform(-0.7, 0.1), rng.uniform(-1.0, -0.2), L * 0.5, 0.0048, "straw", 2, 0.4, 0, "thin", v=(0.5, 1.0), stem=P.nstem, flex=0.5)
        else:
            P.leaf(p, az, e, e - rng.uniform(0.6, 2.4), L, rng.uniform(0.0048, 0.0062) if not fresh else 0.0075, "green" if fresh else "straw", 4 if q > 0.8 else 3, rng.uniform(-1.6, 1.6), rng.uniform(-0.7, 0.7),
                   "thin", stem=P.nstem, flex=0.6)
    if h > 0.2:
        for k in range(_n(rng, 1.4 * min(1, q))):                              # last ears, tan
            az = rng.uniform(0, 2 * PI) if away is None else math.atan2(away[1], away[0]) + rng.uniform(-1.3, 1.3)
            le = rng.uniform(0.15, 0.7)
            P.nstem += 1
            C, T = P.stem((0, 0, 0), az, PI / 2 - le * 0.6, PI / 2 - le * 1.2, h * rng.uniform(0.7, 0.95), 0.0032, "straw", 3, 0, P.nstem)
            P.ear(C[-1], T[-1], 0.060, 0.019, "ear", EAR["tan"], rng.uniform(0.2, 1.2), 2, P.nstem, 2)
    if h > 0.12:
        _body(P, 1, h * 0.95, "wdry", away, (1.0, 1.45), (0.1, 0.5), 0.02, aspect=1.0, q=min(q, 0.7), flex=0.6)
    thatch(P, _n(rng, 9 * q), 0.06 + 0.22 * h, away)


def seedling(P, h, q=1.0, away=None):
    """Three to six broad little leaves: young crabgrass in a joint."""
    rng = P.rng
    P.nstem += 1
    n = rng.randint(3, 6)
    for az in fan(rng, n, away, 1.8):
        L = h * rng.uniform(0.7, 1.3)
        e = rng.uniform(0.35, 1.1)
        P.leaf((0, 0, -0.004), az, e, e - rng.uniform(0.5, 1.2), L, min(0.009, max(0.005, L * 0.14)), "straw" if rng.random() < 0.15 else "green", 2, 0, rng.uniform(-0.3, 0.3), "broad", stem=P.nstem, flex=0.3)


SPECIES = {"crab": crab, "runner": runner, "foxtail": foxtail, "plume": plume, "goose": goose, "kaze": kaze, "sedge": sedge, "chigaya": chigaya, "susuki": susuki, "sorghum": sorghum, "dry": dry_tuft, "seedling": seedling}


def rects(cells):
    """strip -> list of (u0, v0, u1, v1) per column, out of atlas.load_cells("Grass")."""
    out = {}
    for name, k in STRIPS.items():
        if name in ALIAS:
            if all(n in cells for n in ALIAS[name]):
                out[name] = [cells[n].rect for n in ALIAS[name]]
        elif name in cells:
            out[name] = [tuple(cells[name].boxes[str(i)]) for i in range(k)]
        else:
            out[name] = [cells["%s%d" % (name, i)].rect for i in range(k)]
    return out


# ---------------------------------------------------------------- light inside

def sky_light(q, area, at, voxel=0.03, k=1.15, keep=0.90, lift=0.02):
    """How much sky reaches the points `at` (n, 3) through the leaves q (m, 3) with their areas: light falls from the top through a grid, spreads sideways as it goes down. 0..1."""
    lo = np.minimum(q.min(0), at.min(0)) - 3 * voxel
    hi = np.maximum(q.max(0), at.max(0)) + 3 * voxel
    n = np.ceil((hi - lo) / voxel).astype(int) + 1
    from scipy import ndimage as ndi
    g = np.zeros(n, np.float32)
    i = ((q - lo) / voxel).astype(int)
    np.add.at(g, (i[:, 0], i[:, 1], i[:, 2]), (area / voxel ** 2).astype(np.float32))
    L = np.ones(n, np.float32)
    now = np.ones(n[:2], np.float32)
    for z in range(n[2] - 1, -1, -1):
        L[:, :, z] = now
        now = now * np.exp(-k * 0.5 * g[:, :, z])                               # leaves stand at all angles: half their area counts
        now = ndi.uniform_filter(now, 3, mode="constant", cval=1.0)
        now = 1 - (1 - now) * keep
    j = np.clip(((at + [0, 0, lift] - lo) / voxel), 0, np.array(n) - 1.001)
    return ndi.map_coordinates(L, j.T, order=1, mode="nearest")
