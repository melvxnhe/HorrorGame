"""port_windows.py - writes what IwWindowRooms.cginc says into the lab's port of the window shader (shaders/window.glsl, between the two "generated" lines): one source for engine and lab.
    python3 Tools/world/lab/port_windows.py          (after every change of the .cginc; --check: only say whether the port is up to date)"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "../../../Assets/Iwatsuki/Shaders/IwWindowRooms.cginc"); OUT = os.path.join(HERE, "shaders/window.glsl")
A, B = "// ---- generated from IwWindowRooms.cginc by ../port_windows.py: do not edit here\n", "// ---- end of the generated part\n"
HEAD = "vec4 tex2Dlod(sampler2D s, vec4 c) { return textureLod(s, c.xy, c.w); }\n#define tex2Dgrad textureGrad\n"


def glsl(s):
    s = s[s.index("sampler2D _RoomTex"):s.rindex("#endif")]
    s = re.sub(r"^sampler2D", "uniform sampler2D", s, flags=re.M)
    s = re.sub(r"static const (half3?) (\w+)\[(\d+)\] = \{(.*?)\};", lambda m: "const %s %s[%s] = %s[%s](%s);" % (m[1], m[2], m[3], m[1], m[3], m[4]), s, flags=re.S)
    for a, b in (("half", "float"), ("float", "float")):
        s = re.sub(r"\b%s([234])\b" % a, r"vec\1", s); s = re.sub(r"\b%s\b" % a, b, s)
    for a, b in (("lerp", "mix"), ("frac", "fract"), ("fmod", "mod")):
        s = re.sub(r"\b%s\(" % a, b + "(", s)
    return re.sub(r"\(int\)(\w+)", r"int(\1)", s)


if __name__ == "__main__":
    with open(SRC, encoding="utf-8") as f:
        new = HEAD + glsl(f.read())
    with open(OUT, encoding="utf-8") as f:
        old = f.read()
    a, b = old.index(A) + len(A), old.index(B); out = old[:a] + new + old[b:]
    if "--check" in sys.argv:
        raise SystemExit(0 if out == old else "window.glsl is older than IwWindowRooms.cginc: run port_windows.py")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)
