// Assets/Iwatsuki/Shaders/IwInterior.shader. The lab has no reflection probe of the room: the mirrored room is one mean colour here.
//@ shader IW/Interior
//@ keyword _LAMPS LAMPS
//@ keyword _SHEEN SHEEN
uniform float _GlossVary, _GlossMiddle, _BakedSpec, _Mirror, _MirrorFullAt, _Sheen, _Lamps; uniform vec4 _SheenColor;
void main()
{
    vec4 t = texture(_MainTex, uv), c = t * _Color;
#ifdef CUTOUT
    if (c.a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); vec3 alb = min(c.rgb * vc.rgb, 0.95), gd = baked(l, n, ng); float smoo = _GlossVary > 0 ? clamp(_Glossiness + _GlossVary * (dot(t.rgb, vec3(0.3, 0.59, 0.11)) - _GlossMiddle), 0.05, 0.96) : _Glossiness;
    float lit = saturate(dot(gd, vec3(0.3, 0.59, 0.11)) / _MirrorFullAt); vec3 gs = vec3(0.13, 0.095, 0.065) * (_Mirror * lit);
    vec3 dir = l.dir; float sq = dot(dir, dir), unit = inversesqrt(max(sq, 1e-6)), focus = saturate(sq * unit); vec3 to = dir * unit, h = normalize(to + v); float rough = max(1 - smoo, 0.12); rough = mix(saturate(rough + 0.35), rough, focus); rough *= rough;
    float nh = saturate(dot(n, h)), lh = saturate(dot(to, h)), spec = rough * inversesqrt(max(0.1, lh * lh) * (rough * 4 + 2)) / (nh * nh * (rough * rough - 1) + 1.00001); gs += _BakedSpec * min(spec, 6) * saturate(dot(n, to)) * focus * toGamma(l.lin);
#ifdef LAMPS
    gs += _Lamps * (0.25 + 0.75 * lit) * RoomLamps(wp, n, v, smoo);
#endif
    float omr = DIEL.a * (1 - _Metallic); vec3 o = brdf1(alb * omr, mix(DIEL.rgb, alb, _Metallic), omr, smoo, n, v, sunDir, sunCol * l.sun, gd, gs);
#ifdef SHEEN
    float rim = 1 - saturate(dot(n, v)); rim = rim * rim * rim; o += _Sheen * rim * _SheenColor.rgb * alb * (gd + sunCol * l.sun * saturate(dot(n, sunDir)));
#endif
    frag = vec4(o + emission() * vc.rgb, 1);
}
