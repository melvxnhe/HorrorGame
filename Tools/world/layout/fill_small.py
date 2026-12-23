"""fill_small.py - the clutter at the foot of walls along the two walk routes (graphics loop round 2, P4; DECISIONS FR-323).

Bottles of water against cats, a bucket and a broom, boxes waiting to be collected, an umbrella stand: Tools/world/blender/streets_small.py. A hand-made list
(the free places were searched once on the built meshes: flat wall over the whole width, nothing within 0.3 m), so no random number of build_layout / fill_u2
moves. The pieces have no collider, stand within 0.4 m of a wall and are counted by check_walkable.py / check_clearance.py like any other prop (kit_sizes.py).

Each row: kit, point on the wall face (x, z), direction the wall faces (x, z), what stands there. Ids pr_p4_001 ... in this order; add new rows at the end.
  python3 Tools/world/layout/build_layout.py --small      writes them into the committed layout (every other entry stays as it is)
"""
import math

DEPTH = {"Prop_CatBottles": 0.117, "Prop_CatBottles_B": 0.107, "Prop_BucketCorner": 0.166, "Prop_BoxStack": 0.25, "Prop_UmbrellaStand": 0.22}     # origin to the back
GAP = 0.06
SE, NW = (-0.682, 0.7314), (0.682, -0.7314)          # the two sides of the mound lane
SW, NE = (-0.7314, -0.682), (0.7314, 0.682)          # the two sides of the lane to the station road
PR = (-0.5736, 0.8192)                               # south side of the prefectural road
PLACES = [
    ("Prop_CatBottles", (38.60, 74.49), SE, "yard wall on the mound lane"),
    ("Prop_CatBottles_B", (24.80, 61.62), SE, "yard wall, three houses on"),
    ("Prop_CatBottles_B", (44.18, 86.74), NW, "yard wall of the blue-roofed house"),
    ("Prop_CatBottles", (55.46, 107.44), NE, "block wall at the bend"),
    ("Prop_CatBottles_B", (66.73, 105.85), SW, "yard wall"),
    ("Prop_CatBottles", (18.40, 64.38), NW, "block wall by the box house"),
    ("Prop_CatBottles", (258.31, -32.64), PR, "yard wall between the doll shops"),
    ("Prop_CatBottles_B", (266.50, -26.91), PR, "yard wall"),
    ("Prop_CatBottles", (-29.975, 19.15), (-1.0, 0.0), "block wall of the railway road"),
    ("Prop_BucketCorner", (-31.93, 52.00), (-0.9982, 0.0605), "closed flower shop"),
    ("Prop_BucketCorner", (48.92, 91.33), NW, "closed barber"),
    ("Prop_BucketCorner", (51.67, 123.21), SW, "house wall"),
    ("Prop_BucketCorner", (57.00, 102.82), NW, "garage with a shutter"),
    ("Prop_BucketCorner", (278.62, -25.57), PR, "house set back from the road"),
    ("Prop_BoxStack", (47.39, 89.90), NW, "beside the barber's shutter"),
    ("Prop_BoxStack", (-43.89, 26.55), (0.9809, -0.1947), "side wall of the chemist's"),
    ("Prop_BoxStack", (-31.865, 53.08), (-0.9982, 0.0605), "closed flower shop, next to the bucket"),
    ("Prop_UmbrellaStand", (241.50, -45.99), PR, "doll shop, beside the door"),
    ("Prop_UmbrellaStand", (252.17, -37.64), PR, "doll shop, beside the door"),
    ("Prop_UmbrellaStand", (41.23, 117.37), SE, "house door on the station road, beside the porch step"),
]


# Three pieces of the plaza kit in the empty middle before the museum side, off the axis of the slabs (graphics loop round 3, FR-455): kit, (x, z), facing.
PLAZA = [("Prop_Bench", (365.4, 16.9), 235.0), ("Prop_TrashBin", (366.5, 15.5), 235.0), ("Prop_Planter", (364.2, 18.5), 325.0),
         # and three beside the way from the street to the museum, 6 m before whoever turns into the plaza there (li_plaza, walk2_010; FR-573)
         ("Prop_Bench", (338.57, 0.57), 325.0), ("Prop_Planter", (339.95, 1.54), 55.0), ("Prop_TrashBin", (337.32, -0.30), 325.0)]


def entries():
    out = []
    for i, (kit, (x, z), (nx, nz), _what) in enumerate(PLACES):
        d = DEPTH[kit] + GAP
        out.append({"id": "pr_p4_%03d" % (i + 1), "kit": kit, "pos": [round(x + nx * d, 3), 0.0, round(z + nz * d, 3)],
                    "facing": round(math.degrees(math.atan2(nx, nz)) % 360.0, 2), "variant": i % 4, "label": "I", "p4": True})
    for i, (kit, (x, z), facing) in enumerate(PLAZA):
        out.append({"id": "pr_p4_plaza_%d" % (i + 1), "kit": kit, "pos": [x, 0.0, z], "facing": facing, "variant": i, "label": "I", "p4": True})
    return out


def apply(props):
    """Replaces the pr_p4_* entries of a props list."""
    props[:] = [p for p in props if not str(p["id"]).startswith("pr_p4_")] + entries()
    print("P4 small: %d pieces" % (len(PLACES) + len(PLAZA)))
