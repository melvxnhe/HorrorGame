#!/usr/bin/env python3
"""Pack a Windows player build into zips that each stay under the project
folder's 500 MB file limit, then check that every file of the build is in
exactly one zip.

Why: the 2026-12-20 Main build was split by hand and lost
`Iwatsuki_Data/Resources/unity default resources` (the name has spaces).
Without that file the player crashes at start-up ("Internal-ErrorShader.shader
could not be loaded from the resource file"). This script handles any file
name and refuses to finish if a file is missing.

Usage: python3 Tools/unity/zip_split.py <build_dir> <out_prefix> [--limit-mb 480]
  -> <out_prefix>_part1.zip, _part2.zip, ... (a single file <out_prefix>.zip if it fits)
"""
import argparse, os, sys, zipfile

REQUIRED = ["UnityPlayer.dll", "Iwatsuki_Data/globalgamemanagers",
            "Iwatsuki_Data/Resources/unity default resources",
            "Iwatsuki_Data/Resources/unity_builtin_extra"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build_dir")
    ap.add_argument("out_prefix")
    ap.add_argument("--limit-mb", type=int, default=480)
    a = ap.parse_args()
    root = os.path.abspath(a.build_dir)
    files = []
    for d, _, names in os.walk(root):
        for n in names:
            p = os.path.join(d, n)
            files.append((os.path.relpath(p, root).replace(os.sep, "/"), p))
    files.sort()
    rels = {r for r, _ in files}
    exe = [r for r in rels if r.endswith(".exe") and "/" not in r and r != "UnityCrashHandler64.exe"]
    stem = exe[0][:-4] if exe else "Iwatsuki"
    missing = [r.replace("Iwatsuki_Data", stem + "_Data") for r in REQUIRED]
    missing = [r for r in missing if r not in rels]
    if missing:
        sys.exit(f"build is incomplete, missing: {missing}")

    # Greedy split on the compressed size estimate (deflate on these assets saves
    # little, so the raw size is a safe upper bound).
    limit = a.limit_mb * 1024 * 1024
    parts, cur, size = [], [], 0
    for r, p in files:
        s = os.path.getsize(p)
        if cur and size + s > limit:
            parts.append(cur); cur, size = [], 0
        cur.append((r, p)); size += s
    if cur:
        parts.append(cur)

    outs = []
    for i, part in enumerate(parts, 1):
        out = f"{a.out_prefix}.zip" if len(parts) == 1 else f"{a.out_prefix}_part{i}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as z:
            for r, p in part:
                z.write(p, r)
        outs.append(out)

    # Verify: union of the zips == the build, every file once, every zip < 500 MB.
    seen = []
    for out in outs:
        with zipfile.ZipFile(out) as z:
            if z.testzip() is not None:
                sys.exit(f"{out}: corrupt entry")
            seen += [n for n in z.namelist() if not n.endswith("/")]
        mb = os.path.getsize(out) / 1048576
        if mb >= 500:
            sys.exit(f"{out}: {mb:.1f} MB, over the 500 MB limit; lower --limit-mb")
        print(f"{out}: {mb:.1f} MB")
    if sorted(seen) != sorted(rels):
        sys.exit(f"file list mismatch: missing {sorted(rels - set(seen))}, duplicated {len(seen) - len(set(seen))}")
    print(f"OK: {len(rels)} files in {len(outs)} zip(s)")


if __name__ == "__main__":
    main()
