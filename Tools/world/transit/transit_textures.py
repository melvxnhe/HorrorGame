"""transit_textures.py - stop plates and timetable panels of the community-bus stops (transit owner; Design/Transit/BUILD_PROMPT.md B1).

Writes Assets/Iwatsuki/Art/Textures/Transit_<Name>/Transit_<Name>_Color.png at 1024 x 1024:
  Transit_BusSign_<stop>                 round stop plate (both faces of the disc): teal ring, stop name, さいたま市コミュニティバス
  Transit_BusTimetable_<stop>_<dir>      timetable panel: stop, direction (方面), weekday departures from iwatsuki_buses.json, 運休 notes
Own work: Pillow drawing + numpy grime through the helpers of streets_textures.py, fixed seeds, deterministic. Fonts Noto Sans CJK JP
(SIL OFL 1.1, in CREDITS.md). Public names only (stop names, the city's public route name, answer 8 of the build prompt); the colours
are invented, no operator mark or logo (WORLD.md "no real business names or logos"). Departure times are the public timetable
(Tools/town_life/bus_timetable.py lists the source).

Run:  /home/user/bpyvenv/bin/python Tools/world/transit/transit_textures.py    (about 3 s; transit_build.py runs it first)
"""
import os
import sys

from PIL import ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "textures"))
import transit_common as C  # noqa: E402
import streets_textures as T  # noqa: E402
from streets_textures import N, canvas, font, text_fit  # noqa: E402
from streets_fill_textures import grime  # noqa: E402
from PIL import Image  # noqa: E402

TEAL = C.COLOUR_RING
ACCENT = C.COLOUR_ACCENT
INK = (28, 30, 32)
WRITTEN = []


def save(name, img, kind="Color"):
    d = os.path.join(C.TEX_DIR, "Transit_" + name)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "Transit_%s_%s.png" % (name, kind))
    if img.size != (N, N):
        img = img.resize((N, N), Image.LANCZOS)
    img.save(p)
    WRITTEN.append(os.path.relpath(p, C.REPO))
    return p


def stop_plate(stop):
    """Disc UVs cover the square (panel_uv of the kit); outside the disc = pole grey. Same art on both faces."""
    img = canvas(N, N, (150, 150, 150))
    d = ImageDraw.Draw(img)
    d.ellipse((8, 8, N - 8, N - 8), fill=TEAL)
    d.ellipse((64, 64, N - 64, N - 64), fill=(247, 247, 242))
    text_fit(d, (190, 170, N - 190, 260), "さいたま市", TEAL, 70)
    text_fit(d, (150, 262, N - 150, 340), "コミュニティバス", TEAL, 70)
    d.rectangle((150, 360, N - 150, 368), fill=TEAL)
    name = stop["name_ja"]
    text_fit(d, (110, 390, N - 110, 600), name, INK, 210 if len(name) <= 5 else 150)
    text_fit(d, (200, 610, N - 200, 670), stop["kana"], (80, 82, 84), 46, bold=False)
    d.rounded_rectangle((300, 700, N - 300, 830), radius=24, fill=ACCENT)
    text_fit(d, (310, 708, N - 310, 822), "No.%d" % stop["no"], (255, 255, 255), 90)
    save("BusSign_" + stop["id"], grime(img, "tx:" + stop["id"], 0.035))


def timetable(stop, dir_row, tt):
    termini = tt["termini_ja"]
    to = termini[dir_row["dir"]]
    img = canvas(600, 1000, (245, 245, 240))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 600, 118), fill=TEAL)
    text_fit(d, (20, 8, 580, 64), "時刻表", (255, 255, 255), 54)
    text_fit(d, (20, 64, 580, 112), tt["public_name_ja"], (255, 255, 255), 34)
    text_fit(d, (20, 128, 580, 190), stop["name_ja"], INK, 52)
    d.rounded_rectangle((24, 198, 576, 262), radius=10, fill=ACCENT)
    text_fit(d, (34, 202, 566, 258), "%s 方面" % to, (255, 255, 255), 44)
    d.rectangle((24, 274, 576, 316), fill=(222, 236, 233))
    text_fit(d, (34, 276, 300, 314), "平日", TEAL, 32)
    text_fit(d, (300, 276, 566, 314), "時 : 分", (90, 92, 94), 26, bold=False)
    by_hour = {}
    for hm in dir_row["listed"]:
        h, m = hm.split(":")
        by_hour.setdefault(int(h), []).append(m)
    f = font(34, bold=False)
    y = 330
    for h in range(7, 20):
        d.line((24, y, 576, y), fill=(190, 192, 188), width=2)
        d.text((70, y + 22), "%d" % h, fill=TEAL, font=font(32), anchor="mm")
        d.line((112, y, 112, y + 43), fill=(190, 192, 188), width=2)
        if h in by_hour:
            d.text((140, y + 22), "   ".join(by_hour[h]), fill=INK, font=f, anchor="lm")
        y += 43
    d.line((24, y, 576, y), fill=(190, 192, 188), width=2)
    fares = tt["fares"]
    text_fit(d, (24, y + 10, 576, y + 46), "運賃 現金 %d円 / IC %d円〜" % (fares["core_cash"], fares["core_ic"]), INK, 28, bold=False)
    text_fit(d, (24, y + 48, 576, y + 84), "土曜・日曜・祝日 運休  12/29〜1/3 運休", (180, 40, 34), 28)
    save("BusTimetable_%s_%d" % (stop["id"], dir_row["dir"]), grime(img, "tt:%s%d" % (stop["id"], dir_row["dir"]), 0.035))


def main():
    tt = C.load_timetable()
    wanted = {p["stop"] for p in C.pole_frames()}
    for stop in tt["stops"]:
        if stop["id"] not in wanted:
            continue
        stop_plate(stop)
        for row in stop["departures"]:
            timetable(stop, row, tt)
    for p in WRITTEN:
        print("[transit-tex]", p)
    return WRITTEN


if __name__ == "__main__":
    main()
