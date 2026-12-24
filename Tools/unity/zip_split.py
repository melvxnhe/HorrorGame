#!/usr/bin/env python3
"""zip_split.py - packs a Windows build into zip files that each stay under 500 MB (the file limit of the project folder) and proves that
every file of the build is in exactly one of them. From pull request 20, with a self-test (FR-543).

Why: the build of 2026-12-20 was split by hand and lost `Iwatsuki_Data/Resources/unity default resources` (spaces in the name); the player
then crashes at the start with "Internal-ErrorShader.shader could not be loaded from the resource file".
Every part is a zip of its own: unzip all of them into one folder. Older parts of the same prefix are replaced. MB = 1,000,000 bytes, the smaller reading of the limit.

  python3 Tools/unity/zip_split.py <build folder> <out prefix> [--limit-mb 460]     -> <out prefix>_part1.zip, _part2.zip ... (<out prefix>.zip if it fits in one)
  python3 Tools/unity/zip_split.py <build folder> <out prefix> --verify             only checks the parts that are there
  python3 Tools/unity/zip_split.py --selftest
The build has to be made with -ftfZip (GameBuild), else all its data lies in one file that fits in no part.
Exit code 0 only when the parts hold the whole build.
"""
import argparse
import concurrent.futures
import contextlib
import glob
import io
import os
import sys
import tempfile
import zipfile
import zlib

MB, HARD_LIMIT = 1000000, 500
REQUIRED = ("UnityPlayer.dll", "{0}.exe", "{0}_Data/globalgamemanagers", "{0}_Data/Resources/unity default resources",
            "{0}_Data/Resources/unity_builtin_extra")


def build_files(root):
    """{name in the zip: path}; an incomplete build is refused before anything is packed."""
    files = {}
    for d, _, names in os.walk(root):
        for n in names:
            p = os.path.join(d, n)
            files[os.path.relpath(p, root).replace(os.sep, "/")] = p
    exe = sorted(r[:-4] for r in files if "/" not in r and r.endswith(".exe") and not r.startswith("UnityCrashHandler"))
    missing = [r.format(exe[0] if exe else "Iwatsuki") for r in REQUIRED]
    missing = [r for r in missing if r not in files]
    if missing:
        one = any(r.endswith("_Data/data.unity3d") for r in files)      # LZ4: all data in one file, larger than a part may be (FR-758)
        raise ValueError("all data lies in one file (data.unity3d): build again with -ftfZip" if one else "the build is not complete, missing: %s" % ", ".join(missing))
    return files


def parts_of(prefix):
    """The zips of this name that are there: the single one and _part<number>."""
    return sorted((p for p in glob.glob(glob.escape(prefix) + "*.zip") if p[len(prefix):-4] == "" or p[len(prefix):-4].startswith("_part") and p[len(prefix) + 5:-4].isdigit()),
                  key=lambda p: int(p[len(prefix) + 5:-4] or 0))


def packed_size(path):
    """About what the file takes in a zip: deflate at its fastest, so rather a little more than in the part."""
    c, n = zlib.compressobj(1, zlib.DEFLATED, -15), 0
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                return n + len(c.flush())
            n += len(c.compress(b))


def pack(files, prefix, limit):
    """Fills one part after another by the packed size (by the raw size a build of 2.0 GB made six parts of 37 to 177 MB instead of two)."""
    parts, size = [[]], 0
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        need = dict(zip(sorted(files), pool.map(lambda r: packed_size(files[r]), sorted(files))))
    for r in sorted(files):
        s = need[r]
        if parts[-1] and size + s > limit:
            parts.append([])
            size = 0
        parts[-1].append(r)
        size += s
    for old in parts_of(prefix):                                     # a third part of an older, larger build would be unzipped over this one
        os.remove(old)
    for i, part in enumerate(parts, 1):
        with zipfile.ZipFile(prefix + (".zip" if len(parts) == 1 else "_part%d.zip" % i), "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for r in part:
                z.write(files[r], r)


def crc(path):
    c = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                return c
            c = zlib.crc32(b, c)


def verify(files, prefix, hard):
    """[what is wrong]: every part opens and is whole and small enough; every file of the build is in one part, once, with the same bytes."""
    bad, seen, parts = [], {}, parts_of(prefix)
    if not parts:
        return ["no zip %s*.zip" % prefix]
    for out in parts:
        name, size = os.path.basename(out), os.path.getsize(out)
        try:
            with zipfile.ZipFile(out) as z:
                broken = z.testzip()
                infos = [i for i in z.infolist() if not i.is_dir()]
        except (zipfile.BadZipFile, zlib.error) as e:
            bad.append("%s: %s" % (name, e))
            continue
        if broken:
            bad.append("%s: damaged entry %s" % (name, broken))
        if size >= hard:
            bad.append("%s: %.1f MB, the limit is %.0f: lower --limit-mb" % (name, size / MB, hard / MB))
        for i in infos:
            if i.filename in seen:
                bad.append("%s is in two parts" % i.filename)
            seen[i.filename] = i
        print("%s: %.1f MB, %d files" % (name, size / MB, len(infos)))
    bad += ["missing in the parts: %s" % r for r in sorted(files) if r not in seen]
    bad += ["not in the build: %s" % r for r in sorted(seen) if r not in files]
    bad += ["other content than in the build: %s" % r for r in sorted(files) if r in seen and seen[r].CRC != crc(files[r])]
    return bad


def run(folder, prefix, limit, hard=HARD_LIMIT * MB, only_verify=False):
    try:
        if (os.path.abspath(prefix) + os.sep).startswith(os.path.abspath(folder) + os.sep):
            raise ValueError("the zip files may not lie in the build folder")
        files = build_files(os.path.abspath(folder))
        if not only_verify:
            pack(files, prefix, limit)
        bad = verify(files, prefix, hard)
    except (ValueError, OSError) as e:
        bad = [str(e)]
    for b in bad:
        print("FAIL", b)
    if not bad:
        print("OK: %d files in %d zip(s)" % (len(files), len(parts_of(prefix))))
    return 1 if bad else 0


def selftest():
    """A made-up build in a temporary folder, packed whole and spoilt in every way that has to be noticed."""
    fails = 0

    def go(*a):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            rc = run(*a)
        return rc, o.getvalue()

    def refuses(word, *a):
        rc, text = go(*a)
        return rc == 1 and any(r.startswith("FAIL") and word in r for r in text.splitlines())

    def t(what, ok):
        nonlocal fails
        fails += not ok
        print("  %s %s" % ("PASS" if ok else "FAIL", what))
    with tempfile.TemporaryDirectory() as d:
        b, out = os.path.join(d, "Build x"), os.path.join(d, "Game [dev]")
        engine = "Iwatsuki_Data/Resources/unity default resources"
        for k, r in enumerate(["Iwatsuki.exe", "UnityCrashHandler64.exe", "UnityPlayer.dll", "Iwatsuki_Data/globalgamemanagers", engine, "Iwatsuki_Data/Resources/unity_builtin_extra",
                               "Iwatsuki_Data/level0", "Iwatsuki_Data/StreamingAssets/時の鐘.txt", "Iwatsuki_Data/empty"]):
            p = os.path.join(b, r)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b"" if r.endswith("empty") else os.urandom(20000 + k))
        t("packs into parts", go(b, out, 50000, 60000)[0] == 0 and len(parts_of(out)) == 4)
        t("every part opens alone", all(zipfile.ZipFile(p).testzip() is None for p in parts_of(out)))
        t("checks parts that are there", go(b, out, 0, 60000, True)[0] == 0)
        open(os.path.join(b, "new file"), "wb").close()
        t("a file of the build that is in no part", refuses("new file", b, out, 0, 60000, True))
        os.remove(os.path.join(b, "new file"))
        with open(os.path.join(b, "Iwatsuki_Data/level0"), "ab") as f:
            f.write(b"x")
        t("a file that changed since", refuses("other content", b, out, 0, 60000, True))
        t("a part that is too large", refuses("the limit is", b, out, 50000, 30000))
        t("one zip when it fits, older parts are gone", go(b, out, MB, 2 * MB)[0] == 0 and parts_of(out) == [out + ".zip"])
        with open(out + ".zip", "r+b") as f:
            f.seek(5000)
            f.write(b"\0" * 64)
        t("a damaged part", refuses("damaged", b, out, 0, 2 * MB, True))
        t("zip files in the build folder", refuses("may not lie", b, os.path.join(b, "x"), MB))
        os.remove(os.path.join(b, engine))
        t("a build without the engine file is refused", refuses("unity default resources", b, out, MB, 2 * MB))
        open(os.path.join(b, "Iwatsuki_Data/data.unity3d"), "wb").close()
        t("a build with all data in one file is refused", refuses("-ftfZip", b, out, MB, 2 * MB))
    print("zip_split --selftest: %d FAIL" % fails)
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("build_dir", nargs="?")
    ap.add_argument("out_prefix", nargs="?")
    ap.add_argument("--limit-mb", type=float, default=460, help="packed size of one part (default 460)")
    ap.add_argument("--verify", action="store_true", help="pack nothing, check the parts that are there")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.build_dir or not a.out_prefix:
        ap.error("give the build folder and the prefix of the zip files")
    return run(a.build_dir, a.out_prefix, a.limit_mb * MB, only_verify=a.verify)


if __name__ == "__main__":
    sys.exit(main())
