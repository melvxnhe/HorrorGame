"""signs.py - sign bands, blade signs and lettering from the sign atlases (textures: bldg_tex/signs.py). Invented names only (W§5a).
Contracts: Design/AssetQuality/buildings/MODULES.md."""
from .core import M, T, Z, add, cross, dmb, fbox, frect, mul, norm, rect_uv

# signs (W§5a: invented names, Noto CJK baked into the atlas)
M("IW_Bldg_SignBand", (1, 1, 1), T("SignBand"), None, 0.3)
M("IW_Bldg_SignBandLit", (1, 1, 1), T("SignBand"), None, 0.3, emission=(0.80, 0.80, 0.78), emissionTex=T("SignBand", "Emission"),
  note="internally lit sign bands")
M("IW_Bldg_SignBandLit_Night", (1, 1, 1), T("SignBand"), None, 0.3, emission=(0.52, 0.52, 0.507), emissionTex=T("SignBand", "Emission"),
  note="night gain is x2.0 instead of x1.3: same picture on the screen, white grounds do not clip (ST-12, rule of FR-20)")
M("IW_Bldg_SignSpot", (1, 1, 1), T("SignBand"), None, 0.25, emission=(0.50, 0.40, 0.26), emissionTex=T("SignBand"),
  note="ST-12: wooden shop board under two small lamps, evening only (the light is painted: emission = its own picture)")
M("IW_Bldg_SignSpot_Night", (1, 1, 1), T("SignBand"), None, 0.25, note="night: the lamps over the board are off")
M("IW_Bldg_SignVert", (1, 1, 1), T("SignVert"), None, 0.3)
M("IW_Bldg_SignVertLit", (1, 1, 1), T("SignVert"), None, 0.3, emission=(0.85, 0.85, 0.82), emissionTex=T("SignVert", "Emission"))
M("IW_Bldg_SignVertLit_Night", (1, 1, 1), T("SignVert"), None, 0.3, emission=(0.553, 0.553, 0.533), emissionTex=T("SignVert", "Emission"))


def sign_quad(mb, center, n, w, h, mat, uvr):
    """Text-bearing quad facing n (reads correctly from the front)."""
    right = norm(cross(Z, n))
    bl = add(add(center, mul(right, -w / 2)), (0, 0, -h / 2))
    pts = [bl, add(bl, mul(right, w)), add(add(bl, mul(right, w)), (0, 0, h)), add(bl, (0, 0, h))]
    mb.poly(pts, mat, rect_uv(uvr))


def bg_uv(r):
    """A thin upright strip in the left margin of an atlas cell = the sign's background colour with its tube light over the height (ST-12)."""
    u0, v0, u1, v1 = r
    return (u0 + 0.0015, v0, u0 + 0.004, v1)


def bg_uv_mid(r):
    """A tiny UV patch at half height of the left margin (store fascia: the cell has stripe rows)."""
    u0, v0, u1, v1 = r
    vm = (v0 + v1) / 2
    return (u0 + 0.0015, vm - 0.0015, u0 + 0.004, vm + 0.0015)


def board_face(mb, F, a0, a1, z0, z1, d, mat, r, aspect=4.0, twice=False):
    """Face of a sign: the text cell r in the middle at its own aspect (no stretched characters), plain board in its background colour left and right of it, all in ONE plane
    (C6B-4, FR-656): a text 4 mm before the board got a piece of the light map of its own and stood on the sign as a darker or brighter rectangle.
    `twice`: a board more than 3.6 times as long as its text carries it at a quarter and at three quarters (FR-714: an 11 m band with one name of 2.5 m in the
    middle was an empty white bar for whoever stands at its end). Returns the plain parts (from, to)."""
    w = min(a1 - a0, aspect * (z1 - z0)); L = a1 - a0; plain, x = [], a0
    for m in ((a0 + L / 4, a1 - L / 4) if twice and L > 3.6 * w else ((a0 + a1) / 2,)):
        if m - w / 2 - x > 0.002:
            plain.append((x, m - w / 2))
        frect(mb, F, m - w / 2, m + w / 2, z0, z1, d, mat, rect_uv(r)); x = m + w / 2
    if a1 - x > 0.002:
        plain.append((x, a1))
    for q0, q1 in plain:
        frect(mb, F, q0, q1, z0, z1, d, mat, rect_uv(bg_uv(r)))
    return plain


def text_board(mb, F, a0, a1, z0, z1, d, key, mat, aspect=4.0, atlas="band", twice=False):
    return board_face(mb, F, a0, a1, z0, z1, d, mat, SIGNS[atlas][key], aspect, twice)


SIGNS = {}


def sign_band(mb, F, a0, a1, z0, z1, key, lit, d_out=0.16, d0=0.0, rim="IW_Bldg_SteelGrey", sheets=True):
    r = SIGNS["band"].get(key)
    if r is None:
        return
    fbox(mb, F, a0, a1, z0, z1, d0, d0 + d_out, rim)
    d = d0 + d_out + 0.005
    plain = text_board(mb, F, a0 + 0.03, a1 - 0.03, z0 + 0.03, z1 - 0.03, d, key, "IW_Bldg_SignBandLit" if lit else "IW_Bldg_SignBand", twice=sheets)
    for q0, q1 in (plain if sheets else ()):           # FR-714: such a box is made of sheets of 1.8 m, held by a metal strip at every joint
        n = max(1, int(round((q1 - q0) / 1.8)))
        for i in range(n + 1):
            x = q0 + (q1 - q0) * i / n
            if a0 + 0.1 < x < a1 - 0.1:
                fbox(dmb(mb), F, x - 0.014, x + 0.014, z0 + 0.03, z1 - 0.03, d, d + 0.010, rim)


def sign_blade(mb, F, a, z0, z1, key, lit, out=0.95, t=0.22):
    r = SIGNS["vert"].get(key)
    if r is None:
        return
    fbox(mb, F, a - t / 2, a + t / 2, z0, z1, 0.12, 0.12 + out, "IW_Bldg_SteelGrey", skip_back=False)
    mat = "IW_Bldg_SignVertLit" if lit else "IW_Bldg_SignVert"
    zc = (z0 + z1) / 2
    for s in (-1, 1):
        c = F.P(a + s * (t / 2 + 0.004), zc, 0.12 + out / 2)
        sign_quad(mb, c, mul(F.r, s), out - 0.06, z1 - z0 - 0.06, mat, r)
