"""extract_jp_font.py - the Japanese UI font of Phase C (owner: phone, PLAN C3).

TextMesh Pro cannot read a .ttc collection, so this script takes the Japanese face (index 0, "Noto Sans CJK JP Regular")
out of the locally installed Ubuntu package fonts-noto-cjk (/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc,
SIL Open Font License 1.1, see /usr/share/doc/fonts-noto-cjk/copyright) and subsets it to what the game can show:
ASCII, Latin-1, general punctuation, arrows and symbols, the CJK symbol / kana / full-width blocks, every character of
JIS X 0208 (levels 1 and 2 kanji, about 6,900), plus every character found in Assets/Game/Content/*.json. The result is a
CFF-flavoured OpenType file that Unity imports as a dynamic Font; Game.GameFonts turns it into a TMP font asset at run
time (TMP_FontAsset.CreateFontAsset) and adds it as a fallback to the Inter / Libre Baskerville / VT323 assets.

Offline and deterministic (no network): the same TTC gives the same bytes. Needs fontTools (pip install fonttools into
any venv; it is not in /home/user/bpyvenv):

    python3 -m venv /tmp/ftvenv && /tmp/ftvenv/bin/pip install fonttools
    /tmp/ftvenv/bin/python Tools/game/map/extract_jp_font.py

Writes Assets/Game/UI/Fonts/Resources/NotoSansCJKjp-Regular-JIS.otf and Assets/Game/UI/Fonts/OFL.txt.
The Reserved Font Name of the upstream licence is "Source" (Adobe); the subset keeps the Noto name, which is not reserved.
"""
import glob
import json
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTCollection

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TTC = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
OUT_DIR = os.path.join(REPO, "Assets", "Game", "UI", "Fonts")
OUT = os.path.join(OUT_DIR, "Resources", "NotoSansCJKjp-Regular-JIS.otf")
LICENSE_SRC = "/usr/share/doc/fonts-noto-cjk/copyright"

RANGES = [(0x20, 0x7E), (0xA0, 0xFF), (0x2000, 0x206F), (0x2100, 0x214F), (0x2190, 0x21FF), (0x2200, 0x22FF),
          (0x2460, 0x24FF), (0x2500, 0x257F), (0x25A0, 0x25FF), (0x2600, 0x26FF), (0x3000, 0x303F), (0x3040, 0x309F),
          (0x30A0, 0x30FF), (0x31F0, 0x31FF), (0x3200, 0x32FF), (0xFF00, 0xFFEF)]


def jis_x_0208():
    out = set()
    for hi in range(0xA1, 0xFF):
        for lo in range(0xA1, 0xFF):
            try:
                s = bytes([hi, lo]).decode("euc_jp")
            except UnicodeDecodeError:
                continue
            if len(s) == 1:
                out.add(ord(s))
    return out


def content_chars():
    out = set()
    for p in sorted(glob.glob(os.path.join(REPO, "Assets", "Game", "Content", "*.json"))):
        with open(p, encoding="utf-8") as f:
            out.update(ord(ch) for ch in f.read() if ord(ch) >= 0x80)
    return out


def main():
    coll = TTCollection(TTC, recalcTimestamp=False)
    font = coll.fonts[0]
    name = font["name"].getDebugName(4)
    if "JP" not in name or "Mono" in name:
        sys.exit("unexpected face 0 in %s: %s" % (TTC, name))
    cmap = font.getBestCmap()
    want = set()
    for a, b in RANGES:
        want.update(range(a, b + 1))
    want |= jis_x_0208() | content_chars()
    have = sorted(u for u in want if u in cmap)
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = False
    opts.hinting = True
    opts.desubroutinize = False
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=have)
    sub.subset(font)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    font.recalcTimestamp = False                       # deterministic: keep head.modified of the source, no time of our own
    font.save(OUT)
    copyright_line = font["name"].getDebugName(0) or ""
    with open(LICENSE_SRC, encoding="utf-8") as f:
        lic = f.read()
    i = lic.find("SIL OPEN FONT LICENSE Version 1.1")
    end = "OTHER DEALINGS IN THE FONT SOFTWARE."
    j = lic.find(end, i) + len(end)                    # the end of this licence, not the next heading: the file names GPL-3+ before it too
    if i < 0 or j < len(end):
        sys.exit("no complete SIL OFL 1.1 in " + LICENSE_SRC)
    body = "\n".join(l[1:] if l.startswith(" ") else l for l in lic[i:j].strip().splitlines())
    body = body.replace("\n.\n", "\n\n")
    with open(os.path.join(OUT_DIR, "OFL.txt"), "w", encoding="utf-8") as f:
        f.write("NotoSansCJKjp-Regular-JIS.otf: a subset (JIS X 0208 + kana + Latin + symbols) of Noto Sans CJK JP Regular,\n"
                "face 0 of NotoSansCJK-Regular.ttc (Ubuntu package fonts-noto-cjk, upstream https://github.com/notofonts/noto-cjk),\n"
                "made by Tools/game/map/extract_jp_font.py. Modified Version under the SIL Open Font License 1.1.\n\n")
        f.write(copyright_line.strip() + "\n\n")
        f.write(body + "\n")
    print("wrote %s: %d code points (%d asked), %.1f MB, face '%s'" % (os.path.relpath(OUT, REPO), len(have), len(want),
                                                                    os.path.getsize(OUT) / 1e6, name))


if __name__ == "__main__":
    main()
