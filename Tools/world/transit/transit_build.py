"""transit_build.py - community-bus stop poles of the transit owner (Design/Transit/BUILD_PROMPT.md B1; DECISIONS TX-3, TX-4).

Builds one kit FBX per pole, Assets/Iwatsuki/Art/Transit/Transit_BusStop_<stop>_<dir>.fbx (LOD0 + LOD1 when over 1 k tris), from the
streets owner's bus-stop kit (streets_fill.bus_stop: heavy round base, white pole, round double-sided plate along the road, timetable
box facing the pavement) with per-stop plate and per-direction timetable materials, and the bench only where the pavement has room.
Kit rules (WORLD.md): origin = the pole at ground level, front (timetable side) faces Blender -Y, metres. Then writes
  Tools/world/materials/transit.json             IW_Transit_* materials (merged by IwMaterialBuilder like every registry file)
  Assets/Iwatsuki/Layout/iwatsuki_transit.json   poles (pos, facing, kit, collider boxes), taxi stand, off-map fade point
Own geometry and textures only (nothing to credit).

Run:  /home/user/bpyvenv/bin/python Tools/world/transit/transit_build.py [--notex] [--sheet]
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.normpath(os.path.join(HERE, "..", "blender"))
sys.path.insert(0, HERE)
sys.path.insert(0, BL)
import transit_common as C  # noqa: E402
import bpy  # noqa: E402
import streets_lib as S  # noqa: E402
from streets_lib import MB  # noqa: E402
import wlib  # noqa: E402
import streets_fill as F  # noqa: E402  (import-safe: registers its IW_Fill_* in streets_lib.REG, writes nothing)
from streets_fill import sd, beam, ring_shadow, contact_shadow, panel_uv, FillKit  # noqa: E402

W1 = (1.0, 1.0, 1.0)
MATS = {}
BENCH_X = 1.9          # bench centre on the kit's +X (along the road), clear of the pole base


def tex(name):
    return "Assets/Iwatsuki/Art/Textures/Transit_%s/Transit_%s_Color.png" % (name, name)


def reg(name, colour, albedo=None, smooth=0.4, pv=None):
    S.reg(name, colour, albedo, smooth=smooth, pv=pv)
    MATS[name] = {k: v for k, v in S.REG[name].items() if not k.startswith("_")}


def materials(stops):
    for s in stops:
        reg("IW_Transit_BusSign_" + s, W1, tex("BusSign_" + s), 0.4, pv=(0.6, 0.8, 0.78))
        for d in (0, 1):
            reg("IW_Transit_BusTimetable_%s_%d" % (s, d), W1, tex("BusTimetable_%s_%d" % (s, d)), 0.5, pv=(0.85, 0.88, 0.85))
    reg("IW_Transit_PoleTeal", tuple(c / 255.0 for c in C.COLOUR_RING), None, 0.45)


def bus_stop(stop, d, bench):
    """streets_fill.bus_stop with the pole at the origin, the operator-free plate / timetable of this stop and direction, a teal
    band under the plate, a 本町 / museum timetable per direction, and the bench on +X only where `bench`."""
    def fn():
        m = MB()
        xp = 0.0
        sign, tt = "IW_Transit_BusSign_" + stop, "IW_Transit_BusTimetable_%s_%d" % (stop, d)
        m.lathe((xp, 0, 0), [(0.27, 0.0), (0.27, 0.07), (0.24, 0.11), (0.06, 0.13), (0.04, 0.14)], sd(18), "IW_Fill_BusBase", cap_top=True)
        m.cyl((xp, 0, 0.12), (xp, 0, 2.4), 0.03, sd(12), "IW_Prop_PlasticWhite", cap1=False)
        m.lathe((xp, 0, 2.4), [(0.032, 0.0), (0.02, 0.02), (0.001, 0.025)], sd(12), "IW_Prop_PlasticWhite", cap_top=False)
        m.cyl((xp, 0, 1.9), (xp, 0, 1.84), 0.034, sd(12), "IW_Transit_PoleTeal")
        zc = 2.1
        for sg in (-1, 1):
            m.disc((xp + sg * 0.02, 0, zc), (sg, 0, 0), 0.23, sd(24), sign, up=(0, 0, 1))
        m.cyl((xp - 0.019, 0, zc), (xp + 0.019, 0, zc), 0.232, sd(24), "IW_Prop_PlasticWhite", cap0=False, cap1=False)
        m.cyl((xp, 0, zc - 0.29), (xp, 0, zc - 0.25), 0.034, sd(10), "IW_Prop_SteelGrey")
        # timetable box facing the pavement (-Y), glass in front
        S.bev_box(m, (xp, -0.06, 1.5), (0.34, 0.06, 0.52), "IW_Prop_PlasticWhite", bev=0.01, bev_bottom=True, bottom=True)
        panel_uv(m, (xp, -0.0905, 1.5), (1, 0, 0), (0, 0, 1), 0.3, 0.48, tt)
        m.quad2((xp - 0.15, -0.093, 1.26), (xp + 0.15, -0.093, 1.26), (xp + 0.15, -0.093, 1.74), (xp - 0.15, -0.093, 1.74), "IW_Fill_BoothGlass")
        ring_shadow(m, 0.27, 0.4, 14, cx=xp)
        if bench:
            xb = BENCH_X
            for x in (xb - 0.52, xb + 0.52):
                for y in (-0.12, 0.12):
                    S.bev_box(m, (x, y, 0.2), (0.04, 0.04, 0.4), "IW_Fill_BenchFrame", bev=0.004)
                beam(m, (x, -0.17, 0.4), (x, 0.17, 0.4), 0.04, 0.03, "IW_Fill_BenchFrame")
            for i in range(3):
                S.bev_box(m, (xb, -0.12 + i * 0.12, 0.432), (1.2, 0.1, 0.03), "IW_Fill_BenchWood", bev=0.006, bev_bottom=True, bottom=True)
            contact_shadow(m, xb - 0.56, xb + 0.56, -0.16, 0.16, reach=0.12)
        return m
    return fn


def colliders(bench):
    """Boxes in kit-root space with Unity axes after the axis wrapper (x = Blender x, y up, z = Blender y): pole base, bench."""
    out = [{"center": [0.0, 0.6, 0.0], "size": [0.4, 1.2, 0.4]}]
    if bench:
        out.append({"center": [BENCH_X, 0.23, 0.0], "size": [1.2, 0.46, 0.38]})
    return out


def world_point(pos, facing, local_x, local_y):
    """Kit-local Blender (x, y) -> world (x, z) for a kit placed at pos facing `facing` (wlib.facing_to_rot_z)."""
    a = wlib.facing_to_rot_z(facing)
    return (pos[0] + local_x * math.cos(a) - local_y * math.sin(a), pos[2] + local_x * math.sin(a) + local_y * math.cos(a))


def main():
    args = sys.argv[1:]
    if "--notex" not in args:
        import transit_textures
        transit_textures.main()
    poles = C.pole_frames()
    stops = sorted({p["stop"] for p in poles})
    materials(stops)
    os.makedirs(C.ART_DIR, exist_ok=True)
    tris = {}
    for p in poles:
        wlib.reset_scene()
        k = FillKit(bus_stop(p["stop"], p["dir"], p["bench"]))
        obs = k.to_objects(p["kit"])
        S.export(obs, os.path.join(C.ART_DIR, p["kit"] + ".fbx"))
        tris[p["kit"]] = k.lod_tris
        p["colliders"] = colliders(p["bench"])
        if p["bench"]:
            bx, bz = world_point(p["pos"], p["facing"], BENCH_X, 0.0)
            p["benchPos"] = [round(bx, 2), 0.0, round(bz, 2)]
        print("[transit] %-30s tris %s" % (p["kit"], k.lod_tris))
    with open(C.REGISTRY, "w", encoding="utf-8") as f:
        json.dump(MATS, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    tt = C.load_timetable()
    names = {s["id"]: s for s in tt["stops"]}
    out = {
        "note": "Generated by Tools/world/transit/transit_build.py (transit owner, Design/Transit/BUILD_PROMPT.md). Bus-stop poles of the "
                "community bus (dir 0 towards 府内一丁目, dir 1 towards 慈恩寺観音), kit FBX in Assets/Iwatsuki/Art/Transit/, colliders in "
                "kit-root space (Unity axes). stopPoint = where the bus front stops (on the lane, 1.2 m past the pole in the bus heading).",
        "version": 1,
        "poles": [],
        "stops": [{"id": s, "no": names[s]["no"], "name_ja": names[s]["name_ja"], "romaji": names[s]["romaji"]} for s in stops],
        "offMap": [{"id": "station", "name_en": "Iwatsuki Station", "fadePoint": [-38.5, 0.0, -2.0], "enabled": False,
                    "note": "edge fade on the bd_station road; off until a station scene exists (answer 11)"}],
    }
    for p in poles:
        hx, hz = math.sin(math.radians(p["busHeading"])), math.cos(math.radians(p["busHeading"]))
        fx, fz = -math.sin(math.radians(p["facing"])), -math.cos(math.radians(p["facing"]))   # towards the road
        lane = 3.0 if p["road"] == "r122" else 2.6
        sp = [p["pos"][0] + fx * lane + hx * 1.2, 0.0, p["pos"][2] + fz * lane + hz * 1.2]
        q = dict(p)
        q["stopPoint"] = [round(v, 2) for v in sp]
        out["poles"].append(q)
    with open(C.OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("[transit] wrote", os.path.relpath(C.OUT_JSON, C.REPO), "and", os.path.relpath(C.REGISTRY, C.REPO), "-", len(MATS), "materials")
    if "--sheet" in args:
        sheet(poles)


def sheet(poles):
    """Workbench preview of the four kits side by side -> Captures/world/transit/busstops.png (for the log; not a look capture)."""
    wlib.reset_scene()
    for i, p in enumerate(poles):
        bpy.ops.import_scene.fbx(filepath=os.path.join(C.ART_DIR, p["kit"] + ".fbx"))
        for o in bpy.context.selected_objects:
            if o.name.endswith("_LOD1"):
                bpy.data.objects.remove(o)
                continue
            o.location.x += i * 4.0
    out = os.path.join(C.REPO, "Captures", "world", "transit")
    os.makedirs(out, exist_ok=True)
    print(wlib.preview(os.path.join(out, "busstops.png")) if hasattr(wlib, "preview") else "no preview helper")


if __name__ == "__main__":
    main()
