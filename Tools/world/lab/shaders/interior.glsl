// Assets/Iwatsuki/Shaders/IwInterior.shader. The lab has no reflection probe of the room: the mirrored room is one mean colour here.
//@ shader IW/Interior
//@ keyword _LAMPS LAMPS
//@ keyword _SHEEN SHEEN
uniform float _GlossVary, _GlossMiddle, _BakedSpec, _Mirror, _MirrorFullAt, _Sheen, _Lamps; uniform vec4 _SheenColor;
// IwRoomLamps.cginc: the lamps of the café in polished things. gl.py fills _IwLamp... and roomCol (what a rough mirror shows of the room) when the camera is near the café
uniform vec3 roomCol; uniform float _IwLampCount; uniform vec4 _IwLampFrame, _IwLampPos[40], _IwLampAxis[40], _IwLampColor[40], _IwLampBox[40];
vec3 RoomLamps(vec3 p, vec3 n, vec3 v, float smoo)
{
    vec2 q = p.xz - _IwLampFrame.xy; q = vec2(q.x * _IwLampFrame.z + q.y * _IwLampFrame.w, q.x * _IwLampFrame.w - q.y * _IwLampFrame.z); float rough = max(1 - smoo, 0.05); rough *= rough; vec3 nx = dFdx(n), ny = dFdy(n);
    float a2 = min(rough * rough + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.12), 1); vec3 r = reflect(-v, n), sum = vec3(0);
    for (int i = 0; i < int(_IwLampCount); i++)
    {
        vec4 box = _IwLampBox[i]; if (q.x < box.x || q.y < box.y || q.x > box.z || q.y > box.w) continue; vec3 l = _IwLampPos[i].xyz - p, tube = _IwLampAxis[i].xyz; float radius = _IwLampPos[i].w, tt = dot(tube, tube), up = dot(r, tube);
        l += tube * clamp((dot(r, l) * up - dot(l, tube)) / max(tt - up * up, 1e-4), -1, 1); vec3 off = dot(l, r) * r - l, c = l + off * saturate(radius * inversesqrt(max(dot(off, off), 1e-8))); float d2 = max(dot(c, c), 1e-4); c *= inversesqrt(d2); float nl = dot(n, c); if (nl <= 0) continue;
        float nh = saturate(dot(n, normalize(c + v))), lobe = a2 / (nh * nh * (a2 - 1) + 1), size = radius * inversesqrt(radius * radius + 4 * a2 * d2); size = tt > 0 ? sqrt(size) : size; float can = _IwLampAxis[i].w; can = can < -0.5 ? 1 : saturate((c.y - can) / (1.02 - can) * 4);
        vec3 one = _IwLampColor[i].rgb * (lobe * size * can * saturate(nl * 12)); sum += one * one;
    }
    return min(sqrt(sum), 6) * saturate((smoo - 0.3) * 3.5);
}
void main()
{
    vec4 t = texture(_MainTex, uv), c = t * _Color;
#ifdef CUTOUT
    if (c.a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); vec3 alb = min(c.rgb * vc.rgb, 0.95), gd = baked(l, n, ng); float smoo = _GlossVary > 0 ? clamp(_Glossiness + _GlossVary * (dot(t.rgb, vec3(0.3, 0.59, 0.11)) - _GlossMiddle), 0.05, 0.96) : _Glossiness;
    float lit = saturate(dot(gd, vec3(0.3, 0.59, 0.11)) / _MirrorFullAt); vec3 gs = roomCol * (_Mirror * lit);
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
