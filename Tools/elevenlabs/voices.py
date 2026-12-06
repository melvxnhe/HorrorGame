#!/usr/bin/env python3
"""voices.py - list the account's voices (GET /v1/voices; free): id, name, labels.

    python3 Tools/elevenlabs/voices.py [--filter calm] [--json]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import el_common as el  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--filter", help="case-insensitive substring of name or labels")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.dry_run:
        el.request("GET", "/v1/voices", dry_run=True)
        return 0
    try:
        d = el.get_json("/v1/voices")
    except el.ApiError as e:
        print(f"voices: {e}", file=sys.stderr)
        return 1
    rows = [{"voice_id": v.get("voice_id"), "name": v.get("name"), "labels": v.get("labels") or {}}
            for v in d.get("voices", [])]
    if a.filter:
        f = a.filter.lower()
        rows = [r for r in rows if f in (r["name"] or "").lower() or f in json.dumps(r["labels"]).lower()]
    if a.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
    else:
        for r in rows:
            print(f"{r['voice_id']}\t{r['name']}\t{', '.join(f'{k}={v}' for k, v in r['labels'].items())}")
        print(f"{len(rows)} voices", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
