"""Shared paths and plot style for the T19 file figures (no game data here)."""
import csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))          # docs/fears-to-fathom-audio
FILES = os.path.join(ROOT, "evidence", "files")
FIGDIR = os.path.join(ROOT, "figures")
CLIPS = os.environ.get("FTF_CLIPS", "/home/user/ftf_audio_work/clips")  # LOCAL ONLY, never committed
sys.path.insert(0, os.path.join(ROOT, "tools"))

W = 16.0  # inches; saved at dpi 100 -> 1600 px wide
C = dict(bed="#2b6cb0", step="#2f855a", shot="#c53030", other="#718096", amber="#b7791f",
         ink="#1a202c", grid="#e2e8f0", purple="#6b46c1")

plt.rcParams.update({
    "font.size": 12, "axes.titlesize": 14, "axes.labelsize": 12, "figure.dpi": 100,
    "axes.edgecolor": "#4a5568", "axes.grid": True, "grid.color": C["grid"], "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans",
})

def rows(name):
    with open(os.path.join(FILES, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def fnum(s):
    try:
        v = float(s)
        return v
    except (TypeError, ValueError):
        return float("nan")

def title(fig, num, text, sub=None):
    fh = fig.get_figheight()
    fig.text(0.012, 1 - 0.08 / fh, f"Fig {num:02d}  {text}", fontsize=17, fontweight="bold", va="top", color=C["ink"])
    if sub:
        fig.text(0.012, 1 - 0.50 / fh, sub, fontsize=11.5, va="top", color="#4a5568")

def foot(fig, text):
    fig.text(0.012, 0.008, text, fontsize=9.5, color="#4a5568", va="bottom")

def save(fig, fname):
    os.makedirs(FIGDIR, exist_ok=True)
    p = os.path.join(FIGDIR, fname)
    fig.savefig(p, dpi=100, facecolor="white")
    print("wrote", p)
