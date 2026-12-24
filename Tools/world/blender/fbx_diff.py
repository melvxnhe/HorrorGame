#!/usr/bin/env python3
"""fbx_diff.py - prove what a generator run changed in the world FBX files (phase FR, package I). Owner: lead / streets.

Reads the binary FBX files directly (numpy only, no Blender) and compares two folders, old against new, by FACE CONTENT and not by
file bytes (an FBX of the same mesh differs in time stamps and object ids, DECISIONS W23):
  every face = its material name + its corners (world position, UV, normal); a mesh = the multiset of its faces.
A mesh cut into cells (wlib.split_cells: `<name>_c08_09`) is compared as one mesh, so "the same faces, only cut up" reads `split`.

  python3 Tools/world/blender/fbx_diff.py <old dir> <new dir> [--glob 'Streets_*.fbx'] [--verbose] [--only-changed] [--list-same]
  exit 0 = every file the same or only split, 1 = something else changed (listed: faces gone / added, their materials and bounds)
"""
import argparse
import fnmatch
import os
import re
import struct
import sys
import zlib

import numpy as np

CELL_RE = re.compile(r"_c\d\d_\d\d$")
POS_TOL, UV_TOL, NOR_TOL = 2e-4, 2e-5, 2e-2       # rounding steps: metres, UV units, normal components


# ---------------------------------------------------------------- binary FBX (version 7400 / 7500)
def _props(buf, p, n):
    out = []
    for _ in range(n):
        t = chr(buf[p]); p += 1
        if t in "YCILFD":
            f = {"Y": "<h", "C": "<b", "I": "<i", "L": "<q", "F": "<f", "D": "<d"}[t]
            out.append(struct.unpack_from(f, buf, p)[0]); p += struct.calcsize(f)
        elif t in "SR":
            ln = struct.unpack_from("<I", buf, p)[0]; p += 4
            out.append(bytes(buf[p:p + ln])); p += ln
        elif t in "fdlibc":
            cnt, enc, clen = struct.unpack_from("<III", buf, p); p += 12
            raw = bytes(buf[p:p + clen]); p += clen
            if enc:
                raw = zlib.decompress(raw)
            out.append(np.frombuffer(raw, {"f": "<f4", "d": "<f8", "l": "<i8", "i": "<i4", "b": "i1", "c": "i1"}[t], cnt))
        else:
            raise ValueError("fbx property type %r" % t)
    return out, p


def _node(buf, p, big):
    f, sz = ("<QQQ", 24) if big else ("<III", 12)
    end, nprop, _ = struct.unpack_from(f, buf, p); p += sz
    nl = buf[p]; p += 1
    name = bytes(buf[p:p + nl]).decode(); p += nl
    if end == 0:
        return None, p
    props, p = _props(buf, p, nprop)
    kids = []
    while p < end:
        k, p = _node(buf, p, big)
        if k is None:
            break
        kids.append(k)
    return (name, props, kids), end


def parse(path):
    buf = memoryview(open(path, "rb").read())
    if bytes(buf[:18]) != b"Kaydara FBX Binary":
        raise ValueError("%s is not a binary FBX (LFS pointer?)" % path)
    big = struct.unpack_from("<I", buf, 23)[0] >= 7500
    p, out = 27, []
    while p < len(buf):
        n, p = _node(buf, p, big)
        if n is None:
            break
        out.append(n)
    return out


def _kid(n, name):
    return next((k for k in n[2] if k[0] == name), None)


def _val(n, name, default=None):
    k = _kid(n, name)
    return k[1][0] if k is not None else default


def _matrix(model):
    """Local transform of a Model node (Lcl Translation / Rotation XYZ / Scaling)."""
    t, r, s = np.zeros(3), np.zeros(3), np.ones(3)
    p70 = _kid(model, "Properties70")
    for q in (p70[2] if p70 else []):
        nm = q[1][0]
        if nm in (b"Lcl Translation", b"Lcl Rotation", b"Lcl Scaling"):
            v = np.array(q[1][4:7], float)
            if nm.endswith(b"Translation"):
                t = v
            elif nm.endswith(b"Rotation"):
                r = np.radians(v)
            else:
                s = v
    cx, cy, cz = np.cos(r); sx, sy, sz = np.sin(r)
    R = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    return R * s, t


def meshes(path):
    """[{name, faces: [(material name, corner array (n, 8) = x y z u v nx ny nz)]}] in Blender world axes (metres), numpy per face size."""
    top = {n[0]: n for n in parse(path)}
    geo, mod, mat = {}, {}, {}
    for n in top["Objects"][2]:
        if n[0] == "Geometry":
            geo[n[1][0]] = n
        elif n[0] == "Model":
            mod[n[1][0]] = n
        elif n[0] == "Material":
            mat[n[1][0]] = n[1][1].split(b"\x00")[0].decode("utf-8")
    g_of, m_of, par = {}, {}, {}
    for c in top["Connections"][2]:
        if c[1][0] != b"OO":
            continue
        a, b = c[1][1], c[1][2]
        if a in geo:
            g_of[b] = a
        elif a in mat:
            m_of.setdefault(b, []).append(mat[a])
        elif a in mod:
            par[a] = b
    out = []
    for mid, m in mod.items():
        if mid not in g_of:
            continue
        g = geo[g_of[mid]]
        co = np.asarray(_val(g, "Vertices"), float).reshape(-1, 3)
        q = mid
        while q in mod:
            R, t = _matrix(mod[q])
            co = co @ R.T + t
            q = par.get(q)
        co = np.stack([co[:, 0], -co[:, 2], co[:, 1]], 1) / 1.0           # FBX Y up -> Blender Z up
        ix = np.asarray(_val(g, "PolygonVertexIndex")).astype(np.int64)
        endf = ix < 0
        vi = np.where(endf, -ix - 1, ix)
        stop = np.nonzero(endf)[0] + 1
        start = np.concatenate([[0], stop[:-1]])
        nl = len(vi)

        def layer(kind, key, idx, dim):
            L = _kid(g, kind)
            if L is None:
                return np.zeros((nl, dim))
            d = np.asarray(_val(L, key), float).reshape(-1, dim)
            ref, mp = _val(L, "ReferenceInformationType"), _val(L, "MappingInformationType")
            if ref == b"IndexToDirect" and _kid(L, idx) is not None:
                d = d[np.asarray(_val(L, idx)).astype(np.int64)]
            if mp in (b"ByVertice", b"ByVertex"):
                d = d[vi]
            return d
        uv = layer("LayerElementUV", "UV", "UVIndex", 2)
        nor = layer("LayerElementNormal", "Normals", "NormalsIndex", 3)
        ml = _kid(g, "LayerElementMaterial")
        mi = np.asarray(_val(ml, "Materials")).astype(np.int64) if ml else np.zeros(len(start), np.int64)
        if len(mi) == 1 and len(start) > 1:
            mi = np.repeat(mi, len(start))
        out.append({"name": m[1][1].split(b"\x00")[0].decode("utf-8"), "verts": len(co), "mats": m_of.get(mid, ["-"]), "mi": mi,
                    "start": start, "stop": stop, "loop": np.concatenate([co[vi], uv, nor], 1)})
    return out


# ---------------------------------------------------------------- face content
_K = np.array([0x9E3779B97F4A7C15, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9, 0x27D4EB2F165667C5, 0x85EBCA77C2B2AE63, 0xFF51AFD7ED558CCD,
               0xC4CEB9FE1A85EC53, 0x2545F4914F6CDD1D], dtype=np.uint64)


def face_keys(m, normals=True):
    """One 64-bit content key per face: material + the corner cycle from its smallest corner key on."""
    tol = np.array([POS_TOL] * 3 + [UV_TOL] * 2 + [NOR_TOL] * 3)
    q = np.round(m["loop"] / tol).astype(np.int64)
    if not normals:
        q[:, 5:] = 0
    with np.errstate(over="ignore"):
        h = np.zeros(len(q), np.uint64)
        for k in range(8):
            h = (h ^ (q[:, k].astype(np.uint64) * _K[k])) * _K[(k + 3) % 8]
            h ^= h >> np.uint64(29)
        keys = np.zeros(len(m["start"]), np.uint64)
        n = m["stop"] - m["start"]
        for s in np.unique(n):
            f = np.nonzero(n == s)[0]
            c = h[m["start"][f][:, None] + np.arange(s)]
            k0 = c.argmin(1)
            c = np.take_along_axis(c, (k0[:, None] + np.arange(s)) % s, 1)
            a = np.full(len(f), np.uint64(s), np.uint64)
            for j in range(s):
                a = (a ^ c[:, j]) * _K[j % 8]
                a ^= a >> np.uint64(31)
            keys[f] = a
        names = np.array([zlib.crc32(x.encode()) for x in m["mats"]], np.uint64)
        keys ^= names[np.minimum(m["mi"], len(names) - 1)] * _K[1]
    return keys


def tri_n(m):
    return int((m["stop"] - m["start"] - 2).sum())


def load(path):
    """{base name: {"parts": [names], "keys", "tris", "verts", "cen" (n, 3), "mat"}} with the cell parts of a split mesh joined."""
    out = {}
    for m in meshes(path):
        base = CELL_RE.sub("", m["name"])
        e = out.setdefault(base, {"parts": [], "keys": [], "tris": 0, "verts": 0, "cen": [], "mat": []})
        e["parts"].append(m["name"])
        e["keys"].append(face_keys(m))
        e["tris"] += tri_n(m); e["verts"] += m["verts"]
        n = (m["stop"] - m["start"])[:, None]
        e["cen"].append(np.add.reduceat(m["loop"][:, :3], m["start"], axis=0) / n if len(m["start"]) else np.zeros((0, 3)))
        e["mat"] += [m["mats"][min(k, len(m["mats"]) - 1)] for k in m["mi"]]
    for e in out.values():
        e["keys"] = np.concatenate(e["keys"]); e["cen"] = np.concatenate(e["cen"])
    return out


def only_in(a, b):
    """Indices of a's faces that b does not hold (as multisets)."""
    ka, ia = np.sort(a["keys"]), np.argsort(a["keys"], kind="stable")
    ub, cb = np.unique(b["keys"], return_counts=True)
    ua, first, ca = np.unique(ka, return_index=True, return_counts=True)
    pos = np.searchsorted(ub, ua)
    have = np.zeros(len(ua), int)
    ok = pos < len(ub)
    ok[ok] = ub[pos[ok]] == ua[ok]
    have[ok] = cb[pos[ok]]
    out = []
    for f, c, h in zip(first, ca, have):
        if c > h:
            out += list(ia[f + h:f + c])
    return np.array(out, int)


def describe(e, ix):
    c = e["cen"][ix]
    n = {}
    for i in ix:
        n[e["mat"][i]] = n.get(e["mat"][i], 0) + 1
    return "%d faces  x %.1f..%.1f  y %.1f..%.1f  z %.2f..%.2f  %s" % (len(ix), c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max(), c[:, 2].min(),
                                                                     c[:, 2].max(), dict(sorted(n.items())))


def compare(old, new, verbose=False):
    """(state, lines) for two files: same | split | changed."""
    A, B = load(old), load(new)
    state, lines = "same", []
    for k in sorted(set(A) | set(B)):
        if k not in A or k not in B:
            state = "changed"
            e = A.get(k) or B.get(k)
            lines.append("  %s mesh %s (%d tris)" % ("GONE" if k in A else "NEW ", k, e["tris"]))
            continue
        a, b = A[k], B[k]
        gone, new_ = only_in(a, b), only_in(b, a)
        if len(gone) or len(new_):
            state = "changed"
            lines.append("  %s: %d -> %d tris, %d parts" % (k, a["tris"], b["tris"], len(b["parts"])))
            if len(gone):
                lines.append("      gone  " + describe(a, gone))
            if len(new_):
                lines.append("      added " + describe(b, new_))
            if verbose:
                for i in new_[:40]:
                    lines.append("        + %s at (%.2f, %.2f, %.2f)" % (b["mat"][i], *b["cen"][i]))
        elif len(a["parts"]) != len(b["parts"]):
            if state == "same":
                state = "split"
            lines.append("  %s: %d tris, all faces the same, %d -> %d parts" % (k, b["tris"], len(a["parts"]), len(b["parts"])))
    return state, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old"); ap.add_argument("new")
    ap.add_argument("--glob", default="*.fbx")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--only-changed", action="store_true")
    ap.add_argument("--list-same", action="store_true", help="print only the names of files whose content did not change (for git checkout)")
    a = ap.parse_args()
    fo = {f for f in os.listdir(a.old) if fnmatch.fnmatch(f, a.glob) and f.endswith(".fbx")}
    fn = {f for f in os.listdir(a.new) if fnmatch.fnmatch(f, a.glob) and f.endswith(".fbx")}
    count = {}
    for f in sorted(fo | fn):
        if f not in fo or f not in fn:
            st, lines = ("gone" if f in fo else "new"), []
        else:
            st, lines = compare(os.path.join(a.old, f), os.path.join(a.new, f), a.verbose)
        count[st] = count.get(st, 0) + 1
        if a.list_same:
            if st == "same":
                print(f)
            continue
        if st != "same" or not a.only_changed:
            print("%-8s %s" % (st, f))
        for ln in lines:
            print(ln)
    if not a.list_same:
        print("fbx_diff:", ", ".join("%s %d" % (k, count[k]) for k in sorted(count)))
    return 0 if not set(count) - {"same", "split"} else 1


if __name__ == "__main__":
    sys.exit(main())
