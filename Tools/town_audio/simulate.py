#!/usr/bin/env python3
"""simulate.py - offline mix of the town sound layer, the way Assets/Iwatsuki/Scripts/IwTownSoundscape.cs plays it (phase T,
Design/TownAudio/PLAN.md "Levels"), to check and calibrate Assets/Iwatsuki/Audio/Town/town_sound.json against the lead's T-row targets.

    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/simulate.py                 # report
    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/simulate.py --calibrate     # print the dB values that meet the targets
    options: --times 04:40,10:00,...   --scene auto|evening|night|day   --json <path>

Model (same rules as IwTownSoundscape / IwTownSoundProfile):
  species dB   = base_db + activity(t) + scene_db[scene]; activity linear in dB between keys, wraps at 24:00; activity <= -80 = off;
                 a result <= global.silence_below_db = off. At most min(max_bed_voices, 7 - hotspots(2) - 1) beds, loudest first.
  beds         2D loops, each from IwTownSoundscape.LoopOffset (seed 1, salt = species index); stereo clip: gain on both channels;
                 a mono clip in 2D gets the -3 dB centre pan law (L = R = x / sqrt 2); stereo does not.
  hotspot      the loudest at_hotspots species now; 3D mono, centre pan law as above (ASSUMPTION: Unity pans a 3D source in front of
                 the listener with the same equal-power law), gain = species dB + hotspots.db + 20 log10(min(1, min_distance / d)),
                 faded linearly to 0 between cull_fade_start x max_distance and max_distance.
  bell         3D mono, gain = bell.db + 20 log10(min(1, min_distance / d)) (Unity logarithmic roll-off), M-max of the whole clip.
  chime        2D stereo, gain = chime.db, M-max.
  hum          3D mono at a place, gain = db + 20 log10(min(1, min_distance / d)), faded linearly to 0 from 0.7 x max_distance (IwTownHums.Edge).
  scene        auto: the scene the game loads at that clock time (FR-2): 04:50-16:29 day, 16:30-19:19 evening, 19:20-04:49 night.
Levels: short-term loudness (3 s) median over 20 s, momentary max (audiometrics, the phase B meter). Anchor R_E = -31.1 LUFS.
Not modelled: the 4 Hz update and slew (steady state only), mixer snapshots (Play = 0 dB), distance to the walls.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import townlib as tl  # noqa: E402

FS = tl.FS
R_E = tl.R_E
SILENT = -80.0
MAX_VOICES, HOTSPOTS = 7, 2
TIMES = "02:00,04:40,06:00,08:00,10:00,12:00,14:00,16:00,17:00,18:00,18:40,19:00,19:30,20:00,22:00,23:30"
WIN_S = 20.0

# lead targets (DECISIONS T-rows), relative to R_E
T_BED_DAY = ("10:00", R_E + 2.0)
T_BED_DUSK = ("18:40", R_E - 2.0)
T_BED_DAWN = ("04:40", R_E - 6.0)
T_SPOT_10 = R_E + 3.0
T_SPOT_60_MAX = R_E - 10.0
T_BELL_300 = (R_E + 8.0, 2.0)
T_CHIME = (R_E + 6.0, 2.0)
R_N = -39.6  # night loud bed (S§0)
T_NIGHT = (R_N + 2.0, R_N + 4.0)  # the cricket bed, FR-59
# machines in the street (FR-413), each alone: at 2 m plain at night and under the evening bed; at 10 m 8 dB or more under the cricket bed.
# A transformer hangs 10.5 m up its pole: 9 m from an ear under it, and 10 m along the street
T_HUM_2 = (R_N - 6.0, R_N + 5.0)
T_HUM_10 = R_N - 6.0
T_DUSK = ("17:58", "19:30", R_E - 8.5, R_E - 0.5)  # from New Game into the night: insects all the time, no hole and no jump (FR-412)


def minutes(s):
    if isinstance(s, (int, float)):
        return float(s)
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def activity(keys, m):
    """IwTownSoundProfile.ActivityDb."""
    if not keys:
        return 0.0
    if len(keys) == 1:
        return keys[0][1]
    m = m % 1440.0
    n = len(keys)
    i = n - 1
    for k in range(n):
        if keys[k][0] <= m:
            i = k
        else:
            break
    (ax, ay), (bx, by) = keys[i], keys[(i + 1) % n]
    x = m
    if bx <= ax:
        bx += 1440.0
    if x < ax:
        x += 1440.0
    span = bx - ax
    t = min(1.0, max(0.0, (x - ax) / span)) if span > 1e-4 else 0.0
    return ay + (by - ay) * t


def scene_for(m):
    m = m % 1440.0
    if 4 * 60 + 50 <= m < 16 * 60 + 30:
        return "day"
    if 16 * 60 + 30 <= m < 19 * 60 + 20:
        return "evening"
    return "night"


class Town:
    def __init__(self, path):
        self.path = path
        self.j = json.load(open(path, encoding="utf-8"))
        self.g = self.j["global"]
        self.sp = self.j["species"]
        for s in self.sp:
            s["_keys"] = sorted((minutes(k[0]), float(k[1])) for k in s["activity"])
        self.clips = {}

    def clip(self, rel):
        if rel not in self.clips:
            self.clips[rel] = tl.read(os.path.join(tl.REPO, rel))
        return self.clips[rel]

    def species_db(self, s, m, scene):
        act = activity(s["_keys"], m)
        if act <= SILENT:
            return SILENT
        db = s["base_db"] + act + s.get("scene_db", {}).get(scene, 0.0)
        return SILENT if db <= self.g.get("silence_below_db", -60) else db

    def beds(self, m, scene):
        """[(species index, dB)] of the beds that play (cap, loudest first)."""
        cap = max(0, min(self.g.get("max_bed_voices", 4), MAX_VOICES - HOTSPOTS - 1))
        lv = [(i, self.species_db(s, m, scene)) for i, s in enumerate(self.sp) if s.get("clips")]
        lv = [(i, d) for i, d in lv if d > SILENT]
        lv.sort(key=lambda t: -t[1])          # stable: ties keep the species order, like the C# loop (strict >)
        return lv[:cap]

    def stereo(self, x, g_db):
        g = 10 ** (g_db / 20)
        if x.shape[1] == 1:
            return np.repeat(x * g / np.sqrt(2), 2, axis=1)
        return x * g

    def loop_window(self, x, salt, secs):
        """secs of a looped clip from IwTownSoundscape.LoopOffset (seed 1)."""
        u = (1 * 0.6180339 + salt * 0.3819661) % 1.0
        off = int(u * len(x))
        n = int(secs * FS)
        idx = (off + np.arange(n)) % len(x)
        return x[idx]

    def bed_mix(self, m, scene, only=None):
        secs = WIN_S + 3.0
        out = np.zeros((int(secs * FS), 2))
        parts = {}
        for i, d in self.beds(m, scene):
            if only is not None and i != only:
                continue
            s = self.sp[i]
            x = self.loop_window(self.clip(s["clips"][(1 + i) % len(s["clips"])]), i, secs)
            y = self.stereo(x, d)
            parts[s["id"]] = (d, tl.st_median(y))
            out += y
        return out, parts

    def hotspot_species(self, m, scene):
        best, bd = -1, SILENT
        for i, s in enumerate(self.sp):
            if not s.get("at_hotspots") or not s.get("hotspot_clip"):
                continue
            d = self.species_db(s, m, scene)
            if d <= SILENT:
                continue
            d += s.get("hotspot_db", 0.0)          # per-species hotspot offset (DECISIONS T-6), as IwTownSoundscape.SpotDb
            if best < 0 or d > bd:
                best, bd = i, d
        return best, bd

    def hotspot(self, m, scene, dist):
        h = self.j["hotspots"]
        i, d = self.hotspot_species(m, scene)
        if i < 0:
            return None, -np.inf
        mx = max(1.0, h["max_distance"])
        start = h.get("cull_fade_start", 0.8) * mx
        fade = 1.0 if dist <= start else 0.0 if dist >= mx else 1.0 - (dist - start) / (mx - start)
        if fade <= 0:
            return self.sp[i]["id"], -np.inf
        g = d + h["db"] + 20 * np.log10(min(1.0, h["min_distance"] / dist)) + 20 * np.log10(fade)
        x = self.loop_window(self.clip(self.sp[i]["hotspot_clip"]), 100, WIN_S + 3.0)
        return self.sp[i]["id"], tl.st_median(self.stereo(x, g))

    def bell(self, dist):
        b = self.j["bell"]
        g = b["db"] + 20 * np.log10(min(1.0, b["min_distance"] / dist))
        return tl.m_max(self.stereo(self.clip(b["clip"]), g))

    def chime(self):
        c = self.j["chime"]
        return tl.m_max(self.stereo(self.clip(c["clip"]), c["db"]))


    def hum(self, h, dist):
        mx = h["max_distance"]
        edge = min(1.0, max(0.0, (mx - dist) / (0.3 * mx)))
        if edge <= 0:
            return -np.inf
        g = h["db"] + 20 * np.log10(min(1.0, h["min_distance"] / dist) * edge)
        x = self.clip(h["clip"])
        # the loudest 20 s: a drinks machine's compressor runs only part of the loop
        return max(tl.st_median(self.stereo(np.roll(x, -int(o * FS), axis=0)[:int(WIN_S * FS)], g)) for o in range(0, int(len(x) / FS), 5))


def fmt(v):
    return "  off " if not np.isfinite(v) else "%6.1f" % v


def report(t, times, scene_mode):
    print("town_sound.json: %s  (placeholder %s)" % (os.path.relpath(t.path, tl.REPO), t.j.get("placeholder")))
    print("R_E = %.1f LUFS. Beds: short-term median over %.0f s (LUFS); per species: its own contribution." % (R_E, WIN_S))
    ids = [s["id"] for s in t.sp]
    print("time   scene    beds   vs R_E  leader           n  " + " ".join("%10s" % i[:10] for i in ids))
    rows = {}
    for ts in times:
        m = minutes(ts)
        sc = scene_for(m) if scene_mode == "auto" else scene_mode
        mix, parts = t.bed_mix(m, sc)
        tot = tl.st_median(mix) if parts else -np.inf
        lead = max(parts.items(), key=lambda kv: kv[1][1])[0] if parts else "-"
        rows[ts] = (sc, tot, lead, parts)
        print("%s  %-7s %s  %s  %-15s %2d  %s" % (ts, sc, fmt(tot), ("%+6.1f" % (tot - R_E)) if np.isfinite(tot) else "   -  ", lead,
                                                  len(parts), " ".join("%10s" % (fmt(parts[i][1]) if i in parts else "   -") for i in ids)))
    print()
    print("Hotspot alone (the loudest at_hotspots species; 3D mono, centre pan law), ST median LUFS:")
    for ts in ("10:00", "18:40", "04:40"):
        m = minutes(ts)
        sc = scene_for(m) if scene_mode == "auto" else scene_mode
        line = []
        for dist in (10, 30, 60):
            sid, v = t.hotspot(m, sc, dist)
            line.append("%d m %s" % (dist, fmt(v)))
        bedtot = rows[ts][1] if ts in rows else tl.st_median(t.bed_mix(m, sc)[0])
        print("  %s %-7s %-12s %s   (beds %s)" % (ts, sc, sid, "  ".join(line), fmt(bedtot)))
    print()
    print("Bell M-max (LUFS): " + "  ".join("%d m %s" % (d, fmt(t.bell(d))) for d in (60, 100, 300, 500)))
    print("Chime M-max (LUFS): %s" % fmt(t.chime()))
    print()
    print("True peak of every asset (dBTP):")
    rels = sorted({c for s in t.sp for c in s.get("clips", [])} | {s["hotspot_clip"] for s in t.sp if s.get("hotspot_clip")}
                  | {t.j["bell"]["clip"], t.j["chime"]["clip"]})
    for r in rels:
        x = t.clip(r)
        print("  %-44s %6.2f   %5.1f s %d ch  LUFS-I %6.2f" % (os.path.basename(r), tl.tp_db(x), len(x) / FS, x.shape[1], tl.lufs_i(x)))
    print()
    targets(t, rows, scene_mode)


def targets(t, rows, scene_mode):
    def sc(ts):
        return scene_for(minutes(ts)) if scene_mode == "auto" else scene_mode

    def bed(ts):
        if ts in rows:
            return rows[ts][1], rows[ts][2]
        mix, parts = t.bed_mix(minutes(ts), sc(ts))
        return (tl.st_median(mix) if parts else -np.inf), (max(parts.items(), key=lambda kv: kv[1][1])[0] if parts else "-")

    print("Targets (lead, DECISIONS T-rows):")
    v, _ = bed("10:00")
    print("  beds 10:00 = R_E+2 (%.1f): %s (%+.1f)" % (R_E + 2, fmt(v), v - (R_E + 2)))
    v, lead = bed("18:40")
    print("  beds 18:40 = R_E-2 (%.1f), higurashi leads: %s (%+.1f), leader %s" % (R_E - 2, fmt(v), v - (R_E - 2), lead))
    for ts in ("22:00", "02:00"):
        mix, parts = t.bed_mix(minutes(ts), sc(ts))
        v = tl.st_median(mix) if parts else -np.inf
        print("  beds %s crickets only, R_N+2..+4 (%.1f..%.1f): %s  %s" % (ts, T_NIGHT[0], T_NIGHT[1], fmt(v),
              "yes" if list(parts) == ["crickets"] and T_NIGHT[0] <= v <= T_NIGHT[1] else "NO, playing " + ",".join(parts)))
    lo, hi, least, most, step, before = np.inf, -np.inf, "", "", 0.0, None
    for m in range(minutes(T_DUSK[0]), minutes(T_DUSK[1]) + 1, 2):
        mix, parts = t.bed_mix(m, scene_for(m) if scene_mode == "auto" else scene_mode)
        v = tl.st_median(mix) if parts else -99.0
        now = "%02d:%02d" % (m // 60, m % 60)
        if v < lo:
            lo, least = v, now
        if v > hi:
            hi, most = v, now
        step, before = max(step, abs(v - before) if before is not None else 0.0), v
    print("  beds %s-%s never silent, %.1f..%.1f: %s at %s to %s at %s, at most %.1f dB in 2 minutes  %s" % (
        T_DUSK[0], T_DUSK[1], T_DUSK[2], T_DUSK[3], fmt(lo), least, fmt(hi), most, step,
        "yes" if lo >= T_DUSK[2] and hi <= T_DUSK[3] and step <= 3.0 else "NO"))
    m = minutes("04:40")
    for s_ in ("night", "evening"):
        mix, parts = t.bed_mix(m, s_)
        v = tl.st_median(mix) if parts else -np.inf
        print("  beds 04:40 = R_E-6 (%.1f), higurashi only [%s scene]: %s (%+.1f), playing %s" % (
            R_E - 6, s_, fmt(v), v - (R_E - 6), ",".join(parts)))
    _, v10 = t.hotspot(minutes("10:00"), sc("10:00"), 10)
    _, v60 = t.hotspot(minutes("10:00"), sc("10:00"), 60)
    print("  hotspot 10:00 at 10 m = R_E+3 (%.1f): %s (%+.1f);  at 60 m < R_E-10 (%.1f): %s" % (R_E + 3, fmt(v10), v10 - (R_E + 3),
                                                                                             R_E - 10, fmt(v60)))
    b = t.bell(300)
    print("  bell M-max 300 m = R_E+8+-2 (%.1f): %s (%+.1f)" % (R_E + 8, fmt(b), b - (R_E + 8)))
    c = t.chime()
    print("  chime M-max = R_E+6+-2 (%.1f): %s (%+.1f)" % (R_E + 6, fmt(c), c - (R_E + 6)))
    for h in t.j.get("hums", []):
        near, far = (9, 14) if h["id"] == "transformer_hum" else (2, 10)
        a, b = t.hum(h, near), t.hum(h, far)
        print("  %s at %.1f m %.1f..%.1f: %s (R_N %+.1f);  at %.0f m < %.1f: %s  %s" % (h["id"], near, T_HUM_2[0], T_HUM_2[1], fmt(a), a - R_N, far, T_HUM_10, fmt(b),
              "yes" if T_HUM_2[0] <= a <= T_HUM_2[1] and b < T_HUM_10 else "NO"))


def calibrate(t, scene_mode, rel):
    """Fixed relative bed levels (rel: species id -> dB vs aburazemi) for the day species; one common offset meets the 10:00 target;
    higurashi's base_db then meets 18:40; hotspots.db meets the 10 m target; bell and chime db their M-max targets. Iterated on the
    real mix measurement (ST medians of sums are not exactly power sums)."""
    def sc(ts):
        return scene_for(minutes(ts)) if scene_mode == "auto" else scene_mode
    ref = next(s for s in t.sp if s["id"] == "aburazemi")["base_db"]
    for s in t.sp:
        if s["id"] in rel:
            s["base_db"] = ref + rel[s["id"]]
    for _ in range(6):
        v = tl.st_median(t.bed_mix(minutes(T_BED_DAY[0]), sc(T_BED_DAY[0]))[0])
        for s in t.sp:
            if s["id"] in rel:
                s["base_db"] += T_BED_DAY[1] - v
        hig = next(s for s in t.sp if s["id"] == "higurashi")
        v = tl.st_median(t.bed_mix(minutes(T_BED_DUSK[0]), sc(T_BED_DUSK[0]))[0])
        hig["base_db"] += T_BED_DUSK[1] - v
    _, v10 = t.hotspot(minutes("10:00"), sc("10:00"), 10)
    t.j["hotspots"]["db"] += T_SPOT_10 - v10
    t.j["bell"]["db"] += T_BELL_300[0] - t.bell(300)
    t.j["chime"]["db"] += T_CHIME[0] - t.chime()
    print("calibrated values (round and copy into town_sound.json):")
    for s in t.sp:
        print("  %-16s base_db %.2f" % (s["id"], s["base_db"]))
    print("  hotspots.db %.2f   bell.db %.2f   chime.db %.2f" % (t.j["hotspots"]["db"], t.j["bell"]["db"], t.j["chime"]["db"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", default=tl.JSON_PATH)
    ap.add_argument("--times", default=TIMES)
    ap.add_argument("--scene", default="auto", choices=["auto", "evening", "night", "day"])
    ap.add_argument("--calibrate", action="store_true")
    a = ap.parse_args()
    t = Town(a.json)
    if a.calibrate:
        # day species relative to aburazemi (the dominant one, RESEARCH R3: 63 % of shells in Kawagoe)
        calibrate(t, a.scene, {"aburazemi": 0.0, "minminzemi": -2.0, "tsukutsukuboshi": -1.0, "niiniizemi": -3.0})
        return
    report(t, a.times.split(","), a.scene)


if __name__ == "__main__":
    main()
