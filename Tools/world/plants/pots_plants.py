"""pots_plants.py - the plants of the family pots, one function per species, as they stand in mid-August (research/flowers_pots_crops.md chapters 3, 4, 6, 7): what blooms, what is over, what hangs.
Every function returns a pots_mesh.Plant: metres, soil at z = 0. ARCH at the end = the plants that exist (name: size of the far picture, maker); plant(name) makes each once."""
import math

import numpy as np

from pots_mesh import GOLDEN, Plant, at, closed, curve, globe, lerp, polar, unit

UP = np.array([0, 0, 1.0])


def _leafn(d, tilt, r, noise=0.12):
    """Upper side of a leaf that points along d and turns its face up; tilt < 0 = shows its underside a little."""
    side = np.cross(d, UP)
    n = np.cross(side, d) if np.linalg.norm(side) > 1e-3 else UP
    return unit(unit(n) + UP * tilt + r.normal(0, noise, 3))


def inner(P, cell, c, n, k, up=None, off=0.0, wob=0.45, keep=None, fold=-0.28, droop=0.35, sway=0.15, dry=0.0):
    """A picture of several leaves, bent like a shell, its middle at c, looking along n: the body of a plant behind the single leaves of the outline. off = metres from the foot of the picture to its middle."""
    r = P.r
    n = unit(n)
    u = unit((UP if up is None else np.asarray(up, float)) + np.cross(n, UP) * r.normal(0, wob) + r.normal(0, 0.05, 3))
    P.leaf(cell, np.asarray(c, float) - u * off * k, u, n, k, fold=fold * r.uniform(0.6, 1.3), droop=droop * r.uniform(0.4, 1.4), twist=r.normal(0, 0.12), nv=2, sway=sway, keep=0.45 + 0.5 * r.random() if keep is None else keep, grow=1.15, dry=dry)


def ball(P, cell, c, n, k, dome=0.052, lod1=0.99):
    """A round flower head: two bent pictures back to back."""
    n = unit(n)
    s = unit(np.cross(n, polar(P.r.uniform(0, 6.28)) + UP * 0.1))
    P.leaf(cell, c, s, n, k, 0, 0, nu=4, nv=4, nv1=2, dome=dome, sway=0.1, keep=lod1, grow=1.0)
    P.leaf(cell, c, s, -n, k, 0, 0, nu=2, nv=2, nv1=1, dome=dome * 0.9, sway=0.1, keep=0.35, grow=1.0)


def mop(P, cell, c, n, R=0.072):
    """Head of a hydrangea: six bent pieces of it round a ball (one on top, five about it), so its outline is broken and no rim shows from below."""
    n = unit(n)
    s = unit(np.cross(n, polar(P.r.uniform(0, 6.28)) + UP * 0.1))
    t = np.cross(n, s)
    a0, k = P.r.uniform(0, 6.28), R / 0.072
    for i in range(6):
        a, q = a0 + i * 1.2566 + P.r.normal(0, 0.10), 0.0 if i == 5 else 1.13 + P.r.normal(0, 0.08)
        d = unit(n * math.cos(q) + (s * math.cos(a) + t * math.sin(a)) * math.sin(q))
        u = unit(np.cross(d, polar(P.r.uniform(0, 6.28)) + UP * 0.1))
        P.leaf(cell, c + d * (R - 0.017 * k) * P.r.uniform(0.94, 1.05), u, d, k, 0, 0, nu=2, nv=2, nv1=1, dome=0.017, sway=0.1, keep=0.99, grow=1.0)


def geranium(seed, h=0.26, n=5, red=2, brown=4, spread=0.75, yellow=0.14):
    """Pelargonium: thick stems, woody and bare below, leaves on long stalks on top; most heads are over in August."""
    P = Plant(seed, 0.22)
    r = P.r
    tops = []
    for b in range(n):
        P.group()
        a = b / n * 6.283 + r.normal(0, 0.35)
        ln = h * r.uniform(0.65, 1.05)
        pts = curve(polar(a) * r.uniform(0.006, 0.022) - [0, 0, 0.012], polar(a, 1.57 - spread * r.uniform(0.7, 1.2)), ln, 6, pull=0.9, wobble=0.25, r=r)
        P.stem("brown", pts[[0, 1, 3]], 0.0062, 0.0050, 4, 1, keep=1.0 if b < 3 else 0.5)
        P.stem("green", pts[[3, 4, 6]], 0.0050, 0.0038, 4, 1, keep=0.6)
        tops.append((pts, a))
        m = int(r.integers(10, 14))
        for i in range(m):
            t = 0.34 + 0.66 * i / (m - 1)
            p, d = at(pts, t)
            az = a + i * GOLDEN + r.normal(0, 0.2)
            el = lerp(-0.15, 1.05, (t - 0.34) / 0.66) + r.normal(0, 0.12)
            ln2 = r.uniform(0.055, 0.095) * lerp(1.0, 0.45, (t - 0.34) / 0.66)
            q = p + polar(az, el) * ln2
            q[2] = max(q[2], 0.012)
            P.stalk(p, q, 0.0026, "green", 0.006)
            o = polar(az, -0.10 - 0.25 * r.random())
            old = t < 0.55 and r.random() < yellow * 2.2
            k = r.uniform(0.62, 1.05) * lerp(1.0, 0.62, max(0, t - 0.75) * 4)
            P.leaf("pelaY" if old else "pela%d" % r.integers(3), q - o * 0.020 * k, o, unit(UP + polar(az) * r.uniform(0.0, 0.5) + r.normal(0, 0.10, 3)), k, fold=r.uniform(0.05, 0.25), droop=r.uniform(0.1, 0.5), curl=r.uniform(-0.3, 0.2),
                   dry=0.03 if old else 0.0, sway=0.15)
    seen = []
    for i in range(red + brown):
        P.group()
        dead = i >= red
        for _ in range(14):                                                                 # no two heads in one place
            pts, a = tops[(i * 2 + _) % n]
            p, d = at(pts, r.uniform(0.75, 1.0))
            az = a + r.normal(0, 0.8)
            st = curve(p, polar(az, r.uniform(0.95, 1.35)), r.uniform(0.09, 0.15) * (0.8 if dead else 1.0), 3, pull=0.6, wobble=0.15, r=r)
            if all(np.linalg.norm(st[-1] - q) > 0.085 for q in seen):
                break
        seen.append(st[-1])
        P.stem("straw" if dead else "green", st, 0.0018, 0.0015, 3, 1, keep=0.6)
        c = st[-1]
        cell, w = ("pelaD", 0.9) if dead else ("pelaF", 1.0)
        if not dead:
            ball(P, "pelaF", c + UP * 0.012, UP * 0.9 + polar(az) * 0.5 - np.array([0, 0.35, 0]), r.uniform(0.95, 1.15), 0.034)
            continue
        for j in range(2):
            b = az + j * (1.047 if not dead else 1.571)
            up = polar(b + 1.571, r.uniform(1.15, 1.4))
            P.leaf(cell, c - up * 0.000, up, unit(polar(b) + UP * 0.35), w * r.uniform(0.85, 1.0), 0, 0, nv=1, nu=1, sway=0.2, keep=0.99 if j < 2 else 0.3, grow=1.0)
    return P


def bushy(seed, h, n, cells, k, pairs, spread=0.6, stem="green", r0=0.0035, opposite=True, spiral=False, el=(0.0, 0.7), fold=0.35, droop=0.5, old=None, old_below=0.35, start=0.25, petiole=0.0, flex=0.3, nv=2, side_shoots=0, woody=0.0,
          size=(0.75, 1.0, 0.55), tops=None, wobble=0.2, foot=0.012, pull=0.9, dome=1.0, stem_sides=4):
    """Plant of n stems with leaves in crossed pairs (or a spiral): marigold, vinca, basil, chrysanthemum, small shrubs. size = leaf at the foot, middle and tip of a stem."""
    P = Plant(seed, flex)
    r = P.r
    out = []

    def shoot(p0, d0, ln, r1, m, first, ph0, depth=0):
        P.group()
        pts = curve(p0, d0, ln, 4 if depth == 0 else 2, pull=pull, wobble=wobble, r=r)
        if woody and depth == 0:
            P.stem("grey" if stem != "violet" else "violet", pts, r1, r1 * 0.6, stem_sides, 3)
        else:
            P.stem(stem, pts, r1, r1 * 0.55, stem_sides if depth == 0 else 3, 2, keep=0.75 if depth == 0 else 0.45)
        for i in range(m):
            t = first + (1 - first) * i / max(1, m - 1)
            p, d = at(pts, t)
            for j in range(2 if opposite else 1):
                az = ph0 + (i * 1.571 + j * 3.1416 if opposite else i * GOLDEN) + r.normal(0, 0.18)
                e = lerp(el[0], el[1], t) + r.normal(0, 0.15)
                s = np.interp(t, [0, 0.5, 1], size) * r.uniform(0.85, 1.1)
                dd = polar(az, e)
                q = p + dd * petiole * s
                if petiole > 0.01 and (t > 0.55 or petiole > 0.025):
                    P.stalk(p, q, 0.0026, "green")
                dry = old is not None and t < old_below and r.random() < 0.6
                c = old if dry else cells[int(r.integers(len(cells)))]
                P.leaf(c, q, unit(dd - UP * (0.9 if dry else 0.0)), _leafn(dd, 0.35, r), k * s, fold * r.uniform(0.6, 1.3), droop * r.uniform(0.4, 1.5), 0.0, 0.0, r.normal(0, 0.25), r.normal(0, 0.10), nv=nv if depth == 0 else max(1, nv - 1), dry=0.1 if dry else r.uniform(0, 0.05))
        out.append((pts, r1))
        return pts

    for b in range(n):
        q = math.sqrt((b + 0.35) / n)
        a = b * GOLDEN + r.normal(0, 0.2)
        ln = h * (1 - 0.32 * dome * q * q) * r.uniform(0.88, 1.06)
        pts = shoot(polar(a) * foot * q - [0, 0, 0.008], polar(a, 1.571 - spread * q * r.uniform(0.85, 1.15)), ln, r0, pairs, start, a)
        for s in range(side_shoots):
            t = lerp(0.25, 0.72, (s + 0.5) / side_shoots) + r.normal(0, 0.04)
            p, d = at(pts, t)
            az = a + s * 2.2 + r.normal(0, 0.3)
            shoot(p, unit(polar(az, 0.75)), ln * (1 - t) * r.uniform(0.6, 0.9), r0 * 0.6, max(3, int(pairs * (1 - t) * 0.9)), 0.3, az, 1)
    P.ends = out
    return P


def head(P, c, n, cell, k, dome=0.007, box="green", length=0.05, calyx=0.006, r=None, back=True, lean=0.0):
    """Flower on its own stalk: disc that bulges, a cup below it. c = top of the stem, n = where it looks."""
    n = unit(n)
    q = c + n * length
    P.stem(box, np.array([c, (c + q) / 2 + P.r.normal(0, 0.002, 3), q]), 0.0012, 0.0011, 3, 1, keep=0.6)
    if back:
        P.fruit("stems", q - n * 0.017, n, [(0, 0.0014), (0.008, calyx * 0.8), (0.020, calyx)], 5, 3, box=box, keep=0.5)
    s = unit(np.cross(n, polar(P.r.uniform(0, 6.28)) + UP * 0.1))
    P.leaf(cell, q + n * 0.004, s, n, k, 0, 0, nv=2, dome=dome, sway=0.1, keep=0.99, grow=1.0)


def marigold(seed, h=0.24, w=0.26, flowers=9, dead=3, leaves=26, sprays=6):
    """French marigold, a loose cushion: feather leaves, orange heads of every age on their own stalks."""
    P = Plant(seed, 0.30)
    r = P.r
    A_, C = w / 2, h * 0.60
    mid = np.array([0, 0, h - C - 0.03])

    def shell(i, n, q, low):
        z = lerp(0.97, low, (i + 0.5) / n)
        a = i * GOLDEN + r.normal(0, 0.2)
        s = math.sqrt(1 - z * z)
        o = np.array([s * math.cos(a), s * math.sin(a), z])
        return mid + o * [A_ * q, A_ * q, C * q], o
    for i in range(5):
        P.group()
        a = i * GOLDEN
        e = mid + np.array([A_ * 0.65 * math.cos(a), A_ * 0.65 * math.sin(a), C * 0.35])
        f = np.array([0.012 * math.cos(a), 0.012 * math.sin(a), -0.008])
        P.stem("green", np.array([f, lerp(f, e, 0.5) + [0, 0, -0.01], e]), 0.0040, 0.0025, 4, 1, keep=0.7)
    for i in range(sprays):
        P.group()
        p, n = shell(i, sprays, 0.66, -0.35)
        inner(P, "mariC", p, n + UP * 0.2, 0.72 * (w / 0.26) * r.uniform(0.9, 1.15), fold=-0.4, droop=0.5, keep=0.5 + 0.49 * r.random())
    for i in range(leaves):
        if i % 4 == 0:
            P.group()
        p, n = shell(i, leaves, 0.72, -0.45)
        dd = unit(n + polar(r.uniform(0, 6.28), 0.2) * 0.6)
        P.leaf("mari%d" % (i % 2), p, dd, _leafn(dd, 0.4, r), r.uniform(0.80, 1.10), fold=0.2, droop=r.uniform(0.3, 0.9), nv=1, sway=0.25)
    for i in range(flowers + dead):
        P.group()
        p, n = shell(i + 0.2, flowers + dead, 0.95, 0.0)
        nn = unit(n * 0.8 + UP * 0.7 + r.normal(0, 0.15, 3))
        if i % 4 == 3 and dead > 0:
            for q in range(2):
                P.leaf("mariD", p, unit(nn + r.normal(0, 0.2, 3)), polar(i + q * 1.571), r.uniform(0.9, 1.1), 0, 0, nv=1, nu=1, keep=0.9 if q else 0.99, grow=1.0)
        else:
            L_ = r.uniform(0.028, 0.055)
            c = p + nn * L_
            P.stem("green", np.array([p - nn * 0.02, c]), 0.0016, 0.0016, 3, 1, keep=0.5)
            P.fruit("stems", c - nn * 0.018, nn, [(0, 0.0018), (0.010, 0.0070), (0.020, 0.0078)], 5, 3, box="green", keep=0.4)
            k = r.uniform(0.95, 1.25)
            s = unit(np.cross(nn, polar(r.uniform(0, 6.28)) + UP * 0.1))
            P.leaf("mariF", c + nn * 0.004, s, nn, k, 0, 0, nu=3, nv=3, dome=0.013, sway=0.1, keep=0.99, grow=1.0)
    return P


def vinca(seed, h=0.30, w=0.30, flowers=12, c="W", d=None, leaves=44, sprays=10):
    """Madagascar periwinkle, a round loose cushion that nobody has to look after: glossy, a flat flower on the end of every shoot. White is what still shows at night."""
    P = Plant(seed, 0.28)
    r = P.r
    d = w if d is None else d
    A_, B, C = w / 2, d / 2, h * 0.62
    mid = np.array([0, 0, h - C])

    def shell(i, n, q=1.0, low=-0.45):
        z = lerp(0.97, low, (i + 0.5) / n)
        a = i * GOLDEN + r.normal(0, 0.2)
        s = math.sqrt(1 - z * z)
        o = np.array([s * math.cos(a), s * math.sin(a), z])
        k = q * r.uniform(0.90, 1.08)
        return mid + o * [A_ * k, B * k, C * k], unit(o / [A_, B, C] * [1, 1, 0.8])
    for i in range(6):
        P.group()
        a = i * GOLDEN
        e = mid + np.array([A_ * 0.6 * math.cos(a), B * 0.6 * math.sin(a), C * r.uniform(0.1, 0.6)])
        f = np.array([0.02 * math.cos(a), 0.02 * math.sin(a), -0.008]) * [1 + 2 * (w > 0.4), 1, 1]
        P.stem("green", np.array([f, lerp(f, e, 0.5) + [0, 0, 0.03], e]), 0.0036, 0.0022, 4, 1, keep=0.7)
    for i in range(sprays):
        P.group()
        p, n = shell(i, sprays, 0.72, -0.30)
        inner(P, "vincaC" + c, p, n, 0.92 * r.uniform(0.9, 1.12) * (h / 0.28) ** 0.4, keep=0.5 + 0.49 * (i % 3 != 0), fold=-0.35, droop=0.5)
    for i in range(leaves):
        if i % 4 == 0:
            P.group()
        p, n = shell(i, leaves, 0.90)
        dd = unit(n * 0.7 + polar(r.uniform(0, 6.28), r.uniform(-0.2, 0.5)))
        P.leaf("vinca%d" % (i % 5 == 0), p, dd, _leafn(dd, 0.5, r, 0.2), r.uniform(1.0, 1.35), fold=r.uniform(0.15, 0.35), droop=r.uniform(0.2, 0.7), nv=1, sway=0.2)
    if w > 0.4:                                                                             # a long box: the front hangs over the rim
        for i in range(6):
            x = lerp(-0.46, 0.46, (i + r.uniform(0.3, 0.7)) / 6) * w
            inner(P, "vincaC" + c, np.array([x, -d * 0.44, h * r.uniform(0.16, 0.30)]), unit((r.normal(0, 0.2), -1, 0.75)), 0.80 * r.uniform(0.85, 1.1), keep=0.7 if i % 2 else 0.99, fold=-0.35, droop=0.8)
        for i in range(10):
            x = lerp(-0.48, 0.48, (i + r.random()) / 10) * w
            dd = unit((r.normal(0, 0.5), -1, r.uniform(-0.5, 0.15)))
            P.leaf("vinca0", np.array([x, -d * 0.45, h * r.uniform(0.06, 0.24)]), dd, _leafn(dd, 0.4, r, 0.2), r.uniform(1.0, 1.3), 0.2, r.uniform(0.4, 0.9), nv=1, sway=0.2)
    fc = "vincaF" if c == "W" else "vincaP"
    for i in range(flowers):
        p, n = shell(i + 0.3, flowers, 1.06, -0.05)
        nn = unit(n + UP * 0.25 + r.normal(0, 0.18, 3))
        t = unit(np.cross(nn, polar(r.uniform(0, 6.28)) + UP * 0.1))
        P.leaf(fc, p + nn * 0.008, t, nn, r.uniform(0.88, 1.08), 0, 0, nv=2, dome=0.005, keep=0.99 if i % 3 else 0.3, grow=1.0, sway=0.1)
    return P


def shiso(seed, h=0.42, n=3):
    P = bushy(seed, h, n, ["shiso0", "shiso1"], 1.0, 8, spread=0.40, r0=0.0042, el=(-0.05, 0.6), fold=0.18, droop=0.75, start=0.16, petiole=0.030, side_shoots=1, size=(0.95, 1.0, 0.45), wobble=0.12)
    return P


def kiku(seed, h=0.52, n=4, stakes=True):
    """Pot chrysanthemums grown for November: tall stems, green buds, brown rags at the foot."""
    P = bushy(seed, h, n, ["kiku0", "kiku1", "kiku1"], 1.55, 25, spread=0.30, r0=0.0040, opposite=False, el=(-0.30, 0.75), fold=0.3, droop=0.7, start=0.05, nv=1, petiole=0.008, old="kikuD", old_below=0.30, size=(0.9, 1.05, 0.55), wobble=0.08, foot=0.05, flex=0.15, pull=2.0)
    r = P.r
    for pts, _ in P.ends:
        for i in range(2):
            p = pts[-1] + polar(i * GOLDEN, 0.9) * r.uniform(0.012, 0.028)
            P.fruit("stems", p, UP, [(0, 0.001), (0.005, 0.0042), (0.009, 0.0025)], 3, 3, box="green", keep=0.2)
    return P


def crassula(seed, h=0.30, n=3):
    """Kane-no-naru-ki: a small fat tree, leaves in tight crossed pairs at the ends."""
    P = Plant(seed, 0.06)
    r = P.r

    def grow(p, d, ln, rad, depth):
        P.group()
        pts = curve(p, d, ln, 2, pull=0.35, wobble=0.25, r=r)
        P.stem("grey", pts, rad, rad * 0.75, 5 if depth == 0 else 4, 1, keep=1.0 if depth < 2 else 0.35)
        e, d1 = at(pts, 1.0)
        if depth < 2 and ln > 0.03:
            m = 3 if depth == 0 else 2
            a0 = r.uniform(0, 6.28)
            for i in range(m):
                a = a0 + i * 6.283 / m + r.normal(0, 0.3)
                grow(e, unit(d1 + polar(a) * r.uniform(0.6, 1.1)), ln * r.uniform(0.60, 0.80), rad * 0.72, depth + 1)
        else:
            for i in range(5):
                q = e - d1 * (0.030 - i * 0.0085)
                for j in range(2):
                    a = i * 1.571 + j * 3.1416 + r.normal(0, 0.15)
                    s = np.cross(d1, UP + 0.01)
                    s = unit(s) if np.linalg.norm(s) > 1e-3 else np.array([1.0, 0, 0])
                    b = np.cross(d1, s)
                    o = s * math.cos(a) + b * math.sin(a)
                    el = lerp(-0.1, 1.1, i / 4)
                    dd = unit(o * math.cos(el) + d1 * math.sin(el))
                    P.leaf("crassula%d" % r.integers(2), q, dd, unit(d1 + o * -0.3 + r.normal(0, 0.1, 3)), r.uniform(0.8, 1.05) * lerp(1.0, 0.6, max(0, i - 3)), fold=0.30, droop=-0.4, nv=1, sway=0.0)
    for b in range(n):
        a = b / n * 6.283 + r.normal(0, 0.3)
        grow(polar(a) * 0.012 - [0, 0, 0.01], polar(a, r.uniform(0.9, 1.3)), h * r.uniform(0.30, 0.42), 0.011, 0)
    return P


def aloe(seed, h=0.34, stems=3):
    """Kidachi aloe: rosettes on bare grey stems full of dry leaf ends."""
    P = Plant(seed, 0.05)
    r = P.r
    for b in range(stems):
        P.group()
        a = b / stems * 6.283 + r.normal(0, 0.4)
        ln = h * (0.50 if b == 0 else r.uniform(0.15, 0.40))
        pts = curve(polar(a) * (0.0 if b == 0 else 0.045) - [0, 0, 0.01], polar(a, 1.25), ln, 4, pull=0.4, wobble=0.12, r=r)
        P.stem("straw", pts, 0.012, 0.011, 5, 1)
        m = 13 if b == 0 else 9
        for i in range(m):
            t = i / (m - 1)
            p, d = at(pts, lerp(0.45, 1.0, t))
            az = i * GOLDEN + a
            L = r.uniform(0.22, 0.30) * lerp(0.95, 0.65, max(0, t - 0.7) / 0.3) * (1.0 if b == 0 else 0.75)
            el = lerp(-0.05, 1.25, t) + r.normal(0, 0.1)
            c = curve(p, polar(az, el), L, 5, pull=lerp(0.95, 0.25, t), wobble=0.05, r=r)
            dead = t < 0.15 and r.random() < 0.6
            if dead:
                c = curve(p, polar(az, -0.4), L * 0.7, 4, to=(0, 0, -1), pull=1.2, wobble=0.2, r=r)
            P.ribbon("aloe0", c, 0.056 * r.uniform(0.88, 1.05), None, fold=0.50, nv1=2, pic=True, taper=(1, 1, 1), dry=0.35 if dead else 0.0, sway=0.02)
    return P


def spider(seed, n=34, reach=0.30, runners=3, drop=0.32):
    """Oridzururan: arching striped leaves with brown tips, runners with young plants that hang over the rim."""
    P = Plant(seed, 0.35)
    r = P.r

    def tuft(c, m, ln, w, up0, segs, keep=None, d=None):
        P.group()
        for i in range(m):
            q = (i + 0.5) / m
            az = i * GOLDEN + r.normal(0, 0.25)
            el = lerp(1.35, up0, q) + r.normal(0, 0.10)
            pts = curve(c + polar(az) * 0.006 * q, polar(az, el), ln * r.uniform(0.75, 1.1) * lerp(0.8, 1.0, q), segs, to=(0, 0, -1), pull=r.uniform(1.1, 1.9), wobble=0.06, r=r)
            P.ribbon("varieg", pts, w * r.uniform(0.85, 1.1), fold=0.40, taper=(0.75, 1.0, 0.75, 0.0), nv1=2, keep=keep, sway=0.4)
    tuft(np.array([0, 0, -0.002]), n, reach, 0.015, 0.25, 5)
    for i in range(runners):
        az = -1.57 + (i - (runners - 1) / 2) * 0.8 + r.normal(0, 0.2)
        ln = drop * r.uniform(0.8, 1.2)
        pts = np.concatenate([curve((0, 0, 0.03), polar(az, 0.55), 0.17, 4, to=(0, 0, -1), pull=1.3), curve(np.zeros(3), polar(az, -0.7), ln, 3, to=(0, 0, -1), pull=2.0)[1:]])
        pts[5:] += pts[4]
        P.stem("straw", pts, 0.0014, 0.0011, 3, 3, keep=0.9)
        tuft(pts[-1], 9, 0.085, 0.009, -0.1, 3)
        if r.random() < 0.7:
            tuft(pts[-2], 6, 0.055, 0.008, 0.0, 2)
    return P


def fern(seed, n=17, ln=0.42):
    """Tamashida: a sheaf of narrow fronds, upright in the middle, brown ones lie outside."""
    P = Plant(seed, 0.35)
    r = P.r
    for i in range(n):
        q = (i + 0.5) / n
        az = i * GOLDEN + r.normal(0, 0.2)
        L = ln * r.uniform(0.7, 1.1)
        old = q > 0.8 and r.random() < 0.5
        pts = curve(polar(az) * 0.02 * q - [0, 0, 0.01], polar(az, lerp(1.45, 0.55, q)), L, 6, to=(0, 0, -1), pull=lerp(0.5, 1.3, q) * (1.4 if old else 1), wobble=0.05, r=r)
        P.ribbon("fern0", pts, 0.085 * r.uniform(0.85, 1.05), fold=0.18, taper=(1, 1, 1), pic=True, nv1=3, dry=0.45 if old else r.uniform(0, 0.08), sway=0.45)
    return P


def rhapis(seed, h=1.05, canes=6, fan=7):
    """Shuro-chiku: thin canes in brown fibre, fans of blunt fingers: the plant of old porches."""
    P = Plant(seed, 0.22)
    r = P.r
    for b in range(canes):
        P.group()
        a = b * GOLDEN
        ln = h * lerp(1.0, 0.42, b / max(1, canes - 1)) * r.uniform(0.90, 1.02)
        pts = curve(polar(a) * 0.055 * math.sqrt((b + 0.3) / canes) - [0, 0, 0.01], polar(a, 1.42), ln * 0.86, 5, pull=0.4, wobble=0.05, r=r)
        P.stem("brown", pts[[0, 2, 5]], 0.0082, 0.0068, 5, 2)
        m = 5 if b < 3 else 4
        for i in range(m):
            t = lerp(0.42, 1.0, i / (m - 1))
            p, d = at(pts, t)
            az = a + i * 2.4 + r.normal(0, 0.3)
            el = lerp(0.25, 1.15, i / (m - 1)) + r.normal(0, 0.1)
            pl = r.uniform(0.13, 0.20)
            c = p + polar(az, el) * pl
            P.stalk(p, c, 0.0068, "green", 0.010, keep=0.95)
            axis = unit(polar(az, el - 0.35))
            side = unit(np.cross(axis, UP))
            nrm = np.cross(side, axis)
            for j in range(fan):
                w = lerp(-1.75, 1.75, j / (fan - 1)) + r.normal(0, 0.06)
                dd = unit(axis * math.cos(w) + side * math.sin(w) + nrm * 0.10)
                fl = r.uniform(0.17, 0.225) * (1 - 0.18 * abs(w) / 1.75) * (0.95 if b < 3 else 0.75)
                q = curve(c, dd, fl, 2 if b > 2 else 3, to=(0, 0, -1), pull=r.uniform(0.35, 0.8), wobble=0.03, r=r)
                P.ribbon("palm", q, 0.027, np.cross(dd, nrm), fold=0.22, taper=(0.35, 1.0, 0.72), nv1=1, sway=0.25)
    return P


def straps(seed, n=13, ln=0.32, w=0.046):
    """Omoto / kunshiran: leathery straps in a fan, the oldest lie on the rim."""
    P = Plant(seed, 0.08)
    r = P.r
    for i in range(n):
        q = i / (n - 1)
        az = (0.2 if i % 2 else 3.34) + r.normal(0, 0.55)
        pts = curve(polar(az) * 0.016 * q - [0, 0, 0.006], polar(az, lerp(1.45, 0.62, q)), ln * r.uniform(0.75, 1.1) * lerp(0.75, 1, q), 5, to=(0, 0, -1), pull=lerp(0.25, 1.25, q), wobble=0.05, r=r)
        P.ribbon("strap", pts, w * r.uniform(0.8, 1.05), fold=0.42, taper=(0.70, 1.0, 0.85, 0.12), nv1=2, sway=0.05)
    return P


def negi(seed, clumps=((0, 0),), ln=0.42, per=4, cut=0.0, fat=1.0):
    """Green onions: tubes out of a white foot, some broken over, cut ones with an open end."""
    P = Plant(seed, 0.35)
    r = P.r
    for cx, cy in clumps:
        P.group()
        for i in range(per):
            az = i * GOLDEN + r.uniform(0, 1.0)
            L = ln * r.uniform(0.6, 1.08)
            c = cut and r.random() < cut
            if c:
                L *= r.uniform(0.25, 0.5)
            pts = curve((cx + 0.005 * math.cos(az), cy + 0.005 * math.sin(az), -0.004), polar(az, r.uniform(1.15, 1.5)), L, 4, to=(0, 0, -1), pull=0.0 if c else r.uniform(-0.2, 0.55), wobble=0.05, r=r)
            if not c and r.random() < 0.22:                                                         # a broken tube hangs
                k = int(r.integers(2, 4))
                pts[k:] = pts[k - 1] + np.cumsum(np.repeat([polar(az + r.normal(0, 0.5), -0.75) * L / 4], 5 - k, 0), 0)
            w = fat * r.uniform(0.0078, 0.0118) * (L / 0.42) ** 0.4
            P.tube("negi", pts, w * np.array([0.75, 1.0, 1.0, 0.9, 0.85] if c else [0.75, 1.0, 1.0, 0.8, 0.10]), 3, sway=0.4)
    return P


def nira(seed, clumps=((0, 0),), ln=0.26, per=9, cell_box=None):
    """Garlic chives, or a tuft of grass that came by itself."""
    P = Plant(seed, 0.5)
    r = P.r
    for cx, cy in clumps:
        P.group()
        for i in range(per):
            az = i * GOLDEN + r.uniform(0, 1)
            pts = curve((cx + 0.012 * r.normal(), cy + 0.012 * r.normal(), -0.004), polar(az, r.uniform(0.95, 1.5)), ln * r.uniform(0.55, 1.1), 4, to=(0, 0, -1), pull=r.uniform(0.3, 1.1), wobble=0.05, r=r)
            P.ribbon("blade", pts, r.uniform(0.0055, 0.0075), fold=0.0, taper=(0.8, 1.0, 0.7, 0.0), nv1=2, box=str(r.integers(4)), sway=0.5)
    return P


def hydrangea(seed, h=0.46, n=5, heads=2, cells=("ajisaiF",), spread=0.75, k=1.0, foot=0.03, hk=1.0):
    P = bushy(seed, h, n, ["ajisai0"], 0.92 * k, 5, spread=spread, r0=0.0055, el=(-0.1, 0.45), fold=0.28, droop=0.75, start=0.25, petiole=0.022, old="ajisaiD", old_below=0.30, size=(0.95, 1.05, 0.68), woody=1.0, side_shoots=1, wobble=0.12, foot=foot, flex=0.2, nv=2)
    r = P.r
    ends = sorted([e[0][-1] for e in P.ends], key=lambda c: -c[2] - 0.25 * math.hypot(c[0], c[1]))
    got = []
    for c in ends:
        if len(got) >= heads:
            break
        if any(np.linalg.norm(c - q) < 0.125 * hk for q in got):
            continue
        got.append(c)
        P.group()
        o = np.array([c[0], c[1], 0]) / max(0.06, math.hypot(c[0], c[1]))
        nn = unit(UP + o * r.uniform(0.35, 0.9) + r.normal(0, 0.1, 3))
        q = c + nn * 0.045
        P.stem("green", np.array([c - UP * 0.01, q]), 0.0032, 0.0028, 3, 1, keep=0.3)
        mop(P, cells[len(got) % len(cells)], q, nn, 0.070 * hk * r.uniform(0.90, 1.10))
    return P


def hibiscus(seed, h=0.72, n=6, flowers=5, rolled=3, w=0.24):
    """Rose of China: the August plant of every doorstep; glossy leaves in a round crown, red saucers of one day, yesterday's rolled up."""
    P = bushy(seed, h, n, ["hibi0", "hibi0", "hibi0", "hibi1"], 1.10, 8, spread=0.72, stem="green", r0=0.0065, opposite=False, el=(-0.05, 0.65), fold=0.25, droop=0.55, start=0.22, petiole=0.016, size=(0.95, 1.05, 0.75), woody=1.0, side_shoots=2, wobble=0.16, foot=0.02, flex=0.2, nv=2,
              pull=0.65)
    r = P.r
    mid = np.array([0, 0, h * 0.62])
    for i in range(9):                                                                      # body behind the single leaves
        z = lerp(0.9, -0.7, (i + 0.5) / 9)
        a = i * GOLDEN
        o = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
        inner(P, "hibiC", mid + o * [w * 0.42, w * 0.42, h * 0.20], unit(o + UP * 0.2), 0.70 * (h / 0.72) ** 0.6, keep=0.6 + 0.35 * r.random(), fold=-0.45, droop=0.6)
    for i in range(flowers + rolled):
        P.group()
        z = lerp(0.75, -0.25, ((i * 0.618) % 1.0))
        a = -1.57 + (i - (flowers + rolled - 1) / 2) * 0.62 + r.normal(0, 0.15)
        s = math.sqrt(1 - z * z)
        o = np.array([s * math.cos(a), s * math.sin(a), z])
        c = mid + o * [w * 0.92, w * 0.92, h * 0.36]
        nn = unit(o * 0.8 + np.array([0, -0.45, 0.25]) + r.normal(0, 0.12, 3))
        if (i * 3) % (flowers + rolled) < flowers:
            P.stem("green", np.array([c - nn * 0.05, c]), 0.0020, 0.0024, 3, 1, keep=0.5)
            P.leaf("hibiF", c, unit(np.cross(nn, UP) + UP * r.normal(0, 0.8)), nn, r.uniform(0.66, 0.78), 0, 0, nu=3, nv=3, dome=-0.024, sway=0.15, keep=0.99, grow=1.0)
        else:
            for q in range(2):
                P.leaf("hibiR", c, unit(nn + UP * 0.4), polar(q * 1.571 + r.uniform(0, 3)), 1.0, 0, 0, nv=1, nu=1, keep=0.9 if q else 0.99, grow=1.0)
    return P


def oleander(seed, h=1.10, n=6, flowers=6, k=1.0):
    """Kyochikuto in a big pot: canes that fan out, narrow leaves in threes, pink bunches at the ends: cut back every year, so it is a round bush and no vase."""
    P = Plant(seed, 0.25)
    r = P.r
    ends = []
    for b in range(n):
        a = b * GOLDEN + r.normal(0, 0.2)
        q = math.sqrt((b + 0.3) / n)
        ln = h * r.uniform(0.85, 1.05) * (1 - 0.22 * q)
        pts = curve(polar(a) * 0.07 * q - [0, 0, 0.01], polar(a, 1.571 - 0.86 * q), ln, 7, pull=0.22, wobble=0.07, r=r)
        P.group()
        P.stem("grey", pts[[0, 2, 4, 7]], 0.0085, 0.0035, 5, 2)
        tops = [(pts, 0.13, 1.0, 12)]
        for s in range(2):
            p, d = at(pts, lerp(0.42, 0.66, s) + r.normal(0, 0.03))
            q2 = curve(p, unit(polar(a + 1.7 + s * 2.6, 0.75)), ln * r.uniform(0.26, 0.38), 3, pull=0.7, r=r, wobble=0.08)
            P.stem("green", q2, 0.0040, 0.0026, 3, 1, keep=0.6)
            tops.append((q2, 0.30, 0.95, 5))
        for line, t0, s0, m in tops:
            P.group()
            ends.append(line[-1])
            for i in range(m):
                t = lerp(t0, 1.0, i / (m - 1))
                p, d = at(line, t)
                for j in range(3):
                    az = i * 1.047 + j * 2.094 + r.normal(0, 0.15)
                    dd = polar(az, lerp(0.35, 1.05, t) + r.normal(0, 0.12))
                    P.leaf("olea0", p, dd, _leafn(dd, 0.2, r), 1.42 * k * s0 * lerp(1.10, 0.90, t) * r.uniform(0.85, 1.1), fold=0.12, droop=r.uniform(0.2, 0.8), nv=1, sway=0.2, keep=r.random())
    for b in range(4):                                                                       # young shoots from the foot hide the bare legs
        a = -1.57 + (b - 1.5) * 1.0 + r.normal(0, 0.2)
        line = curve(polar(a) * 0.03 - [0, 0, 0.01], polar(a, 1.05), h * r.uniform(0.30, 0.46), 3, pull=-0.2, wobble=0.06, r=r)
        P.group()
        P.stem("green", line, 0.0042, 0.0026, 3, 1, keep=0.6)
        for i in range(5):
            t = lerp(0.25, 1.0, i / 4)
            p, d = at(line, t)
            for j in range(3):
                dd = polar(i * 1.047 + j * 2.094 + r.normal(0, 0.15), lerp(0.30, 1.0, t) + r.normal(0, 0.12))
                P.leaf("olea0", p, dd, _leafn(dd, 0.2, r), 1.15 * k * r.uniform(0.85, 1.1), fold=0.12, droop=r.uniform(0.2, 0.8), nv=1, sway=0.2, keep=r.random())
    ends.sort(key=lambda c: -c[2] + 0.5 * c[1])
    for c in ends[:flowers]:
        nn = unit(UP * 0.8 + polar(-1.57, 0) * 0.5 + np.array([c[0], c[1], 0]) * 2.0)
        P.group()
        ball(P, "oleaF", c + nn * 0.030, nn, r.uniform(0.95, 1.15), 0.040)
    return P


def olive(seed, h=1.0, trunk=0.34, n=6, lean=0.05):
    """Olive in a pot, as it stands beside doors of shops: a grey stem, thin upright boughs, an airy silver crown; pruned, never dense."""
    P = Plant(seed, 0.22)
    r = P.r
    P.group()
    st = curve((0, 0, -0.01), (lean, 0.02, 1), trunk + 0.02, 4, wobble=0.10, r=r)
    P.stem("grey", st, 0.0125, 0.0095, 7, 2)
    top, H = st[-1], h - trunk
    for b in range(n):
        P.group()
        a, q = b * GOLDEN + r.normal(0, 0.2), math.sqrt((b + 0.2) / n)
        ln = H * (1.0 - 0.20 * q) * r.uniform(0.90, 1.03)
        pts = curve(top - UP * 0.10 * q * trunk, polar(a, 1.50 - 0.95 * q), ln, 6, pull=0.75, wobble=0.10, r=r)
        P.stem("grey", pts[[0, 2, 4, 6]], 0.0062, 0.0022, 4, 2)
        for i in range(9):
            t = lerp(0.18, 0.97, i / 8) + r.normal(0, 0.02)
            p, d = at(pts, min(t, 1.0))
            az = a + i * GOLDEN + r.normal(0, 0.3)
            dd = unit(polar(az, lerp(0.10, 0.75, t) + r.normal(0, 0.18)) + d * 0.35)
            k = lerp(1.0, 0.72, t) * r.uniform(0.82, 1.12)
            P.leaf("oliveC", p, dd, _leafn(dd, 0.35, r), k, 0.35 * r.uniform(0.6, 1.3), 0.55 * r.uniform(0.3, 1.4), twist=r.normal(0, 0.3), nv=3, sway=0.35, keep=r.random())
            if i % 2 == 0:                                                                    # a second shoot turned across, so no twig is one flat card
                d2 = unit(polar(az + r.uniform(1.4, 2.4), lerp(-0.15, 0.6, t)) + d * 0.3)
                P.leaf("oliveC", p, d2, _leafn(d2, -0.2, r), k * 0.80, 0.35, 0.8 * r.uniform(0.4, 1.3), twist=r.normal(0, 0.5), nv=2, sway=0.35, keep=0.7 * r.random())
        P.leaf("oliveC", pts[-2], unit(pts[-1] - pts[-2] + UP * 0.02), _leafn(polar(a, 0.5), 0.3, r), 0.80, 0.4, 0.3, nv=3, sway=0.4, keep=0.95)
    return P


def shrub(seed, h=0.55, n=3, cell="citrus", k=1.0, pairs=9, spread=0.55, shoots=4, r0=0.007, trunk=0.0, fruits=0):
    """Pot shrub: kumquat or laurel (citrus), hibiscus (fuyo). trunk > 0: a bare stem first."""
    P = bushy(seed, h - trunk, n, [cell + "0", cell + "0", cell + "1"], k, pairs, spread=spread, stem="green", r0=r0, opposite=False, el=(0.05, 0.75), fold=0.35, droop=0.45, start=0.22, petiole=0.006, size=(0.8, 1.0, 0.7), woody=1.0, side_shoots=shoots, wobble=0.18,
              foot=0.02 if not trunk else 0.004, flex=0.2, nv=2 if cell == "fuyo" else 1, pull=0.7)
    if trunk:
        for i, it in enumerate(P.items):
            it = list(it)
            for q, v in enumerate(it):
                if isinstance(v, np.ndarray) and v.shape in ((3,),) and q == 2 or isinstance(v, np.ndarray) and v.ndim == 2 and v.shape[1] == 3 and it[0] != "leaf":
                    it[q] = v + UP * trunk
            P.items[i] = tuple(it)
        P.top += trunk
        P.stem("grey", curve((0, 0, -0.01), (0.04, 0.02, 1), trunk + 0.02, 4, wobble=0.08, r=P.r), 0.012, 0.009, 6, 1)
    r = P.r
    ends = [e[0] for e in P.ends]
    if cell == "citrus":
        for i in range(8):
            a, t = i * GOLDEN, (i + 0.5) / 8
            hh = h - trunk
            inner(P, "hibiC", np.array([0.26 * hh * math.cos(a) * (1 - 0.5 * t), 0.26 * hh * math.sin(a) * (1 - 0.5 * t), trunk + hh * lerp(0.30, 0.80, t)]), polar(a, lerp(0.0, 1.0, t)), 0.46, keep=0.6 + 0.35 * r.random())
    for i in range(fruits):
        p, d = at(ends[int(r.integers(len(ends)))], r.uniform(0.5, 1.0))
        c = p + UP * trunk + r.normal(0, 0.012, 3) - UP * 0.028
        P.fruit("tomaG", c, UP, globe(0.0135, 1.05), 7, 4, keep=0.6)
    return P


def eggplant(seed, h=0.62, leaders=3, fruits=2, k=1.0, cutback=False, flowers=2, sprays=6, nodes=9):
    """Nasu: violet forks, big tired leaves with holes, black fruit that hangs under them."""
    P = Plant(seed, 0.18)
    r = P.r
    trunk = curve((0, 0, -0.01), (0.02, 0.01, 1), 0.16, 2, wobble=0.05, r=r)
    P.stem("grey", trunk, 0.0095, 0.008, 6, 1)
    fr = 0
    for b in range(leaders):
        P.group()
        a = b / leaders * 6.283 + r.normal(0, 0.3)
        ln = (h - 0.14) * r.uniform(0.88, 1.08)
        pts = curve(trunk[-1], polar(a, 0.95), ln, 7, pull=1.1, wobble=0.14, r=r)
        P.stem("violet", pts[[0, 1, 3, 5, 7]], 0.0062, 0.0016, 5, 3)
        for i in range(3):                                                                  # young leaves close the tip: no bare rod stands out of the plant
            dd = polar(a + 0.6 + i * 2.2 + r.normal(0, 0.2), r.uniform(0.75, 1.15))
            P.leaf("nasu%d" % (i % 2), pts[-1] - pts[-1] * 0.0 - UP * 0.006 * i, dd, _leafn(dd, 0.2, r), k * r.uniform(0.34, 0.52), fold=0.45, droop=r.uniform(0.2, 0.8), nv=2, sway=0.3, keep=0.8)
        m = nodes if not cutback else 6
        for i in range(m):
            t = lerp(0.10, 1.0, (i / (m - 1)) ** 0.85)
            p, d = at(pts, t)
            az = a + i * GOLDEN + r.normal(0, 0.25)
            el = lerp(-0.05, 0.75, t) + r.normal(0, 0.12)
            pl = r.uniform(0.045, 0.075) * lerp(1.1, 0.4, t)
            q = p + polar(az, el) * pl
            P.stalk(p, q, 0.0038, "violet", 0.004)
            s = k * np.interp(t, [0, 0.35, 0.8, 1], [1.0, 1.15, 0.95, 0.55]) * r.uniform(0.85, 1.1)
            old = t < 0.35 and r.random() < 0.22
            o = polar(az, el * 0.4 - 0.25)
            P.leaf("nasuY" if old else "nasu%d" % r.integers(2), q, o, _leafn(o, 0.3, r, 0.18), s, fold=r.uniform(0.15, 0.45), droop=r.uniform(0.6, 1.3), curl=r.uniform(-0.2, 0.3), wave=0.006, twist=r.normal(0, 0.25), nv=3, sway=0.25)
            if i in (2, 4) and fr < fruits:
                fr += 1
                c = p + polar(az + 1.9, -0.6) * 0.03
                L = r.uniform(0.10, 0.15)
                ax = unit(-UP + polar(az + 1.9) * 0.25)
                P.stem("violet", np.array([p, c]), 0.004, 0.0045, 4, 1, keep=0.8)
                P.fruit("nasuS", c + ax * 0.004, ax, [(0, 0.012), (L * 0.25, 0.019), (L * 0.66, 0.0275), (L * 0.86, 0.0235), (L * 0.965, 0.0125), (L, 0.0)], 9, 5, bend=0.008)
                P.fruit("stems", c - ax * 0.004, ax, [(0, 0.004), (0.006, 0.0140), (0.030, 0.0205)], 9, 5, box="violet", keep=0.7)
            elif i in (5, 6) and flowers > 0:
                flowers -= 1
                nn = unit(polar(az + 2.2, -0.45))
                c = p + nn * 0.035
                P.leaf("nasuF", c, unit(np.cross(nn, UP)), nn, 1.0, 0, 0, dome=-0.006, keep=0.9, grow=1.0)
                P.stalk(p, c, 0.003, "violet")
    for i in range(0 if cutback else sprays):
        a = i * GOLDEN + 0.8
        t = (i + 0.5) / sprays
        rr = 0.12 * (h / 0.7) * (1.0 - 0.35 * t)
        inner(P, "nasuC", np.array([rr * math.cos(a), rr * math.sin(a), h * lerp(0.30, 0.78, t)]), polar(a, 0.35), 0.66 * (h / 0.7) ** 0.5 * k, off=0.17, up=UP * (1 if i % 3 else -1), keep=0.62 + 0.3 * r.random())
    return P


def tomato(seed, h=1.25, dead=0.28, trusses=3, sprays=6, leaves=24, ripe=0.5, spread=0.20, per=4, rags=6, R=(0.022, 0.030), branches=3, cherry=False):
    """Tomato tied to a stake in August. One sees its vines: a main stem and side shoots that lean out, limp feathers that grow from them, brown rags at the foot; the trusses hang free, red below, green on top,
    every fruit with its green star where the stalk is. cherry: the long trusses of small fruit (a picture on two crossed sheets, real fruit before it)."""
    P = Plant(seed, 0.12)
    r = P.r
    pts = curve((0, 0, -0.01), (r.normal(0, 0.06), r.normal(0, 0.06), 1), h, 9, pull=0.4, wobble=0.13, r=r)
    P.stem("green", pts[[0, 1, 3, 5, 7, 9]], 0.0078, 0.0030, 5 if cherry else 4, 2)
    wide = lambda t: spread * float(np.interp(t, [0, 0.25, 0.60, 1.0], [0.80, 1.0, 0.95, 0.60]))
    lines = [(pts, 0.0, 1.0, 1.0)]
    for b in range(branches):
        t = lerp(0.22, 0.74, (b + 0.5) / branches) + r.normal(0, 0.03)
        p, _ = at(pts, t)
        az = b * GOLDEN + r.normal(0, 0.3) + 0.8
        q = curve(p, polar(az, 0.55), wide(t) * r.uniform(1.1, 1.5), 4, pull=r.uniform(0.2, 0.9), wobble=0.22, r=r)
        P.group()
        P.stem("green", q[[0, 1, 2, 4]], 0.0052, 0.0022, 3, 2, keep=0.8)
        lines.append((q, t, 0.55, 0.72))
        e = unit(q[-1] - q[-2])                                                              # a shoot ends in young leaves, never as a bare rod
        P.feather("tomato0", q[-1] - e * 0.01, unit(e + UP * 0.2), _leafn(e, 0.30, r, 0.22), 0.55 * r.uniform(0.85, 1.1), droop=1.1, hang=0.7, sway=0.3, keep=0.98)
    for i in range(sprays):                                                                 # the inside: pictures of the plant that look outwards, none of them sticks out like a board
        P.group()
        t = lerp(max(0.20, dead), 0.72, (i + 0.5) / sprays)
        p, _ = at(pts, t)
        az = i * GOLDEN + r.normal(0, 0.2)
        inner(P, "tomatoC%d" % (i % 2), p + polar(az) * wide(t) * 0.30, polar(az, r.uniform(0.0, 0.5)), 0.66 * (wide(t) / 0.20) ** 0.8 * r.uniform(0.9, 1.15), up=UP * (1 if r.random() < 0.6 else -1), keep=0.55 + 0.40 * r.random(), fold=-0.45, droop=0.6)
    for i in range(leaves):
        if i % 2 == 0:
            P.group()
        line, t0, span, size = lines[0 if i % 5 < 3 or branches == 0 else 1 + (i // 5) % branches]
        u = lerp(max(dead * 0.75, 0.08), 1.0, ((i * 0.618) % 1.0)) if line is pts else lerp(0.35, 1.0, (i * 0.37) % 1.0)
        p, dl = at(line, u)
        t = u if line is pts else t0 + 0.2 * u
        az = i * GOLDEN + r.normal(0, 0.25)
        d = unit(polar(az, lerp(0.20, 0.95, u ** 2) + r.normal(0, 0.15)) + dl * 0.25)
        old = t < dead + 0.15 and r.random() < 0.6
        k = (wide(t) / 0.20) ** 0.7 * size * r.uniform(0.80, 1.08) * (0.62 if u > 0.93 else 1.0)
        P.feather("tomato1" if old else "tomato0", p, d, _leafn(d, 0.30, r, 0.22), k, droop=r.uniform(0.9, 1.9) * lerp(1.0, 0.55, u), hang=r.uniform(0.45, 0.95), fine=i % 8 == 0, twist=r.normal(0, 0.35), sabre=r.normal(0, 0.25), dry=0.02 if old else 0.0, sway=0.35)
    for i in range(rags):
        t = lerp(0.10, dead + 0.08, (i + 0.5) / max(1, rags))
        p, _ = at(pts, t)
        az = i * GOLDEN + 1.0
        P.leaf("tomatoD", p, unit(polar(az) * 0.45 - UP), unit(polar(az) + r.normal(0, 0.3, 3)), r.uniform(0.8, 1.15), 0.3, 0.2, twist=r.normal(0, 0.5), nv=2, sway=0.5, keep=0.3 + 0.6 * r.random())
    for i in range(trusses):
        P.group()
        t = lerp(max(dead, 0.20), 0.80, i / max(1, trusses - 1))
        p, _ = at(pts, t)
        az = (-1.57 if i % 3 != 1 else 1.57) + r.normal(0, 0.6)                              # two of three to the front
        w = wide(t)
        e = curve(p, polar(az, 0.45), w * 0.48 + 0.055, 4, to=(0, 0, -1), pull=1.7)
        P.stem("green", e, 0.0030, 0.0018, 3, 2, keep=0.7)
        red = lambda q: (0 if q > 0.62 else 1 if q > 0.42 else 2)
        if cherry:
            nn = unit(polar(az) + UP * 0.1)
            for j in range(2):
                a = az + (0.55 if j else -0.85)
                P.leaf("tomaT", e[-1], unit(-UP + polar(a + 1.57) * 0.08), polar(a, 0.05), 1.0 * r.uniform(0.92, 1.08), 0.30 if j else -0.20, 0.10, nv=2, nv1=1, sway=0.15, keep=0.99 if j else 0.55, grow=1.0)
        for j in range(2 if cherry else per):
            q, _ = at(e, 1.0) if cherry else at(e, lerp(0.55, 1.0, j / max(1, per - 1)))
            Rj = r.uniform(*R) * lerp(1.05, 0.88, j / per)
            side = polar(az + (1.45 if j % 2 else -1.45), 0.0)
            if cherry:
                c = q - UP * (0.018 + 0.026 * j) + side * Rj * 0.9 + polar(az) * 0.014
            elif j == per - 1:
                c = q - UP * Rj * 1.25
            else:
                c = q + unit(side + UP * -0.65 + polar(az) * 0.25) * Rj * 1.22
            ax = unit(q + UP * 0.012 - c + r.normal(0, 0.10, 3) * Rj)
            m = red(ripe + 0.55 * (1 - t) - 0.13 * j + r.normal(0, 0.08))
            P.fruit(("tomaR", "tomaO", "tomaG")[m], c, ax, globe(Rj, 0.90, 3 if cherry or j > 1 else 4), 7 if cherry or j > 1 else 8, 4, keep=0.99 if j < 2 and i < 2 else 0.35)
            P.leaf("tomaK", c + ax * Rj * 0.92, unit(np.cross(ax, polar(r.uniform(0, 6.28)) + UP * 0.1)), ax, 0.92 * Rj / 0.0165 * 0.62, 0, 0, nu=2, nv=1, nv1=1, dome=0.003, sway=0.1, keep=0.30, grow=1.0)
    for i in range(4 if h > 1.2 else 2):                                                    # flowers stand in the top, where the plant still grows
        p, _ = at(pts, r.uniform(0.86, 0.98))
        nn = unit(polar(i * GOLDEN, -0.2))
        P.stalk(p, p + nn * 0.05 + UP * 0.02, 0.0024)
        P.leaf("tomaF", p + nn * 0.052 + UP * 0.02, unit(np.cross(nn, UP)), nn, 0.9, 0, 0, dome=-0.004, nv=1, nu=1, keep=0.6)
    P.pts = pts
    return P


def dead_plant(seed, h=0.42, n=4):
    """Died in July: bare straw stems, rolled leaves that did not fall."""
    P = Plant(seed, 0.3)
    r = P.r
    for b in range(n):
        P.group()
        a = b / n * 6.283 + r.normal(0, 0.4)
        pts = curve(polar(a) * 0.01 - [0, 0, 0.01], polar(a, r.uniform(1.0, 1.4)), h * r.uniform(0.6, 1.05), 6, pull=0.2, wobble=0.3, r=r)
        P.stem("straw", pts[::2], 0.0034, 0.0016, 4, 2)
        for s in range(3):
            p, d = at(pts, lerp(0.35, 0.95, s / 2))
            q = curve(p, polar(a + s * 2.3 + 1, 0.7), h * r.uniform(0.15, 0.32), 2, pull=0.2, wobble=0.35, r=r)
            P.stem("straw", q, 0.0016, 0.0009, 3, 1, keep=0.5)
            for i in range(2):
                e, _ = at(q, r.uniform(0.4, 1.0))
                o = polar(r.uniform(0, 6.28), -r.uniform(0.5, 1.3))
                P.leaf(["kikuD", "tomatoD"][int(r.integers(2))], e, o, polar(r.uniform(0, 6.28)), r.uniform(0.45, 0.85), 0.3, 0.3, twist=r.normal(0, 0.6), nv=1, dry=0.2, sway=0.6)
    return P


def weeds(seed, rad=0.08, mats=3, blades=14, h=0.13):
    """What comes by itself in an old pot: wood sorrel, a tuft of grass."""
    P = Plant(seed, 0.5)
    r = P.r
    for i in range(mats):
        a = i * 2.1 + r.uniform(0, 1)
        q = rad * (0.15 if i == 0 else 0.60)
        c = np.array([q * math.cos(a), q * math.sin(a), 0.014 + 0.007 * i])
        P.leaf("sorrel", c, polar(r.uniform(0, 6.28)), unit(UP + r.normal(0, 0.12, 3)), r.uniform(0.9, 1.25) * rad / 0.08, 0, 0, dome=0.012, nv=2, sway=0.0, keep=0.9)
    for i in range(blades):
        a = r.uniform(0, 6.28)
        q = rad * 0.6 * math.sqrt(r.random())
        pts = curve((q * math.cos(a), q * math.sin(a), -0.004), polar(a, r.uniform(0.9, 1.45)), h * r.uniform(0.5, 1.2), 3, to=(0, 0, -1), pull=r.uniform(0.5, 1.4), wobble=0.05, r=r)
        P.ribbon("blade", pts, 0.0062, taper=(0.8, 1.0, 0.7, 0.0), nv1=1, box=str(r.integers(4)), sway=0.5)
    return P


# ---------------------------------------------------------------- climbers and vegetables

def _hang(P, p, out, cells, k, r, stalk=0.05, box="green", nv=2, old=None, side=None, dry=0.0, up=0.45, keep=None, face=0.75):
    """Leaf of a climber: its stalk comes out of the net, the blade hangs with its face outwards and up."""
    s = np.cross(UP, out)
    w = r.normal(0, 0.55) if side is None else side
    q = p + unit(out * 0.9 + UP * r.uniform(-0.1, 0.7) + s * w * 0.6) * stalk * r.uniform(0.6, 1.3)
    if stalk > 0.02:
        P.stalk(p, q, 0.0020, box, keep=keep)
    d = unit(-UP * r.uniform(0.45, 1.0) + s * w + out * r.uniform(0.0, 0.55))
    n = unit(out * face + UP * up + s * r.normal(0, 0.30) + r.normal(0, 0.12, 3))
    c = old if old else cells[int(r.integers(len(cells)))]
    P.leaf(c, q, d, n, k, fold=r.uniform(0.05, 0.40), droop=r.uniform(0.2, 0.9), curl=r.uniform(-0.3, 0.3), twist=r.normal(0, 0.2), nv=nv, dry=dry, sway=0.45, keep=keep)


def andon(seed, R=0.135, z0=0.0, z1=0.78, leaves=48, buds=4, rags=3, open_=5):
    """Morning glory of a school child round three rings: some flowers of the blue kind stay open into the evening, the others are violet rags or rolled up for tomorrow."""
    P = Plant(seed, 0.12)
    r = P.r
    vines = []
    for v in range(3):
        P.group()
        a0 = v * 2.094 + r.normal(0, 0.2)
        n = 13
        t = np.linspace(0, 1, n)
        rr = R * np.interp(t, [0, 0.18, 1], [0.35, 1.0, 1.04]) + r.normal(0, 0.006, n)
        a = a0 + t * r.uniform(4.5, 7.5)
        z = z0 - 0.01 + (z1 * r.uniform(0.92, 1.04) - z0) * t ** 0.92
        pts = np.stack([rr * np.cos(a), rr * np.sin(a), z], 1)
        P.stem("green", pts, 0.0021, 0.0014, 3, 6)
        vines.append((pts, a))
        end = curve(pts[-1], polar(a[-1] + 1.2, 0.9), 0.14, 4, to=(0, 0, -1), pull=1.2, wobble=0.3, r=r)                 # a runner that found nothing
        P.stem("green", end, 0.0013, 0.0008, 3, 2, keep=0.5)
    m = leaves // 3
    for v, (pts, a) in enumerate(vines):
        for i in range(m):
            P.group()
            t = lerp(0.10, 1.0, (i + r.uniform(0, 0.8)) / m)
            p, d = at(pts, t)
            out = unit(np.array([p[0], p[1], 0]))
            old = t < 0.38 and r.random() < 0.45
            _hang(P, p, out, ["asagao0", "asagao1", "asagao2"], np.interp(t, [0, 0.5, 1], [0.95, 0.95, 0.75]) * r.uniform(0.78, 1.12), r, 0.050, old="asagaoY" if old else None, dry=0.0, up=0.7)
    for i in range(buds + rags):
        pts, a = vines[i % 3]
        t = lerp(0.35, 0.98, (i + 0.5) / (buds + rags))
        p, d = at(pts, t)
        out = unit(np.array([p[0], p[1], 0]))
        if i % 2 == 0 and i // 2 < buds:
            c = p + out * 0.035 + UP * 0.02
            for q in range(2):
                P.leaf("asaB", c, unit(UP + out * 0.35), polar(q * 1.571 + i), 1.05, 0, 0, nv=1, nu=1, keep=0.9 if q else 0.99, grow=1.0)
        else:
            c = p + out * 0.045 + UP * 0.01
            for q in range(2):
                P.leaf("asaR", c, UP, polar(q * 1.571 + i), 1.05, 0, 0, nv=1, nu=1, keep=0.9 if q else 0.99, grow=1.0)
    for i in range(open_):
        pts, a = vines[i % 3]
        p, d = at(pts, lerp(0.30, 0.95, (i + 0.5) / open_))
        out = unit(np.array([p[0], p[1], 0]))
        out = unit(out + np.array([0, -0.8, 0]) * (1 if out[1] < 0.3 else 0))
        glory(P, p + out * 0.075 + UP * 0.015, out)
    return P


def glory(P, c, out, k=1.0):
    """An open morning glory (the blue garden kind stays open into the evening), looks along out."""
    r = P.r
    nn = unit(out + UP * r.uniform(-0.1, 0.6) + r.normal(0, 0.34, 3))
    u = unit(np.cross(nn, UP) + UP * r.normal(0, 0.6))
    k *= r.uniform(0.62, 1.10)
    P.leaf("asaF", c - u * 0.046 * k, u, nn, k, 0, 0, nu=3, nv=3, dome=-0.014, sway=0.2, keep=0.99, grow=1.0)


class Holes:
    """Where a net is thin: a few soft holes, the lower corners, the ends of the shoots at the top."""

    def __init__(self, r, w, h, n=5, base=1.0, top=0.95):
        self.c = [(r.uniform(-w / 2, w / 2), r.uniform(0.1, 0.95) * h, r.uniform(0.10, 0.24)) for _ in range(n)]
        self.w, self.h, self.base, self.top = w, h, base, top
        self.a, self.b = r.uniform(0, 6.28), r.uniform(0, 6.28)

    def __call__(self, x, z):
        top = self.h * (self.top + 0.05 * math.sin(x * 4.1 + self.a) + 0.03 * math.sin(x * 9.7 + self.b))
        q = min(1.0, max(0.0, (top - z) / (0.10 * self.h)))
        q *= min(1.0, 0.45 + z / (0.25 * self.h))
        q *= min(1.0, 0.45 + (self.w / 2 - abs(x)) / 0.12)
        for cx, cz, s in self.c:
            q *= 1 - 0.92 * math.exp(-((x - cx) ** 2 + (z - cz) ** 2 * 0.7) / (2 * (0.55 * s) ** 2))
        return q


def curtain(seed, kind="goya", w=1.72, h=2.15, z0=0.24, leaves=520, cards=70, k=(0.85, 1.25), feet=(-0.62, -0.2, 0.25, 0.66), fruits=7, yellow=0.10, depth=0.07, buds=0, rags=0, front=-1.0, both=0.0, holes=6, clump=None, foot_dead=0.0, net=0.10,
            stem_box="green", flowers=22, top=0.95, billow=0.07, ck=(1.0, 1.3), blooms=0):
    """Climbers on a net in the plane y = 0 (front = -y): shoots, leaves that hang like tiles with holes between them, a darker layer behind."""
    P = Plant(seed, 0.0)
    P.anchored = True
    r = P.r
    names = {"goya": ["goya0", "goya1", "goya2"], "asagao": ["asagao0", "asagao1", "asagao2"], "kyuri": ["kyuri0", "kyuri1"]}[kind]
    old = {"goya": "goyaY", "asagao": "asagaoY", "kyuri": "kyuriD"}[kind]
    H = Holes(r, w, h, holes, top=top)
    b1, b2, b3 = r.uniform(0, 6.28, 3)
    swell = lambda x, z: billow * (0.5 + 0.30 * math.sin(3.4 * x + 1.7 * z + b1) + 0.20 * math.sin(5.1 * z - 2.0 * x + b2) + 0.12 * math.sin(9.0 * x + b3))        # shoots pile up on each other: the wall has hills and hollows
    if net:                                                                                  # cords of the net, a little slack
        for i in range(int(round(w / net)) + 1):
            x = -w / 2 + i * net
            P.ribbon("stems", [(x, 0, z0 * 0.5), (x + r.normal(0, 0.012), 0.006 * r.normal(), (z0 + h) / 2), (x, 0, h)], 0.0030, side=(1, 0, 0), taper=(1, 1, 1), nv1=1, sway=0.0, keep=1.0 if i % 2 == 0 else 0.2, box="cord", pic=True)
        for i in range(int(round((h - z0) / net)) + 1):
            z = h - i * net
            P.ribbon("stems", [(-w / 2, 0, z), (r.normal(0, 0.05), 0.006 * r.normal(), z - r.uniform(0.004, 0.022)), (w / 2, 0, z)], 0.0030, side=(0, 0, 1), taper=(1, 1, 1), nv1=1, sway=0.0, keep=1.0 if i % 2 == 0 else 0.2, box="cord", pic=True)
    vines = []
    for i, fx in enumerate(feet):
        for j in range(3):
            P.group()
            m = 11
            t = np.linspace(0, 1, m)
            x1 = np.clip(fx + (j - 1) * 0.24 + r.normal(0, 0.08), -w / 2 + 0.03, w / 2 - 0.03)
            x = fx + (x1 - fx) * np.clip(t * 2.2, 0, 1) + np.cumsum(r.normal(0, 0.022, m))
            z = lerp(z0 - 0.05, h * r.uniform(0.80, 1.0), t)
            pts = np.stack([np.clip(x, -w / 2, w / 2), r.normal(0, 0.010, m), z], 1)
            pts[0, 1] = 0.0
            P.stem(stem_box, pts[[0, 1, 3, 6, 10]], 0.0045 if j == 0 else 0.0030, 0.0014, 3, 3, keep=0.9)
            vines.append(pts)
    out = np.array([0, front, 0.0])
    n, tries = 0, 0
    grid = []
    while n < leaves and tries < leaves * 12:
        tries += 1
        x, z = r.uniform(-w / 2 - 0.02, w / 2 + 0.02), z0 * 0.85 + (h - z0 * 0.85) * r.random()
        if r.random() > H(x, z):
            continue
        s = r.uniform(*k) * np.interp((z - z0) / (h - z0), [0, 0.6, 1], [1.05, 1.0, 0.70])
        if any(abs(x - a) < 0.030 * s and abs(z - b) < 0.030 * s for a, b in grid[-400:]) and r.random() < 0.8:       # leaves share the light: seldom two in one place
            continue
        grid.append((x, z))
        n += 1
        if n % 6 == 0:
            P.group()
        low = max(0.0, 1 - (z - z0) / (0.40 * (h - z0)))
        isold = r.random() < yellow * (0.25 + 2.6 * low)
        isdead = kind == "kyuri" and r.random() < foot_dead * low
        o = out if r.random() > both else -out
        P.group() if n % 11 == 0 else None
        y = (r.uniform(-0.1, 1.0) * depth + max(0.0, swell(x, z))) * o[1]
        _hang(P, np.array([x, y, z]), o, names, s * (0.8 if isold else 1.0), r, 0.045 if n % 3 == 0 else 0.018, old=old if isold or isdead else None, dry=0.0, nv=2, up=0.40, keep=r.random())
    if clump:
        for i in range(cards):
            for _ in range(30):
                x, z = r.uniform(-w / 2 + 0.04, w / 2 - 0.04), z0 + 0.10 + (h * top - z0 - 0.12) * ((i + r.random()) / cards)
                if r.random() < H(x, z) ** 1.2:
                    break
            o = -out if i % 3 == 0 else out
            nn = unit(o + UP * 0.25 + r.normal(0, 0.18, 3))
            up = unit(np.array([r.normal(0, 0.5), 0, 1.0 if r.random() < 0.7 else -1.0]))
            P.leaf(clump, np.array([x, o[1] * (max(0.0, swell(x, z)) * 0.8 + r.uniform(-0.01, 0.03)), z]) - up * 0.11, up, nn, r.uniform(*ck), fold=r.uniform(-0.40, 0.05), droop=r.uniform(-0.1, 0.7), nv=2, sway=0.15, keep=0.45 + 0.5 * r.random(), grow=1.1)
    hung = []
    for i in range(fruits):
        for _ in range(40):
            pts = vines[int(r.integers(len(vines)))]
            p, d = at(pts, r.uniform(0.22, 0.85))
            if H(p[0], p[2]) > 0.45 and all(abs(p[0] - q[0]) > 0.13 or abs(p[2] - q[2]) > 0.34 for q in hung):
                break
        hung.append(p)
        c = p + out * (r.uniform(0.07, 0.12) + max(0.0, swell(p[0], p[2]))) - UP * r.uniform(0.02, 0.05)
        if kind == "goya":
            ripe = i == 1
            Ln = r.uniform(0.13, 0.22) * (0.8 if ripe else 1.0)
            R = r.uniform(0.022, 0.029) * (1.15 if ripe else 1.0)
            ax = unit(-UP + r.normal(0, 0.10, 3))
            P.stem("green", np.array([p, (p + c) / 2 + UP * 0.015, c]), 0.0018, 0.0022, 3, 1, keep=0.6)
            P.fruit("goyaR" if ripe else "goyaS", c, ax, [(0, 0), (Ln * 0.05, R * 0.40), (Ln * 0.15, R * 0.78), (Ln * 0.36, R * 1.02), (Ln * 0.62, R * 0.96), (Ln * 0.84, R * 0.60), (Ln * 0.95, R * 0.24), (Ln, 0)], 9, 5, bend=0.012 * r.normal(), sway=0.05, rough=0.075)
        elif kind == "kyuri":
            Ln = r.uniform(0.17, 0.30) * (1.2 if i == 0 else 1.0)
            R = 0.0145 if i else 0.030
            P.fruit("kyuriS" if i else "kyuriO", c, unit(-UP + r.normal(0, 0.12, 3)), [(0, 0), (Ln * 0.02, R * 0.55), (Ln * 0.12, R * 0.88), (Ln * 0.40, R), (Ln * 0.75, R * 1.05), (Ln * 0.93, R * 0.86), (Ln * 0.985, R * 0.50), (Ln, 0)], 8, 4, bend=0.014 * r.normal(), rough=0.02)
    if kind in ("goya", "kyuri"):
        for i in range(flowers):
            pts = vines[int(r.integers(len(vines)))]
            p, d = at(pts, r.uniform(0.25, 0.98))
            nn = unit(out + UP * r.uniform(0.0, 0.7) + r.normal(0, 0.3, 3))
            c = p + out * (r.uniform(0.08, 0.12) + max(0.0, swell(p[0], p[2]))) + np.array([r.normal(0, 0.05), 0, r.normal(0, 0.05)])
            P.leaf("goyaF", c, unit(np.cross(nn, UP) + r.normal(0, 0.3, 3)), nn, r.uniform(0.75, 1.0) if kind == "goya" else 0.95, 0, 0, dome=-0.004, nv=1, nu=1, keep=0.55, grow=1.0)
    for i in range(buds + rags):
        for _ in range(40):
            x, z = r.uniform(-w / 2 + 0.05, w / 2 - 0.05), z0 + 0.15 + (h - z0 - 0.2) * r.random()
            if H(x, z) > 0.5:
                break
        c = np.array([x, out[1] * (r.uniform(0.085, 0.13) + max(0.0, swell(x, z))), z])
        for q in range(2):
            a = r.uniform(-0.4, 0.4) + q * 1.571
            if i < buds:
                P.leaf("asaB", c, unit(UP + out * 0.5 + r.normal(0, 0.2, 3)), polar(a - 1.571), r.uniform(0.95, 1.15), 0, 0, nv=1, nu=1, keep=0.95 if q == 0 else 0.3, grow=1.0)
            else:
                P.leaf("asaR", c, UP, polar(a - 1.571), r.uniform(0.95, 1.2), 0, 0, nv=1, nu=1, keep=0.95 if q == 0 else 0.3, grow=1.0)
    for i in range(blooms):
        for _ in range(40):
            x, z = r.uniform(-w / 2 + 0.06, w / 2 - 0.06), z0 + 0.12 + (h - z0 - 0.15) * ((i * 0.618 + r.uniform(0, 0.2)) % 1.0)
            if i % 3 == 2:                                                                    # two or three on one shoot
                x, z = np.clip(x0 + r.normal(0, 0.09), -w / 2, w / 2), np.clip(z1 + r.normal(0, 0.09), z0 + 0.1, h)
            if H(x, z) > 0.4:
                break
        x0, z1 = x, z
        glory(P, np.array([x, out[1] * (r.uniform(0.07, 0.14) + max(0.0, swell(x, z))), z]), out)
    P.vines = vines
    return P


def taro(seed, h=1.0, leaves=8, k=1.0, side=3):
    """Satoimo: shields on long stalks that face the light and hang their tips, the oldest yellow and torn, young ones of the side corms at the foot."""
    P = Plant(seed, 0.30)
    r = P.r

    def shield(foot, az, ln, s, q, c, segs=4):
        P.group()
        pts = curve(foot, polar(az, lerp(1.45, 0.95, q)), ln, segs, to=unit(polar(az) * 0.9 - UP * 0.1), pull=lerp(0.25, 0.75, q), wobble=0.04, r=r)
        P.stem("green", pts, 0.0130 * s ** 0.5, 0.0058, 5, 3)
        out = polar(az)
        d = unit(out * 0.70 - UP * lerp(0.35, 0.85, q))
        P.leaf(c, pts[-1], d, unit(out * lerp(0.45, 0.85, q) + UP * lerp(0.85, 0.60, q) + r.normal(0, 0.14, 3)), s, fold=r.uniform(0.10, 0.30), droop=r.uniform(0.45, 1.0), curl=r.uniform(-0.25, 0.10), wave=0.016, twist=r.normal(0, 0.15), nu=4, nv=4, nv1=2, sway=0.25, keep=0.99, grow=1.03)
    for i in range(leaves):
        q = i / max(1, leaves - 1)
        az = i * GOLDEN + r.normal(0, 0.2)
        old = i == leaves - 1
        c = "taroY" if old and r.random() < 0.6 else "taro%d" % r.integers(2)
        shield(polar(az) * lerp(0.01, 0.045, q) - UP * 0.02, az, h * lerp(1.0, 0.50, q) * r.uniform(0.92, 1.05), k * (0.72 if i == 0 else lerp(1.0, 1.12, q)) * r.uniform(0.92, 1.08) * (0.85 if old else 1.0), q, c)
    for i in range(side):
        az = i * 2.094 + r.uniform(0, 1)
        shield(polar(az) * 0.10 - UP * 0.02, az + r.normal(0, 0.3), h * r.uniform(0.26, 0.42), k * r.uniform(0.42, 0.60), 0.5, "taro%d" % (i % 2), 3)
    roll = curve((0, 0, 0), polar(r.uniform(0, 6), 1.45), h * 0.72, 3, wobble=0.03, r=r)                                    # the youngest leaf, still rolled
    P.stem("green", roll, 0.0090, 0.0015, 4, 2, keep=0.5)
    return P


def okra(seed, h=1.15, leaves=14, k=1.25):
    P = Plant(seed, 0.15)
    r = P.r
    pts = curve((0, 0, -0.01), (r.normal(0, 0.05), r.normal(0, 0.05), 1), h, 7, pull=0.5, wobble=0.05, r=r)
    P.stem("green", pts, 0.0100, 0.0045, 6, 3)
    for i in range(leaves):
        P.group()
        t = lerp(0.20, 0.99, i / (leaves - 1))
        p, d = at(pts, t)
        az = i * GOLDEN + r.normal(0, 0.2)
        pl = np.interp(t, [0.2, 0.6, 1], [0.20, 0.17, 0.05]) * r.uniform(0.85, 1.15)
        c = curve(p, polar(az, lerp(0.35, 0.9, t)), pl, 2, to=polar(az), pull=0.4)
        P.stem("green", c, 0.0032, 0.0022, 3, 1, keep=0.7)
        old = i < 2 and r.random() < 0.45
        o = polar(az, -0.35)
        P.leaf("okraY" if old else "okra%d" % r.integers(2), c[-1], o, _leafn(o, 0.35, r, 0.15), k * np.interp(t, [0, 0.4, 0.8, 1], [1.0, 1.20, 1.0, 0.6]) * r.uniform(0.9, 1.1), fold=r.uniform(0.1, 0.35), droop=r.uniform(0.4, 1.0), nu=2, nv=3, twist=r.normal(0, 0.2),
               sway=0.35)
        if 0.35 < t < 0.93:
            q = p + polar(az + 0.5) * 0.012
            ax = unit(UP + polar(az + 0.5) * 0.45)
            if t < 0.80:
                L = r.uniform(0.07, 0.13) * (1.7 if i == 4 else 1.0)
                P.fruit("okraS", q, ax, [(0, 0.004), (0.012, 0.009), (L * 0.5, 0.0078), (L, 0.0008)], 5, 3, keep=0.7, bend=0.004)
            else:
                for j in range(2):
                    P.leaf("okraB", q, ax, polar(az + j * 1.571), 1.0, 0, 0, nv=1, nu=1, keep=0.9 if j else 0.99, grow=1.0)
    return P


def imo(seed, w=3.0, d=0.62, leaves=380, runners=9):
    """Sweet potatoes: a carpet of hearts on upright stalks, runners into the furrow."""
    P = Plant(seed, 0.5)
    r = P.r
    for i in range(leaves):
        if i % 5 == 0:
            P.group()
        x, y = r.uniform(-w / 2, w / 2), r.normal(0, 0.36) * d
        y = float(np.clip(y, -0.62 * d, 0.62 * d))
        base = 0.03 - 0.10 * (y / (0.5 * d)) ** 2
        z = base + r.uniform(0.06, 0.155) * (1 - 0.3 * abs(y) / d)
        az = math.atan2(y, 0.15 * r.normal()) + r.normal(0, 0.7)
        q = np.array([x, y, z])
        P.stalk(np.array([x - 0.03 * math.cos(az), y * 0.86, base]), q, 0.0028, "violet" if i % 3 == 0 else "green")
        o = polar(az, -0.2)
        P.leaf("imo%d" % r.integers(2), q - o * 0.03, o, unit(UP + polar(az) * r.uniform(-0.1, 0.55) + r.normal(0, 0.18, 3)), r.uniform(0.85, 1.35), fold=r.uniform(0.05, 0.3), droop=r.uniform(0.2, 0.7), nv=2, sway=0.35, dry=0.08 if r.random() < 0.06 else 0.0)
    for i in range(runners):
        s = 1 if i % 2 else -1
        P.group()
        x = r.uniform(-w / 2 + 0.1, w / 2 - 0.1)
        pts = curve((x, s * 0.25 * d, 0.03), unit((r.normal(0, 0.8), s, 0.05)), r.uniform(0.25, 0.45), 4, to=(0, 0, -1), pull=0.35, wobble=0.25, r=r)
        pts[:, 2] = np.maximum(pts[:, 2], 0.02 - 0.10 * (pts[:, 1] / (0.5 * d)) ** 2)
        pts[:, 2] = np.maximum(pts[:, 2], -0.07)
        P.stem("violet", pts, 0.0022, 0.0015, 3, 2, keep=0.5)
        for j in range(3):
            p, dd = at(pts, 0.4 + 0.3 * j)
            o = polar(r.uniform(0, 6.28), 0.1)
            P.leaf("imo%d" % r.integers(2), p + UP * 0.05, o, unit(UP + r.normal(0, 0.2, 3)), r.uniform(0.6, 0.95), 0.2, 0.4, nv=2, sway=0.2)
    return P


def edamame(seed, h=0.55, n=3, sprays=6):
    """Green soya: leaves of three on long stalks, a round bush; hairy pods in bunches at the stem."""
    P = Plant(seed, 0.25)
    r = P.r
    for i in range(sprays):
        a = i * GOLDEN
        t = (i + 0.5) / sprays
        inner(P, "mameC", np.array([0.085 * math.cos(a), 0.085 * math.sin(a), h * lerp(0.38, 0.82, t)]), polar(a, lerp(0.15, 0.9, t)), 1.0 * r.uniform(0.9, 1.1), keep=0.60 + 0.35 * r.random())
    for b in range(n):
        P.group()
        a = b * GOLDEN
        pts = curve(polar(a) * 0.01 * b - [0, 0, 0.01], polar(a, 1.10 if b else 1.5), h * r.uniform(0.85, 1.0) * (0.88 if b else 1.0), 5, pull=0.6, wobble=0.1, r=r)
        P.stem("green", pts[[0, 2, 5]], 0.0052, 0.0028, 4, 2, keep=0.8)
        for i in range(6):
            t = lerp(0.28, 1.0, i / 5)
            p, d = at(pts, t)
            az = a + i * GOLDEN + r.normal(0, 0.2)
            pl = np.interp(t, [0, 0.6, 1], [0.17, 0.13, 0.05]) * r.uniform(0.85, 1.15)
            c = p + polar(az, lerp(0.35, 0.9, t)) * pl
            P.stalk(p, c, 0.0032, "green", 0.008)
            o = polar(az, -0.25)
            nn = _leafn(o, 0.4, r, 0.15)
            s = np.interp(t, [0, 0.5, 1], [1.15, 1.20, 0.75]) * r.uniform(0.9, 1.1)
            old = t < 0.35 and r.random() < 0.4
            for j, w in enumerate((0.0, 1.35, -1.35)):                                               # three leaflets
                dd = unit(o * math.cos(w) + np.cross(nn, o) * math.sin(w))
                P.leaf("mameY" if old else "mame%d" % r.integers(2), c + dd * (0.020 if j == 0 else 0.002), dd, unit(nn + r.normal(0, 0.12, 3)), s, fold=r.uniform(0.1, 0.35), droop=r.uniform(0.3, 0.8), nv=1, sway=0.35)
            if i % 2 == 0 and t < 0.75:
                for j in range(2):
                    ax = unit(polar(az + 1.6 + j * 0.5, -0.5) + r.normal(0, 0.2, 3))
                    P.fruit("okraS", p + ax * 0.006, ax, [(0, 0.001), (0.022, 0.0068), (0.050, 0.001)], 3, 3, keep=0.45)
    return P


# ---------------------------------------------------------------- the plants that exist: name -> (width, height of the far picture in pixels, maker)

ARCH = {
    "pela_a": (40, 48, lambda n: geranium(n, 0.25, 5, 2, 4)), "pela_b": (40, 40, lambda n: geranium(n, 0.19, 4, 1, 2, spread=0.9)), "pela_c": (40, 48, lambda n: geranium(n, 0.27, 5, 0, 6, yellow=0.25)),
    "crassula_a": (32, 32, lambda n: crassula(n, 0.30, 2)), "crassula_b": (32, 32, lambda n: crassula(n, 0.24, 1)),
    "aloe_a": (48, 40, lambda n: aloe(n, 0.42, 5)), "aloe_b": (40, 40, lambda n: aloe(n, 0.26, 2)),
    "spider_a": (56, 56, lambda n: spider(n, 34, 0.29, 3)), "spider_b": (48, 32, lambda n: spider(n, 26, 0.24, 0)),
    "fern_a": (56, 48, lambda n: fern(n, 17, 0.42)), "fern_b": (48, 40, lambda n: fern(n, 13, 0.33)),
    "rhapis_a": (64, 104, lambda n: rhapis(n, 0.95, 6)), "rhapis_b": (56, 72, lambda n: rhapis(n, 0.62, 4)),
    "andon_a": (40, 80, lambda n: andon(n, 0.135, 0.0, 0.80, 66, 4, 3, 6)),
    "mari_a": (40, 40, lambda n: marigold(n, 0.25, 0.28, 10, 3)), "mari_b": (40, 40, lambda n: marigold(n, 0.21, 0.23, 7, 3, 20, 5)),
    "vinca_a": (40, 48, lambda n: vinca(n, 0.31, 0.32, 14, "W")), "vinca_b": (40, 40, lambda n: vinca(n, 0.25, 0.26, 10, "P", None, 34, 7)),
    "shiso_a": (40, 56, lambda n: shiso(n, 0.40, 3)), "shiso_b": (32, 40, lambda n: shiso(n, 0.30, 2)),
    "kiku_a": (40, 64, lambda n: kiku(n, 0.52, 4)), "kiku_b": (32, 48, lambda n: kiku(n, 0.40, 3)),
    "nasu_a": (64, 80, lambda n: eggplant(n, 0.70, 3, 3)), "nasu_b": (72, 88, lambda n: eggplant(n, 0.84, 3, 3)), "nasu_c": (56, 56, lambda n: eggplant(n, 0.50, 3, 0, cutback=True, flowers=0)),
    "tomato_a": (56, 104, lambda n: tomato(n, 1.00, 0.25, 3, 5, 20, 0.45, 0.17, 4, 4, (0.0125, 0.0150), 2, True)), "tomato_b": (64, 136, lambda n: tomato(n, 1.50, 0.15, 3, 5, 20, 0.36, 0.225, 4, 4, (0.023, 0.030), 3)), "tomato_c": (64, 136, lambda n: tomato(n, 1.58, 0.28, 4, 4, 19, 0.44, 0.215, 4, 8, (0.0125, 0.0150), 3, True)),
    "tomato_d": (48, 80, lambda n: tomato(n, 0.82, 0.55, 2, 1, 10, 0.8, 0.15, 3, 9, (0.017, 0.022), 2)),
    "negi_a": (48, 40, lambda n: negi(n, _rows(4, 2, 0.10, 0.12), 0.36, 5, 0.18, 1.15)), "negi_b": (24, 40, lambda n: negi(n, ((0, 0), (0.03, 0.02), (-0.028, 0.018)), 0.34, 5, 0.25, 1.15)),
    "nira_a": (40, 24, lambda n: nira(n, _rows(3, 2, 0.10, 0.12), 0.25, 9)), "tuft_a": (24, 24, lambda n: nira(n, ((0, 0), (0.02, 0.01)), 0.19, 8)),
    "ajisai_a": (64, 56, lambda n: hydrangea(n, 0.42, 5, 3, ("ajisaiF", "ajisaiR"))),
    "kumquat_a": (56, 72, lambda n: shrub(n, 0.62, 3, "citrus", 1.0, 9, 0.6, 3, 0.006, 0.18, 6)), "laurel_a": (48, 64, lambda n: shrub(n, 0.52, 4, "citrus", 1.05, 10, 0.5, 2, 0.006)),
    "fuyo_a": (56, 64, lambda n: shrub(n, 0.50, 4, "fuyo", 1.0, 9, 0.55, 2, 0.006)),
    "omoto_a": (48, 32, lambda n: straps(n, 13, 0.31)), "omoto_b": (40, 32, lambda n: straps(n, 9, 0.25, 0.040)),
    "dead_a": (40, 48, lambda n: dead_plant(n, 0.40, 4)), "dead_b": (32, 40, lambda n: dead_plant(n, 0.27, 3)),
    "weeds_a": (24, 24, lambda n: weeds(n, 0.085)), "weeds_b": (24, 24, lambda n: weeds(n, 0.065, 3, 9, 0.09)), "weeds_c": (40, 24, lambda n: weeds(n, 0.13, 4, 22, 0.20)),
    # climbers and vegetables
    "asagao_net": (168, 200, lambda n: curtain(n, "asagao", 1.80, 2.16, 0.24, 400, 125, (0.85, 1.30), clump="asagaoC", yellow=0.06, buds=10, rags=12, fruits=0, holes=3, ck=(1.05, 1.35), blooms=34)),
    "goya_net": (168, 200, lambda n: curtain(n, "goya", 1.80, 2.22, 0.24, 430, 130, (0.95, 1.50), clump="goyaC", yellow=0.07, fruits=9, holes=3, flowers=30, ck=(1.05, 1.35))),
    "goya_thin": (168, 200, lambda n: curtain(n, "goya", 1.76, 2.16, 0.24, 360, 95, (0.90, 1.40), clump="goyaC", yellow=0.12, fruits=5, holes=6, top=0.80, flowers=26, ck=(0.95, 1.25))),
    "asagao_strings": (64, 80, lambda n: curtain(n, "asagao", 0.56, 0.78, 0.0, 96, 13, (0.72, 1.0), ck=(0.50, 0.70), blooms=7, feet=(-0.2, 0.02, 0.22), clump="asagaoC", yellow=0.10, buds=4, rags=4, fruits=0, holes=1, net=0, both=0.4, depth=0.06)),
    "negi_c": (40, 56, lambda n: negi(n, ((-0.06, 0), (0.05, 0.012)), 0.56, 7, 0.0)), "negi_d": (40, 56, lambda n: negi(n, ((-0.055, 0.01), (0.03, -0.01)), 0.50, 7, 0.04)),
    "kyuri_net": (248, 144, lambda n: curtain(n, "kyuri", 3.0, 1.72, 0.06, 340, 130, (0.85, 1.30), feet=(-1.25, -0.75, -0.25, 0.25, 0.75, 1.25), clump="kyuriC", yellow=0.05, foot_dead=0.45, fruits=10, holes=4, both=0.45, depth=0.08, flowers=34, ck=(0.95, 1.25))),
    "taro_a": (88, 96, lambda n: taro(n, 0.90, 9, 1.16, 4)), "taro_b": (80, 80, lambda n: taro(n, 0.74, 8, 1.05, 4)), "taro_c": (88, 104, lambda n: taro(n, 1.00, 9, 1.22, 4)),
    "okra_a": (64, 104, lambda n: okra(n, 1.15, 14)), "okra_b": (64, 88, lambda n: okra(n, 0.95, 12)),
    "imo_a": (248, 40, lambda n: imo(n)), "mame_a": (56, 56, lambda n: edamame(n, 0.52, 3)), "mame_b": (56, 48, lambda n: edamame(n, 0.44, 3)),
    # round 1b: plants with a strong form, one of them carries a group
    "ajisai_big": (88, 80, lambda n: hydrangea(n, 0.60, 9, 7, ("ajisaiB", "ajisaiB", "ajisaiF"), 0.85, 1.08, 0.06, 1.12)), "ajisai_rose": (72, 64, lambda n: hydrangea(n, 0.50, 7, 5, ("ajisaiR", "ajisaiF"), 0.80, 1.0, 0.045, 1.05)),
    "hibi_a": (72, 80, lambda n: hibiscus(n, 0.72, 6, 6, 3, 0.25)), "hibi_b": (56, 64, lambda n: hibiscus(n, 0.55, 5, 4, 2, 0.20)),
    "olea_a": (100, 108, lambda n: oleander(n, 0.86, 7, 9)),
    "olive_a": (80, 120, lambda n: olive(n, 1.02, 0.36, 7)), "olive_b": (80, 116, lambda n: olive(n, 0.96, 0.31, 6, -0.07)),
    "vinca_row": (88, 40, lambda n: vinca(n, 0.28, 0.60, 22, "P", 0.27, 60, 17)), "vinca_roww": (88, 40, lambda n: vinca(n, 0.27, 0.62, 22, "W", 0.27, 60, 17)),
}


def _rows(nx, ny, dx, dy):
    return tuple(((i - (nx - 1) / 2) * dx, (j - (ny - 1) / 2) * dy) for j in range(ny) for i in range(nx))


_made = {}


def plant(name):
    if name not in _made:
        P = ARCH[name][2](name)
        P.name = name
        _made[name] = P
    return _made[name]
