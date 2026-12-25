// Assets/Iwatsuki/Shaders/IwInteriorGlass.shader. The mirrored room is one mean colour (no reflection probe in the lab), its lamps are true.
//@ shader IW/InteriorGlass
//@ draw clear
uniform float _Mirror, _Lamps; uniform vec4 _RoomCentre, _RoomHalf, _RoomAxis;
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
vec3 InRoom(vec3 p) { vec3 d = p - _RoomCentre.xyz; return vec3(d.x * _RoomAxis.x - d.z * _RoomAxis.y, d.y, d.x * _RoomAxis.y + d.z * _RoomAxis.x); }
void main()
{
    vec3 n = normalize(vn), v = normalize(-rel); if (dot(n, v) < 0) discard; Light l = fetchLight(n); float omr = DIEL.a * (1 - _Metallic), a = _Color.a; bool inside = all(lessThan(abs(InRoom(wp + n * 0.15)), _RoomHalf.xyz));
    vec3 gs = inside ? roomCol * _Mirror + _Lamps * RoomLamps(wp, n, v, _Glossiness) : probe(n, v, _Glossiness);
    vec3 c = brdf1(_Color.rgb * omr * a, mix(DIEL.rgb, _Color.rgb, _Metallic), omr, _Glossiness, n, v, sunDir, sunCol * l.sun, baked(l, n, n), gs); frag = vec4(c, 1 - omr + a * omr);
}
