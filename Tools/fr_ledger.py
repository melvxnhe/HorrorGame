#!/usr/bin/env python3
"""Writes Design/FullReview/LEDGER.md: one row per finding with verdict, package and state (phase FR). State comes from packages/<ID>_state.json when it exists.
  python3 Tools/fr_ledger.py            writes the file
  python3 Tools/fr_ledger.py --check    writes nothing: exit code 1 when the file is not what would be written (a step of verify_all.sh)"""
import argparse, glob, json, os, re, sys
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--check", action="store_true", help="compare only")
args = ap.parse_args()
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Design", "FullReview")
def expand(t):
    ids = set(re.findall(r"\b(\d\d-V?\d+)\b", t))
    for a, b, _, d in re.findall(r"(\d\d)-(\d+) to (\d\d)-(\d+)", t):
        ids |= {f"{a}-{i}" for i in range(int(b), int(d) + 1)}
    return ids
pk, state = {}, {}
for p in sorted(glob.glob(os.path.join(R, "packages", "?.md"))):
    k = os.path.basename(p)[0]
    for i in expand(open(p, encoding="utf-8").read().split("**Owns")[0]): pk.setdefault(i, []).append(k)
    s = p[:-3] + "_state.json"
    if os.path.exists(s): state.update({(k, i): v for i, v in json.load(open(s, encoding="utf-8")).items()})
    c = os.path.join(R, "checks", k + ".json")                 # the fresh checker's word per finding
    if os.path.exists(c): state.update({(k, i): (v if isinstance(v, str) else v.get("state") or v.get("verdict") or "") for i, v in (json.load(open(c, encoding="utf-8")).get("state") or {}).items()})
title = {x["id"]: x["title"] for f in glob.glob(os.path.join(R, "findings", "*.json")) for x in json.load(open(f, encoding="utf-8"))}
why = json.load(open(os.path.join(R, "ledger_notes.json"), encoding="utf-8")) if os.path.exists(os.path.join(R, "ledger_notes.json")) else {}
out = ["# Ledger of the full pass (phase FR)", "", "Written by `Tools/fr_ledger.py` from `findings/`, `verify/`, `packages/` and `ledger_notes.json`. Do not edit by hand.", "",
       "| Id | Sev | Verdict | Same as | What | Package | State / reason |", "|---|---|---|---|---|---|---|"]
for f in sorted(glob.glob(os.path.join(R, "verify", "*.json"))):
    for x in json.load(open(f, encoding="utf-8")):
        i, same = x["id"], x.get("same_as") or ""
        k = pk.get(i) or pk.get(same) or []
        st = "; ".join(f"{q}: {state[(q, j)]}" for q in k for j in (i, same) if (q, j) in state) or why.get(i, "")
        t = (title.get(i) or (x.get("note") or x.get("fix") or "")).replace("|", "/").replace("\n", " ")
        out.append(f"| {i} | {x['severity']} | {x['verdict']} | {same} | {t[:170]} | {', '.join(k)} | {st} |")
out += ["", "## Later review rounds", "", "| Id | Sev | What | State |", "|---|---|---|---|"]
later = json.load(open(os.path.join(R, "later_state.json"), encoding="utf-8")) if os.path.exists(os.path.join(R, "later_state.json")) else {}
for f in sorted(f for q in ("R[0-9]_*.json", "R[0-9][0-9]_*.json", "FIX[0-9]*.json", "CNLO.json", "C[0-9]_*.json", "J[0-9]_*.json") for f in glob.glob(os.path.join(R, "checks", q))):
    d = json.load(open(f, encoding="utf-8"))
    for x in d.get("findings") or d.get("faults", []) + [w for w in d.get("worse", []) if isinstance(w, dict) and "id" in w]:                    # the picture critics write "faults" and "worse"
        t = (x.get("title") or "%s: %s" % (str(x.get("where") or x["view"]).split(";")[0][:90], x["cause"])).replace("|", "/").replace("\n", " ")
        out.append(f"| {x['id']} | {x['severity']} | {t[:200]} | {later.get(x['id'], '')} |")
path, text = os.path.join(R, "LEDGER.md"), "\n".join(out) + "\n"
if args.check:
    have = open(path, encoding="utf-8").read().split("\n") if os.path.exists(path) else []
    odd = [i for i, (a, b) in enumerate(zip(have, text.split("\n"))) if a != b]
    if have == text.split("\n"): print("ledger --check: PASS,", len(out) - 11, "rows"); sys.exit(0)
    print("ledger --check: FAIL, LEDGER.md is older than its sources%s; run Tools/fr_ledger.py" % (" (line %d: %s)" % (odd[0] + 1, have[odd[0]][:80]) if odd else " (%d lines, not %d)" % (len(have), len(out) + 1)))
    sys.exit(1)
open(path, "w", encoding="utf-8").write(text)
print("ledger rows:", len(out) - 11)
