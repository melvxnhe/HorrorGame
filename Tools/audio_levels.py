#!/usr/bin/env python3
"""audio_levels.py - one level table and mix check for the whole game (full review 11-17, 11-8; DECISIONS FR-115). Run by verify_all.sh.

    PY=/home/user/ftf_audio_work/venv/bin/python
    $PY Tools/audio_levels.py                          the table, the scenes, the crossing and the import settings; exit 1 on a FAIL
    $PY Tools/audio_levels.py --set RailSounds.gate_low=0.22,IwTrainSystem.rollGain=0.6      try other gains (nothing is written)
    $PY Tools/audio_levels.py --selftest               a gate alarm at full gain, a train at full gain, a new clip without a row ... must FAIL

A check of single files cannot see what the player hears: the gate alarm was louder than the big sting although its file was fine.
Tools/audio_levels.json says for each sound which clip plays, where its gain stands in the code, how near the player is, and the range
its loudest moment may have. This script reads the gains from the C# files each time (there is no second copy to keep in step), measures
the clip and prints the level next to the beds.

  level     loudest 400 ms of the clip (momentary max, BS.1770, the phase B meter) + gains + Unity's logarithmic roll-off
            20 log10(min / distance) beyond the min distance. Relative to R_E = -31.1 LUFS, the evening bed (S§0); "ref": "N" = the
            night bed R_N = -39.6. A mono source keeps its loudness whatever its pan (equal-power law, as Tools/town_audio/simulate.py).
  scenes    a public field is stored in the scenes, and the stored value wins over the code. Every scene that holds the component must
            store what the code says; if not, the scene has to be patched or assembled again.
  crossing  a six-car train passes the level crossing next to the player: roll, motor, clatter, bell and the evening bed, 12 phases,
            train on one side and in front. True peak and loudest moment have a limit; there is no limiter in the game (audio rule 8).
  listed    every clip under Assets/ has a row (or a part in the crossing), or lies in one of the few folders of "elsewhere", which another
            check measures. Their number of clips stands in the table, so a new clip is reported there too.
  imports   no sound under Assets/ is imported with preload off: PlayOneShot of a clip that is not loaded comes late or not at all.
Needs numpy, scipy, soundfile and docs/fears-to-fathom-audio/tools/audiometrics.py (or its folder in PYTHONPATH). Under 10 s, the selftest 15 s.
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(REPO, "docs", "fears-to-fathom-audio", "tools"))
import audiometrics as am  # noqa: E402

TABLE = "Tools/audio_levels.json"
FS = 48000
REF = {"E": -31.1, "N": -39.6}
SOUND = (".wav", ".ogg", ".mp3", ".aif", ".aiff", ".flac")
NUM = r"(-?\d+(?:\.\d+)?)f?\b"


class Repo:
    """Files of the repo, read once, and the gains given with --set."""

    def __init__(self, override=None):
        self.texts, self.clips, self.over, self.used = {}, {}, dict(override or {}), set()

    def text(self, rel):
        if rel not in self.texts:
            p = os.path.join(REPO, rel)
            self.texts[rel] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
        return self.texts[rel]

    def clip(self, rel):
        if rel not in self.clips:
            x, fs = sf.read(os.path.join(REPO, rel), always_2d=True)
            if fs != FS:
                raise ValueError(f"{rel}: {fs} Hz, not {FS}")
            self.clips[rel] = x
        return self.clips[rel]

    def guid(self, rel):
        m = re.search(r"^guid: (\w{32})", self.text(rel + ".meta"), re.M)
        return m.group(1) if m else ""


def gain(repo, g):
    """One gain of the table -> (linear factor, "Class.name" or "" for a constant, C# file, field). ValueError when the code has no value."""
    if "const" in g:
        return float(g["const"]), "", "", ""
    src, cls = repo.text(g["cs"]), os.path.basename(g["cs"]).split(".")[0]
    names = g.get("field") or [g["name"]]
    names = [names] if isinstance(names, str) else names
    val, name = None, names[0]
    for n in names:                                         # a list = the first field that exists (a newer field before the older one)
        m = re.search(rf"\b{n}\s*=\s*{NUM}", src) if "field" in g else None
        if m:
            val, name = float(m.group(1)), n
            break
    for pat in g.get("re", []):
        m = re.search(pat, src) if val is None else None
        if m:
            val = float(m.group(1))
    if val is None:
        val = g.get("else")
    for n in names:                                         # --set wins; it may name a field that the code does not have yet
        if f"{cls}.{n}" in repo.over:
            val, name = repo.over[f"{cls}.{n}"], n
            repo.used.add(f"{cls}.{n}")
            break
    key = f"{cls}.{name}"
    if val is None:
        raise ValueError(f"no value for {key} in {g['cs']}: the code changed, fix {TABLE}")
    val = float(val)
    return (10 ** (val / 20) if g.get("unit") == "dB" else val), key, g["cs"], (name if "field" in g else "")


def m_max(x):
    n = int(0.4 * FS)
    if len(x) < n:                                          # a clip shorter than one block: silence after it, as in the game
        x = np.vstack([x, np.zeros((n - len(x), x.shape[1]))])
    return float(np.max(am.momentary(x, FS, hop_s=0.01)[1]))


def check_sounds(repo, table):
    out, fields = [], {}
    for s in table["sounds"]:
        ref = s.get("ref", "E")
        try:
            db = m_max(repo.clip(s["clip"]))
            for g in s["gain"]:
                lin, key, cs, field = gain(repo, g)
                db += 20 * np.log10(max(lin, 1e-6))
                if field:
                    fields[(cs, field)] = lin if g.get("unit") != "dB" else 20 * np.log10(lin)
        except (ValueError, OSError, RuntimeError) as e:
            out.append((False, f"{s['id']}: {e}"))
            continue
        lo, hi = s["range"]
        db += 20 * np.log10(min(1.0, s.get("min", 1.0) / s.get("at", 1.0)))
        rel = db - REF[ref]
        out.append((lo - 0.05 <= rel <= hi + 0.05, f"{s['id']:20s} {db:6.1f} LUFS = R_{ref} {rel:+5.1f}   allowed {lo:+} .. {hi:+}   {s['what']}"))
    return out, fields


def scene_files():
    for root, dirs, files in os.walk(os.path.join(REPO, "Assets", "Iwatsuki", "Scenes")):
        dirs.sort()
        for f in sorted(files):
            if f.endswith(".unity"):
                yield os.path.relpath(os.path.join(root, f), REPO).replace(os.sep, "/")


def blocks(text, needle):
    """The YAML objects of a scene that contain the needle."""
    i = text.find(needle) if needle else -1
    while i >= 0:
        a, b = text.rfind("\n--- ", 0, i), text.find("\n--- ", i)
        b = len(text) if b < 0 else b
        yield text[a:b]
        i = text.find(needle, b)


def check_scenes(repo, fields, table):
    out, n, bells = [], 0, 0
    bell = table["crossing"]["bell"]
    try:
        bell_vol = gain(repo, bell["gain"])[0]
    except ValueError:
        bell_vol = None                                     # reported by the crossing part
    for rel in scene_files():
        text = repo.text(rel)
        for (cs, field), want in sorted(fields.items()):
            g = repo.guid(cs)
            for b in blocks(text, f"m_Script: {{fileID: 11500000, guid: {g}" if g else ""):
                m = re.search(rf"^  {field}: (-?[\d.]+)$", b, re.M)       # a field that is not stored yet takes the value of the code
                n += 1 if m else 0
                if m and abs(float(m.group(1)) - want) > 1e-3:
                    out.append((False, f"{os.path.basename(rel)} stores {field} {m.group(1)}, the code of {os.path.basename(cs)} says {want:g}: patch the scene"))
        for b in blocks(text, "m_Resource: {fileID: 8300000, guid: " + repo.guid(bell["clip"])):       # an AudioSource with this clip
            m = re.search(r"^  m_Volume: ([\d.]+)$", b, re.M)
            bells += 1 if m else 0
            if m and bell_vol is not None and abs(float(m.group(1)) - bell_vol) > 1e-3:
                out.append((False, f"{os.path.basename(rel)} stores the crossing bell at {m.group(1)}, the code says {bell_vol:g}: patch the scene"))
        repo.texts.pop(rel)                                 # 15 MB each
    ok = not out and n > 0 and bells > 0                    # nothing found = the check is blind, not a pass
    out.append((ok, f"scenes: {n} stored gains and {bells} crossing bells looked at, {len(out)} differ from the code"))
    return out


def loop(x, pitch, off, n):
    t = (off + np.arange(n) * pitch) % len(x)
    i = t.astype(int)
    f = t - i
    return x[i] * (1 - f) + x[(i + 1) % len(x)] * f


def crossing_mix(repo, c, k, v, effort, side, phase):
    """8 s at the barrier, the way IwTrainSystem.Sound / Events and the bell source play it. side 0 = the train in front, 1 = at the side."""
    n, vmax, rng = 8 * FS, c["vMax"], np.random.default_rng(1000 + phase)
    sp = min(v / vmax, 1.0)
    clip = {a: repo.clip(p)[:, 0] for a, p in c["clips"].items()}
    m = loop(clip["roll"], 0.6 + 0.5 * sp, rng.random() * len(clip["roll"]), n) * k["roll"] * min(sp * 1.2, 1.0)
    m += loop(clip["motor"], 0.45 + 0.9 * sp, rng.random() * len(clip["motor"]), n) * k["motor"] * (0.25 + 0.75 * effort)
    at = np.array(sorted(c["cars"] * 10 - (20 * (q + 0.5) + b * 6.9) for q in range(c["cars"]) for b in (-1, 1)))      # the bogies
    t = (at - at[0]) / v + 0.5 + rng.random() * 0.05
    hit = clip["clack"] * k["clack"] * min(0.3 + v / vmax, 1.0)
    for i, ti in enumerate(t):                              # one voice: the next bogie cuts the clip
        a = int(ti * FS)
        e = min(n, a + len(hit), int(t[i + 1] * FS) if i + 1 < len(t) else n)
        if a < n:
            m[a:e] += hit[:e - a]
    m += loop(clip["bell"], 1.0, rng.random() * len(clip["bell"]), n) * k["bell"]
    th = (side + 1) * np.pi / 4                             # equal-power pan; train and bell stand on the same side at the barrier
    out = np.column_stack([m * np.cos(th), m * np.sin(th)])
    bed = repo.clip(c["bed"])
    o = int(rng.random() * (len(bed) - n))
    return out + bed[o:o + n] * 10 ** (c["bedDb"] / 20)


def check_crossing(repo, table):
    c = table["crossing"]
    try:
        k = {a: gain(repo, g)[0] for a, g in c["gains"].items()}
        k["bell"] = gain(repo, c["bell"]["gain"])[0]
        c = dict(c, clips=dict(c["clips"], bell=c["bell"]["clip"]))
        for p in [c["bed"], *c["clips"].values()]:
            repo.clip(p)
    except (ValueError, OSError, RuntimeError) as e:        # a renamed field, or a clip that is missing (or only an LFS pointer)
        return [(False, f"crossing: {e}")], {}
    fields = {(g["cs"], gain(repo, g)[3]): k[a] for a, g in c["gains"].items()}
    out = []
    for case in c["cases"]:
        mixes = [crossing_mix(repo, c, k, case["v"], case["effort"], side, p) for side in (0, 1) for p in range(c["phases"] // 2)]
        tp = max(float(am.true_peak_dbtp(x, FS)) for x in mixes)
        mm = max(m_max(x) for x in mixes)
        ok = tp <= c["tpMax"] and mm - REF["E"] <= c["mMax"]
        out.append((ok, f"crossing at {case['v']:g} m/s: true peak {tp:+.1f} dBTP (limit {c['tpMax']}), loudest {mm:.1f} LUFS = R_E {mm - REF['E']:+.1f} "
                        f"(limit {c['mMax']:+}); roll {k['roll']:g} motor {k['motor']:g} clatter {k['clack']:g} bell {k['bell']:g}"))
    return out, fields


def sound_files():
    out = []
    for root, _, files in os.walk(os.path.join(REPO, "Assets")):
        out += [os.path.relpath(os.path.join(root, f), REPO).replace(os.sep, "/") for f in files if f.lower().endswith(SOUND)]
    return sorted(out)


def check_listed(table, clips):
    c, other = table["crossing"], table["elsewhere"]
    rows = {s["clip"] for s in table["sounds"]} | {c["bed"], c["bell"]["clip"], *c["clips"].values()}
    out = []
    for e in other:
        n = sum(1 for p in clips if p.startswith(e["folder"]))
        if n != e["count"]:
            out.append((False, f"listed: {n} clips in {e['folder']}, {TABLE} knows {e['count']}: measure the new one there ({e['why']}), then set the count"))
    bare = [p for p in clips if p not in rows and not p.startswith(tuple(e["folder"] for e in other))]
    out += [(False, f"listed: {p} has no row in {TABLE}: nobody knows how loud it plays") for p in bare]
    out.append((not out and len(clips) > 0, f"listed: {len(clips)} clips, {len(bare)} without a row, {sum(e['count'] for e in other)} measured elsewhere"))
    return out


def check_imports():
    bad, n = [], 0
    for root, _, files in os.walk(os.path.join(REPO, "Assets")):
        for f in files:
            if f.lower().endswith((".wav.meta", ".ogg.meta", ".mp3.meta")):
                n += 1
                with open(os.path.join(root, f), encoding="utf-8") as h:
                    if "preloadAudioData: 0" in h.read():
                        bad.append(os.path.relpath(os.path.join(root, f), REPO))
    return [(False, f"imports: preload is off: {b}") for b in sorted(bad)] + [(not bad and n > 0, f"imports: {n} sounds, {len(bad)} with preload off")]


def run(override=None, scenes=True):
    repo = Repo(override)
    table = json.loads(repo.text(TABLE))
    res, fields = check_sounds(repo, table)
    cr, f2 = check_crossing(repo, table)
    res += cr
    if scenes:
        res += check_scenes(repo, {**fields, **f2}, table) + check_listed(table, sound_files()) + check_imports()
    res += [(False, f"--set {k}: no such gain in {TABLE}") for k in repo.over if k not in repo.used]
    return res


def selftest():
    """The faults this script was written for, put back on purpose (scenes and imports are not needed for that)."""
    ok = True
    for name, start, over in (("a gate alarm at full gain", "gate_low", {"RailSounds.gate_low": 1.0}),
                              ("a train at full gain", "crossing at 22.2", {"IwTrainSystem.rollGain": 1.0, "IwTrainSystem.motorGain": 0.6, "IwTrainSystem.clackGain": 1.0}),
                              ("bus doors at full gain", "bus_door_chime", {"IwBusSystem.chimeGain": 1.0, "IwBusSystem.fxGain": 1.0}),
                              ("the train's brakes at the old gain", "brake_squeal", {"PlatformTrain.brake_squeal": 0.6}),
                              ("the departure melody at the old gain", "depart_melody", {"PlatformTrain.depart_melody": 0.8})):
        hit = any(not good and line.startswith(start) for good, line in run(over, scenes=False))
        ok &= hit
        print(f"selftest: {'PASS' if hit else 'FAIL'}: {name} is reported")
    table, clips = json.loads(Repo().text(TABLE)), sound_files()
    for name, more in (("a new clip without a row", "Assets/Game/Audio/New/bell.wav"), ("a new clip in a folder measured elsewhere", table["elsewhere"][0]["folder"] + "UI/New.ogg")):
        hit = all(good for good, _ in check_listed(table, clips)) and any(not good for good, _ in check_listed(table, sorted(clips + [more])))
        ok &= hit
        print(f"selftest: {'PASS' if hit else 'FAIL'}: {name} is reported")
    return ok


def main():
    ap = argparse.ArgumentParser(description="level table and mix check of the game")
    ap.add_argument("--set", default="", help="Class.name=value,... : other gains for this run")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        ok = selftest()
        print("audio_levels selftest:", "OK" if ok else "FAIL")
        return 0 if ok else 1
    res = run({k: float(v) for k, v in (p.split("=") for p in a.set.split(",") if p)}, scenes=not a.set)
    for ok, line in res:
        print("PASS" if ok else "FAIL", line)
    bad = sum(1 for ok, _ in res if not ok)
    print(f"audio_levels: {'ALL PASS' if not bad else str(bad) + ' FAIL'} ({len(res)} lines)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
