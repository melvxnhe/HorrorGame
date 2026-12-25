"""lights.py - the lamps, glowing panels and skies of the three scenes for the house lab: IwWorldConfig.cs (IwTimeSet), IwWorldBuilder.Lighting.cs and .LightSources.cs in numpy.
The numbers of the time sets are read from IwWorldConfig.cs itself, so a change there is a change here."""
import json
import math
import os
import re

import numpy as np

from materials import LIT, picture, to_lin
from scene import CAFE, LIGHT, REPO, SKY

UP = np.array([0.0, 1.0, 0.0])


def time_set(time, repo=REPO):
    """The IwTimeSet of day / evening / night as a dict of numbers and colours."""
    p = os.path.join(repo, "Assets/Iwatsuki/Editor/IwWorldConfig.cs"); p = p if os.path.exists(p) else os.path.join(REPO, "Assets/Iwatsuki/Editor/IwWorldConfig.cs")
    src = re.sub(r"//.*", "", open(p, encoding="utf-8").read()); d = {"ambient": (0.158, 0.162, 0.165), "sunBounce": 0.0, "skyAngle": 0.0, "glowIntensity": 0.0, "lampFillScale": 0.25}
    d.update({k: 1.0 for k in "poleLampScale laneLampScale securityLampScale lanternLampScale portLampScale smallLampScale parkLampScale shopLight signLight vendingLight boothLight porchLight".split()})
    b = src[src.index("IwTimeSet %s = new" % time.capitalize()):]; b = b[:b.index("};")]
    for k, v in re.findall(r"(\w+) = (new Color\([^)]*\)|[-\d.]+f|true|false)", b):
        d[k] = tuple(float(x.strip(" f")) for x in v[10:-1].split(",")) if v.startswith("new") else v == "true" if v in ("true", "false") else float(v[:-1])
    for k, n in (("exposure", "Sky%sExposure"), ("refl", "Refl%s"), ("reflFull", "ReflFullAt%s")):
        d[k] = float(re.search(n % {"day": "Day", "evening": "Dusk", "night": "Night"}[time] + r" = ([\d.]+)f", src).group(1))
    d["sky"] = {"day": "day", "evening": "dusk", "night": "night"}[time]; d["time"] = time; d["night"] = time == "night"
    return d


def toward(az, el):
    a, e = math.radians(az), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])


def power(col, intensity):
    """(colour x intensity) as the lightmapper of a Gamma project sees it."""
    return to_lin(np.array(col, np.float32)) * max(intensity, 0.0) ** 2.2


def skies(ts, quality=1.0):
    """The wide baked lights (dusk, night) or the sun of the day (its bounce)."""
    out = []; n = lambda k: max(4, int(round(k * quality)))
    if ts["skyAngle"] > 0:
        out.append((toward(ts["sunAzimuth"], ts["skyElevation"]), math.cos(math.radians(ts["skyAngle"] / 2)), power(ts["sunColor"], ts["skyIntensity"]), n(6)))
    else:
        out.append((toward(ts["sunAzimuth"], ts["sunElevation"]), 0.99999, power(ts["sunColor"], ts["sunIntensity"]) * ts["sunBounce"], 0))
    if ts["glowIntensity"] > 0:
        out.append((toward(ts["glowAzimuth"], ts["glowElevation"]), math.cos(math.radians(ts["glowAngle"] / 2)), power(ts["glowColor"], ts["glowIntensity"]), n(6)))
    a = np.zeros(len(out), SKY)
    for i, (d, c, col, k) in enumerate(out):
        a[i]["dir"], a[i]["cosA"], a[i]["col"], a[i]["n"] = d, c, col, k
    return a


def hash01(s):
    """IwWorldBuilder.Hash01"""
    h = 2166136261
    for c in s:
        h = ((h ^ ord(c)) * 16777619) & 0xffffffff
    h ^= h >> 15; h = (h * 0x2c1b3c6d) & 0xffffffff; h ^= h >> 12
    return (h & 0xffffff) / float(0x1000000)


def key(p):
    return "%d_%d" % (round(float(p[0]) * 2), round(float(p[2]) * 2))


class Lamps(list):
    def add(self, kind, pos, col, rng, d=(0, -1, 0), angle=0.0, inner=0.0, size=0.15, right=None, up=None, hx=0.0, hy=0.0, name=""):
        a = np.zeros((), LIGHT); a["pos"], a["range"], a["dir"], a["col"], a["size"], a["kind"] = pos, rng, d, col, size, kind
        a["cosO"], a["cosI"] = math.cos(math.radians(angle / 2)), math.cos(math.radians(inner / 2))
        if right is not None:
            a["right"], a["up"], a["hx"], a["hy"] = right, up, hx, hy
        self.append((name, a))

    def near(self, cams, reach):
        P = np.array([c[:3] for c in cams]); keep = [a for _, a in self if np.min(np.linalg.norm(P - a["pos"], axis=1)) < reach + a["range"]]
        return np.array(keep, LIGHT) if keep else np.zeros(0, LIGHT)


WARM, COOL, PAPER, BULB, CANOPY, SEC, SECG = (0.91, 0.55, 0.35), (0.86, 0.93, 1.0), (1.0, 0.60, 0.30), (1.0, 0.66, 0.38), (0.95, 0.96, 0.92), (0.86, 0.95, 0.92), (0.80, 1.0, 0.82)


def street_lamps(L, ts):
    """IwWorldBuilder.BuildLamps: a cone for the pool, a weak fill for pole and wall, sometimes a second cone."""
    out = Lamps(); T = ts
    if not ts.get("lampsOn"):
        return out
    for lp in L["lamps"]:
        k = lp["kind"]; pos = np.array(lp["pos"], float); fr = math.radians(lp.get("facing", 0)); f = np.array([math.sin(fr), 0, math.cos(fr)]); area = None
        s = dict(fill=1.0, inner=0.3, drop=0.12, size=0.15, frange=7.5, color=WARM if lp.get("color") == "warm" else COOL, tilt=0.0, reach=0.0, angle=0.0, scale=1.0, lantern=False)
        if k == "security":
            s.update(angle=100, tilt=8, scale=T["securityLampScale"], fill=0.6, frange=5.5, color=SECG if lp.get("color") == "green" else SEC)
        elif k == "port_post":
            s.update(angle=100, tilt=12, scale=T["portLampScale"], fill=0.5, frange=4.0)
        elif k == "votive":
            s.update(drop=0.0, size=0.1, fill=0, color=PAPER, scale=T["smallLampScale"])
        elif k == "eave_bulb":
            s.update(angle=142, inner=0.35, drop=0.03, size=0.05, fill=0, color=BULB, scale=T["smallLampScale"])
        elif k in ("wall_arm", "board_arm"):
            s.update(angle=146, drop=0.03, size=0.06, fill=0, color=BULB, scale=T["smallLampScale"])
        elif k == "soffit_row":
            s.update(drop=0.10, fill=0, color=CANOPY, scale=T["shopLight"]); area = lp["size"]
        elif k == "wall_box":
            s.update(drop=0.0, reach=lp.get("reach") or 0.24, size=0.06, fill=0, color=BULB if lp.get("color") == "warm" else CANOPY, scale=T["smallLampScale"])
        elif k == "ground_spot":
            s.update(angle=124, tilt=90 + lp.get("aim", 0), drop=0.0, size=0.05, fill=0, color=BULB, scale=T["smallLampScale"])
        elif k in ("canopy", "canopy_eve"):
            s.update(angle=118, inner=0.25, drop=0.02, size=0.08, fill=0, color=CANOPY, scale=0.0 if k == "canopy_eve" and ts["night"] else T["smallLampScale"])
        elif k == "park_post":
            s.update(angle=136, inner=0.2, drop=0.03, size=0.2, fill=0, color=CANOPY, scale=T["parkLampScale"])
        elif k == "relay_mast":
            s.update(angle=124, inner=0.2, tilt=14, drop=0.03, size=0.08, fill=0, color=SEC, scale=T["parkLampScale"])
        elif k in ("pole_arm", "plain_pole", "wall"):
            lane = pos[1] < 6.0; s.update(angle=96 if lane else 74, tilt=10, scale=T["laneLampScale"] if lane else T["poleLampScale"], frange=7.0 if lane else 7.5, fill=1.0 if lane else 2.5)
        else:
            s.update(lantern=True, angle=86, scale=T["lanternLampScale"], frange=8.0)
        if s["scale"] <= 0:
            continue
        p = pos + f * 0.55 - UP * 0.32 if s["lantern"] else pos - UP * s["drop"]; p = p + f * s["reach"]; t = math.radians(s["tilt"]); d = -UP * math.cos(t) + f * math.sin(t); i = lp.get("intensity", 1.0) * s["scale"]
        i *= 0.72 if lp["id"] in ("lamp_r122_R04", "lamp_pref2_lantern_L02") else 0.88 + 0.24 * hash01(lp["id"]); right = np.array([f[2], 0, -f[0]])
        if area:
            out.add(2, p, power(s["color"], i), lp["range"], d=(0, -1, 0), size=0, right=right, up=f, hx=area[0] / 2, hy=area[1] / 2, name=lp["id"])
        else:
            out.add(1 if s["angle"] else 0, p, power(s["color"], i), lp["range"], d=d, angle=s["angle"], inner=s["angle"] * s["inner"], size=s["size"], name=lp["id"])
        fill = s["fill"] * (1.0 if lp.get("fill") is None else lp["fill"])
        if fill > 0:
            out.add(0, p, power(s["color"], i * T["lampFillScale"] * fill), s["frange"], size=0.05, name=lp["id"] + "/fill")
        if lp.get("throw"):
            w = lp["throw"]; a, b = math.radians(w["to"]), math.radians(w["down"]); dd = np.array([math.sin(a) * math.cos(b), -math.sin(b), math.cos(a) * math.cos(b)])
            out.add(1, p, power(s["color"], i * T["lampFillScale"] * w["strength"]), w["range"], d=dd, angle=w["cone"], inner=w["cone"] * 0.1, size=s["size"], name=lp["id"] + "/throw")
    return out


def cafe_lamps(ts, repo=REPO):
    """The lamps of the café's rooms (Assets/Game/Content/cafe.json, GameAssembler.Cafe.cs CafeSetLamp). scene.CAFE: open or closed at night."""
    out = Lamps(); d = cafe(repo); t = CAFE.get(ts["time"], ts["time"])
    for l in d.get("lights", []):
        v = {**l, **(l.get(t) or {})}; dr = np.array(v.get("direction") or (0, -1, 0), float); n = np.linalg.norm(dr); f = dr / n if n > 1e-3 else np.array([0, -1.0, 0]); a = v.get("spotAngle") or 50.0
        if t not in l.get("scenes", [t]) or v.get("enabled") is False or v["intensity"] <= 0:
            continue
        col = power(v["color"], v["intensity"])
        if v["type"] == "Area":
            r = np.cross((0, 0, 1.0) if abs(f[1]) > 0.99 else UP, f); r /= np.linalg.norm(r); out.add(2, v["pos"], col, v["range"], d=f, size=0, right=r, up=np.cross(f, r), hx=v["size"][0] / 2, hy=v["size"][1] / 2, name="Cafe_" + v["id"])
        else:
            out.add(1 if v["type"] == "Spot" else 0, v["pos"], col, v["range"], d=f, angle=a, inner=a * min(1.0, v.get("inner", 1.0)), size=v.get("radius", 0.03), name="Cafe_" + v["id"])
    return out


def cafe(repo=REPO):
    """cafe.json of a version of the repository, else this one's; {} without the café."""
    for r in (repo, REPO):
        p = os.path.join(r, "Assets/Game/Content/cafe.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    return {}


def room_lamps(ts, cam, repo=REPO):
    """The table of the lamps that show in polished things (IwRoomLamps.cs) as uniforms, or {} when the camera is not in or before the café."""
    d = cafe(repo); at = d.get("cafe", {}).get("center")
    if not at or math.hypot(cam[0] - at[0], cam[2] - at[2]) > 30:
        return {}
    t = CAFE.get(ts["time"], ts["time"]); L = [l for l in d.get("lampImages", []) if t in l.get("scenes", [t])][:40]; k = d.get("lampDay", 1.0) if t == "day" else d.get("lampLate", 1.0) if t == "night_open" else 1.0; P, A, C, B = (np.zeros((40, 4), "f4") for _ in range(4))
    for i, l in enumerate(L):
        P[i] = (*l["pos"], l.get("radius", 0.05)); A[i] = (*(l.get("tube") or (0, 0, 0)), math.cos(math.radians(l["cone"] / 2)) if l.get("cone", 180) < 180 else -1); C[i, :3] = np.array(l["color"][:3]) * k; B[i] = l["box"]
    return {"_IwLampPos": P, "_IwLampAxis": A, "_IwLampColor": C, "_IwLampBox": B, "_IwLampFrame": tuple(d["lampFrame"]), "_IwLampCount": float(len(L)), "roomCol": (0.13, 0.095, 0.065) if len(L) > 20 else (0.01, 0.01, 0.01)}


KINDS = (("IW_Bldg_ShopGlassLit", "Shop"), ("IW_Bldg_StoreGlass", "Store"), ("IW_Bldg_CivicGlassLit", "Civic"), ("IW_Bldg_SignBandLit", "Sign"), ("IW_Sign_Store", "Sign"), ("IW_Vend_Front_", "Vending"),
         ("IW_Bldg_PorchLamp", "Porch"), ("IW_Fill_LampGlass", "Porch"), ("IW_Fill_BoothLight", "Booth"))
PORCH_ROADS = ("lane_mound", "p6_cross", "lane_a", "lane_b", "rail_road")
PINNED = ((73.46, 102.73), (269.61, -28.54))


def groups(tri, lamp):
    """Triangles (n, 3, 3) -> group number: neighbours in one plane (panels, 0.45 m) or close together (lamps, 0.35 m)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    lo, hi = tri.min(1), tri.max(1); c = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-9); gap = 0.35 if lamp else 0.45; I, J = [], []; o = np.argsort(lo[:, 0]); mid = (lo + hi) / 2
    for a in range(len(o)):
        i = o[a]; b = o[a + 1:a + 1 + np.searchsorted(lo[o[a + 1:], 0], hi[i, 0] + gap, "right")]; m = ((lo[b] <= hi[i] + gap) & (hi[b] >= lo[i] - gap)).all(1)
        if not lamp:
            m &= (n[b] @ n[i] >= 0.97) & (np.abs((mid[b] - mid[i]) @ n[i]) <= 0.35)
        b = b[m]; I += [i] * len(b); J += list(b)
    return connected_components(coo_matrix((np.ones(len(I)), (I, J)), (len(tri), len(tri))), False)[1]


def sample(line, step):
    out = []; carry = 0.0
    for a, b in zip(line[:-1], line[1:]):
        a, b = np.array(a[:2], float), np.array(b[:2], float); l = np.linalg.norm(b - a); q = carry
        while q <= l:
            out.append(a + (b - a) * (q / max(l, 1e-9))); q += step
        carry = q - l
    return np.array(out)


def glows(soup, reg, ts, L, tracer):
    """IwWorldBuilder.BuildLightSources: an area light before every lit window, sign and machine, a point before every lamp that burns. Also turns the lamps that burn in the evening on:
    changes soup.mat of their triangles to "<material>!lit". Returns Lamps."""
    out = Lamps()
    if not ts.get("lampsOn"):
        return out
    pos = soup.v["p"].reshape(-1, 3, 3); uv = soup.v["t"].reshape(-1, 3, 2); porch = []; time = ts["time"]; machines = []
    for mi, name in enumerate(list(soup.mats)):
        kind = next((k for p, k in KINDS if name.startswith(p)), None)
        if kind is None:
            continue
        idx = np.nonzero(soup.mat == mi)[0]; m = reg.get(name, time)
        if not len(idx) or (kind not in ("Porch", "Booth") and m["em"] is None):
            continue
        g = groups(pos[idx], kind in ("Porch", "Booth")); em = np.array(m["em"] or [0, 0, 0], np.float32); tex = reg.path(m.get("emissionTex")); px = picture(tex)[0] if tex else None
        for q in range(g.max() + 1):
            t = idx[g == q]; P = pos[t]; lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); c = (lo + hi) / 2; w = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(w, axis=1) / 2
            if kind in ("Porch", "Booth"):
                porch.append((kind, t, c, hi - lo, name)); continue
            col = em
            if px is not None:
                b = np.random.default_rng(1).dirichlet((1, 1, 1), 40); u = (np.einsum("kj,njc->nkc", b, uv[t]) * np.array(m.get("tiling") or (1, 1))) % 1.0; s = px[np.minimum((u[..., 1] * px.shape[0]).astype(int), px.shape[0] - 1), np.minimum((u[..., 0] * px.shape[1]).astype(int), px.shape[1] - 1), :3] / 255.0
                col = em * (s.mean(1) * ar[:, None]).sum(0) / max(ar.sum(), 1e-6)
            n = w.sum(0); n[1] = 0; l = np.linalg.norm(n)
            if l < 1e-6 or l * 0.5 < 0.5 * ar.sum():
                continue
            machines.append([kind, P.reshape(-1, 3), n / l, col, ar.sum(), c])
    rows = []
    for g in machines:       # vending machines side by side are one panel
        r = next((r for r in rows if g[0] == r[0] == "Vending" and r[2] @ g[2] > 0.95 and np.linalg.norm(np.maximum(np.maximum(r[1].min(0) - g[5], g[5] - r[1].max(0)), 0)) < 1.3), None)
        if r is None:
            rows.append(list(g))
        else:
            r[1] = np.concatenate([r[1], g[1]]); r[3] = (r[3] * r[4] + g[3] * g[4]) / (r[4] + g[4]); r[4] += g[4]
    par = {"Sign": (0.9 * ts["signLight"], 40, 1.2, 9), "Vending": (1.7 * ts["vendingLight"], 16, 1.2, 8), "Civic": (1.8 * ts["shopLight"], 20, 2.6, 14), "Store": (1.5 * ts["shopLight"], 26, 1.7, 14), "Shop": (1.3 * ts["shopLight"], 26, 1.7, 14)}
    for kind, V, n, col, _, _ in rows:
        luma = float(col @ np.array([0.299, 0.587, 0.114])); right = np.cross(UP, n); c = (V.min(0) + V.max(0)) / 2; x = (V - c) @ right; d = ((V - c) @ n).max(); y0, y1 = V[:, 1].min(), V[:, 1].max(); w, h = np.ptp(x), y1 - y0
        if luma < 0.02 or w * h < 0.12:
            continue
        scale, tilt, mh, rng = par[kind]; hh = min(h, mh); cy = (y0 + y1) / 2 if kind == "Sign" else min(y0 + 0.05 + hh / 2, (y0 + y1) / 2 + (h - hh) / 2); a = math.radians(tilt)
        mid = c + right * ((x.min() + x.max()) / 2) + n * (d + 0.08 + 0.5 * hh * math.sin(a)); mid[1] = cy; st = scale * min(1.25, max(0.6, math.sqrt(luma / 0.45))); hue = (col / max(col.max(), 1e-4)) ** 1.5; f = n * math.cos(a) - UP * math.sin(a)
        out.add(2, mid, power(hue, st), rng, d=f, size=0, right=right, up=np.cross(f, right), hx=max(0.3, w - 0.1) / 2, hy=max(0.15, hh - 0.05) / 2, name="Src_" + kind)
        if kind == "Vending":
            out.add(0, mid + n * 0.45 + UP * 0.1, power(hue, st * 0.5), 4.5, size=0.1, name="Src_Vending/fill")
    # ---- door lamps
    P = [p for p in porch if p[0] == "Porch"]; on = set()
    if not ts["night"] and P:
        C = np.array([[p[2][0], p[2][2]] for p in P])
        for rd in sorted((r for r in L["roads"] if r["id"] in PORCH_ROADS), key=lambda r: r["id"]):
            line = sample(rd["polyline"], 1.0); dist = np.linalg.norm(C[:, None] - line[None], axis=2); b = dist.argmin(1); dd = dist.min(1); run = 0
            for i in sorted(np.nonzero(dd < 16)[0], key=lambda i: (b[i], dd[i])):
                if i in on or (hash01("eve" + key(P[i][2])) < 0.5 and run < 2) or any(o.startswith("pr_entrancelight_022/") for o in {soup.objs[k] for k in soup.obj[P[i][1][:1]]}):
                    on.add(i); run += 1
                else:
                    run = 0
        for x in PINNED:
            on |= set(np.nonzero(np.linalg.norm(C - np.array(x), axis=1) < 1.0)[0])
    lit = [p for i, p in enumerate(P) if ts["night"] or i in on]; new = {}
    for kind, t, c, size, name in lit + [p for p in porch if p[0] == "Booth"]:
        if not ts["night"]:
            if name not in new:
                new[name] = len(soup.mats); soup.mats.append(name + LIT)
            soup.mat[t] = new[name]
        if kind == "Booth":
            out.add(0, c - UP * 0.25, power((0.86, 0.95, 0.92), 2.0 * ts["boothLight"]), 6.0, size=0.1, name="Src_Booth"); continue
        r = max(size[0], size[2]) / 2; an = np.arange(16) * math.pi / 8; D = np.stack([np.sin(an), 0 * an, np.cos(an)], 1); h, _, _ = tracer.hits(c + D * (r + 0.03), D, 1.5); away = (D * np.where(h < 0, 1.5, h)[:, None]).sum(0); l = np.linalg.norm(away)
        away = away / l if l > 0.7 else np.array([0, 0, -1.0]); cold = hash01("door" + key(c)) < 0.1
        out.add(0, c + away * (r + 0.25) - UP * 0.05, power((0.86, 0.93, 1.0) if cold else (1.0, 0.62, 0.36), 2.0 * ts["porchLight"] * (0.85 + 0.3 * hash01("p" + key(c)))), 4.5, size=0.04, name="Src_Porch")
    return out
