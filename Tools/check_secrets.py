#!/usr/bin/env python3
"""check_secrets.py - fail (exit 1) if an ElevenLabs API key is anywhere in the git working tree.

    python3 Tools/check_secrets.py              # scan the repo this script lives in
    python3 Tools/check_secrets.py --root DIR   # scan another git work tree
    python3 Tools/check_secrets.py --self-test  # prove the scanner on a temp repo with a fake key

Scanned: every file of `git ls-files -co --exclude-standard` (tracked + untracked, not ignored), as BYTES, so binary
files (WAV, PNG, DLL, ...) are covered; large files are read in chunks with an overlap, so a key on a chunk border is found.
AM4c RB-7: also, when present and even if git ignores them: `Logs/` (every file), `Builds/**/*.txt` and all of `Captures/` (a log or a
report can carry a key that git never lists).
Detected:
  (a) the literal value of the env var ELEVENLABS_API_KEY, if set and not a placeholder
      (placeholders: empty, "proxy-injected", "dummy", "placeholder"; values shorter than 8 characters are ignored)
  (b) the ElevenLabs key pattern  sk_[0-9a-f]{48}
  (c) an `xi-api-key` header/argument with a long literal value (>= 20 chars of [A-Za-z0-9_-] containing a digit; plain
      variable names such as `xi-api-key: api_key` do not match)
  (d) AM4c RB-7: a literal of 32 or more hex digits on a line that also names `elevenlabs`, `xi-api-key` or `api_key`
      (case-insensitive), as the key of a form that has no `sk_` prefix. Lines that name `sha256` are a digest, not a key, and are
      skipped (prompts.md lists the raw-delivery sha256 next to the word ElevenLabs).
Output: `path:line: <what> (value masked, N chars)`. The matched value is NEVER printed.
Exit codes: 0 clean, 1 key found, 2 usage/environment error (not a git work tree, git missing).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile

PLACEHOLDERS = {"", "proxy-injected", "dummy", "placeholder"}
CHUNK = 16 * 1024 * 1024
OVERLAP = 1024

PAT_KEY = re.compile(rb"sk_[0-9a-f]{48}")
# xi-api-key as a header ("xi-api-key: VALUE", "'xi-api-key': 'VALUE'", "xi-api-key=VALUE", "-H 'xi-api-key: VALUE'")
NAMES = (b"elevenlabs", b"xi-api-key", b"api_key")
PAT_HEX = re.compile(rb"(?<![0-9A-Za-z])[0-9A-Fa-f]{32,}(?![0-9A-Za-z])")
PAT_HEADER = re.compile(rb"xi-api-key[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{20,200})", re.I)


def env_literal():
    v = os.environ.get("ELEVENLABS_API_KEY", "")
    if v.strip().lower() in PLACEHOLDERS or len(v.strip()) < 8:
        return None
    return v.strip().encode("utf-8")


def list_files(root):
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        msg = getattr(e, "stderr", b"") or str(e).encode()
        raise RuntimeError(f"git ls-files failed in {root}: {msg.decode(errors='replace').strip()}")
    files = set(p for p in out.decode("utf-8", "surrogateescape").split("\0") if p)
    files.update(extra_files(root))
    return sorted(files)


def extra_files(root):
    """AM4c RB-7: files git does not list but a key could be in: Logs/ (all), Builds/**/*.txt, Captures/ (all), when present."""
    found = []
    for top, only_txt in (("Logs", False), ("Builds", True), ("Captures", False)):
        base = os.path.join(root, top)
        if not os.path.isdir(base):
            continue
        for dp, _dn, fn in os.walk(base):
            for f in fn:
                if only_txt and not f.lower().endswith(".txt"):
                    continue
                found.append(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"))
    return found


def _hits(data, literal):
    """Yield (offset, end, what, length) for every detection in `data`."""
    for m in PAT_KEY.finditer(data):
        yield m.start(), m.end(), "ElevenLabs key pattern sk_[0-9a-f]{48}", m.end() - m.start()
    for m in PAT_HEADER.finditer(data):
        v = m.group(1)
        if any(ch in b"0123456789" for ch in v) and v.lower() not in (b"proxy-injected",):
            yield m.start(1), m.end(1), "xi-api-key header with a literal value", len(v)
    low = data.lower()  # (d): find the naming words on the lower-cased copy (much faster than a case-insensitive regex over binary data)
    pos = []
    for name in NAMES:
        i = low.find(name)
        while i >= 0:
            pos.append((i, len(name)))
            i = low.find(name, i + 1)
    for kstart, klen in sorted(pos):
        ls = data.rfind(b"\n", 0, kstart) + 1
        le = data.find(b"\n", kstart + klen)
        le = len(data) if le < 0 else le
        line = data[ls:le]
        if len(line) > 4096 or b"sha256" in low[ls:le]:
            continue
        for h in PAT_HEX.finditer(line):
            yield ls + h.start(), ls + h.end(), "32+ hex literal on a line naming elevenlabs / xi-api-key / api_key", len(h.group(0))
    if literal:
        i = data.find(literal)
        while i >= 0:
            yield i, i + len(literal), "value of env ELEVENLABS_API_KEY", len(literal)
            i = data.find(literal, i + 1)


def scan_file(path, literal=None):
    """Return a list of (line, what, length) for one file; [] if clean or unreadable."""
    found, seen = [], set()
    overlap = max(OVERLAP, (len(literal) if literal else 0) + 16)
    try:
        fh = open(path, "rb")
    except OSError:
        return found
    with fh:
        carry, lines_before = b"", 0
        while True:
            chunk = fh.read(CHUNK)
            data = carry + chunk
            if not data:
                break
            for start, end, what, n in _hits(data, literal):
                if carry and end <= len(carry):
                    continue  # lay wholly in the overlap: already reported with the previous chunk
                line = lines_before + data.count(b"\n", 0, start) + 1
                if (line, what) not in seen:
                    seen.add((line, what))
                    found.append((line, what, n))
            if len(chunk) < CHUNK:  # short read = end of file
                break
            keep = data[-overlap:]
            lines_before += data.count(b"\n", 0, len(data) - len(keep))
            carry = keep
    return found


def scan_tree(root, literal=None, quiet=False):
    """Scan the work tree; returns (n_files, findings) with findings = [(relpath, line, what, length)]."""
    files = list_files(root)
    findings = []
    for rel in files:
        full = os.path.join(root, rel)
        if os.path.islink(full) or not os.path.isfile(full):
            continue
        for line, what, n in scan_file(full, literal):
            findings.append((rel, line, what, n))
            if not quiet:
                print(f"{rel}:{line}: {what} (value masked, {n} chars)")
    return len(files), findings


def self_test():
    fake = "sk_" + "0123456789abcdef" * 3  # 48 hex chars, built at run time so this file never contains a key
    env_fake = "envKeyValue" + "9" * 12
    ok = True
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["git", "init", "-q"], cwd=td, check=True)
        with open(os.path.join(td, ".gitignore"), "w") as fh:
            fh.write("ignored/\nLogs/\nBuilds/\nCaptures/\n")  # ignored by git: only the AM4c extra scan can find these
        os.makedirs(os.path.join(td, "ignored"))
        os.makedirs(os.path.join(td, "sub"))
        W = lambda rel, data: open(os.path.join(td, rel), "wb").write(data)  # noqa: E731
        W("clean.txt", b"nothing here\nxi-api-key: proxy-injected\nxi-api-key: api_key\nsk_tooshort\n")
        W("leak_text.txt", b"line1\nline2\nELEVENLABS_API_KEY=" + fake.encode() + b"\n")
        W("sub/leak_bin.wav", b"RIFF\x00\x00\x00\x00" + b"\x00" * 100 + fake.encode() + b"\xff" * 50)
        W("header.sh", b"curl -H 'xi-api-key: " + (b"a1b2" * 8) + b"' https://example.invalid\n")
        W("ignored/secret.txt", fake.encode())  # ignored by git: must NOT be scanned
        W("digest.txt", b"ElevenLabs raw delivery sha256 " + b"ab" * 32 + b"\n")  # a digest line: not a key
        W("hex_only.txt", b"checksum " + b"cd" * 20 + b"\n")  # long hex without a naming word: not a key
        W("hexkey.txt", b"x\nelevenlabs key = " + b"0f" * 16 + b" # no sk_ prefix\n")  # (d)
        os.makedirs(os.path.join(td, "Logs")); os.makedirs(os.path.join(td, "Builds", "Linux")); os.makedirs(os.path.join(td, "Captures", "audio"))
        W("Logs/editor.log", b"start\nrequest api_key=" + b"9e" * 20 + b"\n")  # not listed by git (here: ignored dir below)
        W("Builds/Linux/report.txt", b"XI-API-KEY " + b"1a" * 16 + b"\n")
        W("Captures/audio/blob.bin", b"\x00" * 64 + fake.encode())
        W("Builds/Linux/player.bin", fake.encode())  # Builds/**/*.bin is NOT in the extra set (only *.txt)
        # a key lying across the chunk border of the big-file path
        global CHUNK
        old = CHUNK
        CHUNK = 4096
        try:
            W("border.bin", b"x" * (4096 - 20) + fake.encode() + b"\n" * 3)
            files_n, found = scan_tree(td, None, quiet=True)
        finally:
            CHUNK = old
        got = {(f, l) for f, l, _, _ in found}
        expect = {("leak_text.txt", 3), ("sub/leak_bin.wav", 1), ("header.sh", 1), ("border.bin", 1),
                  ("hexkey.txt", 2), ("Logs/editor.log", 2), ("Builds/Linux/report.txt", 1), ("Captures/audio/blob.bin", 1)}
        for e in sorted(expect):
            good = e in got
            print(("PASS" if good else "FAIL"), "caught", e)
            ok &= good
        for bad in ("clean.txt", "ignored/secret.txt", "digest.txt", "hex_only.txt", "Builds/Linux/player.bin"):
            good = not any(f == bad for f, _, _, _ in found)
            print(("PASS" if good else "FAIL"), "no finding in", bad)
            ok &= good
        # (a) env literal, and the placeholder must not trigger
        W("envleak.txt", b"token " + env_fake.encode() + b" end\n")
        _, found = scan_tree(td, env_fake.encode(), quiet=True)
        good = any(f == "envleak.txt" and "env" in w for f, _, w, _ in found)
        print(("PASS" if good else "FAIL"), "env literal caught")
        ok &= good
        old_env = os.environ.get("ELEVENLABS_API_KEY")
        try:
            for ph in ("", "proxy-injected", "dummy", "placeholder"):
                os.environ["ELEVENLABS_API_KEY"] = ph
                good = env_literal() is None
                print(("PASS" if good else "FAIL"), f"placeholder {ph!r} ignored")
                ok &= good
        finally:
            if old_env is None:
                os.environ.pop("ELEVENLABS_API_KEY", None)
            else:
                os.environ["ELEVENLABS_API_KEY"] = old_env
        # the printed report must not contain the value
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            scan_tree(td, env_fake.encode())
        good = fake not in buf.getvalue() and env_fake not in buf.getvalue() and ("a1b2" * 8) not in buf.getvalue()
        print(("PASS" if good else "FAIL"), "report never contains a key value")
        ok &= good
    print("self-test", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fail if an ElevenLabs API key is in the git work tree.")
    ap.add_argument("--root", default=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        n, found = scan_tree(a.root, env_literal())
    except RuntimeError as e:
        print(f"check_secrets: {e}", file=sys.stderr)
        return 2
    if found:
        print(f"check_secrets: FAIL, {len(found)} possible ElevenLabs key(s) in {len({f for f, *_ in found})} file(s); "
              "remove them, rotate the key, never commit it", file=sys.stderr)
        return 1
    print(f"check_secrets: OK ({n} files scanned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
