// Assets/Iwatsuki/Shaders/IwTown.shader
//@ shader IW/Town
//@ keyword _TOWN_WALL WALL
//@ keyword _TOWN_ASPHALT ASPHALT
//@ keyword _TOWN_PAINT PAINT
uniform vec4 _DustColor, _MossColor, _FadeColor, _TownRect; uniform float _Tone, _Mottle, _Dust, _Moss, _Crack, _Fade, _Gloss, _SkySheen, _Streak, _SplashHeight;
float lobe(vec3 n, vec3 l, vec3 v, float r) { vec3 h = normalize(l + v); float nh = saturate(dot(n, h)); return r / (max(0.32, saturate(dot(l, h))) * (1.5 + r) * (nh * nh * (r * r - 1) + 1.00001)); }
void main()
{
    vec4 c = texture(_MainTex, uv) * _Color;
#ifdef CUTOUT
    if (c.a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); float gloss = _Glossiness;
#ifdef WALL
    vec2 flat2 = ng.xz / max(length(ng.xz), 0.001); float along = dot(wp.xz, vec2(-flat2.y, flat2.x)), upright = saturate(1.6 - 2.0 * abs(ng.y)); vec2 pm = (wp.xz - flat2 * 0.35 - _TownRect.xy) / _TownRect.zw;
    vec2 q = vec2(along, wp.y); vec4 plot = texture(_TownMap, clamp(pm, 0.0, 1.0)), a = texture(_TownNoise, q * 0.31); float cloud = texture(_TownNoise, q * 0.071 + plot.ga).r, run = texture(_TownNoise, q * vec2(0.16, 0.115) + vec2(plot.r * 7.0, plot.a)).b;
    c.rgb *= (1 + _Tone * (plot.r * 2 - 1)) * (1 + _Mottle * (0.6 * a.r + 0.8 * cloud - 0.7)) * (1 - _Streak * plot.a * upright * (run - 0.14));
    float high = wp.y / _SplashHeight, splash = saturate(1 - high / (0.35 + 1.1 * a.r)); splash = splash * splash * (0.55 + 0.9 * a.g) * upright * (0.35 + 0.65 * plot.g);
    c.rgb *= mix(vec3(1), _DustColor.rgb * 0.95, saturate(splash * _Dust * 1.05));
    float damp = saturate(dot(vec4(plot.b, a.rg, cloud), vec4(1.7, 0.68, 0.85, 2.89)) - 3.145 - min(high * 1.889, 2.295)) * upright; c.rgb = mix(c.rgb, _MossColor.rgb * (0.75 + 0.5 * a.g), damp * _Moss);
    frag = vec4(standard(min(c.rgb, 0.92), _Metallic, gloss, n, v, l, baked(l, n, ng)) + emission(), 1);
#else
    vec2 zw = wp.xz * 0.37; vec4 w = texture(_TownMap, clamp((wp.xz - _TownRect.xy) / _TownRect.zw, 0.0, 1.0)); vec3 m = texture(_TownNoise, zw.yx * (0.059 / 0.37) + 0.37).rgb; vec4 a = texture(_TownNoise, zw); m.gb = a.rg; float tone = w.r * 2 - 1;
    c.rgb *= max(1 + _Tone * tone, 0.3) * (1 + _Mottle * (dot(m, vec3(0.8, 0.7, 0.3)) - 0.9));
#ifdef ASPHALT
    c.rgb *= 1 - _Crack * saturate(a.a * 1.6 * saturate(w.r * 6.0 - 2.95 + m.r * 0.6));
#endif
#ifdef PAINT
    float gone = saturate(dot(vec3(m.rg, w.a), vec3(0.35, 0.35, 0.9)) + _Fade - 1.0);
#ifdef CUTOUT
    float hold = c.a * 2 - 1;
#else
    float hold = c.a;
#endif
    gone = saturate(gone + (4 - 8 * hold) * gone * (1 - gone)); c.rgb = mix(c.rgb, _FadeColor.rgb * max(1 + 1.6 * tone, 0.3), gone);
#endif
    float moss = saturate(dot(vec3(w.b, m.gb), vec3(3.25, 1.04, 1.56)) - 2.236) * _Moss; c.rgb = mix(c.rgb, _MossColor.rgb * (0.65 + 0.7 * m.b), moss);
    float dust = saturate(dot(vec3(w.g, m.gb), vec3(3.78, 0.98, 1.82)) - 2.66) * _Dust; c.rgb = mix(c.rgb, _DustColor.rgb * (dot(m.rb, vec2(0.14, 0.42)) + 0.72), dust);
#ifdef ASPHALT
    gloss += _Gloss * w.a * (0.6 + 0.9 * c.a);
#else
    gloss += _Gloss * w.a;
#endif
    gloss = saturate(gloss - 0.08 * dust);
    vec3 d = rel; d.y = abs(d.y) + 0.06 * length(d.xz); vec3 Sky = refl(d, 0.62 * _IwSkyMirror.z) * (_IwSkyMirror.x * _SkySheen / max(_IwSkyMirror.y, 1e-3));
#if defined(ASPHALT) || defined(PAINT)
    Sky *= 0.06 + 0.50 * gloss;
#else
    Sky *= 0.03 + 0.24 * gloss;
#endif
    vec3 alb = min(c.rgb, 0.92), diff = alb * DIEL.a, gd = baked(l, n, ng); float nv = 1 - saturate(dot(n, v)), rough = 1 - gloss, graze = nv * nv; graze *= graze;
    vec3 gs = Sky * (graze * min(gd.g, _IwSkyMirror.y)); float dl = length(l.dir); vec3 to = l.dir / max(dl, 1e-3); float directed = saturate(dot(n, l.dir) / max(0.5 + 0.5 * dot(ng, l.dir), 1e-2));
    gs += gd * (0.166 * directed * lobe(n, to, v, rough * rough)); gd *= 1 - 0.24 * directed;
    if (reflProbe > 0) gs += probe(n, v, gloss) * ((1 - 0.28 * rough * rough * rough) * mix(DIEL.r, saturate(gloss + 0.22), graze));
    float r = rough; vec3 s = (diff + DIEL.r * lobe(n, sunDir, v, r * r)) * sunCol * l.sun * saturate(dot(n, sunDir)); frag = vec4(s + gd * diff + gs + emission(), 1);
#endif
}
