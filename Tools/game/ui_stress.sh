#!/usr/bin/env bash
# ui_stress.sh  -  one round of the UI stress test (Phase C UI loop): Game.EditorTools.UiStressTest.RunBatch in the batch Editor, then the
# contact sheets (ui_contact_sheet.py). Output: Captures/ui_stress/<round>/ (REPORT.md, issues.json, <res>/<page>.png, contact_<res>.png).
# Usage: Tools/game/ui_stress.sh <round> [-uiRes 1920x1080,800x600] [-uiPages main,opt_] [-uiSource scene] [-uiPng 0]
# Exit code: the Editor's (0 = no issue).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ROUND="${1:?usage: $0 <round> [extra args]}"; shift
export PATH="$HOME/.local/bin:$PATH"
bash "$ROOT/Tools/unity/run_method.sh" Game.EditorTools.UiStressTest.RunBatch -uiRound "$ROUND" "$@" | grep -E "FTF-UI (round|res|summary|total|notes|vanished)|exit code|FTF-UI exception" | grep -v " canvases: "
CODE=${PIPESTATUS[0]}
python3 "$ROOT/Tools/game/ui_contact_sheet.py" "$ROOT/Captures/ui_stress/$ROUND" || true
exit "$CODE"
