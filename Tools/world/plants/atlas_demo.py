"""atlas_demo.py - the demo set of atlas.py + leaves.py + flowers.py: a set of 2048 x 2048 with sixteen cells, and an example for the family builders.

    /home/user/bpyvenv/bin/python Tools/world/plants/atlas_demo.py [cell ...]        # writes to /home/user/pw/work/atlas/demo/ (not a game asset); with names: only these cells
"""
import sys

import atlas as A
import flowers as F
import leaves as L

OUT = "/home/user/pw/work/atlas/demo"
CELLS = {                                                              # x, y from the top left, w, h
    "zelkova": (0, 0, 768, 768), "camphor": (768, 0, 640, 768), "kudzu": (1408, 0, 640, 768),
    "ivy": (0, 768, 768, 640), "dokudami": (768, 768, 640, 640), "foxtail": (1408, 768, 512, 640), "ear": (1408, 1408, 256, 384), "glory": (1664, 1408, 256, 384), "blades": (1920, 768, 128, 1024),
    "fern": (0, 1408, 768, 640), "mari_front": (768, 1408, 320, 320), "mari_side": (1088, 1408, 320, 320), "zinnia": (768, 1728, 320, 320), "crape": (1088, 1728, 320, 320),
    "litter": (1408, 1792, 384, 256), "dogwood": (1792, 1792, 256, 256),
}


def zelkova():
    ls = L.leaf_set("zelkova", 9, seed=1, ppm=1870) * 3 + L.leaf_set("zelkova", 2, seed=5, ppm=1870, age=0.5, holes=2, spots=5)
    return L.twig(ls, length=0.38, spacing=0.019, side=12, side_len=0.55, seed=3, sizes=(0.75, 1.0, 1.1, 0.75), side_angle=0.90, depth=0.16, flat=0.94, jitter=0.09, scale=1.0)


def camphor():
    ls = L.leaf_set("camphor", 9, seed=2, ppm=1870) * 3 + L.leaf_set("camphor", 1, seed=8, ppm=1870, top=(0.42, 0.20, 0.09), vein=(0.5, 0.36, 0.16))        # one old red leaf, as in every camphor
    return L.twig(ls, length=0.36, seed=5, side=12, side_len=0.42, side_angle=0.80, spacing=0.014, flat=0.7, scale=0.9)


def kudzu():
    lf = L.leaf_set("kudzu", 7, seed=1, ppm=1300)
    units = [L.trifoliate(lf, seed=i, stalk=0.09, back=1.2) for i in range(9)]
    return L.wall_patch(units, 0.50, 0.62, n=30, seed=4, vines=2, vine_col=(0.34, 0.33, 0.17), scale=(0.6, 1.0), depth=0.12, fan=0.7, rough=0.0)


def ivy():
    return L.wall_patch(L.scan_set("ivy") + L.scan_set("ivy_young") + L.leaf_set("ivy", 3, seed=3, ppm=1870), 0.46, 0.385, n=230, seed=2, vines=5, rough=0.12, scale=(0.5, 0.95))


def dokudami():
    ls = L.leaf_set("dokudami", 8, seed=1, ppm=1870) + L.leaf_set("dokudami", 2, seed=7, ppm=1870, age=0.55, tip_dry=1.0)
    return A.moved(L.clump(ls, stems=26, radius=0.10, height=0.22, seed=4, spacing=0.028, start=0.10, light=(0, 0.6, 1.0), flat=0.7), axis=(1, 0, 0), angle=0.35)


def foxtail():
    b = L.leaf_set("foxtail", 7, seed=1, ppm=1870)
    return F.culms(b, n=13, height=0.44, seed=2, ear=lambda s: F.foxtail_ear(s, ppm=1870, hair_tip=(0.46, 0.33, 0.24) if s[1] % 3 == 0 else None), leaves=5) + L.grass_tuft(b, n=22, height=0.20, radius=0.035, seed=3)


def fern():
    return A.moved(L.scan_model("fern", 1, gain=(0.80, 0.80, 0.80)), axis=(1, 0, 0), angle=0.7)


def litter():
    ls = L.scan_set("hornbeam_dry", scale=0.6) + L.scan_set("hornbeam_yellow", scale=0.6)[:2] + L.scan_set("hornbeam_old", scale=0.6) + L.leaf_set("camphor", 3, seed=4, ppm=1870, top=(0.38, 0.17, 0.08))
    return F.scattered(ls, 60, 0.26, 0.17, seed=1)


def main(only=()):
    at = A.Atlas("Demo", (2048, 2048), CELLS, out=OUT, update=bool(only))
    jobs = {
        "zelkova": lambda n: at.cell(n, zelkova()),
        "camphor": lambda n: at.cell(n, camphor()),
        "kudzu": lambda n: at.cell(n, kudzu()),
        "ivy": lambda n: at.cell(n, ivy()),
        "dokudami": lambda n: at.cell(n, dokudami(), foot=True),
        "foxtail": lambda n: at.cell(n, foxtail(), foot=True, thin=0.5),
        "blades": lambda n: at.strip(n, None, L.blade_strip(4, seed=3, w=256, h=1024, species="foxtail", blade=(0.009, 0.20))),
        "fern": lambda n: at.cell(n, fern()),
        "mari_front": lambda n: at.cell(n, F.marigold(1, "red")),
        "mari_side": lambda n: at.cell(n, F.side(F.marigold(2, "orange", stalk=0.032), 0.30)),
        "glory": lambda n: at.cell(n, A.moved(F.morning_glory(1), axis=(1, 0, 0), angle=-0.45)),
        "ear": lambda n: at.cell(n, F.foxtail_ear(5, ppm=4000), thin=0.5),
        "zinnia": lambda n: at.cell(n, F.daisy(F.petal_set("zinnia", 6, seed=1, ppm=5000), 15, 0.005, rows=4, lift=0.05, seed=1)),
        "crape": lambda n: at.cell(n, F.crape_myrtle(1, flowers=70, length=0.13)),
        "litter": lambda n: at.cell(n, litter(), window=(0, 0, 0.26, 0.26 * 256 / 384)),
        "dogwood": lambda n: at.cell(n, L.twig(L.scan_set("dogwood"), length=0.20, spacing=0.05, side=2, lay="opposite", seed=2)),
    }
    for n in only or jobs:
        jobs[n](n)
    at.save()


if __name__ == "__main__":
    main(sys.argv[1:])
