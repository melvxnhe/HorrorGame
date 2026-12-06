"""Fig 04: spectrograms of evening bed, night bed, jumpScare1 and a wood footstep, same dB scale, log frequency.
Decoded clips are read from the LOCAL clip folder (never committed); only this PNG is."""
from _figcommon import *
import numpy as np, glob
import audiometrics as am
from scipy import signal

def find(sub):
    return glob.glob(os.path.join(CLIPS, f"*{sub}*.wav"))[0]
PANELS = [
    ("Evening bed: INSOMNIA - Dark Hallway (2D loop)", "INSOMNIA", (60, 90), 4096),
    ("Night bed: darkScene horror ambience (2D loop)", "darkScene", (10, 40), 4096),
    ("Sting: jumpScare1 (exit door / chase)", "jumpScare1", (0, 5.04), 2048),
    ("Footstep: WOOD FLOOR FOOT 3", "WOOD FLOOR FOOT 3", (0, 0.321), 1024),
]
fig, axs = plt.subplots(2, 2, figsize=(W, 9.4))
fig.subplots_adjust(left=0.065, right=0.90, top=0.88, bottom=0.08, hspace=0.32, wspace=0.14)
VMIN, VMAX = -140, -40   # dB re full scale per Hz (power spectral density, one channel mean)
for ax, (ttl, sub, (t0, t1), nper) in zip(axs.flat, PANELS):
    x, fs = am.load(find(sub))
    m = x.mean(axis=1)
    seg = m[int(t0 * fs):int(t1 * fs)]
    f, t, S = signal.spectrogram(seg, fs, window="hann", nperseg=nper, noverlap=int(nper * 0.875), scaling="density", mode="psd")
    D = 10 * np.log10(S + 1e-20)
    keep = f >= 20
    im = ax.pcolormesh(t + t0, f[keep], D[keep], cmap="magma", vmin=VMIN, vmax=VMAX, shading="auto", rasterized=True)
    ax.set_yscale("log"); ax.set_ylim(20, 20000)
    ax.set_yticks([20, 50, 100, 250, 500, 1000, 2000, 4000, 8000, 16000]); ax.set_yticklabels(["20", "50", "100", "250", "500", "1k", "2k", "4k", "8k", "16k"])
    ax.set_title(ttl, fontsize=12.5, loc="left"); ax.set_xlabel("time (s)"); ax.set_ylabel("frequency (Hz)")
    ax.grid(False)
    for yy in (250, 4000):
        ax.axhline(yy, color="white", lw=0.6, alpha=0.5, ls=":")
    ax.text(0.99, 0.04, f"peak {am.sample_peak_dbfs(x):.1f} dBFS", transform=ax.transAxes, ha="right", color="white", fontsize=10, bbox=dict(fc="black", ec="none", alpha=0.6, pad=2))
cax = fig.add_axes([0.92, 0.10, 0.015, 0.76])
cb = fig.colorbar(im, cax=cax); cb.set_label("dB re full scale per Hz (identical scale on all four panels)")
title(fig, 4, "Spectrograms: evening bed, night bed, jumpScare1, a wood footstep",
      "Beds keep their energy below 250 Hz; jumpScare1 is broadband for about 2.5 s and then decays; the footstep is a short thump (0.3 s). Dotted lines: 250 Hz and 4 kHz.")
foot(fig, "Source: decoded clips (local only) via tools/audiometrics.py load; mono mean, Hann, 87.5 % overlap, nperseg 4096/4096/2048/1024; windows 60-90 s and 10-40 s of the beds. Drawn by fig_04_spectrograms.py.")
save(fig, "fig_04_spectrograms.png")
