"""bench_earth.py - IW/Earth for the bench (bench_gl.py): the lines between EARTH-BEGIN and EARTH-END of Assets/Iwatsuki/Shaders/IwEarth.shader are read from the shader itself and turned
into GLSL, so the bench cannot fall behind the game. The light is the bench's own (probes, sun, lamps), as for the Standard shader."""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SHADER = os.path.join(HERE, "..", "..", "..", "Assets", "Iwatsuki", "Shaders", "IwEarth.shader")
FLOATS = {"_Relief": 1.0, "_Cavity": 0.7, "_Shine": 1.0, "_SecondScale": 1.0, "_Second": 0.0, "_Patch": 0.6, "_Along": 0.75, "_Tone": 1.0, "_Mottle": 0.2, "_Dust": 0.5, "_Moss": 0.8, "_Worn": 0.75, "_Fray": 0.35}
COLOURS = {"_SecondColor": (1, 1, 1), "_DustColor": (0.40, 0.355, 0.28), "_MossColor": (0.20, 0.20, 0.095), "_WornColor": (0.47, 0.43, 0.365), "_DampColor": (0.58, 0.58, 0.55)}
PICTURES = {"_SurfTex": (9, (0.5, 0.5, 1, 0.05)), "_SecondTex": (10, (0.5, 0.5, 0.5, 0.5)), "_SecondSurf": (11, (0.5, 0.5, 1, 0.05)), "_TownMap": (12, (0.5, 0, 0, 0)), "_TownNoise": (13, (0.5, 0.5, 0.5, 0.5))}


def fragment(standard):
    """The bench's Standard shader with the ground of IW/Earth in place of its own colour, normal and smoothness."""
    with open(SHADER, encoding="utf-8") as f:
        text = f.read()
    code = text[text.index("EARTH-BEGIN"):text.index("// EARTH-END")].split("\n", 1)[1]
    code = re.sub(r"//.*", "", code)
    code = re.sub(r"(\d)h\b", r"\1", code)
    code = re.sub(r"\bhalf([234]?)\b", lambda m: "vec" + m.group(1) if m.group(1) else "float", code)
    code = re.sub(r"\bfloat([234])\b", r"vec\1", code)
    code = code.replace("saturate(", "sat(").replace("tex2D(", "texture(").replace("lerp(1.0, _DampColor.rgb, damp)", "mix(vec3(1.0), _DampColor.rgb, damp)").replace("lerp(", "mix(")
    code = code.replace("IN.town", "town").replace("IN.color", "vCol").replace("IN.worldPos", "vPos").replace("o.Normal", "normalize(vNor)").replace("_MainTex_ST", "uTile").replace("_MainTex", "uMain").replace("_Color.", "uColor.")
    code = code.replace("clip(cover);", "edge = sat(cover / max(fwidth(cover), 0.004) + 0.5); if (uCount == 0 && edge < 0.3) discard;")
    code = re.sub(r"#ifdef _EARTH_SECOND(.*?)#endif", r"if (uHasSecond == 1) {\1}", code, flags=re.S)
    code = re.sub(r"#ifdef _ALPHATEST_ON(.*?)#endif", r"if (uCutout == 1) {\1}", code, flags=re.S)
    head = "uniform sampler2D %s;\nuniform float %s;\nuniform vec4 %s, uTile, uRect;\nuniform int uHasSecond;\nout_location\n" % (", ".join(PICTURES), ", ".join(FLOATS), ", ".join(COLOURS))
    out = standard.replace("layout(location = 0) out vec4 oColor;", head.replace("out_location\n", "") + "layout(location = 0) out vec4 oColor;")
    a, b = out.index("    vec4 c = texture(uMain, vUv)"), out.index("    // BRDF1_Unity_PBS")
    out = out[:a] + "    float edge = 1.0; vec4 town = vec4((vPos.xz - uRect.xy) / uRect.zw, vPos.xz * 0.37);\n" + code + """
    if (uCount == 1) { oColor = vec4(edge >= 0.3 ? 1.0 : 0.0, 1.0, 0.0, 1.0); oMask = vec4(0.0); return; }
    vec3 N = normalize(vNor), V = normalize(uEye - vPos);
    vec2 tilt = (s.rg * 2.0 - 1.0) * (_Relief * (1.0 - 0.75 * worn));
    N = normalize(N * sqrt(sat(1.0 - dot(tilt, tilt)) + 0.05) + vec3(tilt.x, 0.0, tilt.y));
    float open = 1.0 - _Cavity * (1.0 - s.b) * (1.0 - worn), cover1 = edge;
    c.rgb = min(c.rgb, vec3(0.92));
""" + out[b:]
    out = out.replace("vec3 albedo = c.rgb * uTone;", "vec3 albedo = c.rgb * uTone;", 1)
    out = re.sub(r"    if \(uGround == 1\) albedo \*= 1\.0 \+ 0\.10.*\n", "", out)
    out = out.replace("uSmooth", "gloss").replace("uniform float gloss, uMetal", "uniform float uSmooth, uMetal").replace("vec3 o = diff * E + env", "E *= open; env *= open; vec3 o = diff * E + env")
    return out.replace("o += texture(uEmissionTex, vUv).rgb * uEmission;", "").replace("oColor = vec4(o, cover);", "oColor = vec4(o, cover1);")


def put(r, p, source, e, prog):
    """Sets what IW/Earth needs beside the bench's own uniforms."""
    pr = e.get("props") or {}
    if prog is not None:                    # shadow and depth: the whole strip, as the game's fallback pass
        r.put(p, "uCutout", 0)
        return
    t = e.get("tiling") or [1, 1]
    r.put(p, "uTile", (float(t[0]), float(t[1]), 0.0, 0.0))
    r.put(p, "uRect", tuple(float(v) for v in pr.get("_TownRect", (-90, -95, 512, 256))))
    r.put(p, "uHasSecond", int("_EARTH_SECOND" in (e.get("keywords") or ())))
    for k, d in FLOATS.items():
        r.put(p, k, float(pr.get(k, d)))
    for k, d in COLOURS.items():
        r.put(p, k, tuple(float(v) for v in (list(pr.get(k, d)) + [1.0])[:4]))
    for k, (unit, d) in PICTURES.items():
        (r.texture(source, pr.get(k)) or r.colour(*d)).use(unit)
        r.put(p, k, unit)
