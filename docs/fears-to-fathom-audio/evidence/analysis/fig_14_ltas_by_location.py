"""Fig 14: long-term average spectrum (1/3 octave) per location type from recordings/ltas_by_location.csv, normalised to 0 dB total power.
Duration-weighted power average of the rows of each type. Location type is assigned from the scene / location text (rules in classify())."""
from _figcommon import *
import numpy as np
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
rows_ = rec("ltas_by_location.csv")
cols = [c for c in rows_[0] if c.startswith("to_")]
fc = np.array([float(c[3:]) for c in cols])
def classify(r):
    s, l, ep = r["scene"], r["location"].lower(), int(r["episode"])
    if ep in (5, 6) or s in ("intro", "transition", "unlabelled", "phone"): return None
    if "black" in l or "title" in l or "text card" in l: return None
    if "car interior" in l or s in ("drive", "drive night"): return "car interior"
    if s in ("computer", "cameras"): return "computer / camera screens"
    if s in ("store", "diner", "gas station", "ranger station"): return "shop / diner / station interior (dialogue)"
    if s in ("forest road", "forest", "forest night", "street night"): return "outdoors: forest / street at night"
    if s in ("motel", "motel night"): return "motel"
    if s in ("tower", "tower night"): return "tower cabin (Ep 4)"
    if s in ("house", "house night"): return "house (Ep 3)"
    if s in ("evening", "night") and ep == 1: return "house (Ep 1, evening + night)"
    return None
acc = {}
for r in rows_:
    k = classify(r)
    if k is None: continue
    p = 10 ** (np.array([fnum(r[c]) for c in cols]) / 10)
    a = acc.setdefault(k, [np.zeros(len(cols)), 0.0, 0])
    w = fnum(r["duration_s"]); a[0] += w * p; a[1] += w; a[2] += 1
fig = plt.figure(figsize=(W, 8.6))
ax = fig.add_axes([0.065, 0.14, 0.64, 0.72])
pal = [C["bed"], C["shot"], C["step"], C["amber"], C["purple"], "#319795", "#dd6b20", "#4a5568"]
tab = []
for (k, (p, w, n)), col in zip(sorted(acc.items()), pal):
    db = 10 * np.log10(p / w); db -= 10 * np.log10(np.sum(10 ** (db / 10)))
    ax.plot(fc, db, color=col, lw=2.2, label=f"{k}  ({w:.0f} s, {n} segments)")
    tab.append((k, fc[np.argmax(db)], db))
ax.set_xscale("log"); ax.set_xlim(25, 16000); ax.set_ylim(-70, 0)
ax.set_xticks([31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]); ax.set_xticklabels(["31", "63", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"])
ax.set_xlabel("1/3-octave centre frequency (Hz)"); ax.set_ylabel("level re total power of the curve (dB)")
ax.legend(loc="lower left", fontsize=9.8, framealpha=0.95)
ax.set_title("normalised 1/3-octave long-term average spectrum by location type", loc="left", fontsize=12.5)
tx = fig.add_axes([0.725, 0.14, 0.265, 0.72]); tx.axis("off")
tx.text(0, 1, "Peak band and bass share", fontsize=11.5, fontweight="bold", va="top")
y = 0.95
for k, pk, db in tab:
    bass = 10 * np.log10(np.sum(10 ** (db[(fc >= 25) & (fc <= 160)] / 10)))
    tx.text(0, y, f"{k}\n   peak {pk:.0f} Hz; below 160 Hz: {bass:.1f} dB re total", fontsize=9.8, va="top", color="#2d3748", linespacing=1.3)
    y -= 0.085
tx.text(0, y - 0.01, "Reading: all types carry 30-90 % of their\npower below 160 Hz. The motel is the most bass-heavy and\nhas the emptiest 250 Hz - 1 kHz band (about\n-20 to -25 dB); the tower cabin is flatter with\na hump at 1.6-2 kHz; computer screens peak\nnear 2 kHz; shops/diners (dialogue) peak\nnear 500 Hz. Cars, houses and forest\nare similar in shape. Dialogue or music\noverlays are not removed.", fontsize=9.8, va="top", color="#2d3748", linespacing=1.35)
title(fig, 14, "Long-term average spectrum per location type",
      "Duration-weighted power average of the labelled segments, normalised so each curve has 0 dB total power (shape only; absolute level is not comparable).")
foot(fig, "CAVEAT: recordings are re-encoded uploads (AAC, loudness-normalised); spectra above ~14-16 kHz are codec-limited, the two limited recordings (R-E1-a, R-E2-a) are clipped only at peaks. Ep 5, Ep 6, cards and transitions excluded.\n"
          "Source: evidence/recordings/ltas_by_location.csv (to_* columns). Drawn by fig_14_ltas_by_location.py.")
save(fig, "fig_14_ltas_by_location.png")
