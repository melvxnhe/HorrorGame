#!/usr/bin/env python3
"""usage.py - plan and credit use (GET /v1/user/subscription; free). Prints only tier, character_count, character_limit.

    python3 Tools/elevenlabs/usage.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import el_common as el  # noqa: E402


def main(argv=None):
    if argv and "--dry-run" in argv:
        el.request("GET", "/v1/user/subscription", dry_run=True)
        return 0
    try:
        s = el.subscription()
    except el.ApiError as e:
        print(f"usage: {e}", file=sys.stderr)
        return 1
    print(f"tier={s['tier']} character_count={s['character_count']} character_limit={s['character_limit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
