"""bench_gl.py - the renderer behind bench.py (asset quality update, plants): FBX, materials, textures, light and drawing. No bpy, no GPU, no Unity.

Frame: Unity's world, metres: x east, y up, z north (a Blender point (x, y, z) is (x, z, y) here). Angles are compass bearings in degrees. Colours are the gamma
values the game's shaders see (Gamma project); only light-probe coefficients are linear, as in Unity.
FBX files are read straight (binary FBX 7.4, the only kind wlib.export_fbx writes), so vertex colours and normals are the numbers Unity reads. Everything slow
is cached in CACHE by the hash of its source: meshes, mip levels, skies, probes. The cache may be deleted at any time.
"""
import hashlib
import io
import json
import math
import os
import struct
import subprocess
import sys
import zlib

os.environ.setdefault("LP_NUM_THREADS", "2")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CACHE = os.environ.get("BENCH_CACHE", "/home/user/pw/work/bench/cache")
KIT_DIR = "Assets/Iwatsuki/Art/Kit"
WORLD_DIR = "Assets/Iwatsuki/Art/World"
MAT_DIR = "Tools/world/materials"
SKY = {"day": ("iw_day_sky", 0.8), "evening": ("iw_dusk_sky", 0.65), "night": ("iw_night_sky", 0.55)}      # IwWorldConfig Sky*Exposure
VERSION = "3"                                       # of the cached files

sys.path.insert(0, os.path.join(REPO, "Tools"))
sys.path.insert(0, HERE)
import bench_earth  # noqa: E402


# ---------------------------------------------------------------- files, also of another commit

class Source:
    """Files of the working tree (ref None) or of a commit (`origin/main`), with Git LFS files resolved from the local store."""

    def __init__(self, ref=None):
        self.ref = ref
        self.commit = None if ref is None else self._git("rev-parse", ref).decode().strip()
        self._list, self._mem, self._cat = {}, {}, None

    @staticmethod
    def _git(*a, data=None):
        return subprocess.run(["git", "-C", REPO, *a], input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout

    def _blob(self, rel):
        if rel not in self._mem:
            if self._cat is None:                            # one process for all files
                self._cat = subprocess.Popen(["git", "-C", REPO, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            self._cat.stdin.write(("%s:%s\n" % (self.commit, rel)).encode())
            self._cat.stdin.flush()
            head = self._cat.stdout.readline().split()
            self._mem[rel] = self._cat.stdout.read(int(head[-1]) + 1)[:-1] if len(head) == 3 and head[1] in (b"blob", b"tree") else None
        return self._mem[rel]

    def exists(self, rel):
        return os.path.exists(os.path.join(REPO, rel)) if self.ref is None else self._blob(rel) is not None

    def path(self, rel):
        """A real file with these bytes."""
        if self.ref is None:
            return os.path.join(REPO, rel)
        b = self._blob(rel)
        if b is None:
            raise FileNotFoundError("%s:%s" % (self.ref, rel))
        if b.startswith(b"version https://git-lfs"):
            oid = b.split(b"sha256:")[1][:64].decode()
            p = os.path.join(REPO, ".git", "lfs", "objects", oid[:2], oid[2:4], oid)
            if os.path.exists(p):
                return p
            b = self._git("lfs", "smudge", data=b)
        p = os.path.join(CACHE, "ref", hashlib.sha256(b).hexdigest()[:24] + os.path.splitext(rel)[1])
        if not os.path.exists(p):
            write_atomic(p, b)
        return p

    def read(self, rel):
        with open(self.path(rel), "rb") as f:
            return f.read()

    def listdir(self, rel):
        if self.ref is None:
            p = os.path.join(REPO, rel)
            return sorted(os.listdir(p)) if os.path.isdir(p) else []
        if rel not in self._list:
            try:
                self._list[rel] = sorted(self._git("ls-tree", "--name-only", "%s:%s" % (self.commit, rel)).decode().split("\n"))
            except subprocess.CalledProcessError:
                self._list[rel] = []
        return [n for n in self._list[rel] if n]


def write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


_hashes = {}


def file_hash(path):
    st = os.stat(path)
    key = (path, st.st_mtime_ns, st.st_size)
    if key not in _hashes:
        with open(path, "rb") as f:
            _hashes[key] = hashlib.sha256(f.read()).hexdigest()[:24]
    return _hashes[key]


def cached(kind, key, make):
    """dict of arrays from CACHE/<kind>/<key>.npz, made by make() the first time."""
    p = os.path.join(CACHE, kind, "%s_v%s.npz" % (key, VERSION))
    if os.path.exists(p):
        with np.load(p, allow_pickle=False) as z:
            return {k: z[k] for k in z.files}
    d = make()
    b = io.BytesIO()
    np.savez(b, **d)
    write_atomic(p, b.getvalue())
    return d


# ---------------------------------------------------------------- FBX

def _fbx_tree(b):
    if not b.startswith(b"Kaydara FBX Binary"):
        raise ValueError("not a binary FBX")
    big = struct.unpack_from("<I", b, 23)[0] >= 7500
    size = {"Y": ("<h", 2), "C": ("<?", 1), "I": ("<i", 4), "F": ("<f", 4), "D": ("<d", 8), "L": ("<q", 8)}
    arr = {"f": "<f4", "d": "<f8", "i": "<i4", "l": "<i8", "b": "<u1", "c": "<u1"}

    def node(o):
        if big:
            end, n, _, nl = *struct.unpack_from("<QQQ", b, o), b[o + 24]
            o += 25
        else:
            end, n, _, nl = *struct.unpack_from("<III", b, o), b[o + 12]
            o += 13
        if end == 0:
            return None, o
        name = b[o:o + nl].decode("ascii")
        o += nl
        props = []
        for _ in range(n):
            t = chr(b[o])
            o += 1
            if t in size:
                f, k = size[t]
                props.append(struct.unpack_from(f, b, o)[0])
                o += k
            elif t in "SR":
                k = struct.unpack_from("<I", b, o)[0]
                props.append(b[o + 4:o + 4 + k])
                o += 4 + k
            else:
                cnt, enc, ln = struct.unpack_from("<III", b, o)
                raw = b[o + 12:o + 12 + ln]
                props.append(np.frombuffer(zlib.decompress(raw) if enc else raw, arr[t], cnt))
                o += 12 + ln
        kids = []
        while o < end:
            k, o2 = node(o)
            if k is None:
                break
            kids.append(k)
            o = k[3]
        return (name, props, kids, end), end
    out, o = [], 27
    while o < len(b) - 160:
        k, o = node(o)
        if k is None:
            break
        out.append(k)
    return out


def _kid(n, name):
    return next((k for k in n[2] if k[0] == name), None)


def _triangulate(co, start, total):
    """Corner numbers (n, 3) of the triangles and the face of each: fans for quads, ears for larger faces (walls with corners pushed in)."""
    tris, face = [], []
    ids = np.arange(len(total))
    for n in (3, 4):
        f = ids[total == n]
        s = start[f]
        for a, c in ((1, 2), (2, 3))[:n - 2]:
            tris.append(np.stack([s, s + a, s + c], 1))
            face.append(f)
    for f in ids[total > 4]:
        s, n = int(start[f]), int(total[f])
        p = co[s:s + n].astype(np.float64)
        q = np.roll(p, -1, 0)
        nor = np.cross(p, q).sum(0)
        ax = int(np.argmax(np.abs(nor)))
        u, v = [(1, 2), (2, 0), (0, 1)][ax]
        sg = 1.0 if nor[ax] > 0 else -1.0
        x, y = (p[:, u] * sg).tolist(), p[:, v].tolist()

        def area(a, c, d):
            return (x[c] - x[a]) * (y[d] - y[a]) - (x[d] - x[a]) * (y[c] - y[a])
        left, t = list(range(n)), []
        while len(left) > 3:
            for i in range(len(left)):
                a, c, d = left[i - 1], left[i], left[(i + 1) % len(left)]
                if area(a, c, d) > 1e-12 and not any(area(a, c, k) >= 0 and area(c, d, k) >= 0 and area(d, a, k) >= 0 for k in left if k not in (a, c, d)):
                    break
            else:
                i = min(range(len(left)), key=lambda j: abs(area(left[j - 1], left[j], left[(j + 1) % len(left)])))
                a, c, d = left[i - 1], left[i], left[(i + 1) % len(left)]
            t.append((a, c, d))
            del left[i]
        t.append(tuple(left))
        tris.append(np.array(t) + s)
        face.append(np.full(len(t), f))
    if not tris:
        return np.zeros((0, 3), np.int64), np.zeros(0, np.int64)
    return np.concatenate(tris), np.concatenate(face)


def _euler(rx, ry, rz):
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


VDTYPE = np.dtype([("pos", "<f4", 3), ("nor", "<f2", 4), ("uv", "<f4", 2), ("col", "u1", 4)])


def _read_fbx(path):
    """{"names": objects, "mats": material names, "v": vertices, "i": triangle corners, "parts": rows (object, material, first index, count)}"""
    with open(path, "rb") as f:
        tree = _fbx_tree(f.read())
    obj = next(n for n in tree if n[0] == "Objects")
    con = next(n for n in tree if n[0] == "Connections")
    geo = {n[1][0]: n for n in obj[2] if n[0] == "Geometry"}
    mod = {n[1][0]: n for n in obj[2] if n[0] == "Model"}
    mat = {n[1][0]: n[1][1].split(b"\0")[0].decode("utf-8") for n in obj[2] if n[0] == "Material"}
    links = [(c[1][1], c[1][2]) for c in con[2] if c[0] == "C" and c[1][0] == b"OO"]
    up = {a: b for a, b in links if a in mod and b in mod}
    of_geo = {a: b for a, b in links if a in geo and b in mod}
    slots = {}
    for a, b in links:
        if a in mat and b in mod:
            slots.setdefault(b, []).append(mat[a])

    def local(m):
        p = {k[1][0]: k[1][4:] for k in (_kid(m, "Properties70") or (0, 0, [], 0))[2]}
        t, r, s = (np.array(p.get(k, d), float) for k, d in ((b"Lcl Translation", (0, 0, 0)), (b"Lcl Rotation", (0, 0, 0)), (b"Lcl Scaling", (1, 1, 1))))
        M = np.eye(4)
        M[:3, :3] = _euler(*r) * s
        M[:3, 3] = t
        return M
    # file axes (x, y up, z to the viewer) -> here: Blender (x, y, z) was written as (x, z, -y), and is (x, z, y) here
    unit = next((p[1][4] for g in tree if g[0] == "GlobalSettings" for p in _kid(g, "Properties70")[2] if p[1][0] == b"UnitScaleFactor"), 100.0) / 100.0
    fix = np.diag([unit, unit, -unit, 1.0])
    names, mats, vs, idx, parts, nv, ni = [], [], [], [], [], 0, 0
    for gid, g in geo.items():
        m = of_geo.get(gid)
        if m is None or _kid(g, "PolygonVertexIndex") is None:
            continue
        M, k = local(mod[m]), m
        while k in up:
            k = up[k]
            M = local(mod[k]) @ M
        M = fix @ M
        co = _kid(g, "Vertices")[1][0].reshape(-1, 3)
        pvi = _kid(g, "PolygonVertexIndex")[1][0]
        if len(pvi) == 0:
            continue
        ends = np.nonzero(pvi < 0)[0]
        start = np.concatenate([[0], ends[:-1] + 1])
        total = ends - start + 1
        vi = np.where(pvi < 0, ~pvi, pvi)
        cpos = (co @ M[:3, :3].T + M[:3, 3])[vi]
        nc = len(vi)
        face_of = np.repeat(np.arange(len(total)), total)

        def layer(name, data, index, dim, default):
            n = _kid(g, name)
            if n is None or _kid(n, data) is None:
                return np.tile(np.array(default, float), (nc, 1))
            a = _kid(n, data)[1][0].reshape(-1, dim)
            ix = _kid(n, index)
            if ix is not None and _kid(n, "ReferenceInformationType")[1][0] == b"IndexToDirect":
                a = a[ix[1][0]]
            how = _kid(n, "MappingInformationType")[1][0]
            return a if how == b"ByPolygonVertex" else a[vi] if how.startswith(b"ByVert") else a[face_of]
        nor = layer("LayerElementNormal", "Normals", "NormalsIndex", 3, (0, 1, 0)) @ np.linalg.inv(M[:3, :3])
        nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)
        uv = layer("LayerElementUV", "UV", "UVIndex", 2, (0, 0))
        col = layer("LayerElementColor", "Colors", "ColorIndex", 4, (1, 1, 1, 1))
        lm = _kid(g, "LayerElementMaterial")
        mi = np.zeros(len(total), int)
        if lm is not None:
            a = _kid(lm, "Materials")[1][0]
            mi = np.full(len(total), a[0]) if _kid(lm, "MappingInformationType")[1][0] == b"AllSame" else a
        v = np.zeros(nc, VDTYPE)
        v["pos"], v["uv"] = cpos, uv
        v["nor"][:, :3] = nor
        v["col"] = np.clip(np.round(col * 255), 0, 255)
        tri, tf = _triangulate(cpos, start, total)
        if np.linalg.det(M[:3, :3]) > 0:            # the file is right-handed, this frame is left-handed: M mirrors, which leaves the winding as seen; a mirrored object turns it
            tri = tri[:, ::-1]
        uq, inv = np.unique(v.view(np.dtype((np.void, VDTYPE.itemsize))), return_inverse=True)
        v = uq.view(VDTYPE)
        tri = inv.reshape(-1)[tri]
        sl = slots.get(m) or [""]
        order = np.argsort(mi[tf], kind="stable")
        tri, tm = tri[order], mi[tf][order]
        names.append(mod[m][1][1].split(b"\0")[0].decode("utf-8"))
        for k in np.unique(tm):
            mn = clean_name(sl[min(int(k), len(sl) - 1)])
            if mn not in mats:
                mats.append(mn)
            w = np.nonzero(tm == k)[0]
            parts.append((len(names) - 1, mats.index(mn), ni + int(w[0]) * 3, len(w) * 3))
        vs.append(v)
        idx.append((tri + nv).astype(np.uint32).ravel())
        nv += len(v)
        ni += tri.size
    v = np.concatenate(vs) if vs else np.zeros(0, VDTYPE)
    return {"names": np.array(names), "mats": np.array(mats), "v": np.frombuffer(v.tobytes(), np.uint8), "i": np.concatenate(idx) if idx else np.zeros(0, np.uint32),
            "parts": np.array(parts, np.int64).reshape(-1, 4)}


def clean_name(n):
    base, dot, tail = n.rpartition(".")
    return base if dot and tail.isdigit() else n


class Mesh:
    """One LOD (or one whole chunk): vertices, triangles, and per material a range of them."""

    def __init__(self, name, v, i, parts):
        self.name, self.v, self.i, self.parts = name, v, i, parts           # parts: [(material, first, count)]
        p = v["pos"][i] if len(i) else np.zeros((1, 3), np.float32)
        self.lo, self.hi = p.min(0), p.max(0)
        self.vao = None

    @property
    def tris(self):
        return len(self.i) // 3


def load_fbx(source, rel):
    """[Mesh] of a file, one per object, in the order of the file."""
    path = source.path(rel)
    d = cached("fbx", file_hash(path), lambda: _read_fbx(path))
    v = np.frombuffer(d["v"].tobytes(), VDTYPE)
    out = []
    for k, name in enumerate(d["names"]):
        rows = [r for r in d["parts"] if r[0] == k]
        if not rows:
            continue
        lo, hi = min(r[2] for r in rows), max(r[2] + r[3] for r in rows)
        i = d["i"][lo:hi]
        a, b = int(i.min()), int(i.max()) + 1
        out.append(Mesh(str(name), v[a:b], i - a, [(str(d["mats"][r[1]]), int(r[2] - lo), int(r[3])) for r in rows]))
    return out


def load_piece(source, piece):
    """[LOD0, LOD1, ...] of a kit piece, each one Mesh (the parts of a level joined)."""
    levels = {}
    for m in load_fbx(source, "%s/%s.fbx" % (KIT_DIR, piece)):
        k = m.name.rpartition("_LOD")
        levels.setdefault(int(k[2]) if k[1] and k[2].isdigit() else 0, []).append(m)
    return [join(piece, levels[k]) for k in sorted(levels)]


def join(name, meshes):
    if len(meshes) == 1:
        return meshes[0]
    v, i, parts, nv, ni = [], [], [], 0, 0
    for m in meshes:
        v.append(m.v)
        i.append(m.i + nv)
        parts += [(a, b + ni, c) for a, b, c in m.parts]
        nv += len(m.v)
        ni += len(m.i)
    return Mesh(name, np.concatenate(v), np.concatenate(i), parts)


# ---------------------------------------------------------------- materials (IwMaterialBuilder.LoadRegistry + IwMaterialLooks)

def load_registry(source):
    files = [f for f in source.listdir(MAT_DIR) if f.endswith(".json") and not f.endswith("_ids.json")]
    looks = [f for f in source.listdir(MAT_DIR + "/looks") if f.endswith(".json")]
    rules = [r for f in looks for r in json.loads(source.read(MAT_DIR + "/looks/" + f)).get("rules", [])]
    reg = {}
    for f in files:
        for k, v in json.loads(source.read(MAT_DIR + "/" + f)).items():
            if k.startswith("IW_") and isinstance(v, dict) and k not in reg:
                reg[k] = v
    for name, e in reg.items():
        for r in rules:
            if any(name.startswith(m[:-1]) if m.endswith("*") else name == m for m in r["match"]):
                e = dict(e)
                for k, v in r["set"].items():
                    e[k] = {**(e.get("props") or {}), **v} if k == "props" else v
        reg[name] = e
    return reg


SMALL = {}                                              # folder -> largest side, IwImportRules.SmallTextures


def _small_textures(source):
    if source.ref not in SMALL:
        import re
        s = source.read("Assets/Iwatsuki/Editor/IwImportRules.cs").decode("utf-8", "replace")
        s = s[s.index("SmallTextures ="):s.index("static bool Ours")]
        SMALL[source.ref] = {n: int(k) for k, names in re.findall(r"\{\s*(\d+),\s*new\[\]\s*\{(.*?)\}\s*\}", s, re.S) for n in re.findall(r'"(\w+)"', names)}
    return SMALL[source.ref]


def import_settings(source, rel, w, h):
    """(largest side, mips keep their coverage) as Unity imports the picture: the .meta file, else the rules for a new file. The sets of this update (Plant_*) come in at
    full size up to 4096 and keep the coverage of their colour picture."""
    folder = os.path.basename(os.path.dirname(rel))
    if folder.startswith("Plant_"):
        return 4096, rel.endswith("_Color.png")
    size, keep = 2048 if max(w, h) >= 2048 else 1024, False
    if source.exists(rel + ".meta"):
        for line in source.read(rel + ".meta").decode("utf-8", "replace").split("\n"):
            if line.startswith("  maxTextureSize:"):
                size = int(line.split(":")[1])
            elif line.strip().startswith("mipMapsPreserveCoverage:"):
                keep = line.strip().endswith("1")
    return _small_textures(source).get(folder, size), keep


def mip_chain(img, keep, ref=0.5):
    """uint8 levels of a uint8 (h, w, 4) picture: box filter in the picture's own (gamma) values, alpha scaled so that the share above `ref` stays (Unity mipMapsPreserveCoverage)."""
    out, a = [img], img.astype(np.float32)
    want = float((a[..., 3] > ref * 255).mean()) if keep else 0
    while max(a.shape[:2]) > 1:
        h, w = a.shape[:2]
        if h > 1:
            a = (a[0:h // 2 * 2:2] + a[1:h // 2 * 2:2]) * 0.5
        if w > 1:
            a = (a[:, 0:w // 2 * 2:2] + a[:, 1:w // 2 * 2:2]) * 0.5
        b = a
        if keep and 0 < want < 1 and a.shape[0] * a.shape[1] >= 16:
            t = float(np.quantile(a[..., 3], 1 - want))
            b = a.copy()
            b[..., 3] = np.clip(a[..., 3] * (ref * 255 / max(t, 1.0)), 0, 255)
        out.append((b + 0.5).astype(np.uint8))
    return out


def load_texture(source, rel):
    """(levels, w, h): mip levels, first row = bottom row (v = 0)."""
    path = source.path(rel)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(path) as im:
        w, h = im.size
    size, keep = import_settings(source, rel, w, h)

    def make():
        with Image.open(path) as im:
            im = im.convert("RGBA")
            k = max(w, h) / size
            if k > 1:                       # Unity makes a too large picture smaller first
                ch = [Image.merge("RGB", im.split()[:3]).resize((round(w / k), round(h / k)), Image.BOX), im.split()[3].resize((round(w / k), round(h / k)), Image.BOX)]
                im = Image.merge("RGBA", (*ch[0].split(), ch[1]))
            a = np.asarray(im)[::-1]
        lv = mip_chain(a, keep)
        return {"data": np.concatenate([x.ravel() for x in lv]), "shapes": np.array([x.shape[:2] for x in lv])}
    d = cached("tex", "%s_%d_%d" % (file_hash(path), size, keep), make)
    out, o = [], 0
    for hh, ww in d["shapes"]:
        out.append(d["data"][o:o + hh * ww * 4].reshape(hh, ww, 4))
        o += hh * ww * 4
    return out


# ---------------------------------------------------------------- light

def read_exr(path):
    """float32 (h, w, 3) of the skies (half, ZIP, B G R): what make_skies.write_exr writes."""
    with open(path, "rb") as f:
        b = f.read()
    o, w, h = 8, 0, 0
    while b[o]:
        e = b.index(0, o)
        n = b[o:e]
        o = b.index(0, e + 1) + 1
        s = struct.unpack_from("<i", b, o)[0]
        if n == b"dataWindow":
            x0, y0, x1, y1 = struct.unpack_from("<4i", b, o + 4)
            w, h = x1 - x0 + 1, y1 - y0 + 1
        o += 4 + s
    o += 1
    out = np.zeros((h, w, 3), np.float32)
    for off in struct.unpack_from("<%dQ" % ((h + 15) // 16), b, o):
        y, n = struct.unpack_from("<ii", b, off)
        rows = min(16, h - y)
        raw = b[off + 8:off + 8 + n]
        want = rows * w * 6
        if n < want:
            r = np.frombuffer(zlib.decompress(raw), np.uint8).astype(np.int64)
            r = ((np.cumsum(r - 128) + 128) & 255).astype(np.uint8)
            z = np.empty(want, np.uint8)
            z[0::2], z[1::2] = r[:(want + 1) // 2], r[(want + 1) // 2:]
            raw = z.tobytes()
        a = np.frombuffer(raw, "<f2").reshape(rows, 3, w)
        out[y:y + rows] = a[:, ::-1].transpose(0, 2, 1)
    return out


def to_gamma(x):
    return np.maximum(1.055 * np.maximum(x, 0) ** 0.416666667 - 0.055, 0)


def load_sky(time):
    """(h, w, 3) float16, first row = straight down, north in the middle: what the camera sees before the look."""
    name, exposure = SKY[time]
    p = os.path.join(REPO, "Assets/Iwatsuki/Art/Skies", name + ".exr")

    def make():
        a = to_gamma(read_exr(p))
        a = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, 3).mean((1, 3))
        return {"sky": a[::-1].astype(np.float16)}
    return cached("sky", file_hash(p), make)["sky"], exposure


def sh_eval(sh, n, bands=3):
    """Linear light (3) that a probe (3, 9) gives a surface with normal n: UnityCG ShadeSH9 before the gamma step."""
    x, y, z = n
    b = np.array([1.0, y, z, x, x * y, y * z, 3 * z * z - 1, z * x, x * x - y * y])
    if bands < 3:
        b[4:] = 0
        b[6] = -1                               # unity_SHA*.w = sh[0] - sh[6]
    return sh @ b


def sh_turn(sh, degrees):
    """The light turned about the vertical axis: what came from bearing b comes from b + degrees."""
    a = math.radians(degrees)
    rng = np.random.default_rng(1)
    d = rng.normal(size=(40, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    B = np.array([sh_eval(np.eye(9), v) for v in d])
    # value at direction d of the turned light = value of the old light at d turned back
    back = np.stack([d[:, 0] * math.cos(a) - d[:, 2] * math.sin(a), d[:, 1], d[:, 0] * math.sin(a) + d[:, 2] * math.cos(a)], 1)
    V = np.array([sh_eval(np.eye(9), v) for v in back])
    T = np.linalg.lstsq(B, V, rcond=None)[0]
    return sh @ T.T


class Probes:
    """The light probes of a baked town scene (Assets/Iwatsuki/Scenes/Iwatsuki_<Time>/LightingData.asset): the light the game itself gives a plant at a place."""

    def __init__(self, time):
        p = os.path.join(REPO, "Assets/Iwatsuki/Scenes/Iwatsuki_%s/LightingData.asset" % time.capitalize())
        d = cached("probes", file_hash(p), lambda: self._read(p))
        self.pos, self.sh = d["pos"], d["sh"]
        self._mesh = None

    @staticmethod
    def _read(p):
        """Unity's asset is a dump of arrays; the two we want are the only ones of their shape: n points inside the town, then n sets of 27 numbers."""
        with open(p, "rb") as f:
            b = f.read()
        i4 = np.frombuffer(b[:len(b) // 4 * 4], "<i4")
        f4 = i4.view("<f4")
        pos = None
        for k in np.nonzero((i4 > 1000) & (i4 < 40000))[0]:
            n = int(i4[k])
            if pos is None:
                q = f4[k + 1:k + 1 + 3 * n]
                if len(q) == 3 * n and np.isfinite(q).all() and np.abs(q).max() < 2000 and np.abs(q.reshape(-1, 3)[:, 1]).max() < 100 and q.reshape(-1, 3)[:, 0].std() > 20:
                    pos = q.reshape(-1, 3).copy()
            elif n == len(pos):
                s = f4[k + 1:k + 1 + 27 * n]
                if len(s) == 27 * n and np.isfinite(s).all() and 1e-4 < s.std() < 100:
                    return {"pos": pos, "sh": s.reshape(-1, 3, 9).copy()}
        raise ValueError("no light probes in " + p)

    def at(self, points):
        """(n, 3, 9): interpolated in the tetrahedra between the probes, as the engine does; outside of them the nearest one."""
        from scipy.spatial import Delaunay, cKDTree
        if self._mesh is None:
            rng = np.random.default_rng(3)
            self._mesh = Delaunay(self.pos + rng.normal(size=self.pos.shape) * 1e-4), cKDTree(self.pos)
        q = np.atleast_2d(np.asarray(points, float))
        dl, near = self._mesh
        s = dl.find_simplex(q)
        out = self.sh[near.query(q)[1]].astype(float)
        ok = np.nonzero(s >= 0)[0]
        if len(ok):
            T = dl.transform[s[ok]]
            b = np.einsum("nij,nj->ni", T[:, :3], q[ok] - T[:, 3])
            w = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
            out[ok] = np.einsum("nk,nkab->nab", w, self.sh[dl.simplices[s[ok]]])
        return out


# ---------------------------------------------------------------- shaders

COMMON = """
#define sat(x) clamp(x, 0.0, 1.0)
vec3 toGamma(vec3 c) { c = max(c, vec3(0.0)); return max(1.055 * pow(c, vec3(0.416666667)) - 0.055, vec3(0.0)); }    // UnityCG LinearToGammaSpace
"""

VERT = """#version 430
""" + COMMON + """
in vec3 aPos; in vec3 aNor; in vec2 aUv; in vec4 aCol;
in vec4 iPlace; in vec2 iTurn;                      // x, y, z, scale; cos and sin of the turn
uniform mat4 uClip; uniform vec3 uEye; uniform vec2 uTiling;
uniform vec4 uWind, uPush; uniform float uSway, uFlutter, uGive, uVariation; uniform int uOld, uShadowPass; uniform vec3 uSunDir; uniform float uNormalBias;
uniform vec4 uSHB[4];                               // unity_SHBr, g, b, unity_SHC
out vec3 vPos; out vec3 vNor; out vec2 vUv; out vec4 vLeaf; out vec3 vRest; out vec4 vCol;

// ---- IwFoliage.shader IwWindOffset / IwPushOffset, the third version
vec3 windOffset(vec3 wp, float weight, float phase, float flutterFade, out float f)
{
    float t = uWind.w; vec2 dir = uWind.xy;
    float along = dot(wp.xz, dir), across = dot(wp.xz, vec2(-dir.y, dir.x));
    float g = sin(along * 0.25 - t * 1.05 + sin(across * 0.13) * 1.7) * 0.5 + 0.5;
    float gust = g * g * 0.95 + 0.05;
    float ph = dot(wp.xz, vec2(0.21, 0.17)) + phase * 6.283;
    float sway = sin(t * 2.1 + ph) * 0.65 + sin(t * 1.27 + ph * 1.9 + 1.3) * 0.35;
    float side = sin(t * 1.7 + ph * 1.3 + 2.1);
    vec3 o = vec3(dir.x, 0, dir.y) * ((sway * 0.8 + 0.7) * gust) + vec3(-dir.y, 0, dir.x) * (side * 0.3 * gust);
    o *= uSway;
    o.y -= dot(o.xz, o.xz) * 2.0;
    float leaf = fract(phase * 15.94), slot = t * 0.23 + leaf * 13.0 - along * 0.06, id = floor(slot), q = slot - id;
    float on = step(fract(sin(id * 12.99 + leaf * 78.2) * 43758.5), 0.10 + 0.65 * gust);
    f = sin(t * (19.0 + 16.0 * leaf)) * on * q * 32.6 * exp2(-17.3 * q) * flutterFade;
    o += vec3(f * 0.6, f, -f * 0.5) * (uFlutter * 1.6);
    return o * (uWind.z * weight);
}
vec3 pushOffset(vec3 wp, float weight)
{
    vec2 d = wp.xz - uPush.xz;
    float r = max(length(d), 0.02), h = wp.y - uPush.y;
    float k = sat(1 - r / 0.75); k *= k * (3 - 2 * k);
    k *= uPush.w * weight * sat(1.6 - h) * step(-0.4, h);
    return vec3(d.x / r, -0.55, d.y / r) * (k * uGive);
}
// ---- the version on main before this update
vec3 windOffsetOld(vec3 wp, float weight, float flutterFade)
{
    float t = uWind.w, ph = dot(wp.xz, vec2(0.21, 0.17));
    float sway = sin(t * 2.1 + ph) * 0.65 + sin(t * 1.27 + ph * 1.9 + 1.3) * 0.35;
    vec3 o = vec3(uWind.x, 0, uWind.y) * (sway + 0.45) * uSway;
    float f = sin(t * 8.6 + dot(wp, vec3(3.1, 2.3, 2.7)));
    o += vec3(f * 0.6, f, -f * 0.5) * (uFlutter * flutterFade);
    return o * (uWind.z * weight);
}

vec3 turn(vec3 p) { return vec3(p.x * iTurn.x - p.z * iTurn.y, p.y, p.x * iTurn.y + p.z * iTurn.x); }

void main()
{
    vec3 wp = turn(aPos) * iPlace.w + iPlace.xyz;
    vNor = turn(aNor);
    float weight = 1.0 - aCol.g, fade = uShadowPass == 1 ? 0.0 : sat(1.2 - distance(wp, uEye) * 0.05);
    float n = sin(wp.x * 0.23 + sin(wp.z * 0.11) * 2.0) + sin(wp.z * 0.29 + sin(wp.x * 0.13) * 2.0);
    float twitch = 0.0;
    vec3 move = uOld == 1 ? windOffsetOld(wp, weight, fade) : windOffset(wp, weight, aCol.a, fade, twitch) + pushOffset(wp, weight);
    if (uOld == 0) vNor = normalize(vNor + vec3(twitch, 0.0, -twitch) * (0.35 * uWind.z * weight));
    if (uOld == 0) n += (fract(aCol.a * 7.31 + 0.31) - 0.5) * 1.2 * step(aCol.a, 0.998);
    vec3 tint = 1.0 + uVariation * vec3(0.11, 0.05, -0.10) * n;
    tint *= mix(vec3(1.22, 1.02, 0.55), vec3(1.0), aCol.b);
    vLeaf = vec4(tint, aCol.r);
    vCol = aCol;
    vPos = wp + move;
    vUv = aUv * uTiling;
    vec4 b = vNor.xyzz * vNor.yzzx;                  // SHEvalLinearL2 per vertex, linear
    vRest = vec3(dot(uSHB[0], b), dot(uSHB[1], b), dot(uSHB[2], b)) + uSHB[3].rgb * (vNor.x * vNor.x - vNor.y * vNor.y);
    vec3 cp = vPos;
    if (uShadowPass == 1) { vec3 q = normalize(vNor); float c = dot(q, uSunDir); cp -= q * (uNormalBias * sqrt(max(0.0, 1.0 - c * c))); }      // UnityClipSpaceShadowCasterPos
    gl_Position = uClip * vec4(cp, 1.0);
}
"""

LIGHT = """
uniform vec4 uSHA[3];
uniform int uVolume; uniform sampler3D uVolR, uVolG, uVolB; uniform vec3 uVolLo, uVolSize;       // a grid of probe light (LightProbeProxyVolume)
uniform vec3 uSunDir, uSunCol; uniform mat4 uSunClip[2]; uniform sampler2DShadow uShadow, uShadowFar; uniform int uHasShadow;      // near and far map
uniform vec3 uEye;

void probe(vec3 wp, out vec4 r, out vec4 g, out vec4 b, out float rest)
{
    if (uVolume == 1) { vec3 q = (wp - uVolLo) / uVolSize; r = texture(uVolR, q); g = texture(uVolG, q); b = texture(uVolB, q); rest = 0.0; }
    else { r = uSHA[0]; g = uSHA[1]; b = uSHA[2]; rest = 1.0; }
}
float soft(sampler2DShadow t, vec3 q)
{
    vec2 px = 1.0 / vec2(textureSize(t, 0)); float s = 0.0;
    for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) s += texture(t, vec3(q.xy + vec2(x, y) * px * 1.2, q.z)) * float((2 - abs(x)) * (2 - abs(y)));
    return s / 16.0;
}
float sunlit(vec3 wp, vec3 n)
{
    for (int k = 0; k < uHasShadow; ++k)
    {
        vec3 q = (uSunClip[k] * vec4(wp, 1.0)).xyz * 0.5 + 0.5;
        if (all(greaterThan(q.xy, vec2(0.004))) && all(lessThan(q.xy, vec2(0.996)))) return k == 0 ? soft(uShadow, q) : soft(uShadowFar, q);
    }
    return 1.0;
}
// The street lamps that shine at run time (ForwardAdd): spot with the cookie of IwWorldBuilder.LampCookie, Unity's fall-off. Without shadows.
uniform int uLamps; uniform vec4 uLampPos[8], uLampDir[8], uLampCol[8];       // position, range; direction, cos of the outer edge; colour x strength, cos of the inner one
vec3 lampLight(int k, vec3 wp, out vec3 l)
{
    vec3 d = uLampPos[k].xyz - wp; float x = dot(d, d) / (uLampPos[k].w * uLampPos[k].w); l = normalize(d);
    float cookie = pow(sat((dot(-l, uLampDir[k].xyz) - uLampDir[k].w) / (uLampCol[k].w - uLampDir[k].w)), 0.909);
    return uLampCol[k].rgb * (cookie * sat((1.0 - sqrt(x)) * 5.0) / (1.0 + 25.0 * x));
}
"""

ADAPT = float(os.environ.get("IW_ADAPT", "0.75"))
FOLIAGE = """#version 430
#define ADAPT %.3f
""" % ADAPT + COMMON + LIGHT + """
in vec3 vPos; in vec3 vNor; in vec2 vUv; in vec4 vLeaf; in vec3 vRest; in vec4 vCol;
uniform sampler2D uMain, uSurf; uniform vec4 uColor, uTransTint, uUnderTint;
uniform float uCutoff, uBump, uGloss, uTrans, uUnder, uDust, uWrap, uInside, uFacet, uFade; uniform int uOld, uCount; uniform vec4 uMaskValue; uniform vec3 uProbe; uniform vec4 uSHB[4];
layout(location = 0) out vec4 oColor; layout(location = 1) out vec4 oMask;

vec3 dirOf(vec3 v) { return v * inversesqrt(max(dot(v, v), 1e-20)); }                                    // IwDir
float sheenOf(vec3 n, vec3 h, float gloss) { float e = exp2(3.0 + 4.5 * gloss); return pow(sat(dot(n, h)), e) * (e + 8.0) * 0.04 * gloss; }

void main()
{
    vec4 c = texture(uMain, vUv) * uColor;
    float a = sat((c.a - uCutoff) / max(fwidth(c.a), 0.004) + 0.5), solid = abs(vUv.x - 0.5) > 0.5001 ? 1.0 : 0.0;
    vec3 V = normalize(uEye - vPos), F = dirOf(cross(dFdx(vPos), dFdy(vPos)) * 1e4);
    float fv = dot(F, V); F *= fv < 0.0 ? -1.0 : 1.0; fv = abs(fv);
    if (uOld == 0) a *= mix(sat((fv - 0.06) * 6.0), 1.0, solid);                                      // a card from its edge melts away
    if (uFade != 0.0) { float leafNo = fract(vCol.a * 15.94); if ((uFade > 0.0 ? uFade - leafNo : uFade + leafNo) < 0.0) discard; }      // change of level, whole leaves
    if (uCount == 1) { oColor = vec4(a >= 0.3 ? 1.0 : 0.0, 1.0, 0.0, 1.0); oMask = vec4(0.0); return; }      // overdraw (bench.py --stats)
    if (a < 0.3) discard;
    vec4 s = uOld == 1 ? vec4(0.5) : texture(uSurf, vUv);
    float facing = gl_FrontFacing ? 1.0 : -1.0, back = sat(-facing);
    vec3 N = dirOf(vNor), col = c.rgb * vLeaf.rgb;
    float open = vLeaf.a, through = 1.0, gloss = 0.0;
    vec3 leaf = N;
    if (uOld == 0)
    {
        float grey = dot(col, vec3(0.3, 0.59, 0.11));
        col = mix(col, uUnderTint.rgb * (0.4 + grey), back * uUnder);
        float up = sat(N.y * 0.8 + 0.2) * (1.0 - back) * sat(1.5 - vPos.y * 0.5) * uDust;
        col = mix(col, grey * vec3(1.15, 1.07, 0.92) + 0.02, up * (0.35 + 0.65 * s.a));
        through = s.b * 2.0 * (1.0 - 0.5 * up);
        gloss = s.a * uGloss * (1.0 - 0.7 * up) * (1.0 - 0.6 * back);
        vec2 bump = (s.rg * 2.0 - 1.004) * uBump * facing;
        vec3 dpx = dFdx(vPos), dpy = dFdy(vPos); vec2 dux = dFdx(vUv), duy = dFdy(vUv);
        float side = dux.x * duy.y - dux.y * duy.x < 0.0 ? -1.0 : 1.0;
        vec3 T = (dpx * duy.y - dpy * dux.y) * side, B = (dpy * dux.x - dpx * duy.x) * side;
        float inv = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
        float near = sat(1.6 - distance(uEye, vPos) * 0.12); bump *= mix(0.35, 1.0, near);
        leaf = dirOf(dirOf(mix(N, F, uFacet * near * solid)) + (T * inv) * bump.x + (B * inv) * bump.y);
    }
    float ao = mix(uInside, 1.0, open);

    // LightingIwFoliage_GI
    vec4 shR, shG, shB; float k; probe(vPos, shR, shG, shB, k);
    vec3 l0 = vec3(shR.w, shG.w, shB.w), l1 = vec3(dot(shR.xyz, leaf), dot(shG.xyz, leaf), dot(shB.xyz, leaf)), rest = vRest * k, R = reflect(-V, leaf), o;
    vec3 lr = vec3(dot(shR.xyz, R), dot(shG.xyz, R), dot(shB.xyz, R));
    if (uOld == 1)
    {
        vec3 front = max(vec3(0.0), l0 + l1 + rest), far = max(vec3(0.0), l0 - l1 + rest);
        o = col * toGamma(front * ao + far * uTransTint.rgb * (uTrans * 0.5 * open));
    }
    else
    {
        vec3 mean = l0 + vec3(uSHB[0].z, uSHB[1].z, uSHB[2].z) * (k / 3.0), v1 = shR.xyz * 0.30 + shG.xyz * 0.59 + shB.xyz * 0.11;
        float m = max(length(v1), 1e-5), my = max(dot(mean, vec3(0.30, 0.59, 0.11)), 1e-5), focus = min(0.5 * m / (uProbe.x * my), 0.92);
        vec3 dir = v1 / m;
        float kk = smoothstep(0.35, 0.60, focus) * smoothstep(1.5, 5.0, my * uProbe.z);
        vec3 lamp = max(vec3(0.0), vec3(dot(shR.xyz, dir), dot(shG.xyz, dir), dot(shB.xyz, dir))) * (4.0 * focus * my / m * kk);
        float x = dot(leaf, dir), X = dot(N, dir);
        vec3 ambient = max(vec3(0.0), l0 + l1 + rest - lamp * (0.25 + 0.5 * uProbe.x * x + k * uProbe.y * 0.15625 * (3.0 * X * X - 1.0)));
        float open2 = open * open, shade = sat(mix(0.45 + 0.9 * X, 1.0, open2)), seen = sat(dot(V, -dirOf(dir + leaf * 0.3))); seen *= seen;
        vec3 thr = lamp * (uTrans * through * open2 * (0.35 * sat(-x) + 0.65 * seen)) + mean * (0.5 * uTrans * 0.3 * open2 * through * (1.0 - kk));
        vec3 leafCol = sqrt(col / max(max(col.r, col.g), 0.05)) * uTransTint.rgb;
        vec3 e = ambient * ao + lamp * (sat(x) * shade * mix(1.0, 1.2, 1.0 - ao)) + thr * leafCol;
        e.r *= mix(1.0, pow(max(e.r / max(e.g, 1e-5), 1.0), -ADAPT), sat((col.g - col.r) / max(col.r, 0.02) * 6.0));      // the red of a warm lamp is long-wave: a green leaf swallows it
        e = toGamma(e);
        float g = gloss * mix(0.6, 1.0, sqrt(focus)), hidden = sat(mix(0.55 + dot(R, N), 1.0, open)), rim = 1.0 - sat(dot(leaf, V)); rim *= rim; rim *= rim;
        vec3 sheen = toGamma(lamp * (sheenOf(leaf, dirOf(dir + V), g) * 0.4 * shade * hidden * sat(x * 4.0)) + max(vec3(0.0), mean + lr) * ((1.0 - 0.7 * kk) * g * hidden * (0.06 + 0.75 * rim * g)));
        o = col * e + min(sheen * sat(g * 4.0), vec3(0.6));
    }

    // LightingIwFoliage: the sun, then the lamps
    for (int k = -1; k < uLamps; ++k)
    {
        vec3 l = uSunDir, light;
        if (k < 0) { if (dot(uSunCol, uSunCol) == 0.0) continue; light = uSunCol * sunlit(vPos, N); } else light = lampLight(k, vPos, l);
        float nl = sat((dot(leaf, l) + uWrap) / (1.0 + uWrap));
        float th = sat(dot(V, -dirOf(l + leaf * 0.3))); th *= th * uTrans * open * through;
        o += col * light * (nl * ao + th * uTransTint.rgb) * (k < 0 ? 1.3 : 1.0);
        o += light * (sheenOf(leaf, dirOf(l + V), gloss) * ao * sat(dot(leaf, l) * 4.0));
    }
    oColor = vec4(o, a);
    oMask = vec4(uMaskValue.rgb, 1.0);
}
"""

STANDARD = """#version 430
""" + COMMON + LIGHT + """
in vec3 vPos; in vec3 vNor; in vec2 vUv; in vec4 vLeaf; in vec3 vRest; in vec4 vCol;
uniform sampler2D uMain, uNormal, uEmissionTex, uContact; uniform vec4 uColor; uniform vec3 uEmission; uniform float uSmooth, uMetal, uBump, uCutoff, uReflect, uTone;
uniform int uHasNormal, uCutout, uCount, uGround; uniform vec4 uContactRect; uniform vec4 uMaskValue;
layout(location = 0) out vec4 oColor; layout(location = 1) out vec4 oMask;

void main()
{
    vec4 c = texture(uMain, vUv) * uColor;
    float cover = 1.0;
    if (uCutout == 1)
    {
        cover = sat((c.a - uCutoff) / max(fwidth(c.a), 0.004) + 0.5);
        if (uCount == 0 && cover < 0.3) discard;
    }
    if (uCount == 1) { oColor = vec4(cover >= 0.3 ? 1.0 : 0.0, 1.0, 0.0, 1.0); oMask = vec4(0.0); return; }
    vec3 N = normalize(vNor), V = normalize(uEye - vPos);
    if (uHasNormal == 1)
    {
        vec2 t = (texture(uNormal, vUv).rg * 2.0 - 1.0) * uBump;
        vec3 dpx = dFdx(vPos), dpy = dFdy(vPos); vec2 dux = dFdx(vUv), duy = dFdy(vUv);
        float side = dux.x * duy.y - dux.y * duy.x < 0.0 ? -1.0 : 1.0;
        vec3 T = (dpx * duy.y - dpy * dux.y) * side, B = (dpy * dux.x - dpx * duy.x) * side;
        T -= N * dot(N, T); B -= N * dot(N, B);
        float inv = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
        N = normalize(N * sqrt(max(1.0 - dot(t, t), 0.05)) + (T * inv) * t.x + (B * inv) * t.y);
    }
    // BRDF1_Unity_PBS in Gamma space
    vec3 albedo = c.rgb * uTone;
    if (uGround == 1) albedo *= 1.0 + 0.10 * (sin(vPos.x * 0.9 + sin(vPos.z * 0.7) * 2.0) * sin(vPos.z * 1.1 + sin(vPos.x * 0.6)));      // the painted wear of IW/Town, roughly
    float dark = 1.0;
    if (uGround == 1 && uContactRect.z > 0.0) { vec2 q = (vPos.xz - uContactRect.xy) / uContactRect.zw; if (all(greaterThan(q, vec2(0.0))) && all(lessThan(q, vec2(1.0)))) dark = 1.0 - texture(uContact, q).r; }
    float omr = 0.779083699 * (1.0 - uMetal);
    vec3 diff = albedo * omr, spec = mix(vec3(0.220916301), albedo, uMetal);
    float pr = 1.0 - uSmooth, r = max(pr * pr, 0.002), nv = min(abs(dot(N, V)), 1.0);
    vec4 shR, shG, shB; float k; probe(vPos, shR, shG, shB, k);
    vec3 E = toGamma(max(vec3(0.0), vec3(dot(shR, vec4(N, 1.0)), dot(shG, vec4(N, 1.0)), dot(shB, vec4(N, 1.0))) + vRest * k) * dark);
    vec3 R = reflect(-V, N), env = toGamma(max(vec3(0.0), vec3(dot(shR, vec4(R, 1.0)), dot(shG, vec4(R, 1.0)), dot(shB, vec4(R, 1.0))))) * uReflect * dark;
    vec3 o = diff * E + env * (1.0 - 0.28 * r * pr) * mix(spec, vec3(sat(uSmooth + 1.0 - omr)), pow(1.0 - nv, 5.0));
    for (int k = -1; k < uLamps; ++k)
    {
        vec3 L = uSunDir, light;
        if (k < 0) { if (dot(uSunCol, uSunCol) == 0.0) continue; light = uSunCol * sunlit(vPos, N); } else light = lampLight(k, vPos, L);
        vec3 H = normalize(L + V);
        float nl = sat(dot(N, L)), nh = sat(dot(N, H)), lh = sat(dot(L, H));
        float f90 = 0.5 + 2.0 * lh * lh * pr;
        float d = (1.0 + (f90 - 1.0) * pow(1.0 - nl, 5.0)) * (1.0 + (f90 - 1.0) * pow(1.0 - nv, 5.0)) * nl;
        float a2 = r * r, q = (nh * a2 - nh) * nh + 1.0;
        float D = 0.31830988618 * a2 / (q * q + 1e-7), Vis = 0.5 / (nl * (nv * (1.0 - r) + r) + nv * (nl * (1.0 - r) + r) + 1e-5);
        float sp = max(0.0, sqrt(max(1e-4, Vis * D * 3.14159265)) * nl);
        o += diff * light * d + sp * light * mix(spec, vec3(1.0), pow(1.0 - lh, 5.0));
    }
    o += texture(uEmissionTex, vUv).rgb * uEmission;
    oColor = vec4(o, cover);
    oMask = vec4(uMaskValue.rgb, 1.0);
}
"""

SHADOW = """#version 430
in vec3 vPos; in vec3 vNor; in vec2 vUv; in vec4 vLeaf; in vec3 vRest; in vec4 vCol;
uniform sampler2D uMain; uniform vec4 uColor; uniform float uCutoff; uniform int uCutout;
void main() { if (uCutout == 1 && texture(uMain, vUv).a * uColor.a < uCutoff) discard; }
"""

SKY_VERT = """#version 430
in vec2 aXY; out vec2 vXY; void main() { vXY = aXY; gl_Position = vec4(aXY, 0.9999, 1.0); }
"""
SKY_FRAG = """#version 430
in vec2 vXY; uniform vec3 uRight, uUp, uForward; uniform vec2 uTan; uniform sampler2D uSky; uniform float uExposure;
layout(location = 0) out vec4 oColor; layout(location = 1) out vec4 oMask;
void main()
{
    vec3 d = normalize(uForward + uRight * vXY.x * uTan.x + uUp * vXY.y * uTan.y);
    oColor = vec4(textureLod(uSky, vec2(atan(d.x, d.z) / 6.28318531 + 0.5, asin(clamp(d.y, -1.0, 1.0)) / 3.14159265 + 0.5), 0.0).rgb * uExposure, 1.0);
    oMask = vec4(0.0);
}
"""

# What the camera sees before the look, after the shaders: ambient obscurance and bloom of Post Processing 3.5.4 (§4.1: 0.47 / 0.25 m / Medium; 3.26 / 1.0 / 0.5 / 7),
# line by line from its ScalableAO.hlsl, Bloom.shader and Uber.shader. The normals of the first pass come from Unity's depth-normals picture, which leaves the backs of cards out.
GEO = """#version 430
in vec3 vPos; in vec3 vNor; in vec2 vUv; in vec4 vLeaf; in vec3 vRest; in vec4 vCol;
uniform sampler2D uMain; uniform vec4 uColor; uniform float uCutoff; uniform int uCutout; uniform vec3 uEye, uRight, uUp, uForward;
layout(location = 0) out vec4 oGeo;
void main()
{
    if (uCutout == 1 && texture(uMain, vUv).a * uColor.a < uCutoff) discard;
    vec3 n = normalize(vNor), v = vec3(dot(n, uRight), dot(n, uUp), -dot(n, uForward));
    vec2 e = clamp(v.xy / max(v.z + 1.0, 1e-4) / 1.7777 * 0.5 + 0.5, 0.0, 1.0);                                  // UnityCG EncodeViewNormalStereo and back
    vec3 q = vec3(e * 2.0 * 1.7777 - 1.7777, 1.0); float g = 2.0 / dot(q, q);
    oGeo = vec4(g * q.xy, -(g - 1.0), dot(vPos - uEye, uForward));
}
"""
POST_VERT = """#version 430
in vec2 aXY; out vec2 uv; void main() { uv = aXY * 0.5 + 0.5; gl_Position = vec4(aXY, 0.0, 1.0); }
"""
AO = """#version 430
in vec2 uv; uniform sampler2D uDepth, uNormal; uniform vec2 uTan, uScreen; out vec4 o;
float rnd(float u, float v) { return fract(43758.5453 * sin(12.9898 * u + 78.233 * v)); }
float depthAt(vec2 q) { return texture(uDepth, q).w + (any(lessThan(q, vec2(0.0))) || any(greaterThan(q, vec2(1.0))) ? 1e8 : 0.0); }
vec3 viewPos(vec2 q, float d) { return vec3((q * 2.0 - 1.0) * uTan * d, d); }
void main()
{
    const float RADIUS = 0.25, INTENSITY = 0.47, COUNT = 10.0;
    vec3 n = texture(uNormal, uv).xyz; float d = depthAt(uv); vec3 p = viewPos(uv, d); float ao = 0.0;
    vec2 cell = floor(uv * 0.5 * uScreen); float gn = fract(52.9829189 * fract(dot(vec2(0.06711056, 0.00583715), cell)));
    for (float s = 0.0; s < COUNT; s += 1.0)
    {
        float u = fract(rnd(0.0, s) + gn) * 2.0 - 1.0, t = (rnd(1.0, s) + gn) * 6.28318531;
        vec3 v = vec3(vec2(cos(t), sin(t)) * sqrt(1.0 - u * u), u) * (sqrt((s + 1.0) / COUNT) * RADIUS);
        v = dot(v, -n) < 0.0 ? v : -v;
        vec3 q = p + v; vec2 w = (q.xy / q.z / uTan + 1.0) * 0.5;
        vec3 r = viewPos(w, depthAt(w)) - p;
        ao += max(dot(r, n) - 0.002 * d, 0.0) / (dot(r, r) + 1e-4);
    }
    o = vec4(pow(max(ao * RADIUS * INTENSITY / COUNT, 1.19e-7), 0.6), n * 0.5 + 0.5);
}
"""
AO_BLUR = """#version 430
in vec2 uv; uniform sampler2D uTex, uNormal; uniform vec2 uDelta; uniform int uCentre, uSmall; out vec4 o;
float same(vec3 a, vec4 b) { return smoothstep(0.8, 1.0, dot(a, b.gba * 2.0 - 1.0)); }
void main()
{
    vec4 p0 = texture(uTex, uv); vec3 n = uCentre == 1 ? texture(uNormal, uv).xyz : p0.gba * 2.0 - 1.0;
    if (uSmall == 1)
    {
        float s = p0.r, w = 1.0;
        for (int i = 0; i < 4; i++) { vec4 q = texture(uTex, uv + uDelta * vec2((i & 1) * 2 - 1, (i & 2) - 1)); float k = same(n, q); s += q.r * k; w += k; }
        o = vec4(s / w); return;
    }
    vec4 a = texture(uTex, uv - uDelta * 1.3846153846), b = texture(uTex, uv + uDelta * 1.3846153846), c = texture(uTex, uv - uDelta * 3.2307692308), d = texture(uTex, uv + uDelta * 3.2307692308);
    vec4 w = vec4(same(n, a), same(n, b), same(n, c), same(n, d)) * vec4(0.3162162162, 0.3162162162, 0.0702702703, 0.0702702703);
    o = vec4((p0.r * 0.2270270270 + dot(w, vec4(a.r, b.r, c.r, d.r))) / (0.2270270270 + w.x + w.y + w.z + w.w), n * 0.5 + 0.5);
}
"""
BLOOM = """#version 430
in vec2 uv; uniform sampler2D uTex, uAdd, uAo; uniform vec2 uTexel; uniform float uScale; uniform int uStep; out vec4 o;
vec3 T(vec2 d) { return texture(uTex, uv + d * uTexel).rgb; }
vec3 tent(float s) { return (T(vec2(-s)) + T(vec2(s)) + T(vec2(s, -s)) + T(vec2(-s, s)) + (T(vec2(0, -s)) + T(vec2(0, s)) + T(vec2(-s, 0)) + T(vec2(s, 0))) * 2.0 + T(vec2(0)) * 4.0) / 16.0; }
vec3 toLinear(vec3 c) { return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThanEqual(c, vec3(0.04045))); }
vec3 toSRGB(vec3 c) { return mix(1.055 * pow(max(c, vec3(1e-7)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThanEqual(c, vec3(0.0031308))); }
void main()
{
    if (uStep == 3) { vec3 q = texture(uTex, uv).rgb; if (any(isnan(q)) || any(isinf(q))) q = vec3(0.0); o = vec4(q * toSRGB(vec3(1.0 - clamp(texture(uAo, uv).r, 0.0, 1.0))), 1.0); return; }     // Stop NaN, then obscurance over the picture
    if (uStep == 4) { o = vec4(toSRGB(toLinear(max(texture(uAdd, uv).rgb, vec3(0.0))) + tent(uScale) * (exp2(0.326) - 1.0)), 1.0); return; }    // Uber
    if (uStep == 2) { o = vec4(tent(uScale) + texture(uAdd, uv).rgb, 1.0); return; }
    vec3 g = T(vec2(0)), b = T(vec2(0, -1)), f = T(vec2(-1, 0)), h = T(vec2(1, 0)), l = T(vec2(0, 1));
    vec3 c = (T(vec2(-0.5)) + T(vec2(0.5, -0.5)) + T(vec2(-0.5, 0.5)) + T(vec2(0.5))) * 0.125
           + (T(vec2(-1)) + T(vec2(1, -1)) + T(vec2(-1, 1)) + T(vec2(1)) + (b + f + h + l) * 2.0 + g * 4.0) * 0.03125;
    if (uStep == 0) { float br = max(c.r, max(c.g, c.b)), rq = clamp(br - 0.49999, 0.0, 1.00002); rq = 0.25 / 0.50001 * rq * rq; c *= max(rq, br - 1.0) / max(br, 1e-4); }
    o = vec4(c, 1.0);
}
"""


# ---------------------------------------------------------------- drawing

PROBE = {"day": (0.59, 0.136, 0.001), "evening": (0.59, 0.136, 1 / (0.52 * 0.01041)), "night": (0.59, 0.136, 1 / (0.52 * 0.0020))}      # what IwPlantLight.Measure finds in the bakes of 2026-12-24
UNDAMPED = os.environ.get("IW_UNDAMPED") == "1"              # as after a new bake without "Remove Ringing" (estimate: craft.md 4.0)


class Light:
    """What falls on a plant: sh (3, 9) linear, sun direction (towards it) and colour, the sky behind, the state of the look."""

    def __init__(self, sh, time, sun=False, sky=None, volume=None):
        self.sh, self.time, self.sky, self.volume = np.asarray(sh, float), time, sky or time, volume
        if UNDAMPED and time != "day":
            self.sh = self.sh / np.array([1] + [0.59] * 3 + [0.136] * 5)
        az, el = math.radians(245.0), math.radians(42.0)                                                      # IwWorldConfig.Day
        self.sun_dir = (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
        self.sun_col = tuple(c * 0.85 for c in (1.00, 0.95, 0.86)) if sun else (0.0, 0.0, 0.0)
        self.reflect = 0.5 if time == "day" else 0.0
        self.probe = PROBE.get(time, PROBE["evening"])       # _IwProbe of IwPlantLight.cs
        if UNDAMPED and time != "day":
            self.probe = (1.0, 1.0, self.probe[2])
        self.state = "WalkingDark" if time == "night" else "WalkingLit"
        self.lamps = []                                      # [(position, range, direction, cos of the outer edge, colour x strength, cos of the inner edge)], at most 8


class Camera:
    def __init__(self, pos, yaw=0.0, pitch=0.0, fov=60.0):
        """yaw = compass bearing of the view, pitch in degrees, positive = down (Unity euler x), fov vertical."""
        self.pos, self.yaw, self.pitch, self.fov = np.array(pos, float), yaw, pitch, fov

    @staticmethod
    def looking(pos, at, fov=60.0):
        d = np.array(at, float) - np.array(pos, float)
        return Camera(pos, math.degrees(math.atan2(d[0], d[2])), -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2]))), fov)

    def axes(self):
        y, p = math.radians(self.yaw), math.radians(self.pitch)
        f = np.array((math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)))
        r = np.array((math.cos(y), 0.0, -math.sin(y)))
        return r, np.cross(f, r), f                 # left-handed frame: up = forward x right

    def clip(self, aspect, near=0.05, far=900.0):
        r, u, f = self.axes()
        t = math.tan(math.radians(self.fov) / 2)
        m = np.zeros((4, 4))
        m[0, :3], m[1, :3], m[3, :3] = r / (t * aspect), u / t, f
        m[2, :3] = f * (far + near) / (far - near)
        m[:, 3] = -m[:, :3] @ self.pos
        m[2, 3] -= 2 * far * near / (far - near)
        return m


class Item:
    """One mesh at one or many places. places: rows x, y, z, bearing of the front, scale. mask: value written for its pixels (0 = ground, wall)."""

    def __init__(self, mesh, source, places, mask=1.0, light=None, ground=False, tone=1.0, shadow=True, seen=True, swaps=None):
        self.mesh, self.source, self.mask, self.light, self.ground, self.tone, self.shadow = mesh, source, mask, light, ground, tone, shadow
        self.seen, self.swaps = seen, swaps or {}           # seen False = only its shadow falls into the picture; swaps: other materials in its slots
        p = np.atleast_2d(np.asarray(places, float))
        a = np.radians(180.0 - p[:, 3])
        self.inst = np.stack([p[:, 0], p[:, 1], p[:, 2], p[:, 4], np.cos(a), np.sin(a)], 1).astype("f4")

    def bounds(self):
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        for x, y, z, s, c, sn in self.inst:
            q = np.array([(a, b) for a in (self.mesh.lo[0], self.mesh.hi[0]) for b in (self.mesh.lo[2], self.mesh.hi[2])]) * s
            wx, wz = q[:, 0] * c - q[:, 1] * sn + x, q[:, 0] * sn + q[:, 1] * c + z
            lo = np.minimum(lo, (wx.min(), y + self.mesh.lo[1] * s, wz.min()))
            hi = np.maximum(hi, (wx.max(), y + self.mesh.hi[1] * s, wz.max()))
        return lo, hi


TEXEL, SHADOW_BIAS = 23.6 / 2048, 2.0                          # metres; texels: fitted to ten plants of the engine's day pictures (results/bench.md)


class Renderer:
    def __init__(self, size=(960, 540), msaa=4, aniso=8.0):
        import moderngl
        self.gl = moderngl
        self.ctx = moderngl.create_standalone_context(backend="egl")
        c = self.ctx
        self.size, self.msaa, self.aniso = size, msaa, aniso
        w, h = size
        self.fbo = c.framebuffer([c.texture(size, 4, dtype="f2"), c.texture(size, 4)], c.depth_renderbuffer(size))
        self.ms = c.framebuffer([c.renderbuffer(size, 4, samples=msaa, dtype="f2"), c.renderbuffer(size, 4, samples=msaa)], c.depth_renderbuffer(size, samples=msaa)) if msaa else self.fbo
        self.prog = {"leaf": c.program(vertex_shader=VERT, fragment_shader=FOLIAGE), "std": c.program(vertex_shader=VERT, fragment_shader=STANDARD), "earth": c.program(vertex_shader=VERT, fragment_shader=bench_earth.fragment(STANDARD)),
                     "shadow": c.program(vertex_shader=VERT, fragment_shader=SHADOW), "sky": c.program(vertex_shader=SKY_VERT, fragment_shader=SKY_FRAG)}
        self.shadows = []
        self.quad_vbo = c.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.quad = c.vertex_array(self.prog["sky"], [(self.quad_vbo, "2f", "aXY")])
        for k, v, f in (("geo", VERT, GEO), ("ao", POST_VERT, AO), ("blur", POST_VERT, AO_BLUR), ("bloom", POST_VERT, BLOOM)):
            self.prog[k] = c.program(vertex_shader=v, fragment_shader=f)
        self.full = {k: c.vertex_array(self.prog[k], [(self.quad_vbo, "2f", "aXY")]) for k in ("ao", "blur", "bloom")}
        self.geo = [c.framebuffer([self._target(size, "f4")], c.depth_renderbuffer(size)) for _ in range(2)]
        half = (w // 2, h // 2)
        self.ao_fbo = [c.framebuffer([self._target(q, "f1")]) for q in (half, size, size, size)]
        self.pic = [c.framebuffer([self._target(size, "f2")]) for _ in range(2)]
        logs = math.log2(max(half)) + 7 - 10
        self.bloom_scale, self.pyramid, q = 0.5 + logs - int(logs), [], half
        for _ in range(max(1, int(logs))):
            self.pyramid.append([c.framebuffer([self._target(q, "f2")]) for _ in range(2)])
            q = max(q[0] // 2, 1), max(q[1] // 2, 1)
        self.tex, self.flat, self.skies, self.regs, self.missing = {}, {}, {}, {}, set()
        self.bytes = 0
        self.limit = None                                    # largest side of pictures that are not leaves (bench_world.py)
        self.rename = lambda name, reg: name                 # materials that change with the time of day
        self.skip = ()                                       # shaders that lay light or stains over what is there

    def _target(self, size, dtype):
        t = self.ctx.texture(size, 4, dtype=dtype)
        t.filter = (self.gl.LINEAR, self.gl.LINEAR)
        t.repeat_x = t.repeat_y = False
        return t

    # ------------------------------------------------ resources
    def registry(self, source):
        if source.ref not in self.regs:
            self.regs[source.ref] = load_registry(source)
        return self.regs[source.ref]

    def colour(self, *rgba):
        if rgba not in self.flat:
            self.flat[rgba] = self.ctx.texture((1, 1), 4, bytes(int(round(v * 255)) for v in rgba))
        return self.flat[rgba]

    def texture(self, source, rel):
        if not rel:
            return None
        key = (source.ref, rel)
        if key in self.tex:
            return self.tex[key]
        try:
            lv = load_texture(source, rel)
        except (FileNotFoundError, OSError):
            if rel not in self.missing:
                print("bench: WARN picture missing: %s" % rel, file=sys.stderr)
            self.missing.add(rel)
            self.tex[key] = None
            return None
        while self.limit and max(lv[0].shape[:2]) > self.limit and len(lv) > 1 and not os.path.basename(os.path.dirname(rel)).startswith(("Plant_", "Tree")):
            lv = lv[1:]
        h, w = lv[0].shape[:2]
        t = self.ctx.texture((w, h), 4, lv[0].tobytes())
        t.build_mipmaps(0, len(lv) - 1)
        for k, a in enumerate(lv[1:], 1):
            t.write(a.tobytes(), level=k)
        t.filter = (self.gl.LINEAR_MIPMAP_LINEAR, self.gl.LINEAR)
        t.anisotropy = self.aniso
        self.bytes += sum(a.nbytes for a in lv)
        self.tex[key] = t
        return t

    def _vao(self, mesh, prog):
        if mesh.vao is None:
            v = mesh.v
            mesh.vbo, mesh.ibo, mesh.vao = self.ctx.buffer(v.tobytes()), self.ctx.buffer(mesh.i.astype("u4").tobytes()), {}
            mesh.ins = self.ctx.buffer(reserve=24, dynamic=True)
        if prog not in mesh.vao:
            p = self.prog[prog]
            names, fmt = [], []
            for n, f, pad in (("aPos", "3f4", "12x"), ("aNor", "3f2 2x", "8x"), ("aUv", "2f4", "8x"), ("aCol", "4f1", "4x")):
                if n in p:
                    names.append(n)
                    fmt.append(f)
                else:
                    fmt.append(pad)
            ins = [(n, f) for n, f in (("iPlace", "4f4"), ("iTurn", "2f4")) if n in p]
            mesh.vao[prog] = self.ctx.vertex_array(p, [(mesh.vbo, " ".join(fmt), *names), (mesh.ins, " ".join(f for _, f in ins) + "/i", *[n for n, _ in ins])], mesh.ibo, index_element_size=4)
        return mesh.vao[prog]

    def free(self, mesh):
        if mesh.vao is not None:
            for v in mesh.vao.values():
                v.release()
            for b in (mesh.vbo, mesh.ibo, mesh.ins):
                b.release()
            mesh.vao = None

    @staticmethod
    def put(p, name, value):
        if name in p:
            u = p[name]
            if isinstance(value, np.ndarray):
                u.write(value.astype("f4").tobytes())
            else:
                u.value = value

    # ------------------------------------------------ one material
    def _material(self, source, name, prog):
        """Sets the uniforms of registry material `name`; returns None when nothing is drawn."""
        name = self.rename(name, self.registry(source))
        e = self.registry(source).get(name)
        if e is None:
            if name not in self.missing:
                print("bench: WARN no material %s in the registry%s (magenta)" % (name, "" if source.ref is None else " of " + source.ref), file=sys.stderr)
                self.missing.add(name)
            e = {"color": [1.0, 0.0, 1.0]}
        if e.get("shader") in self.skip:
            return None
        leaf, earth = e.get("shader") == "IW/Foliage", e.get("shader") == "IW/Earth"
        p = self.prog[prog or ("leaf" if leaf else "earth" if earth else "std")]
        pr = e.get("props") or {}
        put = self.put
        col = list(e.get("color") or (1, 1, 1))[:4]
        put(p, "uColor", tuple(col + [1.0] * (4 - len(col))))
        t = e.get("tiling") or [1, 1]
        put(p, "uTiling", (float(t[0]), float(t[1])))
        cut = e.get("cutout")
        if e.get("transparent"):                             # no blending here: a pane is not drawn, a stain or a line of paint is cut at half
            cut, col = 0.5, col[:3] + [float(e["transparent"])]
            put(p, "uColor", tuple(col))
        put(p, "uCutout", int(bool(cut)))
        put(p, "uCutoff", float(e.get("cutoff", cut if isinstance(cut, float) else 0.5)))
        (self.texture(source, e.get("albedo")) or self.colour(1, 1, 1, 1)).use(0)
        put(p, "uMain", 0)
        old = source.ref is not None and "_SurfTex" not in self._shader(source)
        put(p, "uOld", int(old))
        for u, k, d in (("uSway", "_Sway", 0.04), ("uFlutter", "_Flutter", 0.012), ("uGive", "_Give", 0.0), ("uVariation", "_Variation", 0.5)):
            put(p, u, float(pr.get(k, d)) if leaf else 0.0)
        if leaf:
            for u, k, d in (("uTrans", "_Trans", 0.7), ("uWrap", "_Wrap", 0.4), ("uInside", "_Inside", 0.35), ("uBump", "_Bump", 0.0), ("uGloss", "_Gloss", 0.0), ("uUnder", "_Under", 0.0),
                            ("uDust", "_Dust", 0.0), ("uFacet", "_Facet", 0.5)):
                put(p, u, float(pr.get(k, d)))
            put(p, "uTransTint", tuple(pr.get("_TransTint", (0.95, 1.0, 0.60, 1.0))))
            put(p, "uUnderTint", tuple(pr.get("_UnderTint", (0.55, 0.60, 0.48, 1.0))))
            (self.texture(source, pr.get("_SurfTex")) or self.colour(0.502, 0.502, 0.502, 0.502)).use(1)
            put(p, "uSurf", 1)
        else:
            n = self.texture(source, e.get("normal"))
            put(p, "uHasNormal", int(n is not None))
            (n or self.colour(0.5, 0.5, 1, 1)).use(1)
            put(p, "uNormal", 1)
            put(p, "uBump", float(e.get("bumpScale", 1.0)))
            put(p, "uSmooth", float(e.get("smoothness", 0.1)))
            put(p, "uMetal", float(e.get("metallic", 0.0)))
            em = e.get("emission")
            glow = (em is not None or e.get("emissionTex")) and not e.get("night_only_emission") and self.glow
            put(p, "uEmission", tuple(float(c) for c in (em or (1, 1, 1))[:3]) if glow else (0.0, 0.0, 0.0))
            ((self.texture(source, e.get("emissionTex")) if glow else None) or self.colour(1, 1, 1, 1)).use(2)
            put(p, "uEmissionTex", 2)
            if earth:
                bench_earth.put(self, p, source, e, prog)
        return p, leaf, bool(cut)

    _shaders = {}
    glow = True

    def _shader(self, source):
        if source.ref not in self._shaders:
            self._shaders[source.ref] = source.read("Assets/Iwatsuki/Shaders/IwFoliage.shader").decode("utf-8")
        return self._shaders[source.ref]

    def _light(self, p, L):
        s = L.sh
        self.put(p, "uSHA", np.stack([(s[c, 3], s[c, 1], s[c, 2], s[c, 0] - s[c, 6]) for c in range(3)]))
        self.put(p, "uSHB", np.stack([(s[c, 4], s[c, 5], s[c, 6] * 3, s[c, 7]) for c in range(3)] + [(s[0, 8], s[1, 8], s[2, 8], 1.0)]))
        self.put(p, "uProbe", tuple(L.probe))
        self.put(p, "uSunDir", tuple(L.sun_dir))
        self.put(p, "uSunCol", tuple(L.sun_col))
        self.put(p, "uReflect", L.reflect)
        self.put(p, "uLamps", len(L.lamps))
        if L.lamps:
            a = np.zeros((3, 8, 4))
            for k, (pos, reach, d, outer, col, inner) in enumerate(L.lamps):
                a[:, k] = (*pos, reach), (*d, outer), (*col, inner)
            for k, n in enumerate(("uLampPos", "uLampDir", "uLampCol")):
                self.put(p, n, a[k])
        self.put(p, "uVolume", int(L.volume is not None))
        if L.volume is not None:
            tx, lo, size = L.volume
            for k, t in enumerate(tx):
                t.use(5 + k)
            self.put(p, "uVolLo", tuple(lo))
            self.put(p, "uVolSize", tuple(size))
        for k, n in enumerate(("uVolR", "uVolG", "uVolB")):
            self.put(p, n, 5 + k)

    # ------------------------------------------------ passes
    def _shadow_map(self, k, size):
        while len(self.shadows) <= k:
            self.shadows.append(None)
        if self.shadows[k] is None or self.shadows[k][0].size[0] != size:
            t = self.ctx.depth_texture((size, size))
            t.compare_func = "<="
            t.filter = (self.gl.LINEAR, self.gl.LINEAR)
            t.repeat_x = t.repeat_y = False
            self.shadows[k] = t, self.ctx.framebuffer(depth_attachment=t)
        return self.shadows[k]

    def _sun_maps(self, items, cam, L, focus, wind, push):
        """Shadow maps of the sun. focus = [(centre, radius, pixels)], near one first, as the cascades of the game; None = one map round everything, its texels as large as in the
        game's first cascade (23.6 m on 2048 pixels). Returns the matrices for the picture."""
        if focus is None:
            lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
            for it in items:
                if it.shadow:
                    a, b = it.bounds()
                    lo, hi = np.minimum(lo, a), np.maximum(hi, b)
            if not np.isfinite(lo).all():
                return []
            r = float(np.linalg.norm(hi - lo)) / 2 + 0.2
            focus = [((lo + hi) / 2, r, int(min(4096, max(64, math.ceil(2 * r / TEXEL)))))]
        f = -np.array(L.sun_dir)
        rt = np.cross((0.0, 1.0, 0.0), f)
        rt /= np.linalg.norm(rt)
        u, out = np.cross(f, rt), []
        for k, (c, r, size) in enumerate(focus):
            deep = max(r, 60.0) if len(focus) > 1 else r
            m = np.zeros((4, 4))
            m[0, :3], m[1, :3], m[2, :3], m[3, 3] = rt / r, u / r, f / deep, 1.0
            m[:3, 3] = -m[:3, :3] @ np.asarray(c)
            tex, fbo = self._shadow_map(k, size)
            fbo.use()
            fbo.clear(depth=1.0)
            texel = 2 * r / size
            self.put(self.prog["shadow"], "uNormalBias", 0.4 * texel * 1.4)
            self.put(self.prog["shadow"], "uSunDir", tuple(L.sun_dir))
            self.draw_items(items, m, cam, L, "shadow", wind=wind, push=push)
            m = m.copy()
            m[2, 3] -= SHADOW_BIAS * texel / deep
            out.append(m)
        return out

    def draw_items(self, items, clip, cam, L, prog=None, count=False, contact=None, wind=None, push=None, sun=None, keep_culling=False):
        for it in items:
            if prog == "shadow" and not it.shadow or prog != "shadow" and not it.seen:
                continue
            light = it.light or L
            for mat, first, n in it.mesh.parts:
                mat = it.swaps.get(mat, mat)
                got = self._material(it.source, mat, prog)
                if got is None:
                    continue
                p, leaf, cut = got
                put = self.put
                put(p, "uClip", clip.T)
                put(p, "uEye", tuple(cam.pos))
                put(p, "uWind", tuple(wind or (0.0, 0.0, 0.0, 0.0)))
                put(p, "uPush", tuple(push or (0.0, 0.0, 0.0, 0.0)))
                put(p, "uShadowPass", int(prog == "shadow"))
                put(p, "uCount", int(count))
                put(p, "uGround", int(it.ground))
                put(p, "uTone", it.tone)
                put(p, "uMaskValue", (it.mask, 1.0 if leaf else 0.0, 0.0, 1.0))
                if prog not in ("shadow", "geo"):
                    self._light(p, light)
                    put(p, "uHasShadow", len(sun or ()))
                    if sun:
                        put(p, "uSunClip", np.stack([m.T for m in (sun * 2)[:2]]))
                        for k in range(len(sun)):
                            self.shadows[k][0].use((4, 8)[k])
                    put(p, "uShadow", 4)
                    put(p, "uShadowFar", 8)
                    if contact is not None:
                        contact[0].use(3)
                        put(p, "uContactRect", tuple(contact[1]))
                    else:
                        put(p, "uContactRect", (0.0, 0.0, 0.0, 0.0))
                    put(p, "uContact", 3)
                if keep_culling:
                    pass
                elif leaf or prog == "shadow" or count:
                    self.ctx.disable(self.gl.CULL_FACE)
                else:
                    self.ctx.enable(self.gl.CULL_FACE)
                vao = self._vao(it.mesh, prog or ("leaf" if leaf else "earth" if p is self.prog["earth"] else "std"))
                b = it.inst.tobytes()
                if it.mesh.ins.size != len(b):
                    it.mesh.ins.orphan(len(b))
                it.mesh.ins.write(b)
                vao.render(self.gl.TRIANGLES, vertices=n, first=first, instances=len(it.inst))

    def render(self, items, cam, L, contact=None, wind=None, push=None, focus=None, post=True):
        """(rgb float32 (h, w, 3) before the look, mask float32 (h, w), leaf share (h, w)); rows from the top."""
        c, gl, (w, h) = self.ctx, self.gl, self.size
        sun = None
        c.enable_only(gl.DEPTH_TEST)
        if any(L.sun_col):
            sun = self._sun_maps(items, cam, L, focus, wind, push)
        self.ms.use()
        self.ms.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        if L.sky not in self.skies:
            a, ex = load_sky(L.sky)
            t = c.texture((a.shape[1], a.shape[0]), 3, a.tobytes(), dtype="f2")
            t.repeat_y = False
            self.skies[L.sky] = t, ex
        t, ex = self.skies[L.sky]
        p = self.prog["sky"]
        r, u, f = cam.axes()
        tan = math.tan(math.radians(cam.fov) / 2)
        for k, v in (("uRight", r), ("uUp", u), ("uForward", f)):
            self.put(p, k, tuple(v))
        self.put(p, "uTan", (tan * w / h, tan))
        self.put(p, "uExposure", ex)
        t.use(0)
        self.put(p, "uSky", 0)
        self.quad.render(gl.TRIANGLES)
        if self.msaa:
            c.enable_direct(0x809E)                          # GL_SAMPLE_ALPHA_TO_COVERAGE
        clip = cam.clip(w / h)
        self.draw_items(items, clip, cam, L, contact=contact, wind=wind, push=push, sun=sun)
        if self.msaa:
            c.disable_direct(0x809E)
            c.copy_framebuffer(self.fbo, self.ms)
        done = self._post(items, cam, L, clip, wind, push) if post else self.fbo
        a = np.frombuffer(done.read(components=4, attachment=0, dtype="f2"), "f2").reshape(h, w, 4)[::-1, :, :3].astype(np.float32)
        m = np.frombuffer(self.fbo.read(components=4, attachment=1), "u1").reshape(h, w, 4)[::-1].astype(np.float32) / 255
        return a, m[..., 0], m[..., 1]

    def _pass(self, name, fbo, textures, **values):
        p = self.prog[name]
        fbo.use()
        for k, (n, t) in enumerate(textures.items()):
            t.use(k)
            self.put(p, n, k)
        for n, v in values.items():
            self.put(p, n, v)
        self.full[name].render(self.gl.TRIANGLES)

    def _post(self, items, cam, L, clip, wind, push):
        """Ambient obscurance and bloom over self.fbo; returns the framebuffer that holds the result."""
        c, gl, (w, h) = self.ctx, self.gl, self.size
        r, u, f = cam.axes()
        for k in (0, 1):                                    # 0: distance of everything drawn, 1: normals of the front faces only
            self.geo[k].use()
            self.geo[k].clear(0.0, 0.0, -1.0, 1000.0, depth=1.0)
            c.enable_only(gl.DEPTH_TEST | (gl.CULL_FACE if k else 0))
            for n, v in (("uRight", r), ("uUp", u), ("uForward", f)):
                self.put(self.prog["geo"], n, tuple(v))
            self.draw_items(items, clip, cam, L, "geo", wind=wind, push=push, keep_culling=True)
        c.enable_only(gl.NOTHING)
        tan = math.tan(math.radians(cam.fov) / 2)
        depth, normal = (g.color_attachments[0] for g in self.geo)
        m, a, b, e = self.ao_fbo
        tx = [x.color_attachments[0] for x in self.ao_fbo]
        self._pass("ao", m, {"uDepth": depth, "uNormal": normal}, uTan=(tan * w / h, tan), uScreen=(float(w), float(h)))
        self._pass("blur", a, {"uTex": tx[0], "uNormal": normal}, uDelta=(2.0 / m.size[0], 0.0), uCentre=1, uSmall=0)
        self._pass("blur", b, {"uTex": tx[1], "uNormal": normal}, uDelta=(0.0, 4.0 / h), uCentre=0, uSmall=0)
        self._pass("blur", e, {"uTex": tx[2], "uNormal": normal}, uDelta=(2.0 / w, 2.0 / h), uCentre=0, uSmall=1)
        src = self.pic[0]
        self._pass("bloom", src, {"uTex": self.fbo.color_attachments[0], "uAo": tx[3]}, uStep=3)
        last = src.color_attachments[0]
        for k, (down, _) in enumerate(self.pyramid):
            self._pass("bloom", down, {"uTex": last}, uStep=0 if k == 0 else 1, uTexel=(1.0 / last.size[0], 1.0 / last.size[1]))
            last = down.color_attachments[0]
        for down, up in self.pyramid[-2::-1]:
            self._pass("bloom", up, {"uTex": last, "uAdd": down.color_attachments[0]}, uStep=2, uTexel=(1.0 / last.size[0], 1.0 / last.size[1]), uScale=self.bloom_scale)
            last = up.color_attachments[0]
        self._pass("bloom", self.pic[1], {"uTex": last, "uAdd": src.color_attachments[0]}, uStep=4, uTexel=(1.0 / last.size[0], 1.0 / last.size[1]), uScale=self.bloom_scale)
        return self.pic[1]

    def layers(self, items, cam, L):
        """(visible layers, all layers with the empty parts of the cards) per pixel."""
        c, gl, (w, h) = self.ctx, self.gl, self.size
        self.fbo.use()
        self.fbo.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        c.enable_only(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
        self.draw_items(items, cam.clip(w / h), cam, L, count=True)
        c.disable(gl.BLEND)
        a = np.frombuffer(self.fbo.read(components=4, attachment=0, dtype="f2"), "f2").reshape(h, w, 4)[::-1].astype(np.float32)
        return a[..., 0], a[..., 1]


# ---------------------------------------------------------------- the picture after the renderer

def look(rgb, state, frame=3):
    """The game's picture filter (Tools/ftf_reference.py) -> uint8."""
    import ftf_reference as F
    return F.render(np.clip(rgb, 0, None), state, frame, tears=False)


def plain(rgb, state):
    """The same brightness without grain, smear and jitter -> uint8."""
    return (np.clip(rgb * (2.0 if state == "WalkingDark" else 1.3), 0, 1) * 255 + 0.5).astype(np.uint8)
