#!/usr/bin/env python3
"""Writes Design/FullReview/LEDGER.md: one row per finding with verdict, package and state (phase FR). State comes from packages/<ID>_state.json when it exists."""
import glob, json, os, re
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
open(os.path.join(R, "LEDGER.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("ledger rows:", len(out) - 6)
