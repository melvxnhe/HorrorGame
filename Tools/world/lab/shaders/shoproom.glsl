// Assets/Iwatsuki/Shaders/IwShopRoom.shader: its own light, plus the sun at run time
//@ shader Iwatsuki/Shop Room
//@ cutout never
//@ textures full
uniform float _Light; uniform vec4 _LampLeft;
void main() { vec4 a = texture(_MainTex, uv) * _Color; vec3 n = normalize(vn), v = normalize(-rel); Light l = fetchLight(n); frag = vec4(standard(a.rgb, _Metallic, _Glossiness, n, v, l, vec3(0)) + a.rgb * (vc.rgb * _Light + vc.a * _LampLeft.rgb), 1); }
