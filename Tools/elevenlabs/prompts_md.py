#!/usr/bin/env python3
"""prompts_md.py - render generated_log.jsonl as markdown, and print CREDITS.md rows.

    python3 Tools/elevenlabs/prompts_md.py                       # writes Assets/FtfAudio/Generated/prompts.md
    python3 Tools/elevenlabs/prompts_md.py docs_out/prompts.md   # another path
    python3 Tools/elevenlabs/prompts_md.py --credits             # CREDITS.md rows (stdout), one per generated file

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


def render_md(entries):
    out = ["# Generated audio: prompts and settings", "",
           "Every file made with ElevenLabs (DECISIONS A1) has one entry here, so it can be made again; the same text is in its "
           "CREDITS.md row. Allowed only for narration, NPC voices, stingers and special one-off sounds (S§13).", "",
           "Written by `Tools/elevenlabs/prompts_md.py` from `Tools/elevenlabs/generated_log.jsonl`. Do not edit by hand.", ""]
    if not entries:
        out += ["No files generated yet.", ""]
    for e in entries:
        out += [f"## `{e['file']}`", "",
                f"- product: {e['product']}, model: `{e['model_id']}`, plan: {e['plan']}, date (UTC): {e['date']}",
                f"- output: {e.get('output_format')} (source {e.get('source_sample_rate')} Hz), sha256 `{e['sha256']}`"]
        if e.get("voice_id"):
            out.append(f"- voice id: `{e['voice_id']}`")
        out += [f"- settings: `{json.dumps(e['settings'], ensure_ascii=False)}`", "", "Text / prompt (exact):", "",
                "```text", e["text"], "```", ""]
    return "\n".join(out)


def credit_rows(entries):
    rows = []
    for e in entries:
        voice = f", voice {e['voice_id']}" if e.get("voice_id") else ""
        name = f"ElevenLabs {e['product']} output ({e['model_id']}{voice}; plan {e['plan']}; sha256 {e['sha256'][:12]})"
        rows.append(f"| {cell(name)} | https://elevenlabs.io/docs/api-reference | ElevenLabs (generated for this repo from our prompt) "
                    f"| ElevenLabs terms for the {cell(e['plan'])} plan on the generation date (human to confirm commercial use) "
                    f"| {e['date'][:10]} | `{e['file']}` |")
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
    print(f"wrote {a.out} ({len(entries)} entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
