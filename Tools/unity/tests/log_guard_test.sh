#!/usr/bin/env bash
# Does log_guard.sh stop at every kind of line it is there for, and only there? Usage: Tools/unity/tests/log_guard_test.sh   Exit 0 = yes.
source "$(dirname "${BASH_SOURCE[0]}")/../log_guard.sh"; t="$(mktemp)"; rc=0
try() { printf 'Compiling\n%s\nend\n' "$2" > "$t"; ftf_log_guard "$t" test 2>/dev/null; [ $? -eq "$1" ] || { echo "LOG-GUARD-TEST FAIL (expected $1): $2"; rc=1; }; }
try 1 "Script error (FtfAudioPlayer): Start() can not take parameters."
try 1 "Assets/a.cs(3,4): error CS1061: no definition"
try 1 "NullReferenceException: Object reference not set to an instance of an object"
try 1 "Shader error in 'Iwatsuki/Cloth': undeclared identifier 'foo' at line 40 (on d3d11)"
try 1 "The class named 'BoxCollider' is not supported because the module Physics is disabled in the build."
try 0 "Shader warning in 'Iwatsuki/Cloth': implicit truncation of vector type at line 40 (on d3d11)"
try 0 "FTF-CHECK phone summary: 60 PASS, 0 FAIL"
rm -f "$t"; [ $rc -eq 0 ] && echo "log guard: OK (7 lines)"; exit $rc
