"""kit_sizes.py - footprint table of the layout kits and plant kinds (owner: layout; fill pass U2, 2026-12-09).

Shared by Tools/world/layout/check_walkable.py, Tools/world/layout/fill_u2.py and Tools/world/upgrade/check_clearance.py, so the
placement, the walkability check and the clearance check agree on how big a prop is.

KIT_SIZE: kit -> (w, d, h) in metres: w across the front, d front to back, h height (kit frame: origin = footprint centre on the
ground, front = Blender -Y). New U2 kits come from Tools/world/fill/PLAN.md (the streets owner builds them in parallel); the
existing kits from Assets/Iwatsuki/Art/Kit/Prop_Colliders.json when that file has them (kit_box() prefers the exported collider,
the table is the fallback until the FBX exists).
VEG_BLOCK: plant kind -> footprint radius that blocks walking (None = the player walks through it: weeds, grass, vine on a wall).
Pure Python + numpy, no bpy.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
COLLIDERS = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Kit", "Prop_Colliders.json")

# PLAN.md "streets" table (U2) + the optional kits; (w, d, h)
KIT_SIZE = {
    "Prop_Shed": (1.6, 0.9, 1.9), "Prop_Shed_B": (2.2, 1.3, 2.1),
    "Prop_Carport": (2.7, 5.0, 2.3),
    "Prop_LaundryPole": (2.4, 0.5, 1.7), "Prop_LaundryPole_B": (2.4, 0.5, 1.7),
    "Prop_TrashBin": (0.45, 0.4, 0.65), "Prop_TrashBin_B": (0.55, 0.5, 0.85),
    "Prop_RecycleCage": (1.5, 0.8, 1.0),
    "Prop_Scooter": (0.65, 1.7, 1.1),
    "Prop_Mailbox": (0.35, 0.2, 1.2),
    "Prop_HoseReel": (0.5, 0.3, 0.5),
    "Prop_Crates": (0.45, 0.35, 1.0),
    "Prop_TireStack": (0.65, 0.65, 0.8),
    "Prop_Pallets": (1.1, 1.1, 0.6),
    "Prop_BlueSheet": (1.8, 1.2, 0.8),
    "Prop_UtilityBox": (1.0, 0.5, 1.3),
    "Prop_HydrantSign": (0.4, 0.1, 2.6),
    "Prop_FireExtBox": (0.3, 0.25, 1.0),
    "Prop_Bench": (1.8, 0.6, 0.8), "Prop_Bench_B": (1.8, 0.5, 0.45),
    "Prop_SteelBollard": (0.12, 0.12, 0.85),
    "Prop_BusStop": (2.0, 0.6, 2.4),
    "Prop_PhoneBooth": (0.9, 0.9, 2.2),
    "Prop_SmokingStand": (0.4, 0.4, 1.0),
    "Prop_PoleClock": (0.6, 0.3, 3.5),
    "Prop_Nobori": (0.45, 0.4, 2.6), "Prop_Nobori_B": (0.45, 0.4, 2.6),
    "Prop_ABoard": (0.5, 0.4, 0.9),
    "Prop_ShopRack": (1.2, 0.5, 1.1),
    "Prop_CatBottles": (0.82, 0.24, 0.3), "Prop_CatBottles_B": (0.6, 0.22, 0.3), "Prop_BucketCorner": (1.02, 0.35, 1.22),      # P4: fill_small.py
    "Prop_BoxStack": (1.3, 0.52, 0.6), "Prop_UmbrellaStand": (0.66, 0.44, 1.0),
    "Prop_WheelStop": (1.6, 0.15, 0.12),
    "Prop_SaleSign": (1.2, 0.1, 1.6),
    "Prop_RopeFence": (3.0, 0.1, 0.7),
    "Prop_EntranceLight": (0.2, 0.2, 1.3),
    "Prop_WaterBarrel": (0.6, 0.6, 0.9),
    "Prop_Tricycle": (0.5, 0.8, 0.6), "Prop_UmbrellaStand": (0.4, 0.4, 0.6), "Prop_DrinkFountain": (0.5, 0.5, 0.9),
    "Prop_BicycleRack_Plaza": (5.0, 0.7, 0.5),
    # existing kits (fallback only; Prop_Colliders.json wins when it lists the kit)
    "Prop_Bicycle": (0.6, 1.87, 1.1), "Prop_BicycleRack": (3.3, 0.63, 0.45), "Prop_BicycleShelter": (3.6, 1.96, 2.2),
    "Prop_VendingMachine": (1.0, 0.8, 1.85), "Prop_Planter": (1.2, 0.5, 0.6), "Prop_InfoBoard": (1.4, 0.3, 2.0),
    "Prop_StoneBollard": (0.3, 0.3, 0.8), "Prop_GarbageNet": (1.5, 0.6, 0.4), "Prop_KeiCar": (1.52, 3.42, 1.6),
    "Prop_Minivan": (1.82, 4.72, 1.9), "Prop_LockPlate": (0.6, 0.9, 0.1), "Prop_AddressPlate": (0.4, 0.01, 0.1), "Prop_DetourBoard": (2.4, 0.1, 2.25),
}
DEFAULT_SIZE = (0.6, 0.6, 1.0)

# plant kind -> radius that blocks walking (m); None = walk-through. Trees block with the trunk / bed only.
VEG_BLOCK = {
    "weeds": None, "grass_patch": None, "tall_weeds": None, "vine_wall": None,
    "potted": 0.3, "potted_cluster": 0.6, "garden_mix": 0.7, "flower_bed": 0.5, "green_curtain": 0.3,
    "crop_row": 0.5, "sunflower": 0.4, "shrub": 0.8, "hedge": 0.6, "juniper_column": 0.5, "pine_niwaki": 0.5,
    "street_tree": 0.6, "crape_myrtle": 0.6, "garden_tree": 0.4, "cherry": 0.4, "broadleaf": 0.5, "bamboo": 0.6, "ginkgo": 0.6, "weeping_willow": 1.2,
}
# plants that are rows / strips along their facing axis (length, width) rather than discs
VEG_STRIP = {"crop_row": (3.0, 0.6), "flower_bed": (1.0, 0.5), "green_curtain": (1.8, 0.3), "vine_wall": (2.0, 0.1)}

_coll = None


def _colliders():
    global _coll
    if _coll is None:
        try:
            _coll = json.load(open(COLLIDERS, encoding="utf-8"))["colliders"]
        except (OSError, ValueError, KeyError):
            _coll = {}
    return _coll


def kit_size(kit):
    """(w, d, h) of a kit: the exported collider box if there is one, else the table, else DEFAULT_SIZE."""
    c = _colliders().get(kit)
    if c is not None:
        sx, sy, sz = c["size"]
        return float(sx), float(sz), float(sy)
    if kit in KIT_SIZE:
        return KIT_SIZE[kit]
    base = kit.split("_")
    for n in range(len(base) - 1, 1, -1):
        k = "_".join(base[:n])
        if k in KIT_SIZE:
            return KIT_SIZE[k]
    return DEFAULT_SIZE


def table_collider(kit):
    """A Prop_Colliders.json-style box {"center", "size"} from KIT_SIZE for a kit the exported colliders do not list yet."""
    if kit not in KIT_SIZE:
        return None
    w, d, h = KIT_SIZE[kit]
    return {"center": [0.0, h / 2.0, 0.0], "size": [w, h, d], "from": "kit_sizes.KIT_SIZE"}


def bdir(b):
    r = np.radians(b)
    return np.array([np.sin(r), np.cos(r)])


def prop_rect(kit, pos_xz, facing, pad=0.0, size=None):
    """Plan rectangle (4 x 2) of a kit prop at layout pos / facing (front = facing)."""
    w, d, _ = size or kit_size(kit)
    f = bdir(facing)
    r = bdir(facing + 90.0)
    c = np.asarray(pos_xz, float)
    hw, hd = w / 2.0 + pad, d / 2.0 + pad
    return np.array([c + f * hd + r * hw, c + f * hd - r * hw, c - f * hd - r * hw, c - f * hd + r * hw])


def veg_shape(v, pad=0.0):
    """('disc', centre, radius) or ('rect', 4x2) of a plant's walking footprint; None for walk-through kinds."""
    k = v["kind"]
    rb = VEG_BLOCK.get(k, 0.5)
    if rb is None:
        return None
    c = np.asarray(v["pos"], float)
    if k in VEG_STRIP:
        ln, wd = VEG_STRIP[k]
        ln = float(v.get("length", ln))
        f = bdir(float(v.get("facing", 0.0)))
        r = bdir(float(v.get("facing", 0.0)) + 90.0)
        hw, hd = ln / 2.0 + pad, wd / 2.0 + pad
        return ("rect", np.array([c + f * hd + r * hw, c + f * hd - r * hw, c - f * hd - r * hw, c - f * hd + r * hw]))
    if k in ("potted", "potted_cluster", "garden_mix", "shrub", "hedge", "sunflower"):
        rb = min(max(rb, float(v.get("radius", rb)) * 0.8), 1.5)
    return ("disc", c, rb + pad)
