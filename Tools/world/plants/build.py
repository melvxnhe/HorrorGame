#!/usr/bin/env python3
"""build.py - builds the plant families (asset quality update; Design/AssetQuality/plants/BRIEF.md). Deterministic.

  /home/user/bpyvenv/bin/python Tools/world/plants/build.py --family grass                    pictures, kit pieces, chunks, places, registry of one family
  ... --family grass --only Tree_Weeds,Tree_GrassPatch                                         some kit pieces only
  ... --family grass --tex | --mesh | --chunks | --places                                      only these parts
  ... --all                                                                                    every family in order
  ... --merge                                                                                  only writes kit/*.json over materials/nature_baked_ids.json

pl_<family>.py makes meshes, tex_<family>.py (optional; run as a script of its own) makes the pictures.
"""
import argparse
import fcntl
import importlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pl_common as PC  # noqa: E402

FAMILIES = ["grass", "herbs", "flowers", "pots", "trees", "mound", "shrubs", "earth"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family"); ap.add_argument("--only"); ap.add_argument("--all", action="store_true"); ap.add_argument("--merge", action="store_true")
    for p in ("tex", "mesh", "chunks", "places"):
        ap.add_argument("--" + p, action="store_true")
    a = ap.parse_args()
    if a.all:
        for f in FAMILIES:
            if os.path.exists(os.path.join(HERE, "pl_%s.py" % f)):
                subprocess.check_call([sys.executable, os.path.abspath(__file__), "--family", f])
        return
    if a.family:
        assert a.family in FAMILIES, FAMILIES
        every = not (a.tex or a.mesh or a.chunks or a.places or a.only)
        t = os.path.join(HERE, "tex_%s.py" % a.family)
        if (every or a.tex) and os.path.exists(t):
            subprocess.check_call([sys.executable, t])
        m = importlib.import_module("pl_" + a.family)
        assert m.FAMILY == a.family
        PC.write_materials(a.family)
        only = set(a.only.split(",")) if a.only else None
        kit, chunks = {}, {}
        if every or a.mesh or only:
            pieces = [p for p in m.PIECES if not only or p.name in only]
            assert pieces or not only, "no such piece"
            kit = {p.name: PC.build_piece(p) for p in pieces}
        if (every or a.chunks) and hasattr(m, "chunks"):
            import wlib
            chunks = m.chunks(wlib.load_layout())
        if (every or a.places) and hasattr(m, "places"):
            import wlib
            PC.write_places(a.family, m.places(wlib.load_layout()))
        if kit or chunks:
            PC.write_kit(a.family, kit, getattr(m, "KINDS", None), chunks)
    if a.family or a.merge:
        with open(os.path.join("/tmp", "plants_merge.lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            PC.merge_kit()


if __name__ == "__main__":
    main()
