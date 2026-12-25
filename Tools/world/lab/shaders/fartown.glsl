// Assets/Iwatsuki/Shaders/IwFarTown.shader: the far town, one picture, the rest in the vertex colour
//@ shader Iwatsuki/Far Town
//@ cutout never
//@ textures full
uniform float _LampGain, _StreetGain, _GlassGloss, _Mottle, _Streak, _Across, _Night;
float Number(float code) { return code - 32 * floor(code / 32); }
vec3 Hue(float k)
{
    vec3 h = k < 0.5 ? vec3(1.0, 0.86, 0.62) : k < 1.5 ? vec3(1.0, 0.76, 0.46) : k < 2.5 ? vec3(0.92, 0.60, 0.32) : vec3(1.0, 0.97, 0.88);
    vec3 g = k < 4.5 ? vec3(0.86, 0.95, 1.0) : k < 5.5 ? vec3(0.34, 0.46, 0.80) : k < 6.5 ? vec3(1.0, 0.60, 0.46) : vec3(0.80, 0.92, 0.55); return k < 3.5 ? h : g;
}
void main()
{
    vec4 c = texture(_MainTex, uv); float paint = saturate(c.a * 2 - 1), glass = saturate(1 - c.a * 2); vec3 alb = c.rgb * mix(vec3(1), vc.rgb, paint) * _Color.rgb, light = vec3(0), ng = normalize(vn), n = ng, v = normalize(rel); float code = floor(vc.a * 255 + 0.5), mirror = 0; bool window = code > 127.5; Light l = fetchLight(ng);
    if (window)
    {
        float k = code - 128, state = floor(k / 32), num = Number(k), rr = Number(code); n = normalize(ng + 0.022 * vec3(sin(rr * 2.4), sin(rr * 4.1 + 1), sin(rr * 5.3 + 2))); bool on = _Night > 0.5 ? state > 1.5 : state - 2 * floor(state / 2) > 0.5;
        float step8 = floor(num / 8), strength = 0.16 + 0.10 * step8 * (1 + step8); if (on) light = texture(_EmissionMap, uv).rgb * Hue(num - 8 * step8) * (strength * _LampGain);
        vec3 r = reflect(v, n), opp = wp + r * (_Across / max(dot(r, n), 0.08)); vec2 hs = opp.xz / 8.7, hk = floor(hs); float h = fract(sin(dot(hk, vec2(12.9898, 78.233))) * 437.585);
        float roof = 5.0 + 3.2 * h + (fract(h * 7.3) > 0.45 ? 1.5 * (1 - abs(2 * (hs.x - hk.x) - 1)) : 0.0), open = smoothstep(-0.03 * _Across, 0.03 * _Across, opp.y - roof), share = 0.45 + 0.75 * fract(num * 0.379) + (num > 28.5 ? 0.9 : 0.0);
        mirror = glass * min(share * mix(0.35, 1.0, open), 1 / max(mirrorShare(saturate(-dot(v, n))), 0.01));
    }
    else
    {
        float flatness = step(0.35, abs(ng.y)); vec2 q = mix(vec2(uv.x * 64 + dot(wp.xz, vec2(0.13, 0.17)), wp.y), wp.xz, flatness);
        vec3 a = texture(_TownNoise, q * 0.071).rgb; float b = texture(_TownNoise, q * 0.31 + 0.37).r, run = texture(_TownNoise, q * vec2(0.16, 0.10)).b * (1 - flatness);
        alb *= (1 + _Mottle * (1.2 * a.r + 0.8 * b - 1)) * (1 - _Streak * (run - 0.14)); float lamp = vc.a * 2.008; light = alb * vec3(1.0, 0.93, 0.78) * (lamp * lamp * _StreetGain);
    }
    float smoo = window ? mix(0.22, _GlassGloss, glass) : _Glossiness; vec3 gd = baked(l, n, ng);
    frag = mirrored(standard(alb, _Metallic, smoo, n, -v, l, gd), 1, n, -v, smoo, mirror, gd, vec3(1)); frag.rgb += light * _EmissionColor;
}
