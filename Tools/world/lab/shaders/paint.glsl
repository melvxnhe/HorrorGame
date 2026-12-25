// Assets/Iwatsuki/Shaders/IwPaint.shader and IwProp.shader (_Wear > 0), without the lines of the street lamps
//@ shader Iwatsuki/Paint
//@ keyword IW_METAL METAL
//@ shader Iwatsuki/Prop
//@ define PROP
//@ keyword IW_METAL METAL
uniform float _DirtHeight, _Dirt, _Wear, _Foot, _Dust, _Chip, _Rust, _Ao; uniform vec4 _DustColor, _ChipColor;
void main()
{
    vec3 c = texture(_MainTex, uv).rgb * _Color.rgb, ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); float metal = _Metallic, smoo = _Glossiness, mirror = 1, open = 1;
#ifdef PROP
    vec2 q = vec2(wp.x + wp.z * 0.83, wp.y); vec4 a = texture(_TownNoise, q * 0.83), b = texture(_TownNoise, vec2(q.x * 0.61 + 0.37, q.y * 0.27)); open = mix(1.0, vc.r, _Ao); float edge = 1 - vc.g, up = ng.y, level = saturate(up * 1.6 - 0.5), side = saturate(1.2 - 1.6 * abs(up));
    c *= 1 + _Wear * (0.7 * a.g + 0.5 * b.r - 0.62); c *= 1 - _Wear * 0.75 * side * saturate(b.b * 1.5 - 0.35);
    float rust = saturate((a.r * 0.6 + b.g * 0.6 + (1 - open) * 0.35 + edge * 0.35 - 1.15 + _Rust * 0.6) * 5) * step(0.001, _Rust), chip = saturate((edge + a.g * 0.9 - 1.7 + _Chip * 0.45) * 5) * saturate(edge * 3) * step(0.001, _Chip); c = mix(c, _ChipColor.rgb * (0.6 + 0.9 * a.r), max(rust, chip));
    float foot = saturate(1 - max(wp.y, 0) / (_Foot * (0.45 + 1.1 * a.r))); foot *= foot; float dirt = saturate(max(foot * 0.85, level * (0.18 + 0.6 * b.r)) + (1 - open) * 0.35) * _Dust; c = mix(c, _DustColor.rgb * (0.55 + 0.6 * a.g), dirt * 0.8);
    c = max(c * mix(1.0, open, 0.3), 0); float dull = saturate(max(max(rust, chip), dirt)); metal *= 1 - dull; smoo *= (1 - 0.7 * dull) * (0.8 + 0.3 * a.g); mirror = open * (1 - 0.85 * dull);
#else
    if (_Dirt > 0) { vec2 p = uv * vec2(4, 2) + dot(_Color.rgb, vec3(13, 7, 29)); float m = 0.5 + 0.25 * sin(p.x * 6.1 + 2 * sin(p.y * 5.3)) + 0.25 * sin(p.x * 15.7 + 1.7 * sin(p.x * 2.9 + p.y * 4)), t = 1 - max(wp.y, 0) / max(_DirtHeight, 0.01), d = _Dirt * saturate(1.6 * t - 0.6 * m * (1 - t)); c = mix(c, vec3(0.235, 0.21, 0.175), d); metal *= 1 - d; smoo = mix(smoo, 0.25, d); mirror = 1 - 0.85 * d; }
#endif
    vec3 gd = baked(l, n, ng) * open; frag = mirrored(standard(c, metal, saturate(smoo), n, v, l, gd), 1, n, v, saturate(smoo), mirror, gd,
#ifdef METAL
        c); 
#else
        vec3(1));
#endif
    frag.rgb += emission(); frag.a = 1;
}
