"""axis_probe.py - writes Assets/Iwatsuki/Art/Kit/IW_AxisProbe.fbx for the Unity axis self-check (IwWorldBuilder.CheckAxisMapping).

One small mesh with its object at the origin (identity transform): a 1 m base triangle at the origin and ONE tip vertex at
Blender (10, 20, 3) = 10 m east, 20 m north, 3 m up. The tip is the vertex farthest from the origin. Exported with wlib.export_fbx
(the only FBX export of the world). In Unity, under the axis wrapper (IwWorldConfig.AxisWrapperEuler, yaw 180), the tip must land at
(10, 3, 20) = (east, up, north); the builder logs `FTF-CHECK world axis mapping: PASS|FAIL <found>`.

Run:  /home/user/bpyvenv/bin/python Tools/world/unity/axis_probe.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import wlib  # noqa: E402  (imports bpy first; bmesh needs it)
import bmesh  # noqa: E402

TIP = (10.0, 20.0, 3.0)


def main():
    wlib.reset_scene()
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), TIP]]
    for f in [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)]:
        bm.faces.new([vs[i] for i in f])
    bm.normal_update()
    ob = wlib.new_object("IW_AxisProbe", bm, [])
    out = wlib.export_fbx(os.path.join(wlib.KIT_DIR, "IW_AxisProbe.fbx"), [ob])
    far = max(ob.data.vertices, key=lambda v: v.co.length)
    print("axis_probe: wrote", os.path.relpath(out, wlib.REPO), "tip", tuple(round(c, 3) for c in far.co), "expected in Unity (10, 3, 20)")


if __name__ == "__main__":
    main()
