#!/usr/bin/env python3
"""prompts_md.py - render generated_log.jsonl as markdown, and print CREDITS.md rows.

    python3 Tools/elevenlabs/prompts_md.py                       # writes Assets/FtfAudio/Generated/prompts.md
    python3 Tools/elevenlabs/prompts_md.py docs_out/prompts.md   # another path
    python3 Tools/elevenlabs/prompts_md.py --credits             # CREDITS.md rows (stdout), one per committed asset
    python3 Tools/elevenlabs/prompts_md.py --credits-raw         # CREDITS.md rows (stdout), one per raw delivery kept in the repo (AM4c RB-10)

CREDITS columns: Name | Source URL | Author | License | Retrieved | Used in. License text: output of the account's plan on the
generation date (ElevenLabs terms; the human checks the commercial-use right of the plan, HUMAN_TODO).
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "generated_log.jsonl")
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
DEFAULT_OUT = os.path.join(ROOT, "Assets", "FtfAudio", "Generated", "prompts.md")
RAW_DIR = os.path.join(ROOT, "Tools", "elevenlabs", "raw")
RAW_REL = "Tools/elevenlabs/raw"


def raw_repo_path(g):
    """AM4c RB-10: repo path of the raw delivery of generation `g` (Tools/elevenlabs/raw/<original name>, in LFS) when the file is there and its
    sha256 is the logged one; None otherwise (a candidate that was not kept stays outside the repo)."""
    name = os.path.basename(g.get("file", ""))
    path = os.path.join(RAW_DIR, name)
    if not name or not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return f"{RAW_REL}/{name}" if h.hexdigest() == g["sha256"] else None


def read_log(path=LOG):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def split(entries):
    """(generation lines, asset lines). Asset lines come from process.py ({"kind": "asset", ...}); generation lines from
    sfx.py / tts.py. An asset names its generation by from_sha256 == the generation's sha256."""
    gens = [e for e in entries if e.get("kind", "generation") == "generation"]
    assets = [e for e in entries if e.get("kind") == "asset"]
    return gens, assets


def latest_assets(assets):
    """The last processing line per asset path (a re-processed asset replaces its earlier line)."""
    d = {}
    for a in assets:
        d[a["asset"]] = a
    return [d[k] for k in sorted(d)]


def sources(asset):
    """sha256 of the raw deliveries an asset was made from: one (sting / event / voice) or several in layer order (process.py layer, AM4)."""
    s = asset["from_sha256"]
    return list(s) if isinstance(s, list) else [s]


def gens_of(gens, asset):
    """The generation line of every source of the asset, in source order (None where a source is not in the log)."""
    by = {g["sha256"]: g for g in gens}
    return [by.get(h) for h in sources(asset)]


def gen_of(gens, asset):
    """The generation of a single-source asset (the first source of a layered one)."""
    return gens_of(gens, asset)[0]


def settings_text(g):
    s = dict(g["settings"])
    if g["product"] == "TTS":
        vs = s.get("voice_settings") or {}
        return (f"voice id `{g.get('voice_id')}`, model id `{g['model_id']}`, stability {vs.get('stability')}, similarity_boost "
                f"{vs.get('similarity_boost')}, style {vs.get('style')}, speed {vs.get('speed')}, use_speaker_boost "
                f"{vs.get('use_speaker_boost')}, seed {s.get('seed')}")
    return (f"model id `{g['model_id']}`, duration_seconds {s.get('duration_seconds', 'auto')}, prompt_influence "
            f"{s.get('prompt_influence')}, loop {s.get('loop', False)}, seed none (the Sound Effects API takes none)")


def render_md(entries):
    gens, assets = split(entries)
    assets = latest_assets(assets)
    used = {h for a in assets for h in sources(a)}
    out = ["# Generated audio: prompts and settings", "",
           "Every file made with ElevenLabs (DECISIONS A1) has one entry here, so it can be made again; the same text is in its "
           "CREDITS.md row. Allowed only for narration, NPC voices, stingers and special one-off sounds (S§13).", "",
           "Written by `Tools/elevenlabs/prompts_md.py` from `Tools/elevenlabs/generated_log.jsonl`. Do not edit by hand.", "",
           "Regenerate: run the same request (`Tools/elevenlabs/sfx.py` / `tts.py` with the settings below), then the processing "
           "command. Sound Effects takes no seed, so a new call gives a new take of the same prompt; TTS with the same seed and "
           "settings is close but not guaranteed bit-identical.", ""]
    if not assets:
        out += ["No committed files yet.", ""]
    else:
        out += ["## Committed assets", ""]
    for a in assets:
        gs = gens_of(gens, a)
        out += [f"### `{a['asset']}`", ""]
        missing = [h for h, g in zip(sources(a), gs) if g is None]
        if missing:
            out += [f"- generation: NOT FOUND in the log (from_sha256 `{', '.join(missing)}`)", ""]
            continue
        layered = len(gs) > 1
        if layered:
            out += [f"- layered from {len(gs)} generations (in layer order), each made again as below, then the processing command with the raw "
                    "deliveries in that order", ""]
        for i, g in enumerate(gs, 1):
            head = f"- layer {i}: " if layered else "- "
            out += [f"{head}product: ElevenLabs {g['product']}, model: `{g['model_id']}`, plan: {g['plan']}, generation date (UTC): {g['date']}",
                    f"- settings: {settings_text(g)}",
                    f"- request: `{g.get('endpoint')}`, output_format {g.get('output_format')} (source {g.get('source_sample_rate')} Hz); "
                    f"raw delivery sha256 `{g['sha256']}`" + (f", raw file `{raw_repo_path(g)}` (Git LFS)" if raw_repo_path(g) else "")]
            if layered:
                out += ["", f"Text / prompt of layer {i} (exact):", "", "```text", g["text"], "```", ""]
        steps = a["steps"] if layered else a["steps"][1:]
        out += [f"- processing ({a['date']}): `{a['processing']}`: " + "; ".join(steps),
                f"- asset sha256 `{a['sha256']}`; measured: `{json.dumps(a['measured'])}`", ""]
        if not layered:
            out += ["Text / prompt (exact):", "", "```text", gs[0]["text"], "```", ""]
    out += ["## Every generation call", "",
            "All billed calls in order, including candidates that were not kept (the raw deliveries of the takes that were kept are in "
            f"`{RAW_REL}/` (Git LFS, original names, sha256 above); the candidates that were not kept stay outside the repo).", "",
            "| # | date (UTC) | product | model | settings | kept as | text / prompt |", "|---|---|---|---|---|---|---|"]
    for i, g in enumerate(gens, 1):
        kept = ", ".join(f"`{a['asset']}`" for a in assets if g["sha256"] in sources(a)) if g["sha256"] in used else "not kept"
        out.append(f"| {i} | {g['date']} | {g['product']} | `{g['model_id']}` | {cell(settings_text(g))} | {kept} | {cell(g['text'])} |")
    out.append("")
    return "\n".join(out)


def credit_rows(entries):
    """One CREDITS.md row per committed asset (format of the CREDITS ElevenLabs line, DECISIONS A1)."""
    gens, assets = split(entries)
    rows = []
    for a in latest_assets(assets):
        gs = gens_of(gens, a)
        if not gs or any(g is None for g in gs):
            continue
        g = gs[0]
        plans = sorted({x["plan"] for x in gs})
        name = f"{os.path.basename(a['asset'])} (ElevenLabs {g['product']}, `{g['model_id']}`, plan {', '.join(plans)})"
        if len(gs) == 1:
            src = (f"ElevenLabs API `{g.get('endpoint')}`, https://elevenlabs.io; {settings_text(g)}; exact text: \"{g['text']}\"; "
                   f"processed with `{a['processing']}`; exact text and settings also in `Assets/FtfAudio/Generated/prompts.md`")
        else:  # layered (process.py layer): derived from several takes, each named with its own settings and text
            parts = "; ".join(f"layer {i}: generation {x['date']}, {settings_text(x)}, exact text: \"{x['text']}\"" for i, x in enumerate(gs, 1))
            src = (f"ElevenLabs API `{g.get('endpoint')}`, https://elevenlabs.io; derived from {len(gs)} takes ({parts}); "
                   f"processed with `{a['processing']}`; exact text and settings also in `Assets/FtfAudio/Generated/prompts.md`")
        dates = sorted(x["date"][:10] for x in gs)
        rows.append(f"| {cell(name)} | {cell(src)} | ElevenLabs (generated for this repo from our own prompt / text) "
                    f"| {cell(licence_text(', '.join(plans), [x['date'] for x in gs]))} "
                    f"| {dates[0] if dates[0] == dates[-1] else dates[0] + ' / ' + dates[-1]} | `{a['asset']}` |")
    return rows

# HUMAN_TODO H16 (2026-12-07): the human confirmed that the creator plan allows commercial use of the generations made up to that date.
# Later generations need a new confirmation, so they keep the "human to confirm" text.
H16_CONFIRMED_THROUGH = "2026-12-07"


def licence_text(plan, dates):
    if plan == "creator" and all(d[:10] <= H16_CONFIRMED_THROUGH for d in dates):
        return f"ElevenLabs terms for the {plan} plan on the generation date; commercial use confirmed by the account owner (HUMAN_TODO H16, 2026-12-07)"
    return f"ElevenLabs terms for the {plan} plan on the generation date (human to confirm commercial use)"


def credit_rows_raw(entries):
    """One CREDITS.md row per raw delivery kept in the repo (AM4c RB-10): the same terms as the processed assets made from it."""
    gens, assets = split(entries)
    used = {h for a in latest_assets(assets) for h in sources(a)}
    rows = []
    for g in gens:
        rp = raw_repo_path(g)
        if g["sha256"] not in used or rp is None:
            continue
        kept = ", ".join(f"`{a['asset']}`" for a in latest_assets(assets) if g["sha256"] in sources(a))
        name = f"{os.path.basename(rp)} (ElevenLabs {g['product']} raw delivery, `{g['model_id']}`, plan {g['plan']})"
        src = (f"ElevenLabs API `{g.get('endpoint')}`, https://elevenlabs.io; {settings_text(g)}; exact text: \"{g['text']}\"; "
               f"unprocessed delivery, sha256 `{g['sha256']}`, {g.get('output_format')}; kept so that the asset(s) {kept} can be processed again "
               f"identically (`Tools/elevenlabs/process.py`); exact text and settings also in `Assets/FtfAudio/Generated/prompts.md`")
        rows.append(f"| {cell(name)} | {cell(src)} | ElevenLabs (generated for this repo from our own prompt / text) "
                    f"| {cell(licence_text(g['plan'], [g['date']]))} "
                    f"| {g['date'][:10]} | `{rp}` |")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=DEFAULT_OUT)
    ap.add_argument("--credits", action="store_true", help="print CREDITS.md rows instead of writing the markdown")
    ap.add_argument("--credits-raw", action="store_true", help="print CREDITS.md rows for the raw deliveries kept in the repo")
    ap.add_argument("--log", default=LOG)
    a = ap.parse_args(argv)
    entries = read_log(a.log)
    if a.credits_raw:
        print("\n".join(credit_rows_raw(entries)))
        return 0
    if a.credits:
        print("\n".join(credit_rows(entries)))
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(render_md(entries))
    gens, assets = split(entries)
    print(f"wrote {a.out} ({len(gens)} generations, {len(latest_assets(assets))} committed assets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
