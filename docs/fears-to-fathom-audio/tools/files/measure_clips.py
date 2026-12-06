#!/usr/bin/env python3
"""T8: measure every decoded clip with audiometrics and write clip_measurements.csv and clip_as_built.csv.

    python measure_clips.py --clips-csv evidence/files/clips.csv --wav-dir <dir of decoded wavs> \
        --contexts evidence/files/clip_contexts.csv --out-measure clip_measurements.csv \
        --out-asbuilt clip_as_built.csv [--jobs 4]

No game data in this file. Clips shorter than 3 s have no LUFS-I / LRA (plan section 4); `lufs_level` then falls
back to the ungated K-weighted level (basis in `lufs_level_basis`). as_built_db = lufs_level + 20 log10(source
volume x PlayOneShot scale): level at the listener position with no distance attenuation, no mixing, 2D-equivalent.
Flags: clipping runs, DC offset (|mean| above -60 dBFS), leading/trailing digital silence, loop seam not
seamless on clips that are played looped."""
import argparse
import csv
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np  # noqa: E402
import audiometrics as A  # noqa: E402

BANDS = [b[0] for b in A.BANDS]


def f(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, (bool, np.bool_)):
        return str(bool(v))
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    v = float(v)
    if math.isnan(v):
        return ""
    if math.isinf(v):
        return "-inf" if v < 0 else "inf"
    return f"{v:.4g}" if abs(v) < 1e-3 and v != 0 else f"{v:.3f}"


def measure_one(args):
    row, wav = args
    x, fs = A.load(wav)
    x = A.as_2d(x)
    r = A.measure(x, fs, loop=True, decay=True, onsets=False)
    o = {"path_id": row["path_id"], "name": row["name"], "wav": row["wav_file"], "category": row["category"],
         "duration_s": r["duration_s"], "channels": r["channels"], "fs_hz": fs,
         "orig_fs_hz": row["sample_rate_hz"],
         "peak_dbfs": r["peak_dbfs"], "true_peak_dbtp": r["true_peak_dbtp"], "rms_dbfs": r["rms_dbfs"],
         "crest_db": r["crest_db"], "noise_floor_dbfs": r["noise_floor_dbfs"],
         "lufs_i": r.get("lufs_i"), "lufs_m_max": r.get("lufs_m_max"),
         "lufs_s_max": (r.get("short_term") or {}).get("max"), "lra_lu": r.get("lra_lu"),
         "silence_share": r.get("silence_share"), "k_ungated_lufs": r["k_weighted_ungated_lufs"]}
    if o["lufs_i"] is not None and np.isfinite(o["lufs_i"]):
        o["lufs_level"], o["lufs_level_basis"] = o["lufs_i"], "lufs_i"
    else:
        o["lufs_level"], o["lufs_level_basis"] = o["k_ungated_lufs"], "k_ungated"
    for b in BANDS:
        o["band_db_" + b] = r["bands_db"][b]
    o["centroid_hz"], o["rolloff85_hz"], o["hf_cutoff_hz"] = r["centroid_hz"], r["rolloff85_hz"], r["hf_cutoff_hz"]
    o["stereo_corr"], o["stereo_side_mid_db"] = r["stereo"]["corr"], r["stereo"]["side_mid_db"]
    ls = r["loop_seam"]
    o["loop_seam_level_step_db"], o["loop_seam_spectral_diff_db"] = ls["level_step_db"], ls["spectral_diff_db"]
    o["loop_seam_jump_z"], o["loop_seam_slope_z"], o["loop_seam_seamless"] = ls["jump_z"], ls["slope_z"], ls["seamless"]
    c = r["clipping"]
    o["clip_runs"], o["clipped_samples"], o["flat_top_runs"] = c["clip_runs"], c["clipped_samples"], c["flat_top_runs"]
    dc = np.abs(x.mean(axis=0))
    o["dc_offset_dbfs"] = A.db_amp(float(dc.max())) if dc.max() > 0 else float("-inf")
    m = A.mono(x)
    nz = np.flatnonzero(np.abs(m) > 1e-4)  # -80 dBFS
    o["lead_silence_s"] = nz[0] / fs if len(nz) else float(len(m) / fs)
    o["trail_silence_s"] = (len(m) - 1 - nz[-1]) / fs if len(nz) else float(len(m) / fs)
    d = r["decay"]["broadband"]
    o["tail_edt_s"], o["tail_t20_s"], o["tail_t30_s"] = d["edt_s"], d["t20_s"], d["t30_s"]
    o["decay_range_db"] = d["dynamic_range_db"]
    o["tail_valid"] = bool(d["t20_valid"])
    return o


def flags(o, looped, dur):
    out = []
    if o["clip_runs"] > 0:
        out.append(f"CLIPPING {o['clip_runs']} runs/{o['clipped_samples']} samples")
    elif o["flat_top_runs"] > 0:
        out.append(f"flat tops {o['flat_top_runs']} runs (pre-gain clipping?)")
    if o["true_peak_dbtp"] > -0.1:
        out.append(f"true peak {o['true_peak_dbtp']:.2f} dBTP")
    if o["dc_offset_dbfs"] > -60:
        out.append(f"DC offset {o['dc_offset_dbfs']:.1f} dBFS")
    if o["lead_silence_s"] > 0.1 and dur > 1:
        out.append(f"leading silence {o['lead_silence_s']:.2f} s")
    if looped and o["loop_seam_seamless"] is False:
        out.append(f"LOOP SEAM BROKEN while played looped (step {o['loop_seam_level_step_db']:.1f} dB, "
                   f"jump_z {o['loop_seam_jump_z']:.1f}, slope_z {o['loop_seam_slope_z']:.1f}, "
                   f"spec {o['loop_seam_spectral_diff_db']:.1f} dB)")
    if looped and o["lead_silence_s"] + o["trail_silence_s"] > 0.1:
        out.append(f"SILENT GAP AT LOOP WRAP {o['trail_silence_s'] + o['lead_silence_s']:.2f} s "
                   f"(trail {o['trail_silence_s']:.2f} + lead {o['lead_silence_s']:.2f}, below -80 dBFS)")
    if o["channels"] == 2 and o["stereo_corr"] == o["stereo_corr"] and o["stereo_corr"] > 0.999:
        out.append("stereo file is dual-mono")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips-csv", required=True)
    ap.add_argument("--wav-dir", required=True)
    ap.add_argument("--contexts", required=True)
    ap.add_argument("--out-measure", required=True)
    ap.add_argument("--out-asbuilt", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.clips_csv, newline="", encoding="utf-8")))
    jobs = [(r, os.path.join(a.wav_dir, r["wav_file"])) for r in rows]
    with ProcessPoolExecutor(a.jobs) as ex:
        res = list(ex.map(measure_one, jobs, chunksize=1))
    ctx = list(csv.DictReader(open(a.contexts, newline="", encoding="utf-8")))
    looped = {}
    for c in ctx:
        if c["loop"] == "True" and c["source_volume"] not in ("", "0.0") and not c["note"].startswith("never played"):
            looped[c["clip"]] = True
    for o in res:
        o["played_looped"] = looped.get(o["name"], False)
        fl = flags(o, o["played_looped"], o["duration_s"])
        o["flags"] = "; ".join(fl)
        o["audiometrics"] = A.__version__
    cols = list(res[0].keys())
    with open(a.out_measure, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for o in res:
            w.writerow([f(o[k]) if k not in ("name", "wav", "category", "flags", "audiometrics", "lufs_level_basis",
                                           "orig_fs_hz", "path_id") else o[k] for k in cols])
    by = {o["name"]: o for o in res}
    ab_cols = ["clip", "scene", "context", "path_id", "source_object", "source_volume", "scale", "gain_db",
               "volume_basis", "loop", "spatial_blend", "category", "duration_s", "lufs_level", "lufs_level_basis",
               "as_built_db", "true_peak_dbtp", "as_built_peak_dbtp", "note"]
    with open(a.out_asbuilt, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(ab_cols)
        for c in ctx:
            o = by.get(c["clip"])
            if o is None:
                print("WARN no measurement for", c["clip"], file=sys.stderr)
                continue
            if c["source_volume"] == "":
                g = None
            else:
                v = float(c["source_volume"]) * (float(c["scale"]) if c["scale"] != "" else 1.0)
                g = 20 * math.log10(v) if v > 0 else float("-inf")
            ab = None if g is None else (o["lufs_level"] + g)
            tp = None if g is None else (o["true_peak_dbtp"] + g)
            w.writerow([c["clip"], c["scene"], c["context"], c["path_id"], c["source_object"], c["source_volume"],
                        c["scale"], f(g), c["volume_basis"], c["loop"], c["spatial_blend"], o["category"],
                        f(o["duration_s"]), f(o["lufs_level"]), o["lufs_level_basis"], f(ab),
                        f(o["true_peak_dbtp"]), f(tp), c["note"]])
    print(len(res), "clips,", len(ctx), "contexts")


if __name__ == "__main__":
    main()
