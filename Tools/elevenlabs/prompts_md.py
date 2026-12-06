#!/usr/bin/env python3
"""prompts_md.py - render generated_log.jsonl as markdown, and print CREDITS.md rows.

    python3 Tools/elevenlabs/prompts_md.py                       # writes Assets/FtfAudio/Generated/prompts.md
    python3 Tools/elevenlabs/prompts_md.py docs_out/prompts.md   # another path
    python3 Tools/elevenlabs/prompts_md.py --credits             # CREDITS.md rows (stdout), one per committed asset

CREDITS columns: Name | Source URL | Author | License | Retrieved | Used in. License text: output of the account's plan on the
generation date (ElevenLabs terms; the human checks the commercial-use right of the plan, HUMAN_TODO).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "generated_log.jsonl")
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
DEFAULT_OUT = os.path.join(ROOT, "Assets", "FtfAudio", "Generated", "prompts.md")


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


def gen_of(gens, asset):
    for g in gens:
        if g["sha256"] == asset["from_sha256"]:
            return g
    return None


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
    used = {a["from_sha256"] for a in assets}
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
        g = gen_of(gens, a)
        out += [f"### `{a['asset']}`", ""]
        if g is None:
            out += [f"- generation: NOT FOUND in the log (from_sha256 `{a['from_sha256']}`)", ""]
            continue
        out += [f"- product: ElevenLabs {g['product']}, model: `{g['model_id']}`, plan: {g['plan']}, generation date (UTC): {g['date']}",
                f"- settings: {settings_text(g)}",
                f"- request: `{g.get('endpoint')}`, output_format {g.get('output_format')} (source {g.get('source_sample_rate')} Hz); "
                f"raw delivery sha256 `{g['sha256']}`",
                f"- processing ({a['date']}): `{a['processing']}`: " + "; ".join(a["steps"][1:]),
                f"- asset sha256 `{a['sha256']}`; measured: `{json.dumps(a['measured'])}`", "",
                "Text / prompt (exact):", "", "```text", g["text"], "```", ""]
    out += ["## Every generation call", "",
            "All billed calls in order, including candidates that were not kept (raw deliveries stay outside the repo).", "",
            "| # | date (UTC) | product | model | settings | kept as | text / prompt |", "|---|---|---|---|---|---|---|"]
    for i, g in enumerate(gens, 1):
        kept = ", ".join(f"`{a['asset']}`" for a in assets if a["from_sha256"] == g["sha256"]) if g["sha256"] in used else "not kept"
        out.append(f"| {i} | {g['date']} | {g['product']} | `{g['model_id']}` | {cell(settings_text(g))} | {kept} | {cell(g['text'])} |")
    out.append("")
    return "\n".join(out)


def credit_rows(entries):
    """One CREDITS.md row per committed asset (format of the CREDITS ElevenLabs line, DECISIONS A1)."""
    gens, assets = split(entries)
    rows = []
    for a in latest_assets(assets):
        g = gen_of(gens, a)
        if g is None:
            continue
        name = f"{os.path.basename(a['asset'])} (ElevenLabs {g['product']}, `{g['model_id']}`, plan {g['plan']})"
        src = (f"ElevenLabs API `{g.get('endpoint')}`, https://elevenlabs.io; {settings_text(g)}; exact text: \"{g['text']}\"; "
               f"processed with `{a['processing']}`; exact text and settings also in `Assets/FtfAudio/Generated/prompts.md`")
        rows.append(f"| {cell(name)} | {cell(src)} | ElevenLabs (generated for this repo from our own prompt / text) "
                    f"| ElevenLabs terms for the {cell(g['plan'])} plan on the generation date (human to confirm commercial use) "
                    f"| {g['date'][:10]} | `{a['asset']}` |")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", default=DEFAULT_OUT)
    ap.add_argument("--credits", action="store_true", help="print CREDITS.md rows instead of writing the markdown")
    ap.add_argument("--log", default=LOG)
    a = ap.parse_args(argv)
    entries = read_log(a.log)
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
