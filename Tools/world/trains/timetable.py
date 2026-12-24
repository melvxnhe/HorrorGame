"""timetable.py - writes Assets/Iwatsuki/Layout/iwatsuki_trains.json, the train timetable of Living Iwatsuki M4
(Design/TownLife/BUILD_PROMPT.md 8.2, DECISIONS TL-18).

Source (read 2026-12-14, NAVITIME, Tobu Urban Park Line, weekday timetable of Tue 15 Dec 2026; used as the pattern for the game's
Friday 15 August, a weekday; Obon week runs the weekday timetable):
  westbound  Iwatsuki -> Omiya departures:  https://www.navitime.co.jp/diagram/depArrTimeList?departure=00001434&arrival=00005564&line=00000810&updown=0
  eastbound  Omiya -> Iwatsuki arrivals:    https://www.navitime.co.jp/diagram/depArrTimeList?departure=00005564&arrival=00001434&line=00000810&updown=1
Trains that start at Iwatsuki going west (05:01, 06:44) or end at Iwatsuki coming from Omiya (08:48, 21:41, 00:58) never pass the
crossing and are left out. Every passing train stops at Iwatsuki: eastbound trains leave DWELL s after the listed arrival,
westbound trains arrive DWELL s before the listed departure.
Consists: Omiya - Kashiwa runs 6-car sets (Trafficnews 2026-06-12, https://trafficnews.jp/post/676998); the 5-car type (since
March 2025) is mostly east of Kashiwa, so about one train in seven here is a 5-car set, picked by a fixed hash of the time.
Run: python3 Tools/world/trains/timetable.py
"""
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Layout", "iwatsuki_trains.json")
DWELL = 30.0

WEST_DEP = """05:16 05:25 05:37 05:49 05:56
06:04 06:10 06:18 06:25 06:32 06:40 06:48 06:53 06:58
07:03 07:08 07:13 07:17 07:22 07:27 07:31 07:36 07:41 07:45 07:50 07:54 07:59
08:04 08:09 08:14 08:21 08:27 08:35 08:44 08:52
09:02 09:12 09:19 09:24 09:33 09:39 09:44 09:56
10:07 10:15 10:20 10:27 10:37 10:45 10:50 10:57
11:08 11:17 11:25 11:30 11:38 11:47 11:55
12:00 12:08 12:17 12:25 12:30 12:38 12:47 12:55
13:00 13:08 13:17 13:25 13:30 13:38 13:47 13:55
14:00 14:08 14:17 14:25 14:30 14:38 14:47 14:55
15:00 15:08 15:17 15:25 15:30 15:38 15:47 15:55
16:00 16:08 16:17 16:24 16:29 16:38 16:47 16:54 16:59
17:05 17:11 17:19 17:25 17:33 17:41 17:49 17:57
18:05 18:12 18:21 18:29 18:38 18:45 18:54
19:01 19:09 19:16 19:24 19:31 19:40 19:49 19:55
20:04 20:11 20:20 20:31 20:40 20:48 20:55
21:04 21:17 21:26 21:35 21:45 21:55
22:05 22:15 22:27 22:40 22:48
23:02 23:19 23:33 23:42 23:59
00:16 00:28"""

EAST_ARR = """05:36 05:51
06:02 06:11 06:19 06:25 06:34 06:43 06:51 06:56
07:01 07:09 07:14 07:21 07:25 07:31 07:36 07:40 07:45 07:50 07:54 07:59
08:04 08:08 08:13 08:17 08:22 08:27 08:32 08:37 08:42 08:53
09:02 09:09 09:15 09:23 09:32 09:42 09:48 09:54
10:04 10:12 10:19 10:26 10:38 10:45 10:51 10:58
11:07 11:15 11:22 11:28 11:38 11:45 11:52 11:58
12:07 12:15 12:22 12:28 12:38 12:45 12:52 12:58
13:08 13:15 13:22 13:28 13:38 13:45 13:52 13:58
14:08 14:15 14:22 14:28 14:38 14:45 14:52 14:58
15:08 15:15 15:22 15:28 15:38 15:45 15:52 15:58
16:08 16:15 16:22 16:28 16:36 16:45 16:52 16:57
17:07 17:16 17:24 17:30 17:36 17:42 17:50
18:00 18:09 18:17 18:24 18:31 18:39 18:47 18:54
19:02 19:11 19:18 19:26 19:33 19:42 19:49 19:56
20:03 20:10 20:20 20:27 20:36 20:46 20:56
21:06 21:17 21:26 21:34 21:47 21:56
22:08 22:20 22:30 22:40 22:50 22:59
23:10 23:23 23:37 23:52
00:07 00:22 00:35 00:49"""

# rapid trains (急行 / 区間急行) at Iwatsuki: they stop here too (all trains stop at Iwatsuki), so they behave like the others.
# Train rides (Design/Train/BUILD_PROMPT.md R1): per train the Iwatsuki track, the service type, the destination and the arrival /
# departure offsets at the next stops. Sources (read 2026-12-18, Yahoo timetable, weekday, research note station_and_line.md):
#   - weekday evening Kashiwa-bound departures with marks: 18:55 七光台, 19:18 野田市, 19:50 七光台, 20:57 野田市, 22:50 春日部,
#     23:52 高柳, 0:22 七光台, 0:36 七光台, 0:49 春日部; every other eastbound train runs to 柏; every westbound train to 大宮.
#   - weekday 区間急行: Omiya-bound 9:19 and 9:39, Kashiwa-bound 16:22 and 16:52 (departures); weekday daytime 急行 (twice an hour
#     10:15-16:54 / 9:49-15:52) are not listed train by train in the note, so they stay 各駅停車 here (DECISIONS R-2).
#   - ride times: Iwatsuki -> Higashi-Iwatsuki 3 min, Iwatsuki -> Nanasato 3 min (local); dwell at the small stops 30 s like Iwatsuki.
# Tracks at Iwatsuki: 1 = side platform, to Omiya (westbound); 3 = island, to Kashiwa (eastbound); 2 = middle track of the island, used
# by trains that wait for an express (Saturday pattern, not in the weekday table) - so every weekday train here is on 1 or 3.
DEST_EAST_MARKED = {"18:55": "nanakodai", "19:18": "nodashi", "19:50": "nanakodai", "20:57": "nodashi", "22:50": "kasukabe",
                    "23:52": "takayanagi", "00:22": "nanakodai", "00:36": "nanakodai", "00:49": "kasukabe"}
RAPID = {(1, "09:19"): "section_rapid", (1, "09:39"): "section_rapid", (0, "16:22"): "section_rapid", (0, "16:52"): "section_rapid"}
RIDE_NEXT_MIN = 3.0          # Iwatsuki <-> Higashi-Iwatsuki and Iwatsuki <-> Nanasato, local


def minutes(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def consist(minute, d):
    return 1 if ((minute * 2654435761 + d * 97) >> 7) % 7 == 0 else 0


def main():
    trains = []
    for d, txt, off in ((0, EAST_ARR, DWELL), (1, WEST_DEP, -DWELL)):
        for tok in txt.split():
            m = minutes(tok)
            # station event = the moment the train starts (east: departs) or stops (west: arrives) at Iwatsuki, in minutes
            ev = m + (off / 60.0 if d == 0 else 0.0)
            if d == 1:
                ev = m - DWELL / 60.0       # arrival = listed departure - dwell
            t = {"dir": d, "listed": tok, "event": round(ev, 4), "consist": consist(m, d)}
            # departure minute at Iwatsuki (east: listed arrival + dwell; west: listed departure)
            dep = m + DWELL / 60.0 if d == 0 else float(m)
            dep_tok = "%02d:%02d" % ((int(round(dep)) // 60) % 24, int(round(dep)) % 60)
            t["track"] = 3 if d == 0 else 1
            t["type"] = RAPID.get((d, dep_tok), RAPID.get((d, tok), "local"))
            if d == 0:
                dest = "kashiwa"
                for k, v in DEST_EAST_MARKED.items():
                    km = minutes(k)
                    if 0 <= (km - m) % 1440 <= 1:
                        dest = v
                t["dest"] = dest
                # next stop east (Higashi-Iwatsuki): arrives RIDE_NEXT_MIN after leaving Iwatsuki; previous stop west (Nanasato) left
                # RIDE_NEXT_MIN before it reached Iwatsuki
                t["nextArr"] = round(RIDE_NEXT_MIN, 3)
                t["prevDep"] = round(-RIDE_NEXT_MIN, 3)
            else:
                t["dest"] = "omiya"
                t["nextArr"] = round(RIDE_NEXT_MIN, 3)      # Nanasato, after leaving Iwatsuki
                t["prevDep"] = round(-RIDE_NEXT_MIN, 3)     # Higashi-Iwatsuki, before reaching Iwatsuki
            trains.append(t)
    trains.sort(key=lambda t: (t["event"], t["dir"]))
    data = {
        "note": "Generated by Tools/world/trains/timetable.py (sources in its docstring). dir 0 = eastbound (towards Kasukabe, +s on "
                "the world line, left track), dir 1 = westbound (towards Omiya, -s, the other track). event = minute of the day the "
                "train leaves (dir 0) or reaches (dir 1) its stop at Iwatsuki. consist 0 = 6-car set, 1 = 5-car set. Rides (R1): track "
                "= Iwatsuki platform track (1 to Omiya, 3 to Kashiwa), type = local | section_rapid | rapid, dest = destination key "
                "(RailNames), nextArr = minutes from leaving Iwatsuki to reaching the next stop in the train's direction, prevDep = "
                "minutes from leaving the previous stop to reaching Iwatsuki (negative).",
        "source": "NAVITIME Tobu Urban Park Line, Iwatsuki, weekday (Tue 15 Dec 2026), read 2026-12-14",
        "dwellSeconds": DWELL,
        "trains": trains,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    n5 = sum(t["consist"] for t in trains)
    print("wrote", OUT, len(trains), "trains,", n5, "5-car")


if __name__ == "__main__":
    main()
