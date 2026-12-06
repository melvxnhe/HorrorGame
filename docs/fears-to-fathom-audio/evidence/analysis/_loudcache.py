"""Local helper (no game data): momentary and short-term LUFS series of a recording, cached under /home/user/ftf_audio_work/figcache.
Recordings are LOCAL ONLY (never committed)."""
import os, sys
import numpy as np
REC = os.environ.get("FTF_REC", "/home/user/ftf_audio_work/recordings")
CACHE = os.environ.get("FTF_FIGCACHE", "/home/user/ftf_audio_work/figcache")

def series(rec_id, hop_s=0.1):
    """Return (t_m, momentary LUFS, t_s, short-term LUFS) at hop_s (window-end times); cached as npz."""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f"{rec_id}_loud_{hop_s}.npz")
    if os.path.exists(p):
        d = np.load(p); return d["tm"], d["m"], d["ts"], d["s"]
    from _figcommon import ROOT
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import audiometrics as am
    x, fs = am.load(os.path.join(REC, rec_id, "audio_48k_f32.wav"))
    z = am.k_weighted_power(x, fs)
    tm, m = am.momentary(x, fs, hop_s, z=z)
    ts, s = am.short_term(x, fs, hop_s, z=z)
    np.savez(p, tm=tm, m=m, ts=ts, s=s)
    return tm, m, ts, s
