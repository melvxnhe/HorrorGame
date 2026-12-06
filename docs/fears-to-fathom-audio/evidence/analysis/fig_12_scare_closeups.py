"""Fig 12: jumpScare1 close-ups in Ep 1, 2, 3, 4 aligned at the onset (t0 from scares.csv), momentary and short-term loudness relative to the
measured bed (bed_lufs_s), -10 s ... +8 s. Window-end times (a 3 s short-term value at t includes audio from t-3 s)."""
from _figcommon import *
import numpy as np
from _loudcache import series
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
sc = [r for r in rec("scares.csv") if "jumpScare1" in r["kind"]]
order = {"R-E1-a": 1, "R-E2-a": 2, "R-E3-a": 3, "R-E4-a": 4}
sc.sort(key=lambda r: order[r["rec_id"]])
fig = plt.figure(figsize=(W, 9.6))
for i, r in enumerate(sc):
    ax = fig.add_axes([0.055 + (i % 2) * 0.495, 0.545 - (i // 2) * 0.44, 0.43, 0.30])
    tm, m, ts, s = series(r["rec_id"])
    t0 = fnum(r["t0_s"]); bed = fnum(r["bed_lufs_s"])
    for tt, v, col, lw, lab in ((tm, m, "#90cdf4", 1.0, "momentary (400 ms)"), (ts, s, C["bed"], 2.2, "short-term (3 s)")):
        sel = (tt >= t0 - 10) & (tt <= t0 + 8)
        ax.plot(tt[sel] - t0, np.maximum(v[sel] - bed, -45), color=col, lw=lw, label=lab)
    ax.axvline(0, color=C["shot"], lw=1.2)
    ax.axhline(0, color="#718096", lw=1, ls=":")
    qb = fnum(r["quiet_before_s"])
    if qb > 0: ax.axvspan(-qb, 0, color="#4a5568", alpha=0.18, lw=0)
    lim = r["limited"] == "yes"
    ep = order[r["rec_id"]]
    txt = (f"peak {fnum(r['peak_lufs_m']) - bed:+.1f} LU over the bed" + (" (lower bound: limited)" if lim else "") +
           f"\nbed {bed:.1f} LUFS short-term; pre-dip {fnum(r['pre_dip_lu']):.1f} LU\nquiet before onset {qb:.2f} s; tail {fnum(r['tail_s']):.2f} s; decay {fnum(r['decay_s']):.2f} s")
    ax.text(0.015, 0.97, txt, transform=ax.transAxes, fontsize=10, va="top", color="#2d3748",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cbd5e0", alpha=0.92))
    ax.set_xlim(-10, 8); ax.set_ylim(-45, 62)
    ax.set_title(f"Episode {ep}: jumpScare1 ({r['rec_id']}, t0 = {t0:.1f} s)" + ("  [peak limited]" if lim else ""), loc="left", fontsize=12.5)
    ax.set_xlabel("time from onset (s)"); ax.set_ylabel("loudness relative to bed (LU)")
    if i == 0: ax.legend(loc="lower right", fontsize=10, frameon=True, framealpha=0.95)
title(fig, 12, "jumpScare1 close-ups in Episodes 1-4, aligned at the onset",
      "Same clip each time (NCC 0.94-0.99, Fig 17). Level relative to the bed, -10 s to +8 s; grey band = digital/near silence before the onset (pre-dip). Ep 1 and Ep 2 peaks are limiter-flattened.")
foot(fig, "CAVEAT: R-E1-a and R-E2-a pass a brick-wall limiter near -10 dBFS, so their peaks are lower bounds; all levels are RELATIVE to the bed in the same recording (re-encoded uploads). "
          "Pre-dips of -inf are clipped at -45 LU.\nSources: recordings/scares.csv; loudness via audiometrics.py. Drawn by fig_12_scare_closeups.py.")
save(fig, "fig_12_scare_closeups.png")
