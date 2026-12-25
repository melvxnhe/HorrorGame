"""assetlib.py - props to the level of the best released games, from code: model, bake, wear, levels of detail, texture set, registry.

One file per asset family; copy assetlib_example.py (an outdoor electricity cabinet) and read it beside this page.
  nice -n 10 /home/user/bpyvenv/bin/python Tools/world/blender/<family>_build.py            (Blender 5.3 as a module, no window, no GPU; always the same result)

HOW IT GOES
  1  build(q) makes the shape ONCE for all levels: q.hi True = high-poly for the bake, q.lod 0 / 1 / 2 = what the game draws. q.seg(8, 3, 2, 1) picks the segments of
     high, LOD0, LOD1, LOD2; `if q.upto(0):` = high-poly and LOD0 only. q.add("door", piece) puts a piece into a bake group: the low-poly of a group only sees the
     high-poly of the same group, so bolts never print themselves on the door behind them. Every group needs both.
  2  STACK is a list of layers: first what each part is made of (material keys: "paint", "galv"), then what happened to it, in the order it happened.
  3  make(...) unwraps LOD0, bakes, paints, writes the textures, the FBX and the registry entry, and prints the checks. Look at the pictures, change, again.

    import assetlib as A
    from assetlib import G, L, at

    def bin_(q):                                                                    # metres, Z up, front to -Y, middle of the foot at 0
        body = G.lathe([(0.17, 0.02), (0.19, 0.60), (0.186, 0.604), (0.18, 0.60)], q.seg(96, 24, 12, 8), "paint")
        q.add("body", body)
        q.add("rim", G.pipe([(x, y, 0.60) for x, y in G.circle(0.19, q.seg(96, 24, 12, 8))], 0.006, q.seg(24, 8, 6, 4), mat="paint", closed=True))
        if q.upto(1):
            b = G.bolt(0.008, "hex", hi=q.hi)                                       # made on the XY plane, Z away from the wall ...
            q.add("bolt", b.array([at((0.185 * x, 0.185 * y, 0.5), (x, y, 0)) for x, y in G.circle(1, 6)], share=True))   # ... at() puts it on the wall
        q.add("foot", G.box((0.36, 0.36, 0.02), (0, 0, 0.01), 0.004, q.seg(4, 1, 1, 0), "rubber"))

    STACK = [
        L.enamel("paint", (0.30, 0.38, 0.33), gloss=0.6, age=0.6),
        L.metal("steel", "stainless"), L.rubber("rubber"),
        L.dents("paint", [((0.0, -0.18, 0.3), 0.06, 0.003)]),
        L.chips("paint", amount=0.45), L.rust("paint", 0.3), L.streaks("rust"),
        L.scratches("paint", 200), L.rain(strength=0.4), L.splash(0.3), L.dust(0.5), L.corners(0.3)]

    A.make("Prop_TrashBin", "yard", bin_, STACK, size=1024)                          # -> Art/Kit/Prop_TrashBin.fbx, Art/Textures/Asset_TrashBin/, materials/asset_yard.json

MODELLING (asset_geo.py, here G)                     all return a Piece; sizes in metres
  box(size, at, r, seg)          rounded box             prism / plate(outline, t, holes, r)  any outline with holes   pan(w, h, path)   pressed fields, trays, lids, frames
  folded(w, h, depth, t, r)      sheet-metal door        frame(w, h, bar, depth)   loft(rings)   lathe(profile)   sweep(outline, path)   pipe(path, r, bend)   tube_ring
  fillet, resample, hang(a, b, sag), circle, rect, arc   paths and outlines        letters(text, size, depth, font)   raised writing
  bolt(d, kind), washer, head, weld(path), hinge, louvre, grid_wire               hardware; hi=q.hi gives threads, slots, scales
  cloth(w, h, pins, sag)         really hung cloth       row(n, step, jitter)      small seeded irregularity
  Piece: .move .rot .scale .mirror .tf(at()) .array(places, share)  .bevel(r, seg, where) .cut(other) .subdiv(n) .thick(t) .fine(d).displace(f) .dent .bend(f)
         .mat(key, where) .label(tag) .texels(k, where) .drop(where) .clean()     where(c, n): middles and normals of the faces -> bool
BAKE (asset_bake.py, here K)     unwrap, bake_set (normal, position, corners, open sky, gaps, curvature, material shares), uv_from, decimate, check
WEAR (asset_wear.py, here L)     materials: enamel zinc metal plastic rubber concrete stone wood ceramic leather velvet cloth paper glass plain
  wear: chips rust streaks rain dust splash fingers scratches scuffs dents moss       prints: sign sticker (lifted corner, torn, bleached)      glow corners tune
  own layers: a function f(s) that uses s.noise, s.edge, s.dist, s.cells, s.runs, s.strokes, s.project and writes with s.put(mask, colour, smoothness, metallic, height)
WHAT COMES OUT   Asset_<Set>_Color.png (sRGB; alpha = cut-out or glass), _Normal.png (OpenGL, tangents as Unity makes them), _Mask.png (linear: R metallic, G corners, B where dirt
  gathers: the shader adds more there from instance to instance, A smoothness), _Emission.png. The colour picture is complete without the shader's dirt.
LEVELS IN A WORLD CHUNK (poles, wall sections, road pieces; WORLD.md "Levels of detail in a chunk")   objs = lod_group("Streets_Poles_017", [near, mid, far], collider=low)
  gives one empty per thing with the meshes Streets_Poles_017_LOD0, _LOD1, _LOD2 and _COL under it; add objs to the list for wlib.export_fbx. The builder makes the rest: switch
  distances (LodRows in IwWorldBuilder.Lods.cs), lightmap at full, half and a quarter of the texels, collider from _COL (never drawn; its material = footstep sound), else from LOD0.
  Kit pieces (Prop_*) need no empty: make() names their levels, the builder switches them by their height in the picture.
BAKE CACHE   the last bake of every asset, /tmp/assetlib_cache_<work tree> (ASSETLIB_CACHE), together at most 300 MB (ASSETLIB_CACHE_MB): paint again without baking again.
RULES THAT SAVE TIME
  - LOD0 of a thing one stands beside: 3 to 10 k triangles. Bevels on LOD0 with 1 or 2 segments, on LOD1 none; everything under 2 mm only in the high-poly.
  - 1 px = 1 mm (1000 px per metre) holds at 0.5 m together with the detail map of the shader. The report prints what you get; .texels(0.5) on backs and undersides,
    share=True for bolts, one set for several small objects (make_set) buy more.
  - cage = how far the high-poly stands out over LOD0, depth = how deep it lies below. A warning tells how many pixels found nothing.
  - Overdone wear is the mark of an amateur: start with half of what you think. Contrast in smoothness carries more than colour.
  - No metal in the evening scenes gets light from reflection probes; the shader gives it the mirrored sky. Weathered zinc is 0.4 to 0.6 metallic, not 1.
TIMES   alone on 4 cores: see TIMES at the end of assetlib_example.py. --size 512 while you work on the shape, the full size at the end.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib  # noqa: E402
import asset_bake as K  # noqa: E402
import asset_detail  # noqa: E402
import asset_geo as G  # noqa: E402
import asset_wear as L  # noqa: E402
from asset_bake import note  # noqa: E402,F401
from asset_geo import Piece, Quality, at  # noqa: E402,F401

REPO = wlib.REPO
TEX = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
FONT = os.path.join(REPO, "Assets", "Game", "Fonts", "BIZUDPGothic-Bold.ttf")
FONT_REGULAR = os.path.join(REPO, "Assets", "Game", "Fonts", "BIZUDPGothic-Regular.ttf")
BITS = {"Color": 8, "Normal": 8, "Mask": 8, "Emission": 4}                          # bits per pixel as Unity compresses them (IwImportRules): BC7, BC5, BC7, DXT1


def start():
    """Empty scene. Call it once per asset."""
    wlib.reset_scene()
    G.MATS.clear(); G.TAGS[:] = [""]; G.GROUPS.clear()
    G._count.update(chart=0, share=0)


def shapes(build, lods=(0, 1, 2)):
    """Runs a build function for the high-poly and the LODs: (Piece, [Piece, ...])."""
    out = []
    for lod in (-1,) + tuple(lods):
        q = Quality(lod)
        build(q)
        out.append(q.piece())
    return out[0], out[1:]


def _png(path, a):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, optimize=True)


def save_set(name, s, folder=None, alpha=False, sizes=None):
    """Writes the pictures of a painted Surf. sizes = {"Mask": 1024}: a smaller picture where nobody sees the difference. Returns {kind: path}, megabytes.
    The colour picture is called _ColorMark.png when its alpha says where the detail map stays away and what glows (stickers, prints, chrome, glaze); it costs nothing more."""
    B = s.B
    folder = folder or os.path.join(TEX, "Asset_" + name)
    v = s.v
    r = np.random.default_rng(5)
    n = s.normal() * 0.5 + 0.5
    n = n + (r.random(n.shape) - 0.5) / 255.0 * (n != 0.5)                           # long flat waves would show steps of 1/255
    marks = None if alpha or not ((s.fine < 0.98).any() or s.mark.any()) else 0.5 * (1 + s.fine * (1 - s.mark) - s.mark)       # 1 plain, 0.5 without the detail map, 0 glows / throws light back
    colour = "ColorMark" if marks is not None else "Color"
    pics = {colour: K.fill(s.img(np.concatenate([s.col, (s.alpha if alpha else marks)[:, None]], 1) if alpha or marks is not None else s.col), v), "Normal": n,
            "Mask": K.fill(s.img(np.stack([s.met, np.clip(s.ao * (0.55 + 0.45 * s.cav), 0, 1), np.clip(s.dirt, 0, 1), s.smo], 1)), v)}
    if s.emi is not None:
        pics["Emission"] = K.fill(s.img(s.emi), v)
    out, mb = {}, 0.0
    for k, a in pics.items():
        kind = "Color" if k == "ColorMark" else k
        want = (sizes or {}).get(kind, B.size)
        while a.shape[0] > want:
            a = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
        if k == "Normal":
            q = a * 2 - 1
            a = q / np.maximum(np.linalg.norm(q, axis=2, keepdims=True), 1e-6) * 0.5 + 0.5
        out[kind] = os.path.join(folder, "Asset_%s_%s.png" % (name, k))
        _png(out[kind], a)
        if kind == "Color":                                                          # the other name of an earlier run
            old = os.path.join(folder, "Asset_%s_%s.png" % (name, "Color" if k == "ColorMark" else "ColorMark"))
            for f in (old, old + ".meta"):
                if os.path.exists(f):
                    os.remove(f)
        m = a.shape[0] ** 2 * BITS[kind] / 8 * 4 / 3 / 1048576
        mb += m
        note("%-9s %4d px  %.2f MB in the game" % (k, a.shape[0], m))
    note("set Asset_%s: %.2f MB in the game" % (name, mb))
    return out, mb


def rel(p):
    return os.path.relpath(p, REPO).replace("\\", "/")


def register(family, entries):
    """Merges {"IW_Name": {...}} into Tools/world/materials/asset_<family>.json (one file per family, so families never collide)."""
    p = os.path.join(wlib.MAT_DIR, "asset_%s.json" % family)
    d = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
    d.update(entries)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    return p


def cafe_room():
    """The guest room as a box in the world, for things in the cafe (from the registry of the cafe itself)."""
    with open(os.path.join(wlib.MAT_DIR, "cafe.json"), encoding="utf-8") as f:
        d = json.load(f)
    pr = next(e["props"] for e in d.values() if isinstance(e, dict) and "_RoomCentre" in (e.get("props") or {}))
    return {k: pr[k] for k in ("_RoomCentre", "_RoomHalf", "_RoomAxis", "_MirrorFullAt")}


def entry(pics, detail=None, vary=0.35, cutout=False, surface=None, emission=None, props=None, keywords=(), size=2048, density=1000.0, room=False, sheen=0.0, sheen_colour=(1, 1, 1),
          retro=0.0, glow=None):
    """Registry entry of a texture set for the shader Iwatsuki/Asset. detail = "Paint", "Plastic", "Stone", "Metal", "Fabric" (asset_detail.py) or None; size and density
    (pixels per metre) give its scale. vary = how much more dirt some instances get: 0 for everything that moves. See-through glass is a slot of its own: slots=.
    room = a thing in the cafe: mirrors its room and its lamps (vary is off then). sheen 0-2 = cloth and velvet, only where the set is rough. retro = film of traffic signs (layer L.film says
    where), 2 is a good start. glow = (r, g, b): prints marked with L.lit shine in their own colours times this; an _Emission picture of L.glow needs emission instead."""
    pr, kw = {}, list(keywords)
    if room:
        pr.update(cafe_room())
        kw.append("IW_ROOM")
    if sheen:
        pr.update(_Sheen=sheen, _SheenColor=list(sheen_colour))
        kw.append("IW_SHEEN")
    if retro:
        pr["_Retro"] = retro
        kw.append("IW_RETRO")
    if glow is not None:
        emission = list(glow)
        kw.append("IW_GLOW_PRINT")
    if "Emission" in pics and emission is None:
        emission = [1.0, 1.0, 1.0]
    if (retro or glow is not None) and not pics["Color"].endswith("Mark.png"):
        note("WARN retro / glow, but nothing in the set is marked: L.film(part) or L.lit(part) is missing")
    if vary > 0 and not room:
        pr.update(_DirtVary=vary, _TownNoise="Assets/Iwatsuki/Art/Textures/Town/Town_Noise.png")
        kw.append("IW_DIRT_WORLD")
    if detail:
        pr.update(_DetailMap="Assets/Iwatsuki/Art/Textures/Asset_Detail/Asset_Detail_%s_Pack.png" % detail, _DetailTiling=repeats(detail, size, density))
        kw.append("IW_DETAIL")
    pr.update(props or {})
    e = {"color": [1.0, 1.0, 1.0], "albedo": rel(pics["Color"]), "normal": rel(pics["Normal"]), "mask": rel(pics["Mask"]), "smoothness": 1.0, "metallic": 1.0, "emission": emission,
         "emissionTex": rel(pics["Emission"]) if "Emission" in pics else None, "tiling": [1.0, 1.0], "cutout": cutout, "night_only_emission": False, "shader": "Iwatsuki/Asset",
         "props": pr, "keywords": kw}
    if surface:
        e["surface"] = surface
    return e


def repeats(detail, size, density):
    """How often a detail map fits into a texture set."""
    return round(size / density / asset_detail.TILE[detail], 1)


def label(w, h, draw, ppm=8):
    """A print w x h metres drawn with Pillow: draw(d, mm, font) gets the ImageDraw, mm(x) = pixels of x millimetres, font(size in mm, bold=True). Returns the
    picture for L.sticker / L.sign (RGBA, see-through where nothing is drawn)."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (int(w * 1000 * ppm), int(h * 1000 * ppm)), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), lambda x: int(round(x * ppm)), lambda mm, bold=True: ImageFont.truetype(FONT if bold else FONT_REGULAR, int(mm * ppm)))
    return np.asarray(im, np.float32) / 255.0


def dress(ob, slots, base):
    """Puts the Unity materials on a finished object: every material key goes to slots[key] or to `base`; unused slots go."""
    me = ob.data
    keys = [m.name[4:] if m and m.name.startswith("key_") else "" for m in me.materials]
    idx = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", idx)
    want = [slots.get(k, base) for k in keys]
    use = []
    for i in np.unique(idx):
        if want[i] not in use:
            use.append(want[i])
    me.materials.clear()
    for n in use:
        me.materials.append(bpy.data.materials.get(n) or wlib.mat(n, (0.6, 0.6, 0.6)))
    me.polygons.foreach_set("material_index", np.array([use.index(want[i]) for i in idx], np.int32))
    for k in ("ch", "tag", "sk", "inst", "grp", "dn", "si"):
        a = me.attributes.get(k)
        if a is not None:
            me.attributes.remove(a)
    return ob


def lod_group(name, levels, collider=None):
    """A thing with levels of detail inside a world chunk: one empty `name` and under it name_LOD0, name_LOD1, ... (levels: objects, near first, each at its true place in the
    town) and name_COL (collider: a low closed object or None). The name begins with the name of the chunk. Returns the objects for wlib.export_fbx. The rule: IwWorldBuilder.Lods.cs."""
    assert len(levels) > 1, "%s: a thing without levels needs no group" % name
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    tris = [wlib.tri_count([o]) for o in levels]
    assert all(a > b for a, b in zip(tris, tris[1:])), "%s: every level needs fewer triangles than the one before: %s" % (name, tris)
    out = [e]
    for o, n in [(o, "%s_LOD%d" % (name, i)) for i, o in enumerate(levels)] + ([(collider, name + "_COL")] if collider else []):
        o.name = n
        o.data.name = n if o.data.users == 1 else o.data.name                       # things of one kind may share their mesh
        assert o.name == n and e.name == name, "the name %s is taken" % n
        m = o.matrix_world.copy()
        o.parent = e
        o.matrix_world = m
        out.append(o)
    bpy.context.view_layer.update()
    box = [np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in levels]
    size = np.ptp(box[0], axis=0).max()
    for o, b in zip(levels[1:], box[1:]):
        off = max(abs(b.min(0) - box[0].min(0)).max(), abs(b.max(0) - box[0].max(0)).max())
        if off > max(0.05, 0.05 * size):
            note("WARN %s reaches %.2f m further or less far than LOD0" % (o.name, off))
    return out


def make(name, family, build, stack, size=1024, lods=(0, 1, 2), set_name=None, out=None, slots=None, seed=1, detail="Paint", cage=0.004, depth=0.03, ground=True,
         alpha=False, sizes=None, vary=0.35, spp=(6, 24), entries=None, fbx=None, cutout=False, look=None):
    """One asset from start to end. out = folder: everything goes there and nothing into the project (samples, tests). slots = {"glass": "IW_..."}: keys with a
    material of their own. look = more for entry(): dict(room=True), dict(sheen=0.8), dict(retro=2), dict(glow=(1, 0.95, 0.8)). Returns a dict with objects, bakes, surf, pictures."""
    return make_set(set_name or name.replace("Prop_", ""), family, {name: (build, (0, 0, 0))}, stack, size, lods, out, slots, seed, detail, cage, depth, ground, alpha, sizes, vary, spp, entries, fbx, cutout, look)


def make_set(set_name, family, objects, stack, size=2048, lods=(0, 1, 2), out=None, slots=None, seed=1, detail="Paint", cage=0.004, depth=0.03, ground=True, alpha=False,
             sizes=None, vary=0.35, spp=(6, 24), entries=None, fbx=None, cutout=False, look=None):
    """Several objects on one texture set: objects = {"Prop_A": (build, (x, y, z)), ...}, the place is where it stands during the bake (apart from the others).
    Each becomes its own FBX with LODs around its own origin."""
    t0 = time.time()
    start()
    T = {}
    hi, low = [], [[] for _ in lods]
    for i, (name, (build, pos)) in enumerate(objects.items()):
        def placed(q, build=build, pos=pos, name=name):
            build(q)
            if len(objects) > 1:
                for p in q.parts:
                    p.grp[:] = [G.intern(G.GROUPS, name + ":" + G.GROUPS[g]) for g in p.grp]
                    p.move(*pos)
        a, b = shapes(placed, lods)
        hi.append(a)
        for j, p in enumerate(b):
            low[j].append((name, pos, p))
    T["shape"] = time.time() - t0
    joined = Piece.join([p for _, _, p in low[0]])
    l0 = joined.to_object("LOW")
    dens = K.unwrap(l0, size)
    t = time.time()
    B = K.bake_set(l0, Piece.join(hi), size, cage, depth, ground, spp, name=set_name)
    T["bake"] = time.time() - t
    t = time.time()
    s = L.paint(B, stack, seed)
    T["paint"] = time.time() - t
    t = time.time()
    folder = os.path.join(out, "Asset_" + set_name) if out else None
    pics, mb = save_set(set_name, s, folder, alpha, sizes)
    T["save"] = time.time() - t
    base = "IW_Asset_" + set_name
    slots = slots or {}
    faults, result = [], {}
    owner = np.concatenate([np.full(len(p.fn), i) for i, (_, _, p) in enumerate(low[0])])
    tri_owner = _owner_of(l0, joined, owner)
    for i, (name, (build, pos)) in enumerate(objects.items()):
        obs = []
        o0 = K.split_faces(l0, tri_owner == i, name + "_LOD0")
        obs.append(o0)
        for j in range(1, len(lods)):
            p = low[j][i][2]
            obs.append(K.uv_from(p.to_object("%s_LOD%d" % (name, lods[j])), o0))
        for o in obs:
            _shift(o, pos)
            o.data.name = o.name
        faults += K.check(obs, size)
        for o in obs:
            dress(o, slots, base)
        if len(obs) == 1:
            o0.name = o0.data.name = name
        path = (fbx or {}).get(name) or (os.path.join(out, name + ".fbx") if out else os.path.join(wlib.KIT_DIR, name + ".fbx"))
        wlib.export_fbx(path, obs)
        note("%s: %s triangles, %d KB" % (rel(path) if not out else path, " / ".join(str(wlib.tri_count([o])) for o in obs), os.path.getsize(path) // 1024))
        result[name] = obs
    bpy.data.objects.remove(l0)
    e = {base: entry(pics, detail, vary, cutout, size=size, density=dens, **(look or {}))}
    e.update(entries or {})
    if out:
        with open(os.path.join(out, "asset_%s.json" % family), "w", encoding="utf-8") as f:
            json.dump(e, f, indent=1, ensure_ascii=False)
    else:
        register(family, e)
    note("done in %.0f s (%s); %.0f px per metre; %s" % (time.time() - t0, ", ".join("%s %.0f" % kv for kv in T.items()), dens, "PASS" if not faults else "%d FAULTS" % len(faults)))
    return dict(objects=result, bakes=B, surf=s, pics=pics, mb=mb, faults=faults, density=dens, times=T, base=base, entry=e[base])


def _owner_of(ob, piece, owner):
    """Which object each triangle came from (by the position in the joined piece: bake groups are named per object)."""
    grp = K._face(ob.data, "grp")
    by = {int(g): int(o) for g, o in zip(piece.grp, owner)}
    return np.array([by[int(g)] for g in grp])


def _shift(ob, pos):
    if any(pos):
        me = ob.data
        nor = K._get(me.corner_normals, "vector", len(me.loops), d=3)
        co = K._get(me.vertices, "co", len(me.vertices), d=3) - np.array(pos, np.float32)
        me.vertices.foreach_set("co", co.ravel())
        me.normals_split_custom_set(nor)


# ==================================================================================================== a quick look (the real pictures come from Tools/world/studio)
def preview_material(name, pics, props=None):
    """Cycles material that shows a texture set as the shader Iwatsuki/Asset does, detail map included."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    lk, props = nt.links.new, props or {}

    def N(kind, *ins, **kw):
        n = nt.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        for i, v in enumerate(ins):
            if v is not None:
                if hasattr(v, "is_output"):
                    lk(v, n.inputs[i])
                else:
                    n.inputs[i].default_value = v
        return n

    def tex(path, data, vec=None):
        t = N("TexImage")
        t.image = bpy.data.images.load(path, check_existing=False)
        t.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        t.image.alpha_mode = "CHANNEL_PACKED"
        if vec:
            lk(vec, t.inputs[0])
        return t
    math_ = lambda op, a, b=None, c=None: N("Math", a, b, c, operation=op).outputs[0]  # noqa: E731
    out, b = N("OutputMaterial"), N("BsdfPrincipled")
    lk(b.outputs[0], out.inputs[0])
    c, n, k = tex(pics["Color"], False), tex(pics["Normal"], True), tex(pics["Mask"], True)
    colour, smooth, normal = c.outputs[0], k.outputs[1], n.outputs[0]
    if props.get("_DetailMap"):
        uv = N("TexCoord").outputs["UV"]
        sc = N("VectorMath", uv, operation="SCALE")
        sc.inputs["Scale"].default_value = props.get("_DetailTiling", 16.0)
        d = tex(os.path.join(REPO, props["_DetailMap"]), True, sc.outputs[0])
        dn, dc, ds = props.get("_DetailNormal", 1.0), props.get("_DetailColour", 0.2), props.get("_DetailSmooth", 0.35)
        p, q = N("SeparateColor", d.outputs[0]).outputs, N("SeparateColor", normal).outputs
        keep = math_("MAXIMUM", math_("SUBTRACT", math_("MULTIPLY", c.outputs[1], 2.0), 1.0), 0.0) if pics["Color"].endswith("Mark.png") else 1.0
        half = lambda x, s_: math_("MULTIPLY", math_("MULTIPLY", math_("SUBTRACT", x, 0.5), s_), keep)  # noqa: E731
        normal = N("CombineColor", math_("ADD", q[0], half(d.outputs[1], dn)), math_("ADD", q[1], half(p[1], dn)), q[2]).outputs[0]
        smooth = math_("ADD", smooth, math_("MULTIPLY", half(p[2], 2 * ds), math_("ADD", 0.3, smooth)), )
        g = math_("POWER", math_("ADD", 1.0, half(p[0], 2 * dc)), 2.2)
        colour = N("VectorMath", colour, N("CombineXYZ", g, g, g).outputs[0], operation="MULTIPLY").outputs[0]
    sp = N("SeparateColor", k.outputs[0])
    b.inputs["Specular IOR Level"].default_value = 0.5
    lk(colour, b.inputs["Base Color"])
    lk(sp.outputs[0], b.inputs["Metallic"])
    lk(math_("SUBTRACT", 1.0, math_("MINIMUM", math_("MAXIMUM", smooth, 0.0), 0.97)), b.inputs["Roughness"])
    nm = N("NormalMap")
    lk(normal, nm.inputs["Color"]); lk(nm.outputs[0], b.inputs["Normal"])
    if "Emission" in pics:
        lk(tex(pics["Emission"], False).outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1.0
    return m


def preview(result, folder, shots, res=(1600, 900), spp=48, sun=(34, 48), hazy=0.2, lod=0, extra=None):
    """Renders the finished objects in Cycles: shots = {"name": (eye, target, fov)}. Afternoon sun from the left front, houses and sky to mirror, a wall behind.
    hazy 0 clear - 1 overcast. lod = which level is shown. The pictures in the light of the game come from Tools/world/studio."""
    from mathutils import Vector
    s = bpy.context.scene
    for o in list(s.objects):
        o.hide_render = True
    preview_material(result["base"], result["pics"], result["entry"]["props"])
    for obs in result["objects"].values():
        obs[min(lod, len(obs) - 1)].hide_render = False
    tmp = []

    def stuff(piece, colour, rough=0.9, bump=0.0, name="stage"):
        o = piece.to_object(name)
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        tc, no, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMixRGB")
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 90.0, 8.0
        ramp.inputs[1].default_value, ramp.inputs[2].default_value = [(*[c * k for c in colour], 1) for k in (0.65, 1.35)]
        nt.links.new(tc.outputs["Object"], no.inputs[0]); nt.links.new(no.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        if bump:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Distance"].default_value = bump
            nt.links.new(no.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
        o.data.materials.clear(); o.data.materials.append(m)
        tmp.append(o)
        return o
    stuff(G.box((40, 40, 0.1), (0, 0, -0.05), mat="g"), (0.085, 0.083, 0.08), 0.92, 0.004)
    stuff(G.box((14, 0.12, 2.0), (0, 0.75, 1.0), mat="g"), (0.30, 0.29, 0.27), 0.9, 0.003)
    for x, y, z, c in ((-9, -14, 6, (0.34, 0.31, 0.27)), (3, -16, 7, (0.16, 0.15, 0.15)), (13, -12, 5, (0.42, 0.41, 0.38)), (-15, 0, 6, (0.24, 0.22, 0.21))):
        stuff(G.box((8, 6, z), (x, y, z / 2), mat="g"), c)
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc, sep, ramp, no, mixn = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB", "TexNoise", "MixRGB"))
    bg, ow = nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.62, 0.62, 0.60, 1)
    cr.elements[1].position, cr.elements[1].color = 0.75, (0.17 + 0.35 * hazy, 0.29 + 0.27 * hazy, 0.52 + 0.10 * hazy, 1)
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 2.2, 7.0
    mixn.blend_type = "ADD"
    cl = nt.nodes.new("ShaderNodeMapRange")
    cl.inputs["From Min"].default_value, cl.inputs["From Max"].default_value, cl.inputs["To Max"].default_value = 0.48, 0.72, 0.8
    mixn.inputs[2].default_value = (0.55, 0.54, 0.52, 1)
    for a, b in ((tc.outputs["Generated"], sep.inputs[0]), (sep.outputs[2], ramp.inputs[0]), (tc.outputs["Generated"], no.inputs[0]), (no.outputs[0], cl.inputs[0]), (cl.outputs[0], mixn.inputs[0]),
                 (ramp.outputs[0], mixn.inputs[1]), (mixn.outputs[0], bg.inputs[0]), (bg.outputs[0], ow.inputs[0])):
        nt.links.new(a, b)
    bg.inputs[1].default_value = 0.62 + 0.25 * hazy
    la = bpy.data.lights.new("sun", "SUN")
    la.energy, la.angle, la.color = 3.6 * (1 - 0.75 * hazy), math.radians(0.6 + 8 * hazy), (1.0, 0.93, 0.83)
    lo = bpy.data.objects.new("sun", la)
    s.collection.objects.link(lo)
    lo.rotation_euler = Vector((math.sin(math.radians(sun[1])) * math.cos(math.radians(sun[0])), math.cos(math.radians(sun[1])) * math.cos(math.radians(sun[0])), -math.sin(math.radians(sun[0])))).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.use_adaptive_sampling = spp, True, 5, True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = res[0], res[1], 100
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 0.02
    for name, (eye, tgt, fov) in shots.items():
        cam.location = eye
        cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.angle = math.radians(fov)
        s.render.filepath = os.path.join(folder, name + ".png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        note("picture %s %.0f s" % (s.render.filepath, time.time() - t))
    for o in tmp + [cam, lo]:
        bpy.data.objects.remove(o)
