# bike_card.py  -  side pictures of the town's own bicycle (Assets/Iwatsuki/Art/Kit/Prop_Bicycle.fbx) for the rows of the bike parks at
# Higashi-Iwatsuki (StationBuilder.Higashi.Plaza.cs, HBikePark; DECISIONS FR-484): 1024 x 512, two by two, four frame colours, alpha = outline.
# One bicycle is then two triangles a side plus basket, handlebar and saddle instead of 1966 triangles.
#   /home/user/bpyvenv/bin/python Tools/world/station/bike_card.py [out.png]          (Cycles on the CPU, about half a minute)
# Cell: 1.92 m long (front wheel left), 1.15 m high from the ground. The FBX is ours (Tools/world/blender), no external file.
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FBX = os.path.join(ROOT, "Assets/Iwatsuki/Art/Kit/Prop_Bicycle.fbx")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "Assets/Iwatsuki/Station/Art/BikeCards.png")
LEN, HIGH, W, H, SS = 1.92, 1.15, 512, 256, 2
FRAMES = [(0.62, 0.63, 0.64), (0.10, 0.11, 0.13), (0.42, 0.07, 0.07), (0.10, 0.28, 0.30)]
COLOUR = {"IW_Prop_Rubber": (0.055, 0.055, 0.06), "IW_Prop_Chrome": (0.56, 0.57, 0.58), "IW_Prop_PlasticBlack": (0.075, 0.075, 0.08), "IW_Prop_Basket": (0.40, 0.41, 0.42)}


def flat(name, rgb, wire=False):
    """The colour with a soft light from above in it (no lamp): the scene's own light comes on top. wire: a basket of wires 4.5 cm apart."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    geo = t.nodes.new("ShaderNodeNewGeometry"); sep = t.nodes.new("ShaderNodeSeparateXYZ"); ramp = t.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = -1.0, 1.0
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.55, 1.15
    mul = t.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; mul.inputs[0].default_value = rgb
    em = t.nodes.new("ShaderNodeEmission"); out = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(geo.outputs["Normal"], sep.inputs[0]); t.links.new(sep.outputs["Z"], ramp.inputs["Value"]); t.links.new(ramp.outputs["Result"], mul.inputs["Scale"])
    t.links.new(mul.outputs["Vector"], em.inputs["Color"]); t.links.new(em.outputs[0], out.inputs["Surface"])
    if not wire: return m
    pos = t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(geo.outputs["Position"], pos.inputs[0]); line = []
    for axis in "YZ":
        w = t.nodes.new("ShaderNodeMath"); w.operation = "PINGPONG"; w.inputs[1].default_value = 0.0225; t.links.new(pos.outputs[axis], w.inputs[0])
        c = t.nodes.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = 0.0065; t.links.new(w.outputs[0], c.inputs[0]); line.append(c)
    both = t.nodes.new("ShaderNodeMath"); both.operation = "MAXIMUM"; t.links.new(line[0].outputs[0], both.inputs[0]); t.links.new(line[1].outputs[0], both.inputs[1])
    mix = t.nodes.new("ShaderNodeMixShader"); t.links.new(both.outputs[0], mix.inputs[0]); t.links.new(t.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    t.links.new(em.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=FBX)
    bikes = [o for o in bpy.data.objects if o.type == "MESH"]
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
    sc.render.film_transparent = True; sc.view_settings.view_transform = "Raw"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W * SS, H * SS, 100
    sc.render.pixel_aspect_x = 1.0; sc.render.pixel_aspect_y = (HIGH / H) / (LEN / W)
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    cam = bpy.data.cameras.new("side"); cam.type = "ORTHO"; cam.sensor_fit = "HORIZONTAL"; cam.ortho_scale = LEN
    co = bpy.data.objects.new("side", cam); sc.collection.objects.link(co); sc.camera = co
    # front of a kit = Blender -Y: from +X... the camera looks along -X with -Y on its left
    co.matrix_world = Matrix(((0, 0, 1, 3.0), (1, 0, 0, 0.0), (0, 1, 0, HIGH * 0.5), (0, 0, 0, 1)))
    page = np.zeros((H * 2, W * 2, 4), np.float32)
    for k, frame in enumerate(FRAMES):
        for o in bikes:
            for i, m in enumerate(o.data.materials):
                n = m.name.split(".")[0] if not m.name.startswith("side_") else m["slot"]
                rgb = COLOUR.get(n, frame); new = flat("side_%d_%s" % (k, n), rgb, n == "IW_Prop_Basket"); new["slot"] = n; o.data.materials[i] = new
        path = os.path.join(tempfile.gettempdir(), "bike_card_%d.png" % k); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path); im.colorspace_settings.name = "Non-Color"
        a = np.array(im.pixels[:], np.float32).reshape(H * SS, W * SS, 4); os.remove(path)          # rows run upwards
        rgb = a[..., :3] * a[..., 3:] if im.alpha_mode == "STRAIGHT" else a[..., :3]
        a = np.concatenate([rgb, a[..., 3:]], 2).reshape(H, SS, W, SS, 4).mean((1, 3))
        page[(1 - k // 2) * H:(2 - k // 2) * H, (k % 2) * W:(k % 2 + 1) * W] = a
    alpha = page[..., 3:]; rgb = np.where(alpha > 0.02, page[..., :3] / np.maximum(alpha, 0.02), 0.0); have = (alpha[..., 0] > 0.3).astype(np.float32)
    # the colour runs on past the outline, so smaller mips do not pull a black rim in
    rgb = rgb * have[..., None]; w = have.copy()
    for _ in range(24):
        s = np.zeros_like(rgb); c = np.zeros_like(w)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s += np.roll(rgb * w[..., None], (dy, dx), (0, 1)); c += np.roll(w, (dy, dx), (0, 1))
        grow = (w < 0.5) & (c > 0); rgb[grow] = s[grow] / c[grow][:, None]; w[grow] = 1.0
    rgb[w < 0.5] = 0.2
    img = bpy.data.images.new("page", W * 2, H * 2, alpha=True); img.colorspace_settings.name = "Non-Color"; img.alpha_mode = "CHANNEL_PACKED"
    img.pixels = np.concatenate([np.clip(rgb, 0, 1), np.clip(alpha * 1.25, 0, 1)], 2).ravel().tolist()
    img.filepath_raw = OUT; img.file_format = "PNG"; img.save()
    print("bike_card: wrote", OUT, "cover of a cell %.3f" % float((alpha[:H, :W] > 0.5).mean()))


main()
