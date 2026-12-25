"""buildings_textures.py - procedural textures for the Iwatsuki buildings (owner: buildings; WORLD.md, W§4, W§5a, W§8). The entry point; the pictures are drawn in
bldg_tex/ (and door_textures.py, shop_textures.py, store_textures.py, win_things.py).

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/buildings_textures.py
      ... buildings_textures.py --only=walls               # the pictures of one module: walls, roofs, windows, signs, facade, fittings, finish
      ... buildings_textures.py --only=roofs,tex_doors     # several, also single functions
(buildings.py runs it first, so one command rebuilds everything.)

Everything is own work: numpy noise and Pillow drawing, fixed seeds, no external images. Japanese text on signs is
rendered with Noto Sans / Serif CJK JP (SIL OFL 1.1, /usr/share/fonts/opentype/noto/). Every sign text is an invented
shop name from the layout (Tools/world/layout/NAMES.md) or an allowed public name (岩槻駅, 岩槻人形博物館, 時の鐘).

Outputs: Assets/Iwatsuki/Art/Textures/Bldg_<Name>/Bldg_<Name>_Color.png (+ _Normal, _Emission) and
Assets/Iwatsuki/Art/Textures/Bldg_SignBand/Bldg_Signs_index.json (atlas rectangles, read by buildings.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bldg_tex import facade, finish, fittings, roofs, signs, wall_relief, walls, windows  # noqa: E402
from bldg_tex.common import *  # noqa: E402,F401,F403      (paths, fonts and helpers have always been names of this module too)
from bldg_tex.common import _fit_font, log  # noqa: E402,F401
from bldg_tex.walls import *  # noqa: E402,F401,F403      (and so have the drawing functions)
from bldg_tex.roofs import *  # noqa: E402,F401,F403
from bldg_tex.windows import *  # noqa: E402,F401,F403
from bldg_tex.signs import *  # noqa: E402,F401,F403
from bldg_tex.facade import *  # noqa: E402,F401,F403
from bldg_tex.fittings import *  # noqa: E402,F401,F403

MODULES = {"walls": walls, "wall_relief": wall_relief, "roofs": roofs, "windows": windows, "signs": signs, "facade": facade, "fittings": fittings, "finish": finish}
ALL = [fn for m in MODULES.values() for fn in m.ALL]


def select(words):
    """The functions of ALL that `words` name: a module or a function."""
    known = set(MODULES) | {fn.__name__ for fn in ALL}
    assert set(words) <= known, ("no such module or function", sorted(set(words) - known))
    return [fn for name, m in MODULES.items() for fn in m.ALL if name in words or fn.__name__ in words]


if __name__ == "__main__":
    args = [a[len("--only="):] if a.startswith("--only=") else a for a in sys.argv[1:]]           # the bare names of functions work too, as before
    only = [w for a in args for w in a.split(",") if w]
    for fn in select(only) if only else ALL:
        fn()
        log("done", fn.__name__)
