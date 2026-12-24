#!/usr/bin/env python3
"""check_credits.py - licences and credits (full review 14-1, 14-13, 11-1, 11-9; DECISIONS FR-113). Part of Tools/verify_all.sh.

    python3 Tools/check_credits.py              every check on the repo, exit 1 on a FAIL
    python3 Tools/check_credits.py --selftest   breaks the inputs on purpose; every broken version must FAIL

What must be true:
  files    every picture, model, sound, font and video under Assets/ is covered by a table row of CREDITS.md: the row names in backticks
           the file, its folder ("Assets/x/y/": the files in it, not its subfolders) or a pattern ("Assets/x/y/Name_*": everything
           that begins so). A folder does not cover a sound, its clip must be named, too: `Bike_Chain, Bike_Wind` or `Bell_1..3`, in a
           row that names the folder (or under a heading whose text names it). So a new clip fails even in a folder that has a row, and
           so does a new subfolder. Baked scene data is left out (EXCEPT).
  cc-by    every CC BY row of CREDITS.md stands in the text the player reads, Assets/Game/Resources/Credits/credits.txt: title,
           author, licence with its version, the source link, "edited" (the licence asks for all of them), and the link of the
           licence text. A row with NC or ND fails (CLAUDE.md phase B rule 7).
  fonts    every font file has the complete SIL OFL 1.1 text next to it or one folder up, and its copyright holder is in credits.txt.
  works    of the CC0 works with an author of their own (Poly Haven, MakeHuman) credits.txt names the ones the game uses, and none
           that only the Look Lab has: a row whose files all lie in Assets/LookLab/ is not in the game (R5H-3).
  text     credits.txt has its five blocks and no e-mail address, and neither text that ships has a path of our machine (R5H-2).
Standard library only.
"""
import fnmatch
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CREDITS = "CREDITS.md"
PLAYER = "Assets/Game/Resources/Credits/credits.txt"
SOUND = {".wav", ".ogg", ".mp3", ".aif", ".aiff", ".flac", ".m4a"}
FONT = {".ttf", ".otf", ".ttc"}
MEDIA = SOUND | FONT | {".png", ".jpg", ".jpeg", ".tga", ".psd", ".tif", ".tiff", ".exr", ".hdr", ".gif", ".bmp", ".webp", ".fbx", ".obj",
                        ".blend", ".glb", ".gltf", ".dae", ".webm", ".mp4", ".mov"}
EXCEPT = ["Assets/*/Scenes/*"]      # lightmaps and probes, baked by this project from what is credited
OFL_PARTS = ["SIL OPEN FONT LICENSE Version 1.1", "PREAMBLE", "PERMISSION & CONDITIONS", "TERMINATION", "DISCLAIMER"]
BLOCKS = ["SOUNDS", "FONTS", "TEXTURES AND MODELS", "PHOTOS AND DATA", "TOOLS"]


def read(rel):
    p = os.path.join(REPO, rel)
    if not os.path.isfile(p):
        return ""
    with open(p, encoding="utf-8") as f:
        return f.read()


def media_files():
    out = []
    for root, dirs, files in os.walk(os.path.join(REPO, "Assets")):
        dirs.sort()
        rel = os.path.relpath(root, REPO).replace(os.sep, "/")
        out += [rel + "/" + f for f in sorted(files) if os.path.splitext(f)[1].lower() in MEDIA]
    return [f for f in out if not any(fnmatch.fnmatchcase(f, e) for e in EXCEPT)]


def rows(md):
    """The table rows of CREDITS.md as lists of cells (heading and rule rows left out)."""
    out = []
    for line in md.split("\n"):
        if line.startswith("|") and not re.match(r"^\|[\s\-|:]+$", line):
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            if cells[0] not in ("Name", "Asset"):
                out.append(cells)
    return out


def braces(p):
    m = re.search(r"\{([^{}]*)\}", p)
    return [p] if not m else [q for part in m.group(1).split(",") for q in braces(p[:m.start()] + part.strip() + p[m.end():])]


def clip_names(line):
    """Names in backticks that can be clips: `a_b`, `a_b.wav`, `a_b, c_d` or `a_1..3`. A span with anything else (a command) has none."""
    out = set()
    for span in re.findall(r"`([^`]+)`", line):
        items = [i.strip() for i in span.split(",")]
        if all(re.fullmatch(r"\w+(\.\w+)?", i) or re.fullmatch(r"\w+_\d+\.\.\d+", i) for i in items):
            for i in items:
                stem, ext = os.path.splitext(i)
                m = re.fullmatch(r"(\w+_)(\d+)\.\.(\d+)", i)
                if m:
                    out |= {m.group(1) + str(k) for k in range(int(m.group(2)), int(m.group(3)) + 1)}
                elif not ext or ext.lower() in SOUND:
                    out.add(stem)
    return out


def coverage(md):
    """(folders, path patterns, sounds as "folder/name") of the table rows. In a pattern * also matches "/" (fnmatch)."""
    folders, pats, sounds, above = set(), set(), set(), set()
    for line in md.split("\n"):
        paths = [p for span in re.findall(r"`(Assets/[^`]+)`", line) for p in braces(span)]
        if line.startswith("#"):
            above = set()                                           # folders named in the text of this heading
        if not line.startswith("|"):
            above |= {p for p in paths if p.endswith("/")}
            continue
        folders |= {p for p in paths if p.endswith("/")}
        pats |= {p for p in paths if not p.endswith("/") and (p.count("/") >= 3 or "*" not in p)}     # "Assets/Game/*" would cover everything
        here = {p if p.endswith("/") else os.path.dirname(p) + "/" for p in paths} or above
        sounds |= {d + n for d in here for n in clip_names(line)}
    return folders, pats, sounds


def check_files(md, files):
    folders, pats, sounds = coverage(md)
    bad = {}
    for f in files:
        stem, ext = os.path.splitext(f)
        ok = any(fnmatch.fnmatchcase(f, p) for p in pats) or (stem in sounds if ext.lower() in SOUND else os.path.dirname(f) + "/" in folders)
        if not ok:
            bad.setdefault(os.path.dirname(f), []).append(os.path.basename(f))
    return [f"files: no CREDITS.md row for {d}/ ({len(n)}: {', '.join(n[:4])}{', ...' if len(n) > 4 else ''})" for d, n in sorted(bad.items())]


def check_cc_by(md, player):
    out, n = [], 0
    blocks = re.split(r"\n\s*\n", player)
    for cells in rows(md):
        lic = cells[3] if len(cells) > 3 else ""
        if re.search(r"\bCC[ -]BY[- ](NC|ND|SA)", lic) or re.search(r"\bBY-(NC|ND)", lic):
            out.append(f"cc-by: {cells[0][:60]}: licence not allowed here ({lic[:30]})")
            continue
        m = re.search(r"\bCC[ -]BY (\d\.\d)", lic)
        if not m:
            continue
        n += 1
        title = re.sub(r"\.\w{3,4}$", "", re.split(r" \(|,", cells[0])[0].strip())
        author = cells[2].split(" (")[0].strip()
        url = (re.search(r"https?://\S+", cells[1]) or [""])[0]
        entry = next((b for b in blocks if url and url in b), "")
        if not entry:
            out.append(f"cc-by: {title} ({author}): no entry with the link {url or '?'} in {PLAYER}")
            continue
        for what, need in (("title", title), ("author", author), ("licence", "CC BY " + m.group(1)), ("edited", "edited")):
            if need not in entry:
                out.append(f"cc-by: {title} ({author}): the entry in {PLAYER} has no {what} ({need})")
        lic_url = f"https://creativecommons.org/licenses/by/{m.group(1)}/"
        if lic_url not in player:
            out.append(f"cc-by: {PLAYER} has no link to {lic_url}")
    if n == 0:
        out.append("cc-by: no CC BY row found in CREDITS.md (the table changed: fix this check)")
    return out, n


def check_works(md, player):
    out = []
    has = lambda x: re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", player)
    used, lab = set(), set()
    for cells in rows(md):
        if len(cells) < 6 or not re.search(r"polyhaven\.com/a/|makehuman|/add-ons/mpfb", cells[1]):
            continue
        names = {a.strip() for a in cells[2].split(" (")[0].split(",")}
        names.add(cells[0].split(" (Poly Haven")[0] if "polyhaven" in cells[1] else "MakeHuman")
        paths = re.findall(r"`((?:Assets|Tools)/[^`]+)`", cells[5])
        (lab if paths and all(p.startswith("Assets/LookLab/") for p in paths) else used).update(names)
    out += [f"works: {PLAYER} does not name {x}" for x in sorted(used) if not has(x)]
    out += [f"works: {PLAYER} names {x}, which only the Look Lab uses" for x in sorted(lab - used) if has(x)]
    if not used:
        out.append("works: no Poly Haven or MakeHuman row of the game found in CREDITS.md (the table changed: fix this check)")
    return out


def licence_for(font):
    """The OFL file of a font: next to it (the one that starts with the font's family name when there are several) or one folder up."""
    d = os.path.dirname(font)
    for folder in (d, os.path.dirname(d)):
        p = os.path.join(REPO, folder)
        c = sorted(f for f in os.listdir(p) if "OFL" in f and f.endswith(".txt"))
        fam = os.path.basename(font).split("-")[0]
        c.sort(key=lambda f: not f.startswith(fam))
        if c:
            return folder + "/" + c[0]
    return ""


def check_fonts(files, player, texts):
    out, n = [], 0
    for f in files:
        if os.path.splitext(f)[1].lower() not in FONT:
            continue
        n += 1
        lic = licence_for(f)
        t = texts(lic) if lic else ""
        missing = [p for p in OFL_PARTS if p.lower() not in t.lower()]
        if missing:
            out.append(f"fonts: {f}: {lic or 'no OFL text'}{' has no ' + ', '.join(missing) if lic else ''}")
        m = re.search(r"(?:copyright(?: \(c\))?|©)\s*(\d{4})(?:-\d{4})?,?\s+([^(,\n]+)", t, re.I)
        holder = re.split(r" with Reserved", m.group(2))[0].strip() if m else ""
        if not holder:
            out.append(f"fonts: {f}: {lic or 'no OFL text'}: no copyright line")
        elif holder not in player:
            out.append(f"fonts: {f}: {PLAYER} does not name {holder}")
    return out, n


def check_text(md, player):
    out = [] if player.strip() else [f"text: {PLAYER} is missing or empty"]
    out += [f"text: {PLAYER} has no block {b}" for b in BLOCKS if player and b not in player.split("\n")]
    out += [f"text: {PLAYER} holds an e-mail address" for _ in re.findall(r"[\w.]+@[\w.]+", player)[:1]]
    for rel, t in ((CREDITS, md), (PLAYER, player)):                # both are shipped (GameBuild.Licences)
        out += [f"text: {rel}:{i}: a path of our machine ({m.group(0)}...)" for i, line in enumerate(t.split("\n"), 1) for m in [re.search(r"/home/\w*|/Users/\w*|/root/|[A-Z]:\\\w+", line)] if m]
    return out


def run(md, player, files, texts=read):
    cc, n_cc = check_cc_by(md, player)
    fo, n_fo = check_fonts(files, player, texts)
    return check_files(md, files) + cc + fo + check_works(md, player) + check_text(md, player), n_cc, n_fo


def selftest():
    md, player, files = read(CREDITS), read(PLAYER), media_files()
    cut = lambda rel: read(rel)[:400] if rel == "Assets/Game/UI/Fonts/OFL.txt" else read(rel)
    new = lambda f: (md, player, files + [f], read)
    cases = [
        ("a clip without a row", "files:", new("Assets/Game/Audio/Bike/Bike_New.wav")),
        ("a clip whose name is a word of some row", "files:", new("Assets/Game/Audio/Bike/bell.wav")),
        ("such a clip in a new folder", "files:", new("Assets/Game/Audio/New/bell.wav")),
        ("a credited name in another folder", "files:", new("Assets/Game/Audio/New/Bike_Chain.wav")),
        ("a texture folder without a row", "files:", new("Assets/Game/Art/New/a.png")),
        ("a new folder beside the town's textures", "files:", new("Assets/Iwatsuki/Art/Textures/Foo/Foo.png")),
        ("a new folder in a credited folder", "files:", new("Assets/Iwatsuki/Art/Kit/New/a.fbx")),
        ("a CC BY entry taken out", "cc-by:", (md, player.replace("https://www.inaturalist.org/observations/342841041", ""), files, read)),
        ("the wrong licence version", "cc-by:", (md, player.replace("CC BY 3.0, edited", "CC BY 4.0, edited"), files, read)),
        ("an author missing", "cc-by:", (md, player.replace("Yoshihiro Tokue", "someone"), files, read)),
        ("a CC BY-NC row", "cc-by:", (md + "\n| x | https://x | y | CC BY-NC 4.0 | - | - |", player, files, read)),
        ("a font without its licence text", "fonts:", (md, player, files, cut)),
        ("no credits.txt", "text:", (md, "", files, read)),
        ("a sky of the Look Lab on the player's page", "works:", (md, player + '\n"Glasshouse Sunset"', files, read)),
        ("an author of its furniture", "works:", (md, player + "\nby Amin.", files, read)),
        ("the people without MakeHuman", "works:", (md, player.replace("MakeHuman", "someone"), files, read)),
        ("the clouds of the evening sky not named", "works:", (md, player.replace("Evening Road 01", "a road"), files, read)),
        ("a command with a path of our machine", "text:", (md + "\n| x | `/home/me/venv/bin/python -I Tools/x.py` | y | Own | - | - |", player, files, read)),
    ]
    bad = run(md, player, files)[0]
    print("selftest: the real files pass:", "yes" if not bad else "NO")
    ok = not bad
    for name, tag, args in cases:
        hit = any(x.startswith(tag) for x in run(*args)[0])
        ok &= hit
        print(f"selftest: {'PASS' if hit else 'FAIL'}: {name} is reported")
    return ok


def main():
    if "--selftest" in sys.argv[1:]:
        ok = selftest()
        print("check_credits selftest:", "OK" if ok else "FAIL")
        return 0 if ok else 1
    files = media_files()
    bad, n_cc, n_fo = run(read(CREDITS), read(PLAYER), files)
    for b in bad:
        print("FAIL", b)
    print(f"check_credits: {'OK' if not bad else str(len(bad)) + ' FAIL'} ({len(files)} files, {n_cc} CC BY works, {n_fo} fonts)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
