"""scene.py - meshes in, pictures out: the part that studio.py and world.py share. Owner: picture studio (README.md)."""
import contextlib
import math
import os
import re
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

import gamelight as L

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


@contextlib.contextmanager
def quiet():
    """Blender writes to the file descriptor, not to sys.stdout."""
    sys.stdout.flush()
    keep = os.dup(1)
    nul = os.open(os.devnull, os.O_WRONLY)
    os.dup2(nul, 1)
    try:
        yield
    finally:
        sys.stdout.flush()
        os.dup2(keep, 1)
        os.close(keep)
        os.close(nul)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ================================================================================================ meshes
class Part:
    __slots__ = ("name", "mesh", "matrix", "slots", "lod")

    def __init__(self, name, mesh, matrix, slots, lod):
        self.name, self.mesh, self.matrix, self.slots, self.lod = name, mesh, matrix, slots, lod


def lod_of(name):
    m = re.search(r"_LOD(\d)\b", name)
    return int(m.group(1)) if m else None


class Library:
    """FBX files of one checkout, each read once."""

    def __init__(self, root):
        self.root, self.memo = root, {}

    def path(self, name):
        """A path, a path below the checkout or the plain name of a model (Prop_Bench)."""
        for p in (name, os.path.join(self.root, name)):
            if os.path.isfile(p) and p.lower().endswith(".fbx"):
                return os.path.abspath(p)
        if not hasattr(self, "index"):
            self.index = {}
            for d in ("Assets/Iwatsuki", "Assets/Game", "Assets/LookLab"):
                for dp, _, fs in os.walk(os.path.join(self.root, d)):
                    for f in sorted(fs):
                        if f.lower().endswith(".fbx"):
                            self.index.setdefault(f[:-4], os.path.join(dp, f))
        return self.index.get(os.path.basename(name)[:-4] if name.lower().endswith(".fbx") else name)

    def collider(self, name):
        """{"center", "size"} of a kit piece (Prop_Colliders.json) or None."""
        if not hasattr(self, "colliders"):
            import json
            f = os.path.join(self.root, "Assets/Iwatsuki/Art/Kit/Prop_Colliders.json")
            self.colliders = json.load(open(f, encoding="utf-8"))["colliders"] if os.path.exists(f) else {}
        return self.colliders.get(re.sub(r"\.fbx$", "", os.path.basename(name)))

    def load(self, name):
        path = self.path(name)
        if path is None:
            raise FileNotFoundError("no FBX '%s' in %s" % (name, self.root))
        if path in self.memo:
            return self.memo[path]
        before, mats = set(bpy.data.objects), set(bpy.data.materials)
        with quiet():
            bpy.ops.wm.fbx_import(filepath=path, import_colors="LINEAR", use_anim=False, ignore_leaf_bones=True)
        new = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()
        parts = []
        for o in new:
            if o.type != "MESH" or not len(o.data.polygons):
                continue
            me = o.data
            mw = o.matrix_world.copy()
            me["aq_slots"] = "|".join(s.material.name.split(".")[0] if s.material else "" for s in o.material_slots)
            for i, uv in enumerate(me.uv_layers):
                uv.name = "UV%d" % i
            parts.append(Part(re.sub(r"\.\d+$", "", o.name), me, mw, me["aq_slots"].split("|"), lod_of(o.name)))
        for o in new:
            bpy.data.objects.remove(o)
        for m in [m for m in bpy.data.materials if m not in mats]:
            bpy.data.materials.remove(m)
        for p in parts:                                                   # empty slots stay, the names are in aq_slots
            while len(p.mesh.materials) < len(p.slots):
                p.mesh.materials.append(None)
        self.memo[path] = parts
        return parts


def bounds(parts, matrix=Matrix()):
    pts = []
    for p in parts:
        n = len(p.mesh.vertices)
        a = np.empty(n * 3, np.float32)
        p.mesh.vertices.foreach_get("co", a)
        m = np.array(matrix @ p.matrix)
        a = a.reshape(n, 3) @ m[:3, :3].T + m[:3, 3]
        pts.append(np.stack([a.min(0), a.max(0)]))
    pts = np.stack(pts)
    return pts[:, 0].min(0), pts[:, 1].max(0)


def placed(pos=(0, 0, 0), facing=180.0, pitch=0.0, roll=0.0, scale=1.0):
    """Matrix of a model: pos in Unity metres (x east, y up, z north), facing = compass bearing of its front."""
    x, y, z = pos
    s = scale if isinstance(scale, (list, tuple)) else (scale,) * 3
    m = Matrix.Translation((x, z, y)) @ Matrix.Rotation(math.radians(180.0 - facing), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
    return m @ Matrix.Diagonal((s[0], s[2], s[1], 1.0))


def add_part(coll, part, matrix, shaders, lit, probe=None, swaps=None, name=None):
    import rigs
    ob = bpy.data.objects.new(name or part.name, part.mesh)
    ob.matrix_world = matrix @ part.matrix
    coll.objects.link(ob)
    for ms, slot in zip(ob.material_slots, part.slots):
        ms.link = "OBJECT"
        s = (swaps or {}).get(slot, slot)
        ms.material = shaders.get(s, lit) if s else None
    ob["iw_vc"] = 1.0 if any(a.name == "Col" for a in part.mesh.color_attributes) else 0.0
    ob["iw_town"] = [0.0, 0.0, 0.0]
    if probe is not None:
        rigs.tag_probe(ob, probe)
    return ob


def texel_layer(part, shaders, swaps=None):
    """Face attribute aq_texels for the uv rig: 0.5 = 512 texels per metre, one step of 0.166 = twice as many / half as many."""
    me = part.mesh
    if "aq_texels" in me.attributes or not me.uv_layers:
        return
    nl, nf = len(me.loops), len(me.polygons)
    uv = np.empty(nl * 2, np.float32)
    me.uv_layers[0].uv.foreach_get("vector", uv)
    uv = uv.reshape(nl, 2)
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tri, vtx, poly = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32), np.empty(nt, np.int32)
    me.loop_triangles.foreach_get("loops", tri)
    me.loop_triangles.foreach_get("vertices", vtx)
    me.loop_triangles.foreach_get("polygon_index", poly)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ np.array(part.matrix)[:3, :3].T
    a, b, c = (co[vtx[i::3]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    ua, ub, uc = (uv[tri[i::3]] for i in range(3))
    d1, d2 = ub - ua, uc - ua
    uva = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
    fa, fu = np.bincount(poly, area, nf), np.bincount(poly, uva, nf)
    mi = np.empty(nf, np.int32)
    me.polygons.foreach_get("material_index", mi)
    k = np.ones(len(part.slots) or 1)
    for i, s in enumerate(part.slots):
        _, e = shaders.reg.spec((swaps or {}).get(s, s), "day")
        img = shaders.tex.get((e or {}).get("albedo")) or shaders.tex.get((e or {}).get("normal"))
        t = (e or {}).get("tiling") or [1, 1]
        k[i] = math.sqrt(img.size[0] * img.size[1] * abs(t[0] * t[1])) if img else 0
    dens = np.sqrt(fu / np.maximum(fa, 1e-12)) * k[np.minimum(mi, len(k) - 1)]
    val = np.clip(0.5 + np.log2(np.maximum(dens, 1) / 512.0) / 6.0, 0, 1).astype(np.float32)
    at = me.attributes.new("aq_texels", "FLOAT", "FACE")
    at.data.foreach_set("value", val)
    part.mesh["aq_density"] = float(np.average(dens, weights=np.maximum(fa, 1e-9)))


# ================================================================================================ camera and render
def camera(scene, eye, target=None, fov=60.0, heading=None, pitch=0.0):
    """eye, target in Unity metres. Without a target: heading (compass bearing) and pitch (degrees up)."""
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("aq_cam", bpy.data.cameras.new("aq_cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.data.sensor_fit = "VERTICAL"
        cam.data.clip_start, cam.data.clip_end = 0.03, 3000.0
    e = Vector((eye[0], eye[2], eye[1]))
    d = Vector((target[0], target[2], target[1])) - e if target is not None else None
    if d is None:
        v = L.from_bearing(heading, pitch)
        d = Vector((v[0], v[2], v[1]))
    cam.location = e
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.angle_y = math.radians(fov)
    return cam


def setup(scene, res, samples, rig=None, threads=0, denoise=True):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = samples > 32
    c.adaptive_threshold = 0.02
    c.adaptive_min_samples = 16
    c.use_denoising = denoise
    if denoise:
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        c.denoising_prefilter = "FAST"
        c.denoising_quality = "HIGH"
    b = rig.bounces if rig else 2
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = max(b, 0), b, 0, 0, 0
    c.transparent_max_bounces = 24
    c.sample_clamp_direct = 0.0
    c.sample_clamp_indirect = 4.0
    c.caustics_reflective = c.caustics_refractive = False
    c.pixel_filter_type = "BLACKMAN_HARRIS"
    c.filter_width = 1.3
    c.use_light_tree = True
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = res[0], res[1], 100
    r.use_persistent_data = True
    r.film_transparent = False
    if threads:
        r.threads_mode, r.threads = "FIXED", threads
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    im = r.image_settings
    im.file_format, im.color_mode, im.color_depth, im.exr_codec = "OPEN_EXR", "RGB", "32", "NONE"


def render(scene, tmp):
    """One picture as numbers of the frame buffer: rows from the top, rgb, float, not clipped."""
    scene.render.filepath = tmp
    with quiet():
        bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * img.channels, np.float32)
    img.pixels.foreach_get(a)
    ch = img.channels
    bpy.data.images.remove(img)
    os.remove(tmp)
    return np.nan_to_num(a.reshape(h, w, ch)[::-1, :, :3])


def decode(a, rig):
    a = np.maximum(a, 0)
    return a if rig is None or rig.gammaspace else a ** (1 / L.G)


# ================================================================================================ the game's filter
def bloom(a, intensity=3.26, threshold=1.0, knee=0.5, diffusion=7.0):
    """Post Processing v2 bloom of a gamma picture (the numbers of the look profile): soft threshold, pyramid of half sizes, tent upsampling."""
    from scipy.ndimage import zoom
    h, w = a.shape[:2]
    br = a.max(-1, keepdims=True)
    k = threshold * knee + 1e-5
    rq = np.clip(br - (threshold - k), 0, 2 * k)
    rq = rq * rq / (4 * k)
    src = a * np.maximum(rq, br - threshold) / np.maximum(br, 1e-4)
    if src.max() <= 0:
        return a
    def down(x):
        x = x[: x.shape[0] // 2 * 2, : x.shape[1] // 2 * 2]
        x = (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4
        p = np.pad(x, ((1, 1), (1, 1), (0, 0)), "edge")
        return (4 * p[1:-1, 1:-1] + 2 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) + p[:-2, :-2] + p[2:, :-2] + p[:-2, 2:] + p[2:, 2:]) / 16
    s = math.log2(max(w, h) / 2 if False else max(w // 2, h // 2)) + min(diffusion, 10) - 10
    n = max(1, int(s))
    scale = 0.5 + s - int(s)
    lv = [down(src)]
    for _ in range(n - 1):
        if min(lv[-1].shape[:2]) < 4:
            break
        lv.append(down(lv[-1]))
    def up(x, shape):
        y = np.linspace(0, x.shape[0], shape[0], endpoint=False) + 0.5 * x.shape[0] / shape[0] - 0.5
        z = np.linspace(0, x.shape[1], shape[1], endpoint=False) + 0.5 * x.shape[1] / shape[1] - 0.5
        def at(yy, zz):
            yy, zz = np.clip(yy, 0, x.shape[0] - 1), np.clip(zz, 0, x.shape[1] - 1)
            y0, z0 = np.floor(yy).astype(int), np.floor(zz).astype(int)
            y1, z1 = np.minimum(y0 + 1, x.shape[0] - 1), np.minimum(z0 + 1, x.shape[1] - 1)
            fy, fz = (yy - y0)[:, None, None], (zz - z0)[None, :, None]
            return (x[y0][:, z0] * (1 - fz) + x[y0][:, z1] * fz) * (1 - fy) + (x[y1][:, z0] * (1 - fz) + x[y1][:, z1] * fz) * fy
        o = scale / 2
        return (at(y - o, z - o) + at(y - o, z + o) + at(y + o, z - o) + at(y + o, z + o)) / 4
    acc = lv[-1]
    for q in reversed(lv[:-1]):
        acc = q + up(acc, q.shape)
    return a + up(acc, a.shape).astype(np.float32) * (2 ** (intensity / 10) - 1)


_ftf = None


def filtered(a, rig, frame=0):
    """The picture as the player sees it: bloom, then the recipe with the state and gain of the time of day. Returns 8 bit."""
    global _ftf
    if _ftf is None:
        sys.path.insert(0, os.path.join(REPO, "Tools"))
        import ftf_reference as _f
        _ftf = _f
    return _ftf.render(bloom(a).astype(np.float32), state="WalkingDark" if rig is not None and rig.time == "night" else "WalkingLit", frame=frame)


def save_png(a, path):
    """Whole file or nothing."""
    from PIL import Image
    if a.dtype != np.uint8:
        a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    Image.fromarray(a).save(tmp, "PNG", compress_level=4)
    os.replace(tmp, path)


def peak_mb():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
