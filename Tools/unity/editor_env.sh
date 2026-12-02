#!/usr/bin/env bash
# Source me:  source Tools/unity/editor_env.sh
# Exports the Unity CLI on PATH, the Editor binary and the project path (repo root).
export PATH="$HOME/.local/bin:$PATH"
export UNITY_EDITOR="${UNITY_EDITOR:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Unity}"
export UNITY_DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
_ftf_here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export FTF_PROJECT="${FTF_PROJECT:-$(cd "$_ftf_here/../.." && pwd)}"
unset _ftf_here
