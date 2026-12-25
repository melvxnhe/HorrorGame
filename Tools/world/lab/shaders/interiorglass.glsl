// Assets/Iwatsuki/Shaders/IwInteriorGlass.shader. The mirrored room is one mean colour (no reflection probe in the lab), its lamps are true.
//@ shader IW/InteriorGlass
//@ draw clear
uniform float _Mirror, _Lamps; uniform vec4 _RoomCentre, _RoomHalf, _RoomAxis;
vec3 InRoom(vec3 p) { vec3 d = p - _RoomCentre.xyz; return vec3(d.x * _RoomAxis.x - d.z * _RoomAxis.y, d.y, d.x * _RoomAxis.y + d.z * _RoomAxis.x); }
void main()
{
    vec3 n = normalize(vn), v = normalize(-rel); if (dot(n, v) < 0) discard; Light l = fetchLight(n); float omr = DIEL.a * (1 - _Metallic), a = _Color.a; bool inside = all(lessThan(abs(InRoom(wp + n * 0.15)), _RoomHalf.xyz));
    vec3 gs = inside ? vec3(0.13, 0.095, 0.065) * _Mirror + _Lamps * RoomLamps(wp, n, v, _Glossiness) : probe(n, v, _Glossiness);
    vec3 c = brdf1(_Color.rgb * omr * a, mix(DIEL.rgb, _Color.rgb, _Metallic), omr, _Glossiness, n, v, sunDir, sunCol * l.sun, baked(l, n, n), gs); frag = vec4(c, 1 - omr + a * omr);
}
