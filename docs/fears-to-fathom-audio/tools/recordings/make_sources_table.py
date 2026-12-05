#!/usr/bin/env python3
"""Print the per-recording facts block for evidence/recordings/sources.md from the local fetch results
(ffprobe json, sha256) and archive.org metadata. Usage: make_sources_table.py [WORK]"""
import json, sys, os, re, urllib.request, urllib.parse
WORK = sys.argv[1] if len(sys.argv) > 1 else "/home/user/ftf_audio_work"
ROOT = os.path.join(WORK, "recordings")
fetch = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fetch.sh")).read()
rows = re.findall(r'^"(R-[^|]+)\|([^|]+)\|([^|]+)\|([^"]+)"$', fetch, re.M)
cache = {}
def meta(ident):
    if ident not in cache:
        cache[ident] = json.load(urllib.request.urlopen("https://archive.org/metadata/" + ident, timeout=60))["metadata"]
    return cache[ident]
for rid, ident, path, deriv in rows:
    d = os.path.join(ROOT, rid)
    m = meta(ident)
    try:
        a = json.load(open(os.path.join(d, "probe_audio.json")))["streams"][0]
        fa = json.load(open(os.path.join(d, "probe_audio.json")))["format"]
        src = json.load(open(os.path.join(d, "probe_source.json")))
        v = [s for s in src["streams"] if s["codec_type"] == "video"][0]
        sha = dict(l.split()[::-1] for l in open(os.path.join(d, "sha256.txt")))
        size = {f: os.path.getsize(os.path.join(d, f)) for f in sha}
    except Exception as e:
        print(f"| {rid} | not complete: {e} |"); continue
    print(f"### {rid}\n- item: https://archive.org/details/{ident}\n- file: {path}\n- uploader: {m.get('uploader')} ; title: {m.get('title')} ; archive.org publicdate {m.get('publicdate')}")
    print(f"- duration: {float(fa['duration']):.1f} s ; audio: {a['codec_name']} {a.get('profile','')} {int(a.get('bit_rate',0))//1000} kbps, {a['sample_rate']} Hz, {a['channels']} ch ; source video: {v['codec_name']} {v['width']}x{v['height']}")
    print("- local: " + ", ".join(f"{f} ({size[f]/1e6:.1f} MB, sha256 {sha[f]})" for f in sha))
