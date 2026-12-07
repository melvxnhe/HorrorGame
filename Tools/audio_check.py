#!/usr/bin/env python3
"""audio_check.py - Phase B acceptance checker (the audio counterpart of look_check.py).

Spec: docs/fears-to-fathom-audio/evidence/analysis/recreation_spec.md ("S§"), targets table S§11.3.
Measurements: docs/fears-to-fathom-audio/tools/audiometrics.py only (imported, never edited).
Needs numpy, scipy, soundfile (the venv /home/user/ftf_audio_work/venv has them).

    python Tools/audio_check.py assets Assets/FtfAudio/Audio/            # asset hygiene, every file under it
    python Tools/audio_check.py assets some_bed.wav foot1.wav foot2.wav
    python Tools/audio_check.py render walk.wav --target A-ANCH,A-LRA --stem-dir stems/ --events walk.csv
    python Tools/audio_check.py render night_feet.wav --target A-FEET-N --events n.csv --ref evening_feet.wav --ref-events e.csv

Output: one line per check   PASS|FAIL|INFO <file> <check> <value> <target>   (no spaces inside a field), then a count.
Exit code 0 = no FAIL, 1 = at least one FAIL, 2 = usage error.

---------------------------------------------------------------------------------------------------
MODE assets   (S§11.3 A-ASSET, A-LOOP, A-SPEC, A-WIDTH, A-FEET-SET, A-UNIQ(count), A-STING-SPEC, A-T20, A-RISE, A-VOICE)
---------------------------------------------------------------------------------------------------
The category comes from the folder under Assets/FtfAudio/Audio/ (table FOLDER_CATEGORY: the path components
are matched anywhere in the path, so a copy in a temp folder works) refined by keywords in the file name
(night/evening, hum, car, alarm, low/heart/big, phone/radio, body/breath/gasp/hmm). A sidecar `<file>.check.json` overrides:
    {"category": "bed_night", "loop": true, "min_len_s": 120, "tp_max_dbtp": -3, "roomtone": false}
Categories: see CATEGORIES (channels, true-peak limit, loop, minimum length per S§9.2, S§4.5, S§11.3).

---------------------------------------------------------------------------------------------------
MODE render   (S§11.3 render targets; --target ID[,ID...] ; ID = key of RENDER_TARGETS, "-E"/"-N" suffix = --tod)
---------------------------------------------------------------------------------------------------
  <wav>            the mix render (48 kHz float stereo, S§11.1); other rates are resampled with soxr
  --stem-dir DIR   stems written by the capture: Beds.wav, Underscore.wav, Positional.wav, Footsteps.wav,
                   Stings2D.wav, Located3D.wav (any case). A missing stem falls back to <wav> with an INFO line
                   (use it when you pass the stem itself as <wav>).
  --events CSV     event log of FtfAudioEventLog, columns t,cue,clip,gainDb,pitch,x,y,z,group,surface
                   (t = rendered samples / 48000 = the WAV clock, S§11.1)
  --ref WAV / --ref-events CSV   second render: A-FEET-N (the evening one), A-PAN (the dual-mono one)
  --tod e|n        evening / night constants (needed by A-STEP-BED, A-QUIET, A-K, A-Y, A-U, A-FEET-N ...)
  --t a,b,c        explicit event times (s); otherwise taken from the event log by --cue-regex (default per target)
  --window a,b     restrict the measurement to [a,b] s (A-ANCH, A-BED, A-QUIET, A-LRA, A-TP)
  --mode walk|sprint|tour   A-INT (walk or sprint segment), A-LRA (walk <= 6 LU, tour >= 20 LU)
  --clips-dir DIR  where the footstep clips named in the log are found (recursive; default Assets/FtfAudio/Audio/Foley/Footsteps).
                   A-FEET window (S§11.3): detected onset nearest the log stamp (within 50 ms) to onset + clip length / pitch
  --step-len S     window length for a step whose clip is not found (default 0.30 s)
  --ep1-exact      A-JIT expects pitch 1.00 and gain 0 (FtfFootsteps.ep1Exact)
  --dists 1,2,4,8 --min-dist 1 --seg-len 3   A-ROLL

Where the spec leaves something open, the choice is a comment at the function (search for "ASSUMPTION").
Two helpers named in S§11.1 are public: cut_swap_time() and step_stats().
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "docs", "fears-to-fathom-audio", "tools")))
import audiometrics as am  # noqa: E402

FS = 48000
AUDIO_EXT = (".wav", ".flac", ".ogg", ".mp3", ".aif", ".aiff")

# ==========================================================================================================
# CONSTANTS (one table; the S§ citation is on every row)
# ==========================================================================================================
R_E = -31.1   # S§0 evening loud bed, ST p50 (LUFS)
R_N = -39.6   # S§0 night loud bed, ST p50 (LUFS)
RAMP_S = 0.75  # S§4.2 bed level change ramp, linear in dB


def c(center, tol):
    return (center - tol, center + tol)


# id -> (lo, hi, citation).  None = open side.
TARGETS = {
    # ---- render targets, S§11.3 -------------------------------------------------------------------
    "A-ANCH":          (*c(-30.0, 1.5), "S§0, S§11.3 LUFS-I"),
    "A-BED-E":         (*c(R_E, 1.0), "S§11.3 ST p50, F§11+G"),
    "A-BED-N":         (*c(R_N, 1.0), "S§11.3 ST p50, F§11+G"),
    "A-STEP-BED-E":    (*c(12.0, 0.3), "S§11.3, S§4.2 [C] KS§4.2 |dB| after-before"),
    "A-STEP-BED-N":    (*c(14.0, 0.3), "S§11.3, S§4.2 [C] KS§4.2 |dB| after-before"),
    "A-RAMP":          (*c(0.60, 0.08), "S§11.3 10-90 % of a 0.75 s linear-dB ramp = 0.60 s (B-08)"),
    "A-QUIET-E":       (*c(-43.1, 1.0), "S§11.3, S§4.2 quiet zone"),
    "A-QUIET-N":       (*c(-53.6, 1.0), "S§11.3, S§4.2 quiet zone"),
    "A-DRONE-P50":     (*c(R_N + 1, 2.0), "S§11.3 A-DRONE Underscore ST p50 0-80 s"),
    "A-DRONE-SPREAD":  (5.0, 9.0, "S§11.3 A-DRONE p95-p50"),
    "A-DRONE-BED-T":   (*c(5.5, 0.02), "S§11.3 A-DRONE bed starts at 5.5 s +-1 frame"),
    "A-HUM":           (*c(R_E - 17.5, 2.0), "S§11.3 A-HUM, S§4.3 first 10 s Positional stem"),
    "A-FEET-E":        (*c(R_E - 4.4, 2.0), "S§11.3, S§5.5 K-weighted step level median"),
    "A-FEET-N":        (*c(-10.4, 0.3), "S§11.3, S§5.5 night - evening step level"),
    "A-CARPET":        (*c(0.0, 2.0), "S§11.3 carpet vs wood median"),
    "A-INT-WALK":      (*c(0.725, 0.02), "S§11.3, S§5.1 walk interval"),
    "A-INT-SPRINT":    (*c(0.599, 0.02), "S§11.3, S§5.1 sprint interval"),
    "A-INT-SD":        (None, 0.03, "S§11.3 interval SD at constant speed"),
    "A-STILL":         (0, 0, "S§11.3 onsets while standing"),
    "A-REP":           (0, 0, "S§11.3, S§5.4 same clip twice in a row on one surface"),
    "A-JIT-PITCH":     (0.97, 1.03, "S§11.3, S§5.4"),
    "A-JIT-GAIN":      (-1.0, 1.0, "S§11.3, S§5.4 dB"),
    "A-PRE-DT":        (*c(4.5, 0.05), "S§11.3 A-PRE sting onset - cut"),
    "A-PRE-DT-MIN":    (3.0, None, "S§11.3 A-PRE (hard floor, KS§5.2)"),
    "A-PRE-DIP":       (None, -20.0, "S§11.3 A-PRE scare_to_bed pre_dip_lu"),
    "A-K-E":           (20.0, 26.0, "S§11.3 A-K ratio_lu evening"),
    "A-K-N":           (28.0, 34.0, "S§11.3 A-K ratio_lu night"),
    "A-K-PEAK":        (*c(-8.0, 1.0), "S§11.3 A-K peak_lufs_m, S§0"),
    "A-RISE-K":        (4.0, 80.0, "S§11.3 A-RISE, S§6.2 ms"),
    "A-Y-E":           (*c(13.0, 3.0), "S§11.3 A-Y ratio_lu evening (R_E+13)"),
    "A-Y-N":           (*c(22.0, 3.0), "S§11.3 A-Y ratio_lu night (R_N+22)"),
    "A-Y-RISE-E":      (300.0, 1000.0, "S§11.3 A-Y rise ms evening"),
    "A-Y-RISE-N":      (None, 30.0, "S§11.3 A-Y rise ms night"),
    "A-U-E":           (*c(12.0, 3.0), "S§11.3 A-U ratio_lu evening"),
    "A-U-N":           (*c(22.0, 3.0), "S§11.3 A-U ratio_lu night"),
    "A-X-DT":          (None, 0.02, "S§11.3 A-X onset vs X frame (s)"),
    "A-X-STAMP-ENV":   (None, 0.02, "AM4c RA-3: A-X stem envelope onset vs the DSP stamp (s), the detector bound of a 5 ms envelope; the exact line is start_minus_stamp (A61, <= 1 ms)"),
    "A-X-PEAK":        (*c(-9.0, 2.0), "S§11.3 A-X M max LUFS"),
    "A-TP":            (None, -1.0, "S§11.3 A-TP dBTP, F§16"),
    "A-LRA-WALK":      (None, 6.0, "S§11.3 A-LRA walking LU"),
    "A-LRA-TOUR":      (20.0, None, "S§11.3 A-LRA tour LU"),
    "A-ROLL":          (*c(-6.0, 0.3), "S§11.3 A-ROLL dB per doubling beyond min"),
    "A-PAN-CH":        (*c(-3.0, 0.3), "S§11.3 A-PAN per-channel rms diff mono vs dual-mono"),
    "A-PAN-LUFS":      (*c(0.0, 0.3), "S§11.3 A-PAN mono render vs 1-channel file"),
    "A-SIL":           (None, 0.02, "S§11.3 A-SIL silence_share(-30 LU)"),
    "A-TAIL":          (*c(1.0, 0.2), "S§11.3 A-TAIL T20 stem / T20 asset"),
    "A-VOICE-RENDER":  (*c(R_E + 8.0, 2.0), "S§7 / A-VOICE render LUFS-I of a dialogue line"),
    "A-VOICE-BODY":    (*c(R_E + 3.0, 3.0), "S§7 / A-VOICE body vocalisation M max (by ear)"),
    "A-NOTIF-DT":      (None, 0.02, "S§11.3 A-NOTIF onset vs Show() frame (s)"),
    "A-NOTIF-STAMP-ENV": (None, 0.02, "AM4c RA-3: A-NOTIF stem envelope onset vs the DSP stamp (s), the detector bound of a 5 ms envelope; the exact line is start_minus_stamp (A61, <= 1 ms)"),
    "A-START-VISUAL":  (0.0, 0.02, "S§11.3 A-X / A-NOTIF clip start - visual frame (s); 20-45 ms prints WAIVE A80 (AM4c RA-3)"),
    "A-START-STAMP":   (None, 0.001, "A61 (AM4c RA-3): |clip start (cross-correlation) - DSP stamp of its row| (s), <= 1 ms"),
    "A-START-FRAME":   (0.0, 0.045, "DECISIONS A80: clip start - frame clock of the visual frame (s), the bound of the WAIVE"),
    "A-NOTIF-RATIO":   (*c(15.0, 2.0), "S§11.3 A-NOTIF ratio_lu"),
    "A-SILENT-ONS":    (0, 0, "S§11.3 A-SILENT-UI onsets after the key"),
    "A-SILENT-DST":    (None, 0.5, "S§11.3 A-SILENT-UI |dST p50| LU"),
    "A-MENU-DOWN":     (60.0, None, "S§11.3 A-MENU dB down within 20 ms of the swap"),
    "A-MENU-WITHIN":   (None, 0.0413, "S§11.3 A-MENU |cut - swap row| s, two-sided bound one frame + one DSP block (A15); the 20 ms target is the -DOWN line (AM4c RA-2, A103)"),
    "A-MENU-DRONE":    (*c(-23.9, 1.0), "S§11.3 A-MENU drone ST p50"),
    "A-MENU-HOVER":    (*c(-22.3, 2.0), "S§6.1 menu hover M max LUFS (AM4, Lead AM3 condition 8)"),
    "A-MENU-CLICK":    (*c(-16.4, 2.0), "S§6.1 menu click M max LUFS (AM4, Lead AM3 condition 8)"),
    "A-RIG-DST":       (None, 0.5, "S§11.3 A-RIG |dST p50| LU in one zone"),
    "A-RIG-LISTENER":  (None, 0.02, "S§11.3 A-RIG listener moved at the swap (s)"),
    "A-RIG-HUM-STEP":  (None, 0.3, "AM4c RA-9: |hum level step at a swap - S§4.3 roll-off prediction| dB (Positional stem, listener / emitter distances from the log)"),
    "REF-RESIDUAL":    (None, -20.0, "DECISIONS A17 alignment: median residual of the stem against --ref-clip (dB; Vorbis floor about -27)"),
    # ---- asset targets (S§4.5, S§4.6, S§5.5, S§6.2, S§7, S§9.2, S§11.3) ------------------------------
    "ASSET-RATE":      (FS, FS, "S§9.2 / A-ASSET Hz"),
    "ASSET-CLIP":      (0, 0, "A-ASSET clipping runs"),
    "ASSET-DUALMONO":  (None, 0.98, "S§9.2 / A-ASSET stereo corr"),
    "LOOP-SILENCE":    (None, 0.050, "S§4.5 longest |x|<1e-5 run (s)"),
    "LOOP-ST":         (-6.0, None, "S§4.5 ST p10 - p50 (LU)"),
    "BED-LOW-SHARE":   (0.80, None, "S§4.6 / A-SPEC power share < 250 Hz"),
    "BED-PRESENCE":    (None, -30.0, "S§4.6 / A-SPEC presence 4-8k re total (dB)"),
    "BED-CENTROID":    (120.0, 300.0, "S§4.6 / A-SPEC Hz"),
    "WIDTH-E":         (0.5, 0.85, "S§4.6 / A-WIDTH evening corr"),
    "WIDTH-N":         (0.3, 0.6, "S§4.6 / A-WIDTH night corr"),
    "HUM-LRA":         (None, 1.0, "S§4.6 LRA (LU)"),
    "HUM-CENTROID":    (200.0, 400.0, "S§4.6 Hz"),
    "FEET-SET":        (None, 3.0, "S§5.5 / A-FEET-SET k_weighted_level max-min (LU)"),
    "FEET-LEN":        (0.15, 0.40, "S§5.5 clip length (s)"),
    "FEET-COUNT":      (5, None, "S§11.3 A-UNIQ clips per surface (8 preferred)"),
    "FEET-CENTROID":   (200.0, 350.0, "S§5.5 wood centroid Hz (advisory)"),
    "STING-CENTROID":  (1000.0, 3300.0, "S§6.2 / A-STING-SPEC Hz"),
    "STING-LOW-SHARE": (None, 0.15, "S§6.2 / A-STING-SPEC power share < 250 Hz"),
    "LOWHIT-LOW-SHARE": (0.80, None, "S§6.2 low hit share < 250 Hz"),
    "HEART-CENTROID":  (20.0, 120.0, "S§6.2 heartbeat sub-bass, centroid ~50 Hz"),
    "STING-T20":       (3.0, 5.0, "S§6.2 / A-T20 s"),
    "STING-RISE":      (4.0, 80.0, "S§6.2 big sting rise ms"),
    "LOW-RISE":        (None, 30.0, "S§6.2 low hit rise ms"),
    "LOCATED-RISE":    (None, 10.0, "S§6.2 located events rise ms (AM4c RA-5)"),
    "VOICE-LUFS":      (*c(-23.0, 1.0), "S§7 / A-VOICE LUFS-I asset"),
    "VOICE-NOISE":     (None, -70.0, "S§7 noise floor dBFS (room-tone take)"),
    "PHONE-NOISE":     (None, -60.0, "S§7 phone voice noise floor dBFS"),
    "PHONE-HF":        (None, -60.0, "S§7 / A-VOICE phone presence+air re total dB"),
    "VOICE-EDGE":      (40.0, 70.0, "S§7 trim to 50 ms lead / tail (10 ms frames; a 10 ms fade on a padded speech edge can move it one frame)"),
    "BODY-KW":         (*c(-20.0, 2.0), "S§7 player vocalisations, K-weighted level of the asset (ungated)"),
}


def lim(key):
    lo, hi, _ = TARGETS[key]
    return lo, hi


# category -> channels ("mono"|"stereo"|"any"), true-peak limit dBTP, default loop, minimum length s (S§9.2, S§4.5, S§11.3 A-ASSET)
CATEGORIES = {
    "bed_evening": dict(ch="stereo", tp=-3.0, loop=True, min_len=120.0),
    "bed_night":   dict(ch="stereo", tp=-3.0, loop=True, min_len=120.0),
    "bed":         dict(ch="stereo", tp=-3.0, loop=True, min_len=120.0),
    "underscore":  dict(ch="stereo", tp=-3.0, loop=False, min_len=None),
    "room_hum":    dict(ch="mono", tp=-3.0, loop=True, min_len=60.0),
    "car_loop":    dict(ch="mono", tp=-3.0, loop=True, min_len=10.0),
    "alarm_loop":  dict(ch="mono", tp=-3.0, loop=True, min_len=2.0),
    "positional":  dict(ch="mono", tp=-1.0, loop=False, min_len=None),
    "footstep":    dict(ch="mono", tp=-1.0, loop=False, min_len=None),
    "prop":        dict(ch="mono", tp=-1.0, loop=False, min_len=None),
    "sting_big":   dict(ch="any", tp=-1.0, loop=False, min_len=None),
    "sting_low":   dict(ch="any", tp=-1.0, loop=False, min_len=None),
    "sting_heart": dict(ch="any", tp=-1.0, loop=False, min_len=None),
    "located":     dict(ch="mono", tp=-1.0, loop=False, min_len=None),   # AM4c RA-5, S§6.2 "located events: mono, rise <= 10 ms": knock, glass, doorbell, dog (Located3D)
    "sting":       dict(ch="any", tp=-1.0, loop=False, min_len=None),
    "ui":          dict(ch="any", tp=-1.0, loop=False, min_len=None),
    "voice":       dict(ch="mono", tp=-3.0, loop=False, min_len=None),
    "voice_phone": dict(ch="mono", tp=-3.0, loop=False, min_len=None),
    "voice_body":  dict(ch="mono", tp=-3.0, loop=False, min_len=None),  # S§7 player vocalisations (Voice/FtfBody_*)
    "music":       dict(ch="stereo", tp=-3.0, loop=False, min_len=None),
}

# folder (path components under Assets/FtfAudio/Audio/) -> base category; matched anywhere in the path, longest first.
FOLDER_CATEGORY = [
    (("Ambience", "Beds"), "bed"),
    (("Ambience", "Underscore"), "underscore"),
    (("Ambience", "Positional"), "positional"),
    (("Foley", "Footsteps"), "footstep"),
    (("Foley", "Props"), "prop"),
    (("Stingers",), "sting"),
    (("UI",), "ui"),
    (("Voice",), "voice"),
    (("Music",), "music"),
    (("Ambience",), "ambience"),  # flat Ambience/ as in the spec layout (S§9): category by file name below
]
# file-name keywords refining the base category (checked in order)
NAME_REFINE = {
    "bed": [(("night",), "bed_night"), (("evening", "dusk"), "bed_evening")],
    "positional": [(("hum", "roomtone", "room_tone", "fridge"), "room_hum"), (("car", "drive", "vehicle"), "car_loop"),
                   (("alarm",), "alarm_loop")],
    "sting": [(("event_", "windowknock", "glassbreak", "doorbell"), "located"), (("heart",), "sting_heart"), (("lowhit", "low_hit", "low-hit", "thud"), "sting_low"),
              (("big", "jumpscare", "scare"), "sting_big")],
    "voice": [(("phone", "radio", "tv"), "voice_phone"), (("body", "breath", "gasp", "hmm"), "voice_body")],
    "prop": [(("alarmclock_loop", "alarm_loop"), "alarm_loop")],  # the looped alarm (S§4.4) in Foley/Props/
    # flat Ambience/ (S§9): "drone" before "night" (FtfDrone_NightOpen is the night opening underscore, S§4.2)
    "ambience": [(("dog",), "located"), (("drone", "underscore"), "underscore"), (("hum", "roomtone", "room_tone", "fridge"), "room_hum"),
                 (("car", "drive", "vehicle"), "car_loop"), (("alarm",), "alarm_loop"),
                 (("bed_night", "bednight", "bed-night"), "bed_night"), (("bed_evening", "bedevening", "bed-evening", "bed_dusk"), "bed_evening"),
                 (("bed",), "bed")],
}


# ==========================================================================================================
# Report
# ==========================================================================================================
def _s(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        if math.isnan(v):
            return "nan"
        if math.isinf(v):
            return "inf" if v > 0 else "-inf"
        return f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) < 1e4 else f"{v:.1f}"
    return str(v).replace(" ", "_")


def _target(lo, hi):
    if lo is None and hi is None:
        return "-"
    if lo is None:
        return f"<={_s(hi)}"
    if hi is None:
        return f">={_s(lo)}"
    return f"[{_s(lo)},{_s(hi)}]"


class Report:
    def __init__(self, quiet=False):
        self.rows = []
        self.quiet = quiet
        self.file = "-"
        self.waive = {}      # check name -> DECISIONS row of a written deviation (--waive); a FAIL of that check prints as WAIVE

    def add(self, status, check, value, target):
        if status == "FAIL" and check in self.waive:
            status, target = "WAIVE", f"{target} deviation {self.waive[check]}"
        row = (status, self.file, check, _s(value), target)
        self.rows.append(row)
        if not self.quiet:
            print(" ".join(row))

    def info(self, check, value, target="-"):
        self.add("INFO", check, value, target)

    def rng(self, check, value, key=None, lo=None, hi=None, tol=1e-9):
        """PASS if lo <= value <= hi (limits from TARGETS[key] unless given); nan/None = FAIL."""
        if key is not None:
            lo, hi = lim(key)
        ok = value is not None and not (isinstance(value, float) and math.isnan(value))
        if ok and lo is not None and value < lo - tol:
            ok = False
        if ok and hi is not None and value > hi + tol:
            ok = False
        self.add("PASS" if ok else "FAIL", check, "nan" if value is None else value, _target(lo, hi))
        return ok

    def flag(self, check, ok, value, target):
        self.add("PASS" if ok else "FAIL", check, value, target)
        return ok

    @property
    def fails(self):
        return sum(r[0] == "FAIL" for r in self.rows)

    @property
    def passes(self):
        return sum(r[0] == "PASS" for r in self.rows)


# ==========================================================================================================
# Small helpers
# ==========================================================================================================
def p(db):  # dB power -> linear
    return 10.0 ** (db / 10.0)


def read_audio(path):
    """(x float64 (n,ch) resampled to 48 kHz, native rate, native channel count)."""
    info = sf.info(path)
    x, fs = am.load(path)
    return x, int(info.samplerate), int(info.channels)


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def read_events(path):
    """Event-log CSV -> list of dicts (t, gainDb, pitch, x, y, z as float; other columns str)."""
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            d = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in r.items() if k}
            for k in ("t", "gainDb", "pitch", "x", "y", "z"):
                d[k] = _f(d.get(k))
            for k in ("cue", "clip", "group", "surface"):
                d[k] = d.get(k) or ""
            rows.append(d)
    return rows


def max_silence_run_s(x, fs, thr=1e-5):
    """Longest run (s) in which every channel is below `thr` (S§4.5 digital silence)."""
    m = np.max(np.abs(am.as_2d(x)), axis=1) < thr
    d = np.diff(np.concatenate([[0], m.astype(np.int8), [0]]))
    st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return float((en - st).max() / fs) if len(st) else 0.0


def rise_time_ms(x, fs):
    """10 % -> 90 % rise (ms) of the 5 ms rms envelope against the max of the 50 ms envelope (as scare_to_bed, 1 ms resolution)."""
    te, e5 = am.rms_envelope(x, fs, 0.005, hop_s=0.001)
    _, e50 = am.rms_envelope(x, fs, 0.05, hop_s=0.001)
    if len(e5) == 0 or e50.max() <= 0:
        return float("nan")
    pk = e50.max()
    i10 = np.flatnonzero(e5 >= 0.1 * pk)
    if not len(i10):
        return float("nan")
    i90 = np.flatnonzero(e5[i10[0]:] >= 0.9 * pk)
    return float((te[i10[0] + i90[0]] - te[i10[0]]) * 1000.0) if len(i90) else float("nan")


def attack_rise_ms(x, fs, window_s=0.1):
    """AM4c RA-5, S§6.2 "located events: rise <= 10 ms": 10 % -> 90 % rise (ms) of the FIRST attack, the definition of rise_time_ms with a local reference.
    rise_time_ms measures against the loudest 50 ms of the whole file, which for a knock (several hits, the later ones louder) or a doorbell (a quiet first
    strike) would time the loudest hit, not the onset. Here the onset is the first 1 ms-hop sample of the 5 ms rms envelope at 10 % of the file's loudest 50 ms,
    and the 100 % reference is the loudest 50 ms envelope within `window_s` (100 ms) after it. A bark that swells for 100 ms has no attack and reads long."""
    te, e5 = am.rms_envelope(x, fs, 0.005, hop_s=0.001)
    _, e50 = am.rms_envelope(x, fs, 0.05, hop_s=0.001)
    if len(e5) == 0 or e50.max() <= 0:
        return float("nan")
    i10 = np.flatnonzero(e5 >= 0.1 * e50.max())
    if not len(i10):
        return float("nan")
    i0 = int(i10[0])
    pk = e50[i0:i0 + int(window_s * 1000) + 1].max()
    a = np.flatnonzero(e5[i0:] >= 0.1 * pk)
    b = np.flatnonzero(e5[i0:] >= 0.9 * pk)
    if not len(a) or not len(b):
        return float("nan")
    return float((te[i0 + b[0]] - te[i0 + a[0]]) * 1000.0)


def cut_swap_time(env_t, env, t_event, kind="cut", depth_db=40.0, ref_window=(-20.0, -2.0), search=(-1.0, 8.0)):
    """S§11.1 helper (review B-04): cut / swap / onset time read on a 5 ms rms_envelope (env_t, env) of ONE stem,
    compared with an event-log time `t_event`. Never use `momentary` for this (400 ms window bias).
      kind="cut"   : first envelope sample in t_event+search that is >= depth_db under the envelope median over
                     t_event+ref_window (A-PRE cut of the Beds stem: 40 dB; A-MENU swap: 60 dB)
      kind="onset" : first sample in t_event+search that is within depth_db of the stem's maximum in that search window
                     (A-PRE / A-X / A-NOTIF sting onset; depth_db=40 default)
    Returns (time_s, time_s - t_event); (nan, nan) if there is no such sample (or no reference level)."""
    env_t, env = np.asarray(env_t), np.asarray(env)
    s = (env_t >= t_event + search[0]) & (env_t <= t_event + search[1])
    if not s.any():
        return float("nan"), float("nan")
    if kind == "cut":
        r = (env_t >= t_event + ref_window[0]) & (env_t <= t_event + ref_window[1])
        if not r.any():
            return float("nan"), float("nan")
        med = float(np.median(env[r]))
        if med <= 0:
            return float("nan"), float("nan")
        idx = np.flatnonzero(s & (env <= med * 10 ** (-depth_db / 20.0)))
    elif kind == "onset":
        pk = float(env[s].max())
        if pk <= 0:
            return float("nan"), float("nan")
        idx = np.flatnonzero(s & (env >= pk * 10 ** (-depth_db / 20.0)))
    else:
        raise ValueError(kind)
    if not len(idx):
        return float("nan"), float("nan")
    t = float(env_t[idx[0]])
    return t, t - t_event


def step_stats(events, step_cue=r"foot|step", t0=None, t1=None):
    """S§11.1 helper: step statistics straight from the event log (A-INT, A-REP, A-JIT, A-SURF, A-UNIQ).
    Returns dict: n, times, intervals, interval_mean/sd/median, repeats (same clip twice in a row on one surface),
    pitch_min/max, gain_min/max, clips_by_surface {surface: set(clips)}, levels_by_surface placeholders."""
    rx = re.compile(step_cue, re.I)
    ev = [e for e in events if rx.search(e["cue"]) and not math.isnan(e["t"])]
    if t0 is not None:
        ev = [e for e in ev if e["t"] >= t0]
    if t1 is not None:
        ev = [e for e in ev if e["t"] <= t1]
    ev.sort(key=lambda e: e["t"])
    t = np.array([e["t"] for e in ev])
    iv = np.diff(t)
    last, reps, clips = {}, 0, {}
    for e in ev:
        sf_ = e["surface"] or "-"
        if last.get(sf_) is not None and e["clip"] and last[sf_] == e["clip"]:
            reps += 1
        last[sf_] = e["clip"]
        clips.setdefault(sf_, set()).add(e["clip"])
    pit = np.array([e["pitch"] for e in ev if not math.isnan(e["pitch"])])
    gn = np.array([e["gainDb"] for e in ev if not math.isnan(e["gainDb"])])
    nan = float("nan")
    return {"n": len(ev), "events": ev, "times": t, "intervals": iv,
            "interval_mean": float(iv.mean()) if len(iv) else nan,
            "interval_sd": float(iv.std(ddof=1)) if len(iv) > 1 else nan,
            "interval_median": float(np.median(iv)) if len(iv) else nan,
            "repeats": reps, "clips_by_surface": clips,
            "pitch_min": float(pit.min()) if len(pit) else nan, "pitch_max": float(pit.max()) if len(pit) else nan,
            "gain_min": float(gn.min()) if len(gn) else nan, "gain_max": float(gn.max()) if len(gn) else nan}


class Sig:
    """One WAV with cached loudness series and envelopes."""

    def __init__(self, path):
        self.path = path
        self.x, self.fs = am.load(path)
        self._z = self._st = self._mo = None
        self._env = {}

    @property
    def dur(self):
        return len(self.x) / self.fs

    @property
    def z(self):
        if self._z is None:
            self._z = am.k_weighted_power(self.x, self.fs)
        return self._z

    def st(self):
        if self._st is None:
            self._st = am.short_term(None, self.fs, 0.1, z=self.z)
        return self._st

    def mo(self):
        if self._mo is None:
            self._mo = am.momentary(None, self.fs, 0.1, z=self.z)
        return self._mo

    def env(self, win=0.005, hop=0.001):
        k = (win, hop)
        if k not in self._env:
            self._env[k] = am.rms_envelope(self.x, self.fs, win, hop_s=hop)
        return self._env[k]

    def peak(self):
        return float(np.max(np.abs(self.x))) if self.x.size else 0.0

    def st_vals(self, lo=None, hi=None):
        """Short-term values of 3 s windows lying fully inside [lo, hi] (window end times ts: ts-3 >= lo, ts <= hi)."""
        ts, v = self.st()
        m = np.ones(len(ts), bool)
        if lo is not None:
            m &= ts - 3.0 >= lo - 1e-9
        if hi is not None:
            m &= ts <= hi + 1e-9
        v = v[m]
        return v[np.isfinite(v)]

    def st_p50(self, lo=None, hi=None):
        v = self.st_vals(lo, hi)
        return float(np.percentile(v, 50)) if len(v) else float("nan")


def onsets_in(sig, t0, t1):
    """Onsets (am.detect_onsets on the mono mix) inside [t0, t1]; [] for a silent signal."""
    if sig.peak() < 1e-6:
        return np.zeros(0)
    on = am.detect_onsets(sig.x, sig.fs)
    return on[(on >= t0) & (on <= t1)]


# ==========================================================================================================
# MODE assets
# ==========================================================================================================
def components(path):
    return [s for s in re.split(r"[\\/]+", os.path.abspath(path)) if s]


def categorize(path, sidecar):
    """Base category by folder, refined by file-name keywords; sidecar["category"] wins. None if unknown."""
    if sidecar.get("category"):
        return sidecar["category"]
    comp = components(path)
    low = [s.lower() for s in comp[:-1]]
    base = None
    for frag, cat in FOLDER_CATEGORY:
        f = [s.lower() for s in frag]
        for i in range(len(low) - len(f), -1, -1):  # last occurrence = nearest to the file
            if i >= 0 and low[i:i + len(f)] == f:
                base = cat
                break
        if base:
            break
    if base is None:
        return None
    name = os.path.splitext(comp[-1])[0].lower()
    for kws, cat in NAME_REFINE.get(base, []):
        if any(k in name for k in kws):
            return cat
    return base


def surface_of(path):
    comp = components(path)
    low = [s.lower() for s in comp]
    if "footsteps" in low:
        i = low.index("footsteps")
        if i + 1 < len(comp) - 1:
            return comp[i + 1]
    return os.path.basename(os.path.dirname(os.path.abspath(path)))


def voice_edges_ms(x, fs, gate_db=-45.0, win_s=0.010):
    """S§7 lead / tail of a voice asset in ms: silence before the first and after the last 10 ms RMS frame above (frame max + gate_db),
    the speech definition of Tools/elevenlabs/process.py trim_voice."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    w = int(win_s * fs)
    k = len(x) // w
    if k == 0:
        return float("nan"), float("nan")
    e = 10 * np.log10(np.maximum((x[:k * w].reshape(k, w, x.shape[1]) ** 2).mean(axis=1).max(axis=1), 1e-20))
    on = np.flatnonzero(e >= e.max() + gate_db)
    return on[0] * w / fs * 1000.0, (len(x) - (on[-1] + 1) * w) / fs * 1000.0


def check_asset(path, rep, feet_groups):
    rep.file = os.path.basename(path)
    sc = {}
    scp = path + ".check.json"
    if os.path.exists(scp):
        with open(scp, encoding="utf-8") as fh:
            sc = json.load(fh)
    cat = categorize(path, sc)
    try:
        x, rate, nch = read_audio(path)
    except Exception as e:  # unreadable file
        rep.flag("A-ASSET.readable", False, str(e)[:60].replace(" ", "_"), "readable")
        return
    fs = FS
    if cat is None or cat not in CATEGORIES:
        rep.info("category", cat or "unknown", "folder->category table")
        spec = dict(ch="any", tp=-1.0, loop=False, min_len=None)
    else:
        rep.info("category", cat)
        spec = dict(CATEGORIES[cat])
    spec["loop"] = bool(sc.get("loop", spec["loop"]))
    spec["min_len"] = sc.get("min_len_s", spec["min_len"])
    spec["tp"] = sc.get("tp_max_dbtp", spec["tp"])
    dur = len(x) / fs
    # ---- A-ASSET -------------------------------------------------------------------------------------
    rep.rng("A-ASSET.rate_hz", rate, "ASSET-RATE")
    if spec["ch"] == "mono":
        rep.flag("A-ASSET.channels", nch == 1, nch, "1(mono,S§9.2)")
    elif spec["ch"] == "stereo":
        rep.flag("A-ASSET.channels", nch == 2, nch, "2(stereo,S§9.2)")
    else:
        rep.info("A-ASSET.channels", nch, "S§9.2:any")
    tp = am.true_peak_dbtp(x, fs)
    rep.rng("A-ASSET.true_peak_dbtp", tp, hi=spec["tp"])
    cl = am.clipping(x)
    rep.rng("A-ASSET.clip_runs", cl["clip_runs"], "ASSET-CLIP")
    if nch >= 2:
        corr = am.stereo_metrics(x, fs)["corr"]
        rep.rng("A-ASSET.stereo_corr", corr, "ASSET-DUALMONO")
    if sc.get("roomtone") or "roomtone" in rep.file.lower():
        nf = am.noise_floor_dbfs(x, fs)
        rep.rng("A-ASSET.noise_floor_dbfs", nf, "PHONE-NOISE" if cat == "voice_phone" else "VOICE-NOISE")
    # ---- A-LOOP --------------------------------------------------------------------------------------
    if spec["loop"]:
        sm = am.loop_seam(x, fs)
        rep.flag("A-LOOP.seamless", sm["seamless"] is True,
                 f"step={_s(sm['level_step_db'])}dB;jump_z={_s(sm['jump_z'])};slope_z={_s(sm['slope_z'])}",
                 "step<=1.5;jump_z<=3;slope_z<=4")
        rep.rng("A-LOOP.silence_run_s", max_silence_run_s(x, fs), "LOOP-SILENCE")
        _, st = am.short_term(x, fs, 0.1)
        if len(st):
            stv = np.where(np.isfinite(st), st, -120.0)  # digital silence counts as a dropout
            rep.rng("A-LOOP.st_p10_minus_p50", float(np.percentile(stv, 10) - np.percentile(stv, 50)), "LOOP-ST")
        else:
            rep.flag("A-LOOP.st_p10_minus_p50", False, "too_short", "ST")
        if spec["min_len"]:
            rep.rng("A-LOOP.min_length_s", dur, lo=spec["min_len"])
    # ---- beds: A-SPEC, A-WIDTH -----------------------------------------------------------------------
    if cat in ("bed", "bed_evening", "bed_night"):
        be = am.band_energies(x, fs)
        low = p(be["sub"]) + p(be["bass"])
        rep.rng("A-SPEC.share_below_250hz", low, "BED-LOW-SHARE")
        rep.rng("A-SPEC.presence_db", be["presence"], "BED-PRESENCE")
        rep.rng("A-SPEC.centroid_hz", am.spectral_centroid(x, fs), "BED-CENTROID")
        if nch >= 2:
            corr = am.stereo_metrics(x, fs)["corr"]
            if cat == "bed_evening":
                rep.rng("A-WIDTH.corr", corr, "WIDTH-E")
            elif cat == "bed_night":
                rep.rng("A-WIDTH.corr", corr, "WIDTH-N")
            else:
                rep.info("A-WIDTH.corr", corr, "evening0.5-0.85;night0.3-0.6(set_category)")
    if cat == "room_hum":
        rep.rng("A-SPEC.hum_lra_lu", am.loudness_range(x, fs), "HUM-LRA")
        rep.rng("A-SPEC.hum_centroid_hz", am.spectral_centroid(x, fs), "HUM-CENTROID")
    # ---- footsteps -----------------------------------------------------------------------------------
    if cat == "footstep":
        rep.rng("A-FEET.length_s", dur, "FEET-LEN")
        lvl = am.k_weighted_level(x, fs)
        rep.info("A-FEET.k_level_lufs", lvl)
        ce = am.spectral_centroid(x, fs)
        rep.info("A-FEET.centroid_hz", ce, _target(*lim("FEET-CENTROID")))
        feet_groups.setdefault(os.path.dirname(os.path.abspath(path)), []).append((rep.file, lvl))
    # ---- stings --------------------------------------------------------------------------------------
    if cat in ("sting_big", "sting_low", "sting_heart"):
        ce = am.spectral_centroid(x, fs)
        be = am.band_energies(x, fs)
        low = p(be["sub"]) + p(be["bass"])
        if cat == "sting_big":
            rep.rng("A-STING-SPEC.centroid_hz", ce, "STING-CENTROID")
            rep.rng("A-STING-SPEC.share_below_250hz", low, "STING-LOW-SHARE")
            rep.rng("A-RISE.rise_ms", rise_time_ms(x, fs), "STING-RISE")
        elif cat == "sting_low":
            rep.rng("A-STING-SPEC.share_below_250hz", low, "LOWHIT-LOW-SHARE")
            rep.rng("A-RISE.rise_ms", rise_time_ms(x, fs), "LOW-RISE")
        else:
            rep.rng("A-STING-SPEC.centroid_hz", ce, "HEART-CENTROID")
        if cat in ("sting_big", "sting_low"):
            r = am.schroeder_decay(x, fs)
            t20 = r.get("t20_s", float("nan"))
            rep.rng("A-T20.t20_s", t20, "STING-T20")
            rep.info("A-T20.decay_range_db", r.get("dynamic_range_db", float("nan")), ">=35")
            if np.isfinite(t20):
                rep.rng("A-T20.min_length_s", dur, lo=0.6 * t20 + 0.5)  # S§6.2 asset >= 0.6 T20 + 0.5 s
    elif cat == "located":     # AM4c RA-5, S§6.2: mono (A-ASSET.channels above) and rise <= 10 ms (10 -> 90 % of the 5 ms rms envelope)
        rep.rng("A-RISE.rise_ms", attack_rise_ms(x, fs), "LOCATED-RISE")
    elif cat == "sting":
        rep.info("A-STING-SPEC.centroid_hz", am.spectral_centroid(x, fs), "big-sting-only")
    # ---- voice ---------------------------------------------------------------------------------------
    if cat in ("voice", "voice_phone", "voice_body"):  # S§7 trim: 50 ms lead / tail around the speech (10 ms RMS frames above frame max - 45 dB, as process.py)
        lead_ms, tail_ms = voice_edges_ms(x, fs)
        rep.rng("A-VOICE.lead_ms", lead_ms, "VOICE-EDGE")
        rep.rng("A-VOICE.tail_ms", tail_ms, "VOICE-EDGE")
    if cat == "voice_body":  # S§7: vocalisations are levelled K-weighted (-20 +- 2), not LUFS-I (clips of 0.3-1.5 s)
        rep.rng("A-VOICE.k_level", am.k_weighted_level(x, fs), "BODY-KW")
    if cat in ("voice", "voice_phone"):
        rep.rng("A-VOICE.lufs_i", am.integrated_loudness(x, fs), "VOICE-LUFS")
        if cat == "voice_phone":
            be = am.band_energies(x, fs)
            hi_db = am.db_pow(p(be["presence"]) + p(be["air"]))
            rep.rng("A-VOICE.above_4khz_db", hi_db, "PHONE-HF")
    return


def finish_feet_groups(rep, feet_groups):
    for d, items in feet_groups.items():
        rep.file = os.path.basename(d) + "/"
        lv = [v for _, v in items if np.isfinite(v)]
        if len(lv) >= 2:
            rep.rng("A-FEET-SET.spread_lu", max(lv) - min(lv), "FEET-SET")
        rep.rng("A-UNIQ.clips_in_set", len(items), "FEET-COUNT")


def collect_assets(paths):
    files = []
    for pth in paths:
        if os.path.isdir(pth):
            for root, _, names in os.walk(pth):
                for n in sorted(names):
                    if n.lower().endswith(AUDIO_EXT):
                        files.append(os.path.join(root, n))
        else:
            files.append(pth)
    return sorted(files)


def mode_assets(a):
    rep = Report()
    files = collect_assets(a.paths)
    if not files:
        print("no audio files found", file=sys.stderr)
        return 2
    feet = {}
    for f in files:
        check_asset(f, rep, feet)
    finish_feet_groups(rep, feet)
    print(f"SUMMARY files={len(files)} PASS={rep.passes} FAIL={rep.fails}")
    return 1 if rep.fails else 0


# ==========================================================================================================
# MODE render
# ==========================================================================================================
DEFAULT_CUE = {  # ASSUMPTION: cue names of FtfAudioEventLog are not fixed yet; regexes are matched case-insensitively
    "zone": r"zone|bedstep|bed_step|ambience|key7",
    "prescare": r"prescare|pre_scare|bedcut|bed_cut|key_?k",
    "sting": r"sting|scare",
    "located": r"located|doorbell|glass|key_?u",
    "death": r"death|key_?x",
    "notif": r"notif|key_?f4",
    "ui": r"^ui$|title|text|key_?f[56]",           # AM3d: FtfUiAudio logs F5 / F6 as `ui` rows
    "menu": r"menu|swap|key_?f7",
    "rig": r"rig",
}


class Ctx:
    def __init__(self, a, rep):
        self.a, self.rep = a, rep
        self.main = Sig(a.wav)
        self._stems = {}
        self.events = read_events(a.events) if a.events else []
        self.ref = Sig(a.ref) if a.ref else None
        self.ref_events = read_events(a.ref_events) if a.ref_events else []
        self.tod = a.tod
        self.times = [float(v) for v in a.t.split(",")] if a.t else []
        self._warned = set()

    def stem(self, name):
        """Stem `name` (Beds, Underscore, Positional, Footsteps, Stings2D, Located3D) from --stem-dir, else the main WAV."""
        if name in self._stems:
            return self._stems[name]
        sig = None
        d = self.a.stem_dir
        if d and os.path.isdir(d):
            for fn in os.listdir(d):
                if os.path.splitext(fn)[0].lower() == name.lower() and fn.lower().endswith(AUDIO_EXT):
                    sig = Sig(os.path.join(d, fn))
                    break
        if sig is None:
            if name not in self._warned:
                self.rep.info(f"stem.{name}", "missing->using_main_wav", "--stem-dir")
                self._warned.add(name)
            sig = self.main
        self._stems[name] = sig
        return sig

    def stem_opt(self, name):
        """Stem `name` from --stem-dir, or None when it is not there (no fallback to the mix): for checks of a leaf that must be judged on its own stem."""
        d = self.a.stem_dir
        if d and os.path.isdir(d):
            for fn in os.listdir(d):
                if os.path.splitext(fn)[0].lower() == name.lower() and fn.lower().endswith(AUDIO_EXT):
                    return self.stem(name)
        return None

    def event_times(self, key_or_regex, cue=None):
        """Explicit --t list first, else event-log rows whose cue matches the regex; [] if neither."""
        if self.times:
            return list(self.times)
        rx = re.compile(cue or self.a.cue_regex or DEFAULT_CUE.get(key_or_regex, key_or_regex), re.I)
        return sorted(e["t"] for e in self.events if rx.search(e["cue"]) and not math.isnan(e["t"]))

    def window(self, sig):
        if self.a.window:
            lo, hi = [float(v) for v in self.a.window.split(",")]
            return lo, hi
        return 0.0, sig.dur

    def tod_key(self, base):
        if self.tod not in ("e", "n"):
            if "tod" not in self._warned:
                self.rep.info("tod", "not_given->evening", "--tod e|n")
                self._warned.add("tod")
            return base + "-E", "e"
        return base + ("-E" if self.tod == "e" else "-N"), self.tod


def need_times(ctx, name, key):
    t = ctx.event_times(key)
    if not t:
        ctx.rep.flag(name + ".event_time", False, "none", f"--t or events with cue~{DEFAULT_CUE.get(key, key)}")
    return t



# ---------------------------------------------------------------------------------------------------- reference-clip gain (DECISIONS A17)
def ref_align(stem, clip, fs, at=None, L=3.0):
    """Clip index k with stem[n] ~ g * clip[(n - n0 + k) mod len(clip)], found by FFT cross-correlation of an L-second excerpt of the
    stem (default: its loudest second) against the looped clip. For a looping 2D bed played at a constant rate (no resampling)."""
    s = stem.mean(1)
    c = clip.mean(1)
    N = len(c)
    if at is None:
        w = int(fs)
        e = np.array([np.sum(s[i:i + w] ** 2) for i in range(0, max(1, len(s) - w), w)])
        at = (int(np.argmax(e)) * w) / fs
    n0 = int(at * fs)
    ex = s[n0:n0 + int(L * fs)]
    cc = np.concatenate([c, c[:len(ex)]])
    n = 1 << int(np.ceil(np.log2(len(cc) + len(ex))))
    r = np.fft.irfft(np.fft.rfft(cc, n) * np.conj(np.fft.rfft(ex, n)), n)[:N]
    return n0, int(np.argmax(r))


def ref_gain(sig, clip_path, win=0.05):
    """Gain of a stem against its source clip in `win` windows: least-squares g per window (dB), the residual power under the signal
    (dB; Vorbis 0.80 reads about -27 dB) and the stem times where the clip wraps. Cancels the bed's own movement, so gains (bed steps,
    ramps, rig switches, loop wraps) can be judged to +-0.3 dB as S§11.3 intends ("gains, not material")."""
    clip, cfs = am.load(clip_path)
    if cfs != sig.fs:
        raise ValueError(f"ref clip {clip_path}: {cfs} Hz, render {sig.fs} Hz")
    x = sig.x
    if clip.shape[1] != x.shape[1]:
        clip = np.repeat(clip.mean(1, keepdims=True), x.shape[1], axis=1)
    n0, k = ref_align(x, clip, sig.fs)
    N = len(clip)
    ref = clip[(np.arange(len(x)) - n0 + k) % N]
    w = int(win * sig.fs)
    m = len(x) // w
    S = x[:m * w].reshape(m, w, -1)
    R = ref[:m * w].reshape(m, w, -1)
    num, den, pw = (S * R).sum((1, 2)), (R * R).sum((1, 2)), (S * S).sum((1, 2))
    g = num / np.maximum(den, 1e-20)
    res = ((S - g[:, None, None] * R) ** 2).sum((1, 2)) / np.maximum(pw, 1e-20)
    t = (np.arange(m) + 0.5) * win
    gdb = np.where((den > 1e-12) & (g > 1e-9), 20 * np.log10(np.maximum(g, 1e-9)), np.nan)
    wraps = (n0 - k + N * np.arange(0, len(x) // N + 2)) / sig.fs
    wraps = wraps[(wraps > 0) & (wraps < sig.dur)]
    return t, gdb, 10 * np.log10(np.maximum(res, 1e-12)), wraps


def _gmed(t, g, lo, hi):
    m = (t >= lo) & (t <= hi) & np.isfinite(g)
    return float(np.median(g[m])) if m.any() else float("nan")


def ramp_10_90_gain(t, g, tc):
    """10-90 % time of a level change around tc on the reference-gain curve (dB): levels = medians before (tc-4..tc-0.2) and after
    (tc+RAMP_S+0.3..tc+RAMP_S+4); crossings by linear interpolation at 10 % and 90 % of the change."""
    lb, la = _gmed(t, g, tc - 4.0, tc - 0.2), _gmed(t, g, tc + RAMP_S + 0.3, tc + RAMP_S + 4.0)
    if not np.isfinite(lb) or not np.isfinite(la) or abs(la - lb) < 3.0:
        return float("nan"), la - lb
    s = np.flatnonzero((t >= tc - 0.5) & (t <= tc + RAMP_S + 1.0) & np.isfinite(g))
    frac = (g[s] - lb) / (la - lb)
    ts = t[s]
    # S§4.2: the ramp is linear in dB, so fit start and length of a clipped line by least squares (10 ms grid) and report
    # 0.8 x length; first crossings of 20 ms gain readings (about +-0.4 dB of codec noise) fire early on a 1.2 dB threshold.
    best = (float("inf"), float("nan"))
    starts = np.arange(tc - 0.3, tc + 0.3, 0.01)
    for length in np.arange(0.1, 2.0, 0.01):
        model = np.clip((ts[None, :] - starts[:, None]) / length, 0.0, 1.0)
        sse = ((frac[None, :] - model) ** 2).sum(axis=1)
        k = int(np.argmin(sse))
        if sse[k] < best[0]:
            best = (float(sse[k]), float(length))
    return 0.8 * best[1], la - lb


def scene_offset(ctx):
    """Scene time at the capture start, from the event-log row `scenario ... start; scene time X s` (0 if absent)."""
    for e in ctx.events:
        m = re.search(r"start; scene time ([0-9.]+) s", e.get("note", "") or "")
        if e["cue"] == "scenario" and m:
            return float(m.group(1))
    return 0.0

# ---- targets -----------------------------------------------------------------------------------------
def t_anch(ctx):
    lo, hi = ctx.window(ctx.main)
    x = am.segment(ctx.main.x, FS, lo, hi)
    ctx.rep.rng("A-ANCH.lufs_i", am.integrated_loudness(x, FS), "A-ANCH")


def t_bed(ctx):
    key, _ = ctx.tod_key("A-BED")
    sig = ctx.stem("Beds")
    lo, hi = ctx.window(sig)
    ctx.rep.rng("A-BED.st_p50_lufs", sig.st_p50(lo, hi), key)


def t_quiet(ctx):
    key, _ = ctx.tod_key("A-QUIET")
    sig = ctx.stem("Beds")
    lo, hi = ctx.window(sig)
    ctx.rep.rng("A-QUIET.st_p50_lufs", sig.st_p50(lo, hi), key)


def _step_windows(sig, times, i, span=12.0, margin=0.25):
    """ST windows fully outside the ramp before / after step i (S§11.3 A-STEP-BED)."""
    t = times[i]
    prev_end = times[i - 1] + RAMP_S + margin if i > 0 else 0.0
    nxt = times[i + 1] if i + 1 < len(times) else sig.dur
    before = sig.st_p50(max(prev_end, t - span), t)
    after = sig.st_p50(t + RAMP_S + margin, min(nxt, t + span))
    return before, after


def t_step_bed(ctx):
    key, _ = ctx.tod_key("A-STEP-BED")
    times = need_times(ctx, "A-STEP-BED", "zone")
    sig = ctx.stem("Beds")
    if ctx.a.ref_clip:
        tg, g, res, _ = ref_gain(sig, ctx.a.ref_clip)
        ctx.rep.rng("A-STEP-BED.ref_residual_median_db", float(np.nanmedian(res)), "REF-RESIDUAL")  # a failed alignment fails (AM1 Lead)
    for i, t in enumerate(times):
        b, a_ = _step_windows(sig, times, i)
        if ctx.a.ref_clip:  # DECISIONS A17: the gain, not the material; ST windows stay as information
            ctx.rep.info(f"A-STEP-BED.st_windows_signed_db@{_s(t)}s", a_ - b)
            gb, ga = _gmed(tg, g, t - 8.0, t - 0.2), _gmed(tg, g, t + RAMP_S + 0.3, t + 8.0)
            ctx.rep.info(f"A-STEP-BED.gain_before_after_db@{_s(t)}s", f"{gb:.2f}/{ga:.2f}")
            ctx.rep.rng(f"A-STEP-BED.abs_gain_db@{_s(t)}s", abs(ga - gb), key)
        else:
            ctx.rep.info(f"A-STEP-BED.signed_db@{_s(t)}s", a_ - b)
            ctx.rep.rng(f"A-STEP-BED.abs_db@{_s(t)}s", abs(a_ - b), key)


def _pav(y):
    """Pool-adjacent-violators: non-decreasing least-squares fit of y."""
    vals, wts = [], []
    for v in y:
        vals.append(float(v))
        wts.append(1)
        while len(vals) > 1 and vals[-2] > vals[-1]:
            v2, w2 = vals.pop(), wts.pop()
            vals[-1] = (vals[-1] * wts[-1] + v2 * w2) / (wts[-1] + w2)
            wts[-1] += w2
    return np.repeat(vals, wts)


def ramp_10_90(sig, t, before_s=4.0, after_s=4.0):
    """10-90 % time (s) of the dB change of the 50 ms rms_envelope (10 ms hop) around a step command at `t`.
    Levels: median dB before (t-4..t-0.3) and after (t+1.25..t+5.25). Returns (t10_90 from the linear-in-dB ramp fit,
    change in dB, t10_90 from monotone-fit crossings). ASSUMPTION: the spec gives no noise handling for the 10/90 % readings.
    Accuracy (synthetic, 8 seeds): broadband bed 0.60 +-0.02 s; a bed below 250 Hz scatters +-0.1 s (narrow-band noise
    fluctuates in a 50 ms window), so a 0.08 s tolerance needs a broadband step test signal or a longer averaging stem."""
    te, e = sig.env(0.05, 0.01)
    db = 20 * np.log10(np.maximum(e, 1e-9))
    m_b = (te >= t - before_s) & (te <= t - 0.3)
    m_a = (te >= t + RAMP_S + 0.5) & (te <= t + RAMP_S + 0.5 + after_s)
    if not m_b.any() or not m_a.any():
        return float("nan"), float("nan"), float("nan")
    lb, la = float(np.median(db[m_b])), float(np.median(db[m_a]))
    if abs(la - lb) < 3.0:
        return float("nan"), la - lb, float("nan")
    s = np.flatnonzero((te >= t - 1.0) & (te <= t + 4.0))
    frac = (db[s] - lb) / (la - lb)  # 0 before, 1 after, whichever direction
    ts = te[s]
    # (1) parametric: S§4.2 says the ramp is LINEAR IN DB, so fit start and length of a clipped line to the dB envelope by
    #     least squares (grid 10 ms); 10-90 % of a linear ramp = 0.8 x length. Noise-robust (the 50 ms envelope of a bed < 250 Hz
    #     fluctuates by 1-2 dB, more than the 10 % level of a 12 dB step).
    best = (float("inf"), float("nan"))
    t_starts = np.arange(t - 0.4, t + 0.6, 0.01)
    for length in np.arange(0.05, 3.0, 0.01):
        model = np.clip((ts[None, :] - t_starts[:, None]) / length, 0.0, 1.0)
        sse = ((frac[None, :] - model) ** 2).sum(axis=1)
        k = int(np.argmin(sse))
        if sse[k] < best[0]:
            best = (float(sse[k]), float(length))
    fit_len = best[1]
    # (2) crossings of a monotone (pool-adjacent-violators) fit, reported as INFO by t_ramp (no linear-ramp assumption)
    fit = _pav(frac)

    def cross(level):
        i = np.flatnonzero(fit >= level)
        if not len(i) or i[0] == 0:
            return float("nan")
        j = i[0]
        f0, f1 = fit[j - 1], fit[j]
        return float(ts[j - 1] + (ts[j] - ts[j - 1]) * (level - f0) / (f1 - f0)) if f1 > f0 else float(ts[j])

    return 0.8 * fit_len, la - lb, cross(0.9) - cross(0.1)


def t_ramp(ctx):
    times = need_times(ctx, "A-RAMP", "zone")
    sig = ctx.stem("Beds")
    if ctx.a.ref_clip:  # DECISIONS A17
        tg, g, _, _ = ref_gain(sig, ctx.a.ref_clip, win=0.02)
        for t in times:
            r, d = ramp_10_90_gain(tg, g, t)
            ctx.rep.info(f"A-RAMP.gain_change_db@{_s(t)}s", d)
            ctx.rep.rng(f"A-RAMP.t10_90_gain_s@{_s(t)}s", r, "A-RAMP")
        return
    for t in times:
        r, d, r2 = ramp_10_90(sig, t)
        ctx.rep.info(f"A-RAMP.change_db@{_s(t)}s", d)
        ctx.rep.info(f"A-RAMP.t10_90_crossings_s@{_s(t)}s", r2)
        ctx.rep.rng(f"A-RAMP.t10_90_s@{_s(t)}s", r, "A-RAMP")


def t_hum(ctx):
    sig = ctx.stem("Positional")
    lo, hi = (0.0, 10.0) if not ctx.a.window else ctx.window(sig)
    ctx.rep.rng("A-HUM.st_p50_lufs", sig.st_p50(lo, hi), "A-HUM")


def t_drone(ctx):
    u, b = ctx.stem("Underscore"), ctx.stem("Beds")
    v = u.st_vals(0.0, 80.0)
    if len(v):
        p50, p95 = float(np.percentile(v, 50)), float(np.percentile(v, 95))
        ctx.rep.rng("A-DRONE.st_p50_lufs", p50, "A-DRONE-P50")
        ctx.rep.rng("A-DRONE.p95_minus_p50_lu", p95 - p50, "A-DRONE-SPREAD")
    else:
        ctx.rep.flag("A-DRONE.st_p50_lufs", False, "no_windows", "0-80s")
    # Times are scene times (S§4.2: the night bed starts 5.5 s after scene load); the capture starts `off` s after the load.
    off = scene_offset(ctx)
    ctx.rep.info("A-DRONE.capture_start_scene_time_s", off)
    te, e = b.env()
    t_bed = next((ev["t"] for ev in ctx.events if ev["cue"] == "bed"), 5.5 - off)
    pre = e[te < t_bed - 0.02]
    ctx.rep.flag("A-DRONE.beds_silent_before_5.5s", bool(len(pre) and pre.max() < 1e-4),
                 am.db_amp(pre.max()) if len(pre) else "nan", "<-80dBFS")
    # S§11.3 "bed Play() time from the event log": the controller stamps its own scene time in the bed row ("play t=5.5"); the
    # render clock and the scene clock differ by the loading hitch at scene load, so the scene time is read from the stamp.
    beds = [ev for ev in ctx.events if ev["cue"] == "bed"]
    m = re.search(r"play t=([0-9.]+)", (beds[0].get("note") or "")) if beds else None
    if m:
        ctx.rep.rng("A-DRONE.bed_play_scene_time_s (event log stamp)", float(m.group(1)), "A-DRONE-BED-T")
    else:
        ctx.rep.flag("A-DRONE.bed_play_scene_time_s (event log stamp)", False, "no bed row", "play t=5.5")
    # The audible onset (first Beds-stem sample within 50 dB of its maximum; the fade starts 40 dB down) follows the bed row on the
    # render clock within +-(one frame + one DSP block) = +-41.3 ms (DECISIONS A15).
    if beds:
        t_on, _ = cut_swap_time(te, e, beds[0]["t"], "onset", depth_db=50.0, search=(-1.0, 2.0))
        ctx.rep.rng("A-DRONE.bed_onset_minus_log_row_s", t_on - beds[0]["t"] if np.isfinite(t_on) else float("nan"), lo=-0.0413, hi=0.0413)


def _step_events(ctx, events=None, cue=None):
    return step_stats(ctx.events if events is None else events, cue or ctx.a.step_cue)


FOOTSTEP_CLIPS = os.path.normpath(os.path.join(HERE, "..", "Assets", "FtfAudio", "Audio", "Foley", "Footsteps"))  # S§5.5 surface folders
ONSET_DB = -60.0      # step onset: first sample within 60 dB of the stem's peak ...
ONSET_GAP_S = 0.020   # ... after at least 20 ms below that (the stem is digital zero between steps, AM2 Lead finding 1)
ONSET_MATCH_S = 0.050  # an onset belongs to a log step when it is within 50 ms of the stamp (measured -18.4 .. +3.0 ms, AM2 Lead)


def _clip_index(ctx):
    """{clip name without extension (lower case): path} of every audio file under --clips-dir, else under the footstep surface folders
    Assets/FtfAudio/Audio/Foley/Footsteps/<Surface>/ (S§5.5); the log's clip column names the file (AM3, AM2 Lead condition 1)."""
    if getattr(ctx, "_clips", None) is None:
        root = ctx.a.clips_dir or FOOTSTEP_CLIPS
        ctx._clips = {}
        for d, _, files in os.walk(root):
            for fn in sorted(files):
                if fn.lower().endswith(AUDIO_EXT):
                    ctx._clips.setdefault(os.path.splitext(fn)[0].lower(), os.path.join(d, fn))
    return ctx._clips


def _clip_len(ctx, clip):
    """Length (s) of the clip named in the log, None when no file of that name is found."""
    if not clip:
        return None
    f = _clip_index(ctx).get(os.path.splitext(clip)[0].lower() if clip.lower().endswith(AUDIO_EXT) else clip.lower())
    return sf.info(f).duration if f else None


def step_onsets(sig):
    """Sample-accurate onsets (s) on a Footsteps stem: the first sample whose |x| (max over channels) is within ONSET_DB of the stem's peak
    after at least ONSET_GAP_S below that threshold."""
    x = sig.x if sig.x.ndim == 1 else np.max(np.abs(sig.x), axis=1)
    x = np.abs(x)
    pk = float(x.max()) if x.size else 0.0
    if pk <= 0:
        return np.zeros(0)
    act = x > pk * 10 ** (ONSET_DB / 20)
    gap = int(round(ONSET_GAP_S * sig.fs))
    c = np.concatenate([[0], np.cumsum(act)])
    i = np.arange(len(act))
    before = c[i] - c[np.maximum(0, i - gap)]
    return np.flatnonzero(act & (before == 0)) / sig.fs


def step_levels(ctx, sig, events, tag=None):
    """S§11.3 A-FEET window (AM2 Lead condition 1): K-weighted level of each step from its detected audio onset (the onset nearest to the log
    stamp, within ONSET_MATCH_S) to onset + clip length / pitch, on the stereo Footsteps render. The clip is found by the log's clip name
    (_clip_index). A step without a matched onset starts at its stamp, a clip not found falls back to --step-len; both are counted on an
    INFO line (and A-FEET-E fails on an unmatched step). Returns [(event, level)]."""
    out, matched, found, lag = [], 0, 0, []
    on = step_onsets(sig)
    for e in step_stats(events, ctx.a.step_cue)["events"]:
        t0 = e["t"]
        if len(on):
            j = int(np.argmin(np.abs(on - e["t"])))
            if abs(on[j] - e["t"]) <= ONSET_MATCH_S:
                t0 = float(on[j]); matched += 1; lag.append(t0 - e["t"])
        L = _clip_len(ctx, e["clip"])
        if L is None:
            L = ctx.a.step_len
        else:
            found += 1
            pitch = e["pitch"] if np.isfinite(e["pitch"]) and e["pitch"] > 0 else 1.0
            L /= pitch
        seg = am.segment(sig.x, FS, t0, t0 + L)
        out.append((e, am.k_weighted_level(seg, FS) if len(seg) else float("nan")))
    if tag:
        n = len(out)
        lg = f"_onset_minus_stamp_ms_mean_{np.mean(lag) * 1e3:.1f}_min_{np.min(lag) * 1e3:.1f}_max_{np.max(lag) * 1e3:.1f}" if lag else ""
        ctx.rep.info(f"{tag}.window", f"onset_matched_{matched}_of_{n}_clip_found_{found}_of_{n}{lg}", "onset..onset+clip_len/pitch(S§11.3)")
    return out, matched


def t_feet_e(ctx):
    sig = ctx.stem("Footsteps")
    lv, matched = step_levels(ctx, sig, ctx.events, "A-FEET-E")
    if not lv:
        ctx.rep.flag("A-FEET-E.steps", False, 0, "events needed (--events)")
        return
    ctx.rep.flag("A-FEET-E.onsets_matched", matched == len(lv), f"{matched}/{len(lv)}", "every_step_has_an_audio_onset_within_50ms")
    vals = np.array([v for _, v in lv if np.isfinite(v)])
    ctx.rep.info("A-FEET-E.n_steps", len(vals))
    ctx.rep.rng("A-FEET-E.median_k_level_lufs", float(np.median(vals)), "A-FEET-E")
    # A-CARPET: median wood vs carpet (surface column; ASSUMPTION: names containing "carpet"/"rug" are carpet, "wood" is wood)
    car = np.array([v for e, v in lv if re.search(r"carpet|rug", e["surface"], re.I) and np.isfinite(v)])
    wood = np.array([v for e, v in lv if re.search(r"wood", e["surface"], re.I) and np.isfinite(v)])
    if len(car) and len(wood):
        ctx.rep.rng("A-CARPET.median_diff_lu", float(np.median(car) - np.median(wood)), "A-CARPET")


def t_feet_n(ctx):
    if ctx.ref is None:
        ctx.rep.flag("A-FEET-N.ref", False, "missing", "--ref evening feet WAV (+ --ref-events)")
        return
    night, _ = step_levels(ctx, ctx.stem("Footsteps"), ctx.events, "A-FEET-N.night")
    ev, _ = step_levels(ctx, ctx.ref, ctx.ref_events, "A-FEET-N.evening")
    if not (night and ev):
        ctx.rep.flag("A-FEET-N.steps", False, 0, "events for both renders")
        return
    # AM2 Lead condition 7: pair step i of both renders (same seed, same bob start) but only where the clip is the same, so the level difference is
    # the profile gain and not the clip spread
    m = min(len(night), len(ev))
    d_ = [vn - ve for (en, vn), (ee, ve) in zip(night[:m], ev[:m]) if en["clip"] == ee["clip"] and np.isfinite(vn) and np.isfinite(ve)]
    ctx.rep.info("A-FEET-N.pairing", f"by_index_equal_clip_n={len(d_)}_of_{m}_steps_{len(night)}/{len(ev)}")
    if not d_:
        ctx.rep.flag("A-FEET-N.steps", False, 0, "steps with equal clips in both renders")
        return
    ctx.rep.rng("A-FEET-N.median_diff_db", float(np.median(d_)), "A-FEET-N")


NOMINAL_SPEED = {"walk": 1.5, "sprint": 2.0}     # m/s, S§5.1 / S§8.1 (head bob values at 1.5 m/s walk, 2 m/s sprint)


def _speeds(e):
    """(speed at the step, lowest speed since the previous step) from the step note ("speed 1.5 minspd 1.5"; AM2 Lead condition 5), None when absent."""
    note = e.get("note", "") or ""
    m = re.search(r"\bspeed ([0-9.]+)", note)
    k = re.search(r"\bminspd ([0-9.]+)", note)
    return (float(m.group(1)), float(k.group(1))) if m and k else None


def speed_intervals(events, mode, tol, step_cue=r"foot|step", t0=None, t1=None):
    """A-INT 'at constant speed' by measurement (AM2 Lead condition 5): the intervals between consecutive log steps whose lowest speed since the
    previous step AND the speeds at both steps lie within `tol` (fraction) of the nominal speed of `mode`. Returns (kept [(t_a, t_b)], n_all);
    None when the log has no minspd (old renders). Window t0/t1 (optional) keeps only intervals with both steps inside."""
    ss = step_stats(events, step_cue, t0, t1)["events"]
    if not ss or any(_speeds(e) is None for e in ss):
        return None
    nom = NOMINAL_SPEED[mode]
    lo, hi = nom * (1 - tol), nom * (1 + tol)
    kept = []
    for a_, b_ in zip(ss[:-1], ss[1:]):
        sa, sb = _speeds(a_), _speeds(b_)
        if min(sa[0], sb[0], sb[1]) >= lo and max(sa[0], sb[0]) <= hi:
            kept.append((a_["t"], b_["t"]))
    return kept, len(ss) - 1


def t_int(ctx):
    mode = ctx.a.mode if ctx.a.mode in ("walk", "sprint") else "walk"
    lo, hi = ctx.window(ctx.main)
    key = "A-INT-SPRINT" if mode == "sprint" else "A-INT-WALK"
    sig = ctx.stem("Footsteps")
    sel = speed_intervals(ctx.events, mode, ctx.a.speed_tol, ctx.a.step_cue, lo, hi) if ctx.events else None
    if sel is not None:
        kept, n_all = sel
        iv = np.array([b - a for a, b in kept])
        ctx.rep.info("A-INT.selection", f"by_speed_{mode}_{NOMINAL_SPEED[mode]}_m/s_tol_{ctx.a.speed_tol * 100:g}%_kept_{len(kept)}_excluded_{n_all - len(kept)}_of_{n_all}")
        ctx.rep.info("A-INT.log_steps", len(kept) + 1 if kept else 0)
        ctx.rep.rng(f"A-INT.log_mean_{mode}_s", float(iv.mean()) if len(iv) else float("nan"), key)
        ctx.rep.rng("A-INT.log_sd_s", float(iv.std(ddof=1)) if len(iv) > 1 else float("nan"), "A-INT-SD")
        # detected: the audio onset nearest to each stamp of a kept pair (within 50 ms), interval between the two onsets
        on = onsets_in(sig, max(0.0, lo - 0.1), hi + 0.1)
        div = []
        for a_, b_ in kept:
            if not len(on):
                break
            ia, ib = int(np.argmin(np.abs(on - a_))), int(np.argmin(np.abs(on - b_)))
            if abs(on[ia] - a_) <= 0.05 and abs(on[ib] - b_) <= 0.05:
                div.append(on[ib] - on[ia])
        div = np.array(div)
        ctx.rep.info("A-INT.detected_onsets", len(on))
        ctx.rep.info("A-INT.detected_pairs", len(div))
        if len(div):
            ctx.rep.rng(f"A-INT.detected_mean_{mode}_s", float(div.mean()), key)
            ctx.rep.rng("A-INT.detected_sd_s", float(div.std(ddof=1)) if len(div) > 1 else float("nan"), "A-INT-SD")
        else:
            ctx.rep.flag(f"A-INT.detected_mean_{mode}_s", False, "no_onsets", _target(*lim(key)))
        return
    if ctx.events:
        ctx.rep.info("A-INT.selection", "by_time_window (the log has no minspd)")
        ss = step_stats(ctx.events, ctx.a.step_cue, lo, hi)
        ctx.rep.info("A-INT.log_steps", ss["n"])
        ctx.rep.rng(f"A-INT.log_mean_{mode}_s", ss["interval_mean"], key)
        ctx.rep.rng("A-INT.log_sd_s", ss["interval_sd"], "A-INT-SD")
    on = onsets_in(sig, lo, hi)
    iv = np.diff(on)
    ctx.rep.info("A-INT.detected_onsets", len(on))
    if len(iv):
        ctx.rep.rng(f"A-INT.detected_mean_{mode}_s", float(iv.mean()), key)
        ctx.rep.rng("A-INT.detected_sd_s", float(iv.std(ddof=1)) if len(iv) > 1 else float("nan"), "A-INT-SD")
    else:
        ctx.rep.flag(f"A-INT.detected_mean_{mode}_s", False, "no_onsets", _target(*lim(key)))


def t_still(ctx):
    sig = ctx.stem("Footsteps")
    lo, hi = (max(0.0, sig.dur - 10.0), sig.dur) if not ctx.a.window else ctx.window(sig)
    ctx.rep.rng("A-STILL.onsets", len(onsets_in(sig, lo, hi)), "A-STILL")


def t_rep(ctx):
    if not ctx.events:
        ctx.rep.flag("A-REP.events", False, 0, "--events")
        return
    ctx.rep.rng("A-REP.repeats", step_stats(ctx.events, ctx.a.step_cue)["repeats"], "A-REP")


def t_jit(ctx):
    ss = step_stats(ctx.events, ctx.a.step_cue)
    if not ss["n"]:
        ctx.rep.flag("A-JIT.steps", False, 0, "--events")
        return
    if ctx.a.ep1_exact:  # S§5.4 ep1Exact: no jitter
        ctx.rep.rng("A-JIT.pitch_min", ss["pitch_min"], lo=1.0, hi=1.0)
        ctx.rep.rng("A-JIT.pitch_max", ss["pitch_max"], lo=1.0, hi=1.0)
        ctx.rep.rng("A-JIT.gain_min_db", ss["gain_min"], lo=0.0, hi=0.0)
        ctx.rep.rng("A-JIT.gain_max_db", ss["gain_max"], lo=0.0, hi=0.0)
    else:
        ctx.rep.rng("A-JIT.pitch_min", ss["pitch_min"], "A-JIT-PITCH")
        ctx.rep.rng("A-JIT.pitch_max", ss["pitch_max"], "A-JIT-PITCH")
        ctx.rep.rng("A-JIT.gain_min_db", ss["gain_min"], "A-JIT-GAIN")
        ctx.rep.rng("A-JIT.gain_max_db", ss["gain_max"], "A-JIT-GAIN")


def _sting_t0(ctx, stem_name, key):
    """Sting onset: --t / event log if given, else the onset on the stem's 5 ms envelope (first sample within 40 dB of its max)."""
    t = ctx.event_times(key)
    sig = ctx.stem(stem_name)
    te, e = sig.env()
    on, _ = cut_swap_time(te, e, 0.0, "onset", 40.0, search=(0.0, sig.dur))
    if t and np.isfinite(on):
        # event time is only a hint: the onset nearest after it on the stem envelope
        on2, _ = cut_swap_time(te, e, t[0], "onset", 40.0, search=(-0.5, 8.0))
        return on2 if np.isfinite(on2) else on
    return on if np.isfinite(on) else (t[0] if t else float("nan"))


def _own_rows(ctx, sig):
    """AM4: the event rows of the render `sig` comes from: its OWN log (<wav>.csv next to the real file) when `sig` is a stem render, else the
    mix's rows. A stem is a separate render; the same press lands in another frame / DSP block there, so its audio must not be timed against
    the mix's rows (that cross-check gave the 21.3 ms "late starts" of the first AM4 passes)."""
    if sig is ctx.main or ctx.times:
        return ctx.events
    path = os.path.splitext(os.path.realpath(sig.path))[0] + ".csv"
    if os.path.realpath(sig.path) == os.path.realpath(ctx.main.path) or not os.path.exists(path):
        return ctx.events
    return read_events(path)


def _own_event(ctx, sig, key, fallback):
    """AM4: the first row of `key` (DEFAULT_CUE regex) in the OWN event log of a stem render (<stem wav>.csv next to the real file); a stem render
    has its own clock. Fallback (explicit --t, no log, no row): the time of the mix."""
    path = os.path.splitext(os.path.realpath(sig.path))[0] + ".csv"
    if ctx.times or not os.path.exists(path):
        return fallback
    rx = re.compile(DEFAULT_CUE.get(key, key), re.I)
    t = sorted(e["t"] for e in read_events(path) if rx.search(e["cue"]) and not math.isnan(e["t"]))
    return t[0] if t else fallback


def t_pre(ctx):
    rep = ctx.rep
    tk = ctx.event_times("prescare")
    if not tk:
        rep.flag("A-PRE.event_time", False, "none", "--t or cue~" + DEFAULT_CUE["prescare"])
        return
    tk = tk[0]
    beds, st = ctx.stem("Beds"), ctx.stem("Stings2D")
    # AM4: the Beds and Stings2D stems are separate renders, each with its own clock; the press lands up to a frame / DSP block apart in them.
    # So the cut is timed from the Beds render's own prescare row and the onset from the Stings2D render's own row (as A-MENU, _own_times).
    tk_b, tk_s = _own_event(ctx, beds, "prescare", tk), _own_event(ctx, st, "prescare", tk)
    te, e = beds.env()
    t_cut, d_cut = cut_swap_time(te, e, tk_b, "cut", 40.0, (-20.0, -2.0), (-1.0, 6.0))
    rep.info("A-PRE.cut_minus_event_s", d_cut)
    ts_, es_ = st.env()
    t_on, _ = cut_swap_time(ts_, es_, tk_s, "onset", 40.0, search=(0.0, 12.0))
    rep.info("A-PRE.onset_minus_event_s", t_on - tk_s)
    dt = (t_on - tk_s) - (t_cut - tk_b)
    rep.rng("A-PRE.sting_minus_cut_s", dt, "A-PRE-DT")
    rep.rng("A-PRE.sting_minus_cut_min_s", dt, "A-PRE-DT-MIN")
    r = am.scare_to_bed(ctx.main.x, FS, t_on)  # default bed window [t0-30, t0-2]: bed + the cut (S§11.1 timeline)
    dip = r["pre_dip_lu"]
    ok = (dip == float("-inf")) or (np.isfinite(dip) and dip <= -20.0)
    rep.flag("A-PRE.pre_dip_lu", bool(ok), dip, "<=-20|-inf")


def _scare(ctx, stem_name, cue_key):
    t0 = _sting_t0(ctx, stem_name, cue_key)
    if not np.isfinite(t0):
        ctx.rep.flag("event.onset", False, "none", f"{stem_name} stem or --t")
        return None, None
    others = [t for t in (e["t"] for e in ctx.events) if abs(t - t0) > 0.5 and np.isfinite(t)]
    return t0, am.scare_to_bed(ctx.main.x, FS, t0, other_events=others)


def t_k(ctx):
    key, _ = ctx.tod_key("A-K")
    t0, r = _scare(ctx, "Stings2D", "sting")
    if r is None:
        return
    ctx.rep.info("A-K.onset_s", t0)
    ctx.rep.info("A-K.bed_lufs_s", r["bed_lufs_s"])
    ctx.rep.rng("A-K.ratio_lu", r["ratio_lu"], key)
    ctx.rep.rng("A-K.peak_lufs_m", r["peak_lufs_m"], "A-K-PEAK")
    ctx.rep.rng("A-RISE.rise_ms", r["rise_ms"], "A-RISE-K")


def t_y(ctx):
    key, tod = ctx.tod_key("A-Y")
    t0, r = _scare(ctx, "Stings2D", "sting")
    if r is None:
        return
    ctx.rep.rng("A-Y.ratio_lu", r["ratio_lu"], key)
    ctx.rep.rng("A-Y.rise_ms", r["rise_ms"], "A-Y-RISE-E" if tod == "e" else "A-Y-RISE-N")


def t_u(ctx):
    key, _ = ctx.tod_key("A-U")
    t0, r = _scare(ctx, "Located3D", "located")
    if r is None:
        return
    ctx.rep.rng("A-U.ratio_lu", r["ratio_lu"], key)


def _xcorr_start(sig, clip_path, t_stamp, before=0.15, after=0.15, L=1.0):
    """Start time (s) of the clip in `sig` near t_stamp: lag of the largest |cross-correlation| of the clip's first L s (mono) against the
    signal's mono mix in [t_stamp - before, t_stamp + after + L] (Lead AM3 onsets.py method); also the normalised score (0..1)."""
    from scipy.signal import fftconvolve
    a, afs = am.load(clip_path)
    a = am.as_2d(a).mean(axis=1)
    if afs != sig.fs:
        import soxr
        a = soxr.resample(a, afs, sig.fs, quality="VHQ")
    n = min(len(a), int(L * sig.fs))
    seg = a[:n]
    m = am.as_2d(sig.x).mean(axis=1)
    i0 = max(0, int((t_stamp - before) * sig.fs))
    i1 = min(len(m), int((t_stamp + after) * sig.fs) + n)
    x = m[i0:i1]
    if len(x) < n or not np.any(seg):
        return float("nan"), 0.0
    cc = fftconvolve(x, seg[::-1], mode="valid")
    k = int(np.argmax(np.abs(cc)))
    score = abs(cc[k]) / (math.sqrt(float(np.sum(seg ** 2)) * float(np.sum(x[k:k + n] ** 2))) + 1e-20)
    return (i0 + k) / sig.fs, float(score)


def t_start_timing(ctx, prefix, what, ev_key, sig, quiet=False):
    """AM4 (Lead AM3 condition 4, DECISIONS A80): for every `frame` row of visual `what` (X, F4, F6; FtfAudioEventLog.MarkFrame, the frame clock of the
    frame that shows the visual) and the scheduled event row of the same frame (`death` / `notif`, stamped with the DSP start), the clip rows stamped
    at that same DSP start: clip start by cross-correlation of the asset with `sig`. Two lines (AM4c RA-3, Reviewer A):
      start_minus_stamp_s          |start - DSP stamp| <= 1 ms (A61: the scheduled start is sample accurate); this is NOT the S§11.3 line
      start_minus_visual_frame_s   start - the frame clock of the visual frame, the S§11.3 A-X / A-NOTIF line: PASS <= 20 ms, WAIVE A80 up to 45 ms (two DSP
                                   blocks of lead, A61), FAIL above 45 ms or before the frame
    Returns the number of pairs found."""
    if not ctx.a.clips_dir:
        ctx.a.clips_dir = os.path.normpath(os.path.join(HERE, "..", "Assets", "FtfAudio", "Audio"))
    rx = re.compile(DEFAULT_CUE[ev_key], re.I)
    rows = [e for e in _own_rows(ctx, sig) if not math.isnan(e["t"])]
    frames = [e for e in rows if e["cue"] == "frame" and (e.get("note") or "").startswith(what + " visual frame")]
    n = 0
    for fr in frames:
        f = fr.get("frame")
        ev = [e for e in rows if e.get("frame") == f and rx.search(e["cue"]) and e["cue"] != "frame"]
        if not ev:
            continue
        stamp = ev[0]["t"]
        clips = [e for e in rows if e.get("frame") == f and e["clip"] and abs(e["t"] - stamp) < 5e-4]
        for c in clips:
            path = _clip_index(ctx).get(os.path.splitext(c["clip"])[0].lower())
            if not path:
                ctx.rep.info(f"{prefix}.start.{c['clip']}", "clip_not_found", "--clips-dir")
                continue
            start, score = _xcorr_start(sig, path, stamp)
            tag = f"{prefix}.{n + 1}.{os.path.splitext(c['clip'])[0]}"
            ctx.rep.info(f"{tag}.frame_t_s/stamp_s/start_s/corr", f"{fr['t']:.4f}/{stamp:.4f}/{start:.4f}/{score:.3f}")
            ctx.rep.rng(f"{tag}.start_minus_stamp_s", abs(start - stamp), "A-START-STAMP")
            vis, chk = start - fr["t"], f"{tag}.start_minus_visual_frame_s"
            if 0.02 < vis <= 0.045 and chk not in ctx.rep.waive:
                ctx.rep.waive[chk] = "A80"          # a FAIL of this line prints as WAIVE A80 (20 ms < start - frame <= 45 ms)
            ctx.rep.rng(chk, vis, "A-START-VISUAL")
            n += 1
    if n == 0 and not quiet:
        ctx.rep.info(f"{prefix}.start_timing", "no_frame_rows", "AM4 `frame` rows (renders before AM4 have none)")
    return n


def t_x(ctx):
    if ctx.a.mode == "tour":  # AM4: in the tour (mix only, beds under it) only the start timing of every X press is judged
        t_start_timing(ctx, "A-X", "X", "death", ctx.main)
        return
    tx = ctx.event_times("death")
    if not tx:
        ctx.rep.flag("A-X.event_time", False, "none", "--t or cue~" + DEFAULT_CUE["death"])
        return
    st = ctx.stem("Stings2D")
    te, e = st.env()
    t_on, d = cut_swap_time(te, e, _own_event(ctx, st, "death", tx[0]), "onset", 40.0, search=(-0.1, 4.0))   # AM4: the stem's own row
    ctx.rep.rng("A-X.start_minus_stamp_s", d, "A-X-STAMP-ENV")      # AM4c RA-3: the stem envelope against the DSP stamp (A61); the S§11.3 line is start_minus_visual_frame_s
    tm, mo = ctx.main.mo()
    s = (tm - 0.4 >= tx[0] - 1e-9) & (tm <= tx[0] + 10.0)
    ctx.rep.rng("A-X.m_max_lufs", float(np.max(mo[s])) if s.any() else float("nan"), "A-X-PEAK")
    t_start_timing(ctx, "A-X", "X", "death", ctx.stem_opt("Stings2D") or ctx.main)


def t_tp(ctx):
    lo, hi = ctx.window(ctx.main)
    ctx.rep.rng("A-TP.true_peak_dbtp", am.true_peak_dbtp(am.segment(ctx.main.x, FS, lo, hi), FS), "A-TP")


def t_spec(ctx):
    """A-SPEC on the Beds stem of a render (S§4.6, S§11.3; AM1 Lead condition): the bed as heard, after the mixer, keeps the asset's
    spectrum: power share below 250 Hz, presence 4-8 kHz re total, centroid."""
    sig = ctx.stem("Beds")
    lo, hi = ctx.window(sig)
    x = am.segment(sig.x, sig.fs, lo, hi)
    be = am.band_energies(x, sig.fs)
    ctx.rep.rng("A-SPEC.share_below_250hz", p(be["sub"]) + p(be["bass"]), "BED-LOW-SHARE")
    ctx.rep.rng("A-SPEC.presence_db", be["presence"], "BED-PRESENCE")
    ctx.rep.rng("A-SPEC.centroid_hz", am.spectral_centroid(x, sig.fs), "BED-CENTROID")


def t_lra(ctx):
    lo, hi = ctx.window(ctx.main)
    seg = am.segment(ctx.main.x, FS, lo, hi)
    lra = am.loudness_range(seg, FS)
    ctx.rep.rng("A-LRA.lra_lu", lra, "A-LRA-TOUR" if ctx.a.mode == "tour" else "A-LRA-WALK")
    if ctx.a.mode == "tour":
        # AM4 (Lead AM3 condition 7, DECISIONS A82 / A76): the parts of the LRA as information: the gated ST distribution (EBU Tech 3342 gates, as
        # audiometrics.loudness_range) p10 / p95, and the short-term maximum minus p10 (the range the scares actually span over the quiet beds)
        _, st = am.short_term(seg, FS, 0.1)
        st = st[np.isfinite(st) & (st > -70.0)]
        if len(st) >= 2:
            rel = 10.0 * math.log10(np.mean(10.0 ** (st / 10.0))) - 20.0
            g = st[st > rel]
            p10, p95, mx = float(np.percentile(g, 10)), float(np.percentile(g, 95)), float(np.max(st))
            ctx.rep.info("A-LRA.st_p10_lufs", p10)
            ctx.rep.info("A-LRA.st_p95_lufs", p95)
            ctx.rep.info("A-LRA.st_max_lufs", mx)
            ctx.rep.info("A-LRA.st_max_minus_p10_lu", mx - p10)


def t_roll(ctx):
    """ASSUMPTION: test-tone segments of --seg-len s (default 3) start at --t[0] (default 0); level of each = rms of its
    middle 60 %; compared per doubling for distances >= --min-dist (default: the first, 1 m)."""
    d = [float(v) for v in ctx.a.dists.split(",")]
    t0 = ctx.times[0] if ctx.times else 0.0
    L = ctx.a.seg_len
    lv = []
    for i in range(len(d)):
        seg = am.segment(ctx.main.x, FS, t0 + i * L + 0.2 * L, t0 + (i + 1) * L - 0.2 * L)
        lv.append(am.rms_dbfs(seg))
    ctx.rep.info("A-ROLL.levels_db", ";".join(f"{v:.2f}" for v in lv))
    for i in range(len(d) - 1):
        if d[i] >= ctx.a.min_dist and abs(d[i + 1] / d[i] - 2.0) < 1e-6:
            ctx.rep.rng(f"A-ROLL.db_{_s(d[i])}m_to_{_s(d[i + 1])}m", lv[i + 1] - lv[i], "A-ROLL")


def t_pan(ctx):
    """Per-channel rms difference mono render vs dual-mono render (<wav> = mono source on Bed2D, --ref = dual-mono
    source), and k_weighted_level of the mono render vs the 1-channel file. ASSUMPTION: the 1-channel file is taken as
    channel 0 of the dual-mono render (identical to the file by construction at volume 1, mixer 0 dB)."""
    if ctx.ref is None:
        ctx.rep.flag("A-PAN.ref", False, "missing", "--ref dual-mono render")
        return
    m, d = ctx.main.x, ctx.ref.x
    n = min(len(m), len(d))
    diffs = [am.rms_dbfs(m[:n, ch]) - am.rms_dbfs(d[:n, ch]) for ch in range(min(m.shape[1], d.shape[1]))]
    for ch, v in enumerate(diffs):
        ctx.rep.rng(f"A-PAN.rms_diff_ch{ch}_db", v, "A-PAN-CH")
    one = am.k_weighted_level(d[:n, :1], FS)
    ctx.rep.rng("A-PAN.lufs_mono_render_minus_1ch_file", am.k_weighted_level(m[:n], FS) - one, "A-PAN-LUFS")


def t_sil(ctx):
    lo, hi = ctx.window(ctx.main)
    sh = am.silence_share(am.segment(ctx.main.x, FS, lo, hi), FS, below_lu=30.0)
    ctx.rep.rng("A-SIL.silence_share", sh, "A-SIL")


def t_notif_frames(ctx, sig):
    """AM4c RA-3: the start timing of every notification sound: F4 (Show() frame) and the F6 option T1 (the texting window opening, `F6 visual frame` rows)."""
    n = t_start_timing(ctx, "A-NOTIF", "F4", "notif", sig, quiet=True) + t_start_timing(ctx, "A-NOTIF.F6", "F6", "notif", sig, quiet=True)
    if n == 0:
        ctx.rep.info("A-NOTIF.start_timing", "no_frame_rows", "AM4 `frame` rows (renders before AM4 have none)")


def t_notif(ctx):
    if ctx.a.mode == "tour":  # AM4: in the tour only the start timing of every F4 / F6 option (the ratio needs a quiet bed around the event)
        t_notif_frames(ctx, ctx.main)
        return
    tn = ctx.event_times("notif")
    if not tn:
        ctx.rep.flag("A-NOTIF.event_time", False, "none", "--t (Show() frame) or cue~" + DEFAULT_CUE["notif"])
        return
    # AM3d: the notification is on the UI leaf (S§2.1), so its own stem is the UI stem; the Stings2D stem is the fallback (older sets)
    st = ctx.stem_opt("UI") or ctx.stem("Stings2D")
    te, e = st.env()
    t_on, d = cut_swap_time(te, e, _own_event(ctx, st, "notif", tn[0]), "onset", 40.0, search=(-0.1, 2.0))   # AM4: the stem's own row
    ctx.rep.rng("A-NOTIF.start_minus_stamp_s", abs(d) if np.isfinite(d) else d, "A-NOTIF-STAMP-ENV")      # AM4c RA-3: against the DSP stamp (A61), not the visual frame
    r = am.scare_to_bed(ctx.main.x, FS, t_on if np.isfinite(t_on) else tn[0])
    ctx.rep.rng("A-NOTIF.ratio_lu", r["ratio_lu"], "A-NOTIF-RATIO")
    t_notif_frames(ctx, ctx.stem_opt("UI") or ctx.main)


def t_silent_ui(ctx):
    tk = need_times(ctx, "A-SILENT-UI", "ui")
    if not tk:
        return
    sig = ctx.main
    t0 = tk[0]
    # ASSUMPTION: a key press can fire a visual only; onsets are searched on the mix from the key to the end of the file
    ctx.rep.rng("A-SILENT-UI.onsets_after_key", len(onsets_in(sig, t0, sig.dur)), "A-SILENT-ONS")
    b, a_ = sig.st_p50(max(0.0, t0 - 12.0), t0), sig.st_p50(t0 + 0.5, min(sig.dur, t0 + 12.0))
    d = a_ - b
    beds = ctx.stem_opt("Beds")
    if beds is not None:
        # AM3d: the bed's own level moves by up to 1.5 LU between these two windows (loop content, no event involved); the Beds stem of the same scenario
        # (the bed after the mixer, the only thing a silent key may change) is the baseline, so the metric is the change the key adds on top of it.
        db = beds.st_p50(t0 + 0.5, min(beds.dur, t0 + 12.0)) - beds.st_p50(max(0.0, t0 - 12.0), t0)
        ctx.rep.info("A-SILENT-UI.bed_dST_p50_lu", db)
        d -= db
    ctx.rep.rng("A-SILENT-UI.abs_dST_p50_lu", abs(d), "A-SILENT-DST")


def _own_times(ctx, sig, fallback):
    """AM4: the swap times of a stem render from its OWN event log (<stem wav>.csv next to the real file), with the same cue regex, last two; a stem
    render has its own frame clock, so `rig` rows (frame clock) differ between renders by up to a frame. Fallback: the times of the mix."""
    path = os.path.splitext(os.path.realpath(sig.path))[0] + ".csv"
    if not ctx.a.cue_regex or not os.path.exists(path):
        return fallback
    rx = re.compile(ctx.a.cue_regex, re.I)
    t = sorted(e["t"] for e in read_events(path) if rx.search(e["cue"]) and not math.isnan(e["t"]))
    return t[-2:] if t else fallback


def t_menu(ctx):
    ts = need_times(ctx, "A-MENU", "menu")
    if not ts:
        return
    ts = ts[-2:]                          # AM4: the last swap in / out pair (an AM3 render has a warm-up cycle first)
    t0 = ts[0]
    ctx.rep.info("A-MENU.swap_times_s", ";".join(f"{v:.5f}" for v in ts), ctx.a.cue_regex or DEFAULT_CUE["menu"])
    for name in ("Beds", "Underscore", "Positional", "Footsteps"):
        sig = ctx.stem_opt(name)          # AM3d: only stems that were rendered; a missing one falls back to the mix, which holds the menu drone, so it is skipped
        if sig is None:
            ctx.rep.info(f"A-MENU.{name}", "no_stem_render")
            continue
        own = _own_times(ctx, sig, ts)
        t0, end = own[0], (own[1] if len(own) > 1 else sig.dur)
        te, e = sig.env()
        r = (te >= t0 - 3.0) & (te <= t0 - 0.05)
        med = float(np.median(e[r])) if r.any() else 0.0
        if med <= 1e-7:
            ctx.rep.info(f"A-MENU.{name}", "silent_before_swap")
            continue
        down = lambda start: (lambda aft: am.db_amp(med) - am.db_amp(float(e[aft].max())) if aft.any() and float(e[aft].max()) > 0 else float("inf"))((te >= start) & (te <= end - 0.05))
        # S§11.3 A-MENU "60 dB down within 20 ms of the swap" is the judged line (Lead AM4c ruling, DECISIONS A103). The snapshot lands on the first block
        # mixed after the frame (A15); if it is not 60 dB down at 20 ms but is at 41.3 ms (one frame + one DSP block), the 20 ms line prints WAIVE A15
        d20, d41 = down(t0 + 0.02), down(t0 + 0.0413)
        chk = f"A-MENU.{name}_down_db_after_20ms"
        if d20 < 60.0 <= d41 and chk not in ctx.rep.waive:
            ctx.rep.waive[chk] = "A15"
        ctx.rep.rng(chk, d20, "A-MENU-DOWN")
        ctx.rep.info(f"A-MENU.{name}_down_db_after_41ms", d41, "one frame + one DSP block (A15), the bound of the WAIVE")
        # AM4c RA-2 (A91 reverted): the Menu snapshot is applied at the swap (RigChanged, S§2.2). The instant of the cut = the first envelope sample, searched from
        # 1 s before the swap row, from which the stem stays 60 dB under its level before the swap until the swap back; it must lie within +-41.3 ms of the swap
        # row (two-sided: a cut 0.5 s early, as A91 had it, fails like a cut 0.5 s late)
        thr = med * 10 ** (-60.0 / 20.0)
        win = np.flatnonzero((te >= t0 - 1.0) & (te <= end - 0.05))
        loud = win[e[win] >= thr] if len(win) else win
        if not len(win):
            cut_t = float("nan")
        elif not len(loud):
            cut_t = float(te[win[0]])            # already silent at the start of the window: cut at least 1 s early
        else:
            cut_t = float(te[loud[-1] + 1]) if loud[-1] + 1 < len(te) else float("nan")
        ctx.rep.info(f"A-MENU.{name}_cut_minus_swap_ms", (cut_t - t0) * 1000.0 if np.isfinite(cut_t) else float("nan"))
        ctx.rep.rng(f"A-MENU.{name}_cut_within_s", abs(cut_t - t0) if np.isfinite(cut_t) else float("nan"), "A-MENU-WITHIN")
    t0 = ts[0]
    end = ts[1] if len(ts) > 1 else ctx.main.dur
    ctx.rep.rng("A-MENU.drone_st_p50_lufs", ctx.main.st_p50(t0 + 1.0, end), "A-MENU-DRONE")
    # AM4 (Lead AM3 condition 8): hover / click M max (S§6.1) on the UI stem, each sound on its own (the next `ui` row or 1.5 s, whichever is first)
    ui = ctx.stem_opt("UI")
    rows = [e for e in ctx.events if e["cue"] == "ui" and not math.isnan(e["t"])]
    for kind, key in (("hover", "A-MENU-HOVER"), ("click", "A-MENU-CLICK")):
        sel = [e for e in rows if (e.get("note") or "").strip() == "menu " + kind]
        if ui is None or not sel:
            ctx.rep.info(f"A-MENU.{kind}_m_max", "no_UI_stem" if ui is None else "no_row", "UI stem render with `ui` rows 'menu " + kind + "'")
            continue
        tm, mo = ui.mo()
        for i, e in enumerate(sel, 1):
            nxt = [x["t"] for x in rows if x["t"] > e["t"] + 1e-3]
            hi = min([e["t"] + 1.5] + nxt)
            m = (tm >= e["t"] + 0.01) & (tm <= hi + 0.4)
            v = mo[m & np.isfinite(mo)]
            ctx.rep.rng(f"A-MENU.{kind}{i if len(sel) > 1 else ''}_m_max_lufs", float(np.max(v)) if len(v) else float("nan"), key)


def t_rig(ctx):
    sig = ctx.stem("Beds")
    starts = [float(v) for v in ctx.a.segments.split(",")]
    L = ctx.a.seg_len_rig
    meds = [sig.st_p50(s, s + L) for s in starts]
    ctx.rep.info("A-RIG.segment_st_p50_lufs", ";".join(f"{v:.2f}" for v in meds))
    if ctx.a.ref_clip:  # DECISIONS A17: the bed's gain per segment, not its material
        tg, g, res, _ = ref_gain(sig, ctx.a.ref_clip)
        ctx.rep.rng("A-RIG.ref_residual_median_db", float(np.nanmedian(res)), "REF-RESIDUAL")
        meds = [_gmed(tg, g, s, s + L) for s in starts]
        ctx.rep.info("A-RIG.segment_gain_db", ";".join(f"{v:.2f}" for v in meds))
    what = "abs_dgain_seg{}_to_seg{}_db" if ctx.a.ref_clip else "abs_dST_seg{}_to_seg{}_lu"  # gain in dB with --ref-clip (AM1 Lead)
    for i in range(len(meds) - 1):
        ctx.rep.rng("A-RIG." + what.format(i, i + 1), abs(meds[i + 1] - meds[i]), "A-RIG-DST")
    # ASSUMPTION: the event log has cue ~"rig" rows (xyz = the new camera) and cue "listener" rows (xyz = listener).
    sw = [e for e in ctx.events if re.search(ctx.a.cue_regex or DEFAULT_CUE["rig"], e["cue"], re.I) and e["cue"].lower() != "listener"]
    ls = [e for e in ctx.events if e["cue"].lower() == "listener"]
    if sw and ls:
        for e in sw:
            nxt = [m for m in ls if m["t"] >= e["t"] - 1e-6]
            if not nxt:
                ctx.rep.flag(f"A-RIG.listener@{_s(e['t'])}s", False, "none", "listener row")
                continue
            m = nxt[0]
            dist = math.dist((e["x"], e["y"], e["z"]), (m["x"], m["y"], m["z"]))
            ctx.rep.rng(f"A-RIG.listener_dt@{_s(e['t'])}s", m["t"] - e["t"], "A-RIG-LISTENER")
            ctx.rep.flag(f"A-RIG.listener_dist_m@{_s(e['t'])}s", dist < 0.01, dist, "<0.01")
    else:
        ctx.rep.info("A-RIG.listener", "no_rig/listener_rows_in_log")
    t_rig_hum(ctx, sw)


def _preset_rolloff(name="FtfSource_RoomHum3D"):
    """(mode, min m, max m) of an FtfAudioSourcePreset asset (YAML text): mode 0 Logarithmic, 1 Linear, 2 Custom (UnityEngine.AudioRolloffMode)."""
    path = os.path.normpath(os.path.join(HERE, "..", "Assets", "FtfAudio", "Presets", "Sources", name + ".asset"))
    vals = {}
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            m = re.match(r"\s+(rolloff|minDistance|maxDistance):\s*(\S+)", ln)
            if m:
                vals[m.group(1)] = float(m.group(2))
    return int(vals.get("rolloff", 0)), vals.get("minDistance", 1.0), vals.get("maxDistance", 500.0)


def rolloff_db(d, mode, dmin, dmax):
    """Distance gain in dB of a Unity AudioSource: Logarithmic = dmin / d beyond dmin (1 below it); Linear = 1 - (d - dmin) / (dmax - dmin)."""
    d = max(d, dmin)
    if mode == 0:
        return 20.0 * math.log10(dmin / d)
    if mode == 1:
        return 20.0 * math.log10(max(1.0 - (d - dmin) / (dmax - dmin), 1e-6))
    raise ValueError("custom roll-off curve")


# S§4.3 table (hum min 1.2 m): rig -> (distance m, gain dB). The Walking rig stands wherever the viewer is, so it has no entry.
S43_HUM = {"Sofa": (2.7, -7.1), "Desk": (5.2, -12.8), "Bed": (13.8, -21.3)}


def t_rig_hum(ctx, sw):
    """AM4c RA-9 (Reviewer A): the Beds check of A-RIG passes trivially on a 2D bed; the 3D part of a rig switch is the room hum. On the Positional stem the hum's level
    step at each swap must equal the roll-off prediction (the preset's curve at the emitter-listener distances of the log) within 0.3 dB. The distances come from the
    log: the emitter = the `hum` row, the listener before = the listener column of the last row before the switch, after = the `listener` row after the swap.
    The S§4.3 table (listener-to-hum distances and gains of Sofa / Desk / Bed) is printed beside it; a disagreement between the two is information, not a verdict."""
    pos = ctx.stem_opt("Positional")
    if pos is None:
        ctx.rep.info("A-RIG.hum_step", "no_Positional_stem_render", "AM4c RA-9")
        return
    hum = [e for e in ctx.events if e["cue"] == "hum" and not any(math.isnan(e[k]) for k in ("x", "y", "z"))]
    if hum:
        em = (hum[0]["x"], hum[0]["y"], hum[0]["z"])
    elif ctx.a.hum_pos:                        # the ambience starts in Start, before the event log is active (the rig renders have no capture-time begin), so no `hum` row: the scene value is given
        em = tuple(float(v) for v in ctx.a.hum_pos.split(","))
    else:
        em = None
    if em is None or not sw:
        ctx.rep.info("A-RIG.hum_step", "no_hum_row_in_log_and_no_--hum-pos", "AM4c RA-9")
        return
    mode, dmin, dmax = _preset_rolloff()
    segs = [float(v) for v in (ctx.a.hum_segments or "").split(",") if v.strip()]
    if not segs:
        segs = [float(v) for v in ctx.a.segments.split(",")]
        segs.append(segs[-1] + (segs[-1] - segs[-2] if len(segs) > 1 else 10.0))
    L = ctx.a.seg_len_rig
    lvl = [pos.st_p50(s0, s0 + L) for s0 in segs]
    ctx.rep.info("A-RIG.hum_segment_st_p50_lufs", ";".join(f"{v:.2f}" for v in lvl), f"Positional stem, segments {','.join(f'{v:g}' for v in segs)}")
    cars = []
    for e in ctx.events:                       # a moving car on the Positional leaf (e-rigopt) adds to the hum: windows it overlaps are not judged
        m = re.search(r"travel ([0-9.]+) s", e.get("note") or "")
        if e["cue"] == "car" and m and not math.isnan(e["t"]):
            cars.append((e["t"], e["t"] + float(m.group(1))))
    lis = lambda r: tuple(_f(r.get(k)) for k in ("lx", "ly", "lz"))
    swaps = sorted(sw, key=lambda e: e["t"])
    for k, e in enumerate(swaps[:len(segs) - 1]):
        before = [r for r in ctx.events if r["t"] < e["t"] - 0.6 and not any(math.isnan(v) for v in lis(r))]
        after = [r for r in ctx.events if r["cue"].lower() == "listener" and r["t"] >= e["t"] - 1e-6]
        if not before or not after:
            ctx.rep.flag(f"A-RIG.hum_step_swap{k + 1}", False, "no_listener_position_in_log", "rows")
            continue
        lb, la = lis(before[-1]), (after[0]["x"], after[0]["y"], after[0]["z"])
        db_, da_ = math.dist(lb, em), math.dist(la, em)
        try:
            pred = rolloff_db(da_, mode, dmin, dmax) - rolloff_db(db_, mode, dmin, dmax)
        except ValueError:
            ctx.rep.info(f"A-RIG.hum_step_swap{k + 1}", "custom_rolloff_curve_not_predicted", "AM4c RA-9")
            continue
        meas = lvl[k + 1] - lvl[k]
        name_b, name_a = (before[-1].get("clip") or "?"), (e.get("clip") or "?")
        tab = ""
        rn_b = next((r.get("clip") for r in reversed(ctx.events) if r["cue"].lower() == "rig" and r["t"] < e["t"] - 1e-6), None)
        if rn_b in S43_HUM and name_a in S43_HUM:
            tp = S43_HUM[name_a][1] - S43_HUM[rn_b][1]
            tab = f";S4.3_table_{rn_b}->{name_a}={tp:+.2f}dB(dist {S43_HUM[rn_b][0]}->{S43_HUM[name_a][0]}m)"
        ctx.rep.info(f"A-RIG.hum_step_swap{k + 1}_distances_m_pred_db_meas_db", f"{db_:.2f}->{da_:.2f};{pred:+.2f};{meas:+.2f}{tab}", f"{name_a}")
        busy = [c for c in cars if any(c[0] <= s0 + L and c[1] >= s0 for s0 in (segs[k], segs[k + 1]))]
        if busy:
            ctx.rep.info(f"A-RIG.hum_step_swap{k + 1}_error_db", abs(meas - pred), "a car is on the Positional leaf in a window: not judged")
            continue
        ctx.rep.rng(f"A-RIG.hum_step_swap{k + 1}_minus_rolloff_db", abs(meas - pred), "A-RIG-HUM-STEP")


def t_tail(ctx):
    """A-TAIL (S§11.3, S§6.2 "no runtime reverb"): Schroeder T20 of the event's decay on its own stem (--stem-name, default Stings2D) divided by the T20 of the asset
    named in the event log (found under --clips-dir, default Assets/FtfAudio/Audio); 0.8-1.2. The segment runs from the onset of the first matching event (--cue-regex,
    default sting|dog|glass) to the end of the stem or the next event row, whichever is first, capped at the asset length / pitch."""
    name = ctx.a.stem_name or "Stings2D"
    sig = ctx.stem(name)
    if not ctx.a.clips_dir:
        ctx.a.clips_dir = os.path.normpath(os.path.join(HERE, "..", "Assets", "FtfAudio", "Audio"))
    rx = re.compile(ctx.a.cue_regex or r"sting|dog|glass", re.I)
    rows = [e for e in ctx.events if e["clip"] and not math.isnan(e["t"])]
    sel = [e for e in rows if rx.search(e["cue"]) and _clip_index(ctx).get(os.path.splitext(e["clip"])[0].lower())]
    if not sel:
        ctx.rep.flag("A-TAIL.event", False, "none", "event row with a clip found under --clips-dir")
        return
    e0 = sel[0]
    path = _clip_index(ctx)[os.path.splitext(e0["clip"])[0].lower()]
    ax, afs = am.load(path)
    te, env = sig.env()
    t_on, _ = cut_swap_time(te, env, e0["t"], "onset", 40.0, search=(-0.3, 1.0))
    if not np.isfinite(t_on):
        ctx.rep.flag("A-TAIL.onset", False, "none", "onset on the stem")
        return
    nxt = [x["t"] for x in rows if x["t"] > e0["t"] + 0.5]
    t_end = min([sig.dur, t_on + len(ax) / afs / max(e0["pitch"], 0.5) if e0["pitch"] == e0["pitch"] else sig.dur] + ([min(nxt)] if nxt else []))
    seg = am.segment(sig.x, sig.fs, t_on, t_end)
    r_stem, r_ast = am.schroeder_decay(seg, sig.fs), am.schroeder_decay(ax, afs)
    t_s, t_a = r_stem.get("t20_s", float("nan")), r_ast.get("t20_s", float("nan"))
    ctx.rep.info("A-TAIL.stem_t20_s", t_s)
    ctx.rep.info("A-TAIL.asset_t20_s", t_a)
    ctx.rep.rng("A-TAIL.t20_ratio", t_s / t_a if np.isfinite(t_s) and np.isfinite(t_a) and t_a > 0 else float("nan"), "A-TAIL")


def t_voice(ctx):
    """A-VOICE render part (S§7): LUFS-I of each narration / phone line over its own window (row `voice_narration` / `voice_phone`, clip length from --clips-dir) = R_E + 8 +- 2;
    body vocalisations: M max R_E + 3 +- 3 (by ear)."""
    if not ctx.a.clips_dir:
        ctx.a.clips_dir = os.path.normpath(os.path.join(HERE, "..", "Assets", "FtfAudio", "Audio"))
    n = 0
    for e in ctx.events:
        m = re.match(r"voice_(narration|phone|body)$", e["cue"])
        if not m or math.isnan(e["t"]):
            continue
        L = _clip_len(ctx, e["clip"])
        if L is None:
            ctx.rep.flag("A-VOICE.clip", False, e["clip"], "clip found under --clips-dir")
            continue
        n += 1
        seg = am.segment(ctx.main.x, FS, e["t"], e["t"] + L + 0.1)
        if m.group(1) == "body":
            tm, mo = ctx.main.mo()
            s = (tm - 0.4 >= e["t"] - 1e-9) & (tm <= e["t"] + L + 0.1)
            ctx.rep.rng(f"A-VOICE.body_m_max_lufs@{_s(e['t'])}s", float(np.max(mo[s])) if s.any() else float("nan"), "A-VOICE-BODY")
        else:
            ctx.rep.rng(f"A-VOICE.{m.group(1)}_lufs_i@{_s(e['t'])}s", am.integrated_loudness(seg, FS), "A-VOICE-RENDER")
    if not n:
        ctx.rep.flag("A-VOICE.events", False, 0, "voice_* rows in --events")


def t_loop(ctx):
    """A-LOOP render part (S§11.2 AR-LOOP, S§4.5); needs --ref-clip. At each wrap of the clip in the Beds stem: |gain before - after|
    < 1 dB, and no residual spike (a click or a gap reads far above the codec floor); no digital-silence run > 50 ms."""
    sig = ctx.stem("Beds")
    if not ctx.a.ref_clip:
        ctx.rep.flag("A-LOOP.ref_clip", False, "missing", "--ref-clip")
        return
    tg, g, res, wraps = ref_gain(sig, ctx.a.ref_clip, win=0.02)
    floor = float(np.nanmedian(res))
    ctx.rep.rng("A-LOOP.ref_residual_median_db", floor, "REF-RESIDUAL")
    if not len(wraps):
        ctx.rep.flag("A-LOOP.wrap_in_render", False, "none", ">=1 wrap")
    for w in wraps:
        gb, ga = _gmed(tg, g, w - 5.0, w - 0.1), _gmed(tg, g, w + 0.1, w + 5.0)
        ctx.rep.rng(f"A-LOOP.abs_gain_step_db@{_s(w)}s", abs(ga - gb), lo=0.0, hi=1.0)
        m = (tg >= w - 0.1) & (tg <= w + 0.1)
        ctx.rep.rng(f"A-LOOP.residual_at_wrap_minus_floor_db@{_s(w)}s",
                    float(np.max(res[m])) - floor if m.any() else float("nan"), lo=-60.0, hi=6.0)
    q = np.all(np.abs(sig.x) < 1e-5, axis=1)
    run = best = 0
    for v in q[int(sig.fs):]:
        run = run + 1 if v else 0
        best = max(best, run)
    ctx.rep.rng("A-LOOP.longest_silence_run_ms", 1000.0 * best / sig.fs, lo=0.0, hi=50.0)


RENDER_TARGETS = {
    "A-ANCH": t_anch, "A-LOOP": t_loop, "A-BED": t_bed, "A-QUIET": t_quiet, "A-STEP-BED": t_step_bed, "A-RAMP": t_ramp,
    "A-HUM": t_hum, "A-DRONE": t_drone, "A-FEET-E": t_feet_e, "A-FEET-N": t_feet_n, "A-INT": t_int,
    "A-STILL": t_still, "A-REP": t_rep, "A-JIT": t_jit, "A-PRE": t_pre, "A-K": t_k, "A-Y": t_y, "A-U": t_u,
    "A-X": t_x, "A-TP": t_tp, "A-SPEC": t_spec, "A-LRA": t_lra, "A-ROLL": t_roll, "A-PAN": t_pan, "A-SIL": t_sil,
    "A-NOTIF": t_notif, "A-SILENT-UI": t_silent_ui, "A-MENU": t_menu, "A-RIG": t_rig, "A-TAIL": t_tail, "A-VOICE": t_voice,
}
NOT_IMPLEMENTED = {"A-2PC": "needs bob phase in the log", "A-UNIQ": "asset count is in `assets`; played-clip count: use step_stats",
                   "A-SURF": "needs SetBuilder.Rugs geometry", "A-CARPET": "part of A-FEET-E",
                   "A-LOOP": "assets mode (render part needs AudioSource.timeSamples run)"}


def mode_render(a):
    rep = Report()
    rep.waive = dict(w.split("=", 1) for w in (getattr(a, "waive", None) or []))
    rep.file = os.path.basename(a.wav)
    ctx = Ctx(a, rep)
    for raw in a.target.split(","):
        tid = raw.strip().upper()
        if not tid:
            continue
        fn = RENDER_TARGETS.get(tid)
        if fn is None and tid[-2:] in ("-E", "-N") and tid[:-2] in RENDER_TARGETS:
            fn = RENDER_TARGETS[tid[:-2]]
            ctx.tod = tid[-1].lower()
        if fn is None:
            reason = NOT_IMPLEMENTED.get(tid)
            rep.flag(tid, False, "not_implemented" + (f"({reason})".replace(" ", "_") if reason else ""),
                     "one of " + ",".join(sorted(RENDER_TARGETS)))
            continue
        fn(ctx)
    print(f"SUMMARY PASS={rep.passes} FAIL={rep.fails}")
    return 1 if rep.fails else 0


# ==========================================================================================================
# Step 0 (S§11.1): the FtfAudioCalibration render. Segment times are those of FtfAudioCalibration.cs (render clock, seconds).
STEP0_SEGMENTS = {  # name: (start, end) of the measured window, with 0.5-1 s margins inside the segment
    "A": (1.5, 9.5), "B": (12.0, 20.0), "C": (22.5, 30.5),
    "D1": (32.5, 35.0), "D2": (36.0, 38.5), "D3": (39.5, 42.0), "D4": (43.0, 45.5),
    "E": (47.0, 49.0), "F_before": (50.5, 51.9), "F_after": (52.1, 53.9),
}


def mode_step0(a):
    """Step 0 of S§11.1: 1 kHz sine at -20.00 dBFS peak (A: stereo, B: mono -> A-PAN, C: through the Beds leaf), pink at 1/2/4/8 m
    (A-ROLL), exposed AmbienceVol -6 dB (E), snapshot PreScare cut (F). Exit 1 on any FAIL."""
    rep = Report()
    rep.file = os.path.basename(a.wav)
    x, fs = sf.read(a.wav, always_2d=True)
    rep.flag("Step0.sample_rate", fs == 48000, fs, "48000")
    rep.flag("Step0.channels", x.shape[1] == 2, x.shape[1], "2")
    dur = len(x) / fs
    rep.flag("Step0.duration_s", dur >= 54.0, round(dur, 3), ">=54")
    seg = {k: x[int(v[0] * fs):int(v[1] * fs)] for k, v in STEP0_SEGMENTS.items()}
    pk = {k: 20 * np.log10(np.max(np.abs(v), axis=0) + 1e-12) for k, v in seg.items()}
    rms = {k: 10 * np.log10(np.mean(v ** 2, axis=0) + 1e-20) for k, v in seg.items()}

    def within(name, val, want, tol):
        rep.flag(name, abs(val - want) <= tol, round(float(val), 3), f"{want}+-{tol}")

    for ch in range(2):
        within(f"Step0.A_peak_dbfs_ch{ch}", pk["A"][ch], -20.0, 0.1)
        within(f"Step0.A_rms_dbfs_ch{ch}", rms["A"][ch], -23.0, 0.1)
        within(f"Step0.C_minus_A_db_ch{ch} (mixer at 0 dB adds nothing)", rms["C"][ch] - rms["A"][ch], 0.0, 0.1)
        within(f"A-PAN.mono_minus_stereo_db_ch{ch}", rms["B"][ch] - rms["A"][ch], -3.0, 0.3)
        within(f"Step0.E_exposed_minus6_db_ch{ch}", rms["E"][ch] - rms["A"][ch], -6.0, 0.1)
    a_sil = float(np.mean(np.all(np.abs(seg["A"]) < 1e-5, axis=1)))
    rep.info("Step0.A_sample_share_below_1e-5", round(a_sil, 4))  # a 1 kHz sine at 48 kHz has exact zero crossings: information only
    rep.flag("Step0.A_silence_share(-30LU)", am.silence_share(seg["A"], fs) == 0.0, am.silence_share(seg["A"], fs), "0")
    # A-PAN in LUFS: the mono render (2 ch at -3 dB) reads at the 1-channel file level (S§5.5, review B-01) = the stereo render - 3.01
    lb, la = am.k_weighted_level(seg["B"], fs), am.k_weighted_level(seg["A"], fs)
    within("A-PAN.lufs_mono_render_minus_stereo_render (expect -3.01: 1-channel file level)", lb - la, -3.01, 0.3)
    # A-ROLL: -6 dB per doubling beyond min distance 1 m
    d = [float(np.mean(rms[k])) for k in ("D1", "D2", "D3", "D4")]
    for i in range(3):
        within(f"A-ROLL.doubling_{2 ** i}m_to_{2 ** (i + 1)}m_db", d[i + 1] - d[i], -6.0, 0.3)
    within("Step0.D1_rms_at_min_distance_dbfs (pink -20 dBFS RMS mono -> -23.0 per channel)", d[0], -23.0, 0.3)
    # F: PreScare snapshot (Beds -80 dB, 0.02 s)
    within("Step0.F_before_rms_dbfs", float(np.mean(rms["F_before"])), -23.0, 0.1)
    after = float(np.mean(rms["F_after"]))
    rep.flag("Step0.F_after_prescare_rms_dbfs", after < -90.0, round(after, 2), "< -90 (Beds cut)")
    print(f"SUMMARY PASS={rep.passes} FAIL={rep.fails}")
    return 1 if rep.fails else 0


# ==========================================================================================================
def build_parser():
    ap = argparse.ArgumentParser(description="Phase B audio acceptance checks (S§11.3 of the recreation spec).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("assets", help="asset hygiene of files or folders (Assets/FtfAudio/Audio/)")
    s.add_argument("paths", nargs="+")
    z = sub.add_parser("step0", help="Step 0 calibration render (S§11.1): levels, A-PAN, A-ROLL, mixer, snapshot")
    z.add_argument("wav")
    r = sub.add_parser("render", help="render targets of one WAV (+ stems, event log)")
    r.add_argument("wav")
    r.add_argument("--target", required=True, help="ID[,ID...], e.g. A-ANCH,A-BED-E,A-TP; keys: " + ",".join(sorted(RENDER_TARGETS)))
    r.add_argument("--stem-dir")
    r.add_argument("--events")
    r.add_argument("--ref")
    r.add_argument("--ref-events")
    r.add_argument("--tod", choices=["e", "n"])
    r.add_argument("--t", help="event times in s, comma separated (overrides the event log)")
    r.add_argument("--cue-regex", help="cue names of the event of interest (overrides the default of the target)")
    r.add_argument("--window", help="a,b seconds")
    r.add_argument("--mode", choices=["walk", "sprint", "tour"], default="walk")
    r.add_argument("--step-cue", default=r"foot|step", help="regex of the footstep cue names in the log")
    r.add_argument("--step-len", type=float, default=0.30)
    r.add_argument("--speed-tol", type=float, default=0.05, help="A-INT: fraction around the nominal speed (1.5 walk, 2.0 sprint m/s) that a constant-speed interval must stay within (minspd in the step note)")
    r.add_argument("--waive", action="append", default=[], metavar="CHECK=DECISION", help="a written deviation: a FAIL of CHECK prints as WAIVE (AM3d, e.g. A-Y.rise_ms=A59); it does not count as a FAIL")
    r.add_argument("--stem-name", help="A-TAIL: the stem that holds the event (default Stings2D; Located3D for the located events)")
    r.add_argument("--clips-dir")
    r.add_argument("--ref-clip", help="source clip of the Beds stem: judge A-STEP-BED, A-RAMP, A-RIG, A-LOOP on the gain against it (DECISIONS A17)")
    r.add_argument("--ep1-exact", action="store_true")
    r.add_argument("--dists", default="1,2,4,8")
    r.add_argument("--min-dist", type=float, default=1.0)
    r.add_argument("--seg-len", type=float, default=3.0)
    r.add_argument("--segments", default="0,10,20,30", help="A-RIG: segment start times")
    r.add_argument("--seg-len-rig", type=float, default=10.0)
    r.add_argument("--hum-pos", default=None, help="A-RIG hum step (AM4c RA-9): room-hum emitter x,y,z when the log has no `hum` row (Look Lab: 1.0,0.9,5.0, S§4.3)")
    r.add_argument("--hum-segments", default=None, help="A-RIG hum step (AM4c RA-9): segment start times of the Positional stem, one per rig incl. the last one (default: --segments plus the last + 10 s)")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "step0":
            return mode_step0(a)
        return mode_assets(a) if a.cmd == "assets" else mode_render(a)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
