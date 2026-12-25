// Assets/Iwatsuki/Shaders/IwInterior.shader with IwRoomLamps.cginc: rooms lit by baked lamps. Lamp table (_IwLampPos ...), roomCol (colour of the room in a rough mirror) come from
// a driver that knows the room; without one _IwLampCount = 0 and roomCol = 0, and what is left is vertex colour, _GlossVary, the highlight of the baked light and velvet.
//@ shader IW/Interior
//@ keyword _LAMPS LAMPS
//@ keyword _SHEEN SHEEN
//@ keyword _WEAR WEAR
uniform sampler2D _WearMap; uniform vec4 _RoomAxis, _WearRect, _WearHow;
uniform float _GlossVary, _GlossMiddle, _BakedSpec, _Mirror, _MirrorFullAt, _Lamps, _Sheen; uniform vec4 _SheenColor; uniform vec3 roomCol;
uniform vec4 _IwLampPos[40], _IwLampAxis[40], _IwLampColor[40], _IwLampBox[40]; uniform vec4 _IwLampFrame; uniform float _IwLampCount;
vec3 roomLamps(vec3 p, vec3 n, vec3 v, float smoothness)
{
    vec2 q = p.xz - _IwLampFrame.xy; q = vec2(q.x * _IwLampFrame.z + q.y * _IwLampFrame.w, q.x * _IwLampFrame.w - q.y * _IwLampFrame.z);
    float rough = max(1 - smoothness, 0.05); rough *= rough; vec3 nx = dFdx(n), ny = dFdy(n); float a2 = min(rough * rough + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.12), 1); vec3 r = reflect(-v, n), sum = vec3(0);
    for (int i = 0; i < int(_IwLampCount); i++)
    {
        vec4 box = _IwLampBox[i]; if (q.x < box.x || q.y < box.y || q.x > box.z || q.y > box.w) continue;
        vec3 l = _IwLampPos[i].xyz - p, tube = _IwLampAxis[i].xyz; float radius = _IwLampPos[i].w, tt = dot(tube, tube), up = dot(r, tube), along = clamp((dot(r, l) * up - dot(l, tube)) / max(tt - up * up, 1e-4), -1, 1); l += tube * along;
        vec3 off = dot(l, r) * r - l, c = l + off * saturate(radius * inversesqrt(max(dot(off, off), 1e-8))); float d2 = max(dot(c, c), 1e-4); c *= inversesqrt(d2); float nl = dot(n, c); if (nl <= 0) continue;
        float nh = saturate(dot(n, normalize(c + v))), lobe = a2 / (nh * nh * (a2 - 1) + 1), size = radius * inversesqrt(radius * radius + 4 * a2 * d2); size = tt > 0 ? sqrt(size) : size;
        float can = _IwLampAxis[i].w; can = can < -0.5 ? 1.0 : saturate((c.y - can) / (1.02 - can) * 4); vec3 one = _IwLampColor[i].rgb * (lobe * size * can * saturate(nl * 12)); sum += one * one;
    }
    return min(sqrt(sum), vec3(6)) * saturate((smoothness - 0.3) * 3.5);
}
void main()
{
    vec4 t = texture(_MainTex, uv), c = t * _Color;
#ifdef CUTOUT
    if (c.a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng);
    vec3 alb = min(c.rgb * vc.rgb, vec3(0.95)); float smoo = _GlossVary > 0 ? clamp(_Glossiness + _GlossVary * (dot(t.rgb, vec3(0.3, 0.59, 0.11)) - _GlossMiddle), 0.05, 0.96) : _Glossiness;
#ifdef WEAR
    vec2 at = wp.xz - _WearRect.xy; vec3 wear = texture(_WearMap, vec2(dot(at, vec2(_RoomAxis.x, -_RoomAxis.y)), -dot(at, _RoomAxis.yx)) * _WearRect.zw).rgb;
    alb = min(alb * (1 + wear.b * _WearHow.z), vec3(0.95)) * mix(vec3(1), vec3(0.36, 0.31, 0.25), wear.r * _WearHow.x); smoo *= 1 - saturate(wear.g * _WearHow.y + wear.r * 0.35);
#endif
    vec3 gd = baked(l, n, ng), gm = toGamma(l.lin); float lit = saturate(dot(gd, vec3(0.3, 0.59, 0.11)) / _MirrorFullAt);
    float omr = DIEL.a * (1 - _Metallic); vec3 spec = mix(DIEL.rgb, alb, _Metallic);
    vec3 gs = roomCol * _Mirror * lit; vec3 dir = l.dir; float sq = dot(dir, dir), un = inversesqrt(max(sq, 1e-6)), focus = saturate(sq * un); vec3 L = dir * un, h = normalize(L + v);
    float rough = max(1 - smoo, 0.12); rough = mix(saturate(rough + 0.35), rough, focus); rough *= rough; float nh = saturate(dot(n, h)), lh = saturate(dot(L, h));
    float sp = rough * inversesqrt(max(0.1, lh * lh) * (rough * 4 + 2)) / (nh * nh * (rough * rough - 1) + 1.00001);
    gs += _BakedSpec * min(sp, 6) * saturate(dot(n, L)) * focus * gm;
#ifdef LAMPS
    gs += _Lamps * (0.25 + 0.75 * lit) * roomLamps(wp, n, v, smoo);
#endif
    float pr = 1 - smoo, r = max(pr * pr, 0.002), sr = 1 - 0.28 * r * pr, g = saturate(smoo + (1 - omr)); vec3 o = alb * omr * gd + sr * gs * mix(spec, vec3(g), pow5(1 - abs(dot(n, v))));
#ifdef SHEEN
    float rim = 1 - saturate(dot(n, v)); rim = rim * rim * rim; o += _Sheen * rim * _SheenColor.rgb * alb * gd;
#endif
    frag = vec4(o + emission() * vc.rgb, 1);
}
