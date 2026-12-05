import csv, json, os, math, datetime
BASE = "/home/user/ftf_audio_work/recordings"
OUT = "/tmp/claude-0/s/505954910198/scratchpad/t15/out"
DEST = "/home/user/HorrorGame/docs/fears-to-fathom-audio/evidence/recordings/recordings_log.csv"
ORDER = ["R-E1-a","R-E1-b","R-E2-a","R-E2-b","R-E3-a","R-E3-b","R-E4-a","R-E4-b","R-E5-a","R-E5-b",
         "R-E6-a1","R-E6-a2","R-E6-a3","R-E6-a4","R-E6-a5"]
# commentary and music from sources.md (not verified by ear)
COMM = {"R-E1-a":"no","R-E2-a":"no","R-E3-a":"no","R-E4-a":"no","R-E1-b":"probable","R-E2-b":"probable",
        "R-E3-b":"probable","R-E4-b":"probable","R-E5-a":"yes","R-E5-b":"yes"}
MUSIC = {"R-E1-a":"no (not verified)","R-E2-a":"no","R-E3-a":"no","R-E4-a":"no","R-E5-a":"unknown",
         "R-E5-b":"unknown"}
def ep_of(i): return i.split("-")[1][1:]
def sha_map(i):
    d = {}
    for line in open(f"{BASE}/{i}/sha256.txt"):
        h, f = line.split(None, 1); d[f.strip()] = h
    return d["audio_orig.m4a"]
rows = []
for i in ORDER:
    probe = json.load(open(f"{BASE}/{i}/probe_audio.json"))
    st = [s for s in probe["streams"] if s.get("codec_type") == "audio"][0]
    dur = float(probe["format"]["duration"])
    br = float(st.get("bit_rate", probe["format"].get("bit_rate", 0))) / 1000
    sr = int(st["sample_rate"]); ch = int(st["channels"])
    mt = os.path.getmtime(f"{BASE}/{i}/audio_orig.m4a")
    dl = datetime.datetime.fromtimestamp(mt, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    s = json.load(open(f"{OUT}/{i}/stream.json"))
    g = json.load(open(f"{OUT}/{i}/seg.json"))
    lufs = s.get("lufs_i"); lra = s.get("lra_lu"); tp = s.get("true_peak_dbtp")
    cut = g.get("hf_cutoff_hz"); corr = g.get("stereo", {}).get("corr")
    mono = (ch == 1) or (corr is not None and corr >= 0.999)
    flags = []
    if COMM.get(i, "unknown") in ("yes","probable"): flags.append("commentary_suspected")
    if MUSIC.get(i, "not known") not in ("no","no (not verified)"): flags.append("music_overlay_unverified")
    if mono: flags.append("mono")
    if sr < 44100: flags.append("rate_lt_44k")
    if br < 96: flags.append("bitrate_lt_96k")
    if cut is not None and cut < 15000: flags.append("hf_cutoff_lt_15k")
    rows.append({
        "rec_id": i, "episode": ep_of(i), "local_file": "audio_orig.m4a; audio_48k_f32.wav; video_lowres.mp4",
        "sha256": sha_map(i), "duration_s": f"{dur:.3f}", "codec": f"aac-lc ({st.get('profile')}) in mp4",
        "bitrate_kbps": f"{br:.0f}", "sample_rate_hz": sr, "channels": ch,
        "lufs_i": f"{lufs:.2f}" if lufs is not None else "",
        "downloaded_utc": dl,
        "lra_lu": f"{lra:.2f}" if lra is not None else "",
        "true_peak_dbtp": f"{tp:.2f}" if tp is not None else "",
        "peak_dbfs": f"{s['peak_dbfs']:.2f}",
        "hf_cutoff_hz": f"{cut:.0f}" if cut is not None else "",
        "stereo_corr_60s": f"{corr:.4f}" if corr is not None else "",
        "commentary_suspected": COMM.get(i, "unknown"), "music_overlay": MUSIC.get(i, "not known"),
        "mono": "yes" if mono else "no", "rate_lt_44k": "yes" if sr < 44100 else "no",
        "bitrate_lt_96k": "yes" if br < 96 else "no",
        "hf_cutoff_lt_15k": ("yes" if (cut is not None and cut < 15000) else "no"),
        "flags": ";".join(flags),
        "notes": ("LUFS/LRA/TP over whole file (streamed); cutoff and stereo corr from 60 s chunk at mid-file. "
                  "WAV is 48 kHz (resampled from 44.1 kHz if source was 44.1 kHz). Commentary/music from sources.md, not heard."),
    })
with open(DEST, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
for r in rows:
    print(r["rec_id"], r["duration_s"], r["lufs_i"], r["lra_lu"], r["true_peak_dbtp"], r["hf_cutoff_hz"], r["flags"])
