// Assets/Iwatsuki/Shaders/IwWindow.shader (IW_ROOM, IW_SHOP, IW_HALL) and LightingIwMirror
//@ shader Iwatsuki/Window
//@ keyword IW_ROOM PANE
//@ keyword IW_SHOP SHOP
//@ keyword IW_HALL HALL
//@ textures full
uniform vec4 _Panes, _ShopPic; uniform float _Tilt, _RoomGain, _Within, _Across;
#ifdef PANE
// ---- generated from IwWindowRooms.cginc by ../port_windows.py: do not edit here
vec4 tex2Dlod(sampler2D s, vec4 c) { return textureLod(s, c.xy, c.w); }
#define tex2Dgrad textureGrad
uniform sampler2D _RoomTex;       // 4 x 4 rooms, each seen from its open front (textures/win_rooms.py): back wall 0.62 of the picture
uniform sampler2D _ClothTex;      // 4 x 2 cloths (textures/win_cloth.py): r = light from the front, g = light through it, b = print and threads, a = how much it covers
uniform sampler2D _ThingTex;      // 4 x 4 things of 0.8 x 0.5 m (textures/win_sill.py)
uniform sampler2D _StreetTex;     // the other side of a street, 40 x 10 m (textures/win_street.py): upper float by day, a = something stands there; lower float its lit windows and porch lamps

struct IwLook
{
    vec3 body;           // colour in the light of the street
    vec3 glow;           // light of the room, 1 = its lamp
    float sharp;           // 1 clear glass, 0 frosted
    float mirror;          // share of the mirror that is left (screens, blinds, open windows)
};

const vec3 IW_CLOTH[8] = vec3[8]( vec3(0.84, 0.80, 0.70), vec3(0.74, 0.65, 0.52), vec3(0.50, 0.38, 0.29), vec3(0.54, 0.60, 0.44),
                                   vec3(0.47, 0.56, 0.66), vec3(0.77, 0.58, 0.55), vec3(0.63, 0.63, 0.62), vec3(0.30, 0.34, 0.45) );
// mean light of a lit window by its cloth: what the light bake and the light on the wall round it take (window: FLAT in bldg/windows.py is the same row)
const float IW_FLAT[16] = float[16]( 1.00, 0.92, 0.95, 0.88, 0.62, 1.00, 0.80, 0.90, 0.90, 1.05, 0.85, 1.20, 1.15, 1.15, 0.95, 1.05 );

vec3 Pow3(vec3 c, float e) { return pow(max(c, vec3(0.0, 0.0, 0.0)), vec3(e, e, e)); }
// 0-1 from the place of a window; a slow wave instead of a hash, so rounding cannot make a window flicker between two choices
float Wave01(vec3 c, vec3 k, float ph) { return 0.5 + 0.5 * sin(dot(c, k) + ph); }
// 1 between a and b, edges soft over one pixel (f = metres per pixel)
float Between(float x, float a, float b, float f) { return saturate((x - a) / f + 0.5) * saturate((b - x) / f + 0.5); }

void Lay(inout IwLook o, vec3 front, vec3 through, float a) { o.body = mix(o.body, front, a); o.glow = mix(o.glow, through, a); }

// The room as its picture shows it: the eye's ray meets floor, ceiling or a wall, and the point is looked up where the camera of the picture saw it.
vec3 RoomBehind(vec3 org, vec3 d, vec3 R, float room, float flip, float fp, float dist)
{
    vec3 inv = 1.0 / max(abs(d), vec3(1e-4, 1e-4, 1e-4));
    float tx = (d.x > 0.0 ? R.x - org.x : org.x) * inv.x, ty = (d.y > 0.0 ? R.y - org.y : org.y) * inv.y, tz = R.z * inv.z;
    float t = max(0.0, min(tx, min(ty, tz))); vec3 p = org + d * t;
    float s = 0.62 / (0.62 + 0.38 * saturate(p.z / R.z)); vec2 u = 0.5 + (p.xy / R.xy - 0.5) * s; u.x = flip > 0.5 ? 1.0 - u.x : u.x;
    float lod = clamp(log2(max(fp * (1.0 + t / dist) * 512.0 * s / R.x, 1.0)), 0.0, 5.0), m = 0.004 * exp2(lod);
    vec2 at = (vec2(mod(room, 4.0), 3.0 - floor(room * 0.25)) + clamp(u, m, 1.0 - m)) * 0.25;
    return tex2Dlod(_RoomTex, vec4(at, 0.0, lod)).rgb;
}

// One cell of the cloth picture, repeated sideways; u in cells, gx and gy its steps from pixel to pixel
vec4 ClothAt(float cell, vec2 u, vec2 gx, vec2 gy)
{
    vec2 at = vec2((mod(cell, 4.0) + fract(u.x)) * 0.25, (1.0 - floor(cell * 0.25) + clamp(u.y, 0.006, 0.994)) * 0.5);
    return tex2Dgrad(_ClothTex, at, gx * vec2(0.25, 0.5), gy * vec2(0.25, 0.5));
}

// Place in a cell of 0.5 x 0.5 m that goes on for ever: side by side, and upwards there and back (a cell has no neighbour above it).
vec2 Again(vec2 p)
{
    return vec2(p.x * 2.0, 1.0 - abs(fract(p.y) * 2.0 - 1.0));
}

// A hanging curtain between x0 and x1 metres (soft, slightly waving edges); folds are pressed together where it is drawn aside.
vec4 Hanging(float cell, vec2 p, float x0, float x1, float width, float height, vec2 gx, vec2 gy, float shift, float fx, inout float a)
{
    float sway = 0.012 * sin(p.y * 4.1 + shift * 9.0) * saturate(1.3 - p.y / height); vec2 k = vec2(1.0 / width, 1.0 / height);
    vec4 t = ClothAt(cell, vec2((p.x - x0) * k.x + shift, p.y * k.y), gx * k, gy * k); a = Between(p.x, x0 + sway, x1 + sway, max(fx, 0.004)); return t;
}

// q: place on the glass of the whole window (0-1, right and up as seen from the street); S: its size in metres; d: the eye's ray (x right, y up, z into the house);
// c: middle of the window in the world; gx, gy: q x S from pixel to pixel; dist: metres to the eye
IwLook LookIn(vec2 cell, vec2 q, vec2 S, vec3 d, vec3 c, vec2 gx, vec2 gy, float dist, float night, float lit)
{
    IwLook o; float iu = floor(cell.x + 128.5), iv = floor(cell.y + 128.5);
    float room = mod(iu, 16.0), hue = mod(floor(iu / 16.0), 8.0), kind = mod(iv, 16.0), thing = mod(floor(iv / 16.0), 4.0), pane = floor(iv / 64.0);
    float h1 = Wave01(c, vec3(0.61, 0.83, 0.47), 0.3), h2 = Wave01(c, vec3(-0.37, 1.31, 0.71), 1.9), h3 = Wave01(c, vec3(1.13, -0.67, 0.89), 4.2), h4 = Wave01(c, vec3(0.23, 0.31, -0.29), 2.6);
    bool blind = pane > 2.5; vec2 P = q * S, slope = d.xy / d.z; float fx = abs(gx.x) + abs(gy.x), fy = abs(gx.y) + abs(gy.y), fp = max(fx, fy);
    float z0 = blind ? 0.22 : pane > 0.5 ? 0.03 : 0.0;                       // this surface stands so far before the glass
    float zi = z0 + 0.115; vec2 pin = P + slope * zi;                       // the inner face of the wall
    vec3 wall = vec3(0.0, 0.0, 0.0);

    // ------------------------------------------------------------------ the room
    bool frosted = kind > 10.5 && kind < 13.5; float low = kind > 14.5 ? S.y * 0.42 : -1.0;                // 15: the lower part frosted, as in the garden doors of the seventies
    float high = room > 11.5 && room < 13.5 ? 2.6 : 2.4; vec3 R = vec3(max(S.x + 0.9, 3.1 + 1.3 * h1), high, 2.7 + 1.1 * h2);
    float foot = max(0.03, 2.03 - S.y); vec3 org = vec3(clamp(pin.x, 0.0, S.x) + (R.x - S.x) * (0.12 + 0.76 * h3), clamp(foot + pin.y, 0.02, high - 0.02), 0.0);
    vec3 r = RoomBehind(org, d, R, room, fract(h1 * 7.0) > 0.5 ? 1.0 : 0.0, fp, dist); float hot = smoothstep(0.90, 1.0, r.g);
    o.glow = r * (0.74 + 0.36 * h4) * (1.0 + 0.9 * hot); o.body = min(r, vec3(0.55, 0.55, 0.55)) * vec3(0.235, 0.24, 0.25); o.sharp = 1.0; o.mirror = 1.0;
    // light of the ceiling lamp on the plane of the curtains: brightest up in the middle of the room, not in the middle of the window
    vec3 v = vec3(R.x * 0.5 - org.x, high - 0.2 - org.y, R.z * 0.5); float vv = dot(v, v); float lamp = (0.40 + 1.45 * v.z / (vv * sqrt(vv))) * (0.80 + 0.36 * h4);
    // the casing: 11 cm of board between glass and room, seen from the side
    float casing = 1.0 - Between(pin.x, 0.0, S.x, fx) * Between(pin.y, 0.0, S.y, fy); vec3 board = hue > 5.5 || room > 11.5 ? vec3(0.72, 0.71, 0.68) : mix(vec3(0.50, 0.37, 0.24), vec3(0.66, 0.55, 0.40), h2);

    // ------------------------------------------------------------------ cloth, blinds, paper: 5 to 14 cm behind the glass
    vec2 pc = P + slope * (z0 + 0.14), pb = P + slope * (z0 + 0.06); float a = 0.0; vec4 t;
    vec3 cloth = IW_CLOTH[int(hue)], through = Pow3(cloth, 1.35) * 1.12; through = mix(through, dot(through, vec3(0.3, 0.59, 0.11)) * vec3(1.0, 1.0, 1.0), 0.25); float thick = fract(h2 * 5.0) > 0.72 ? 0.16 : 1.0;      // one drape in four lets no light through
    if (kind > 0.5 && kind < 5.5 || kind > 14.5)
    {
        bool lace = kind > 1.5 && (kind < 3.5 || kind > 4.5), shut = kind > 3.5 && kind < 4.5 || lit * night * step(0.34, fract(h3 * 3.0)) > 0.5 && kind < 3.5;      // at ten the drapes of a lit room are drawn
        if (lace)
        {
            float w = 1.55; t = ClothAt(kind > 4.5 && kind < 5.5 ? 1.0 : h1 > 0.72 ? 2.0 : 0.0, vec2(pc.x / w + h2, pc.y / (S.y + 0.03)), gx / vec2(w, S.y), gy / vec2(w, S.y));
            vec3 net = mix(vec3(0.95, 0.95, 0.93), vec3(0.93, 0.88, 0.76), step(0.8, h4)); float cover = t.a * mix(1.0, 0.80, lit);
            Lay(o, net * (t.r * (1.0 + 0.10 * t.b)), net * (t.g * lamp * 0.62), cover);
        }
        float wide = shut ? 0.5 * S.x + 0.004 + 0.02 * h1 : kind > 2.5 && kind < 3.5 ? S.x * (0.34 + 0.2 * h2) : 0.13 + 0.17 * h2 * min(1.0, S.x), other = shut ? 0.5 * S.x + 0.012 * h2 : kind > 2.5 && kind < 3.5 ? 0.10 : 0.11 + 0.15 * h1 * min(1.0, S.x);
        if (kind < 4.5)
        {
            float cellOf = shut || wide > 0.4 ? (h4 > 0.5 ? 3.0 : 4.0) : 5.0, folds = shut || wide > 0.4 ? 0.95 : wide; vec2 e = fract(h3 * 5.0) > 0.5 ? vec2(wide, other) : vec2(other, wide);
            float b1 = 0.0, b2 = 0.0; vec4 t1 = Hanging(cellOf, pc, -0.2, e.x, folds + (cellOf > 4.5 ? 0.2 : 0.0), S.y + 0.04, gx, gy, 0.0, fx, b1), t2 = Hanging(cellOf, pc, S.x - e.y, S.x + 0.2, folds + (cellOf > 4.5 ? 0.2 : 0.0), S.y + 0.04, gx, gy, 0.0, fx, b2);
            t = b2 > b1 ? t2 : t1; a = max(b1, b2); float print = 1.0 - 0.22 * t.b * step(0.55, fract(h4 * 6.0));
            Lay(o, cloth * (t.r * print), through * (t.g * lamp * 0.74 * thick * print), a);
        }
    }
    else if (kind > 5.5 && kind < 7.5)                                        // venetian blind, 25 mm slats; 7: drawn up float way, a little crooked
    {
        float end = kind > 6.5 ? S.y * (0.30 + 0.34 * h2) + (pb.x - S.x * 0.5) * (0.10 * h3 - 0.04) : -1.0, y = pb.y / 0.0235, s = fract(y), wide = fy / 0.0235; float calm = saturate(wide * 1.6 - 0.35);
        float slat = mix(0.70 + 0.30 * s, 0.85, calm), gap = mix(1.0 - Between(s, 0.0, 0.80 + 0.10 * h1, wide + 0.05), 0.14, calm), cord = Between(abs(fract(pb.x / 0.55 + 0.21) - 0.5) * 0.55, -1.0, 0.0022, fx + 0.001);
        vec3 paint = mix(vec3(0.86, 0.86, 0.83), IW_CLOTH[int(hue)], hue > 3.5 && hue < 5.5 ? 0.55 : 0.12); a = saturate((pb.y - end) / max(fy, 0.002) + 0.5);
        Lay(o, paint * (slat * (1.0 - 0.25 * cord)), paint * (lamp * (0.20 + 0.34 * s)), a * (1.0 - gap)); a = Between(pb.y, end - 0.018, end + 0.004, fy); Lay(o, paint * 0.62, paint * (0.10 * lamp), a);
    }
    else if (kind > 7.5 && kind < 8.5)                                        // roller screen
    {
        float end = S.y * (0.10 + 0.42 * h3); vec3 paint = mix(vec3(0.88, 0.87, 0.82), IW_CLOTH[int(hue)], 0.45); a = saturate((pb.y - end) / max(fy, 0.002) + 0.5);
        Lay(o, paint * (0.90 + 0.04 * sin(pb.y * 3.0 + h1 * 6.0)), paint * (lamp * 0.72), a); a = Between(pb.y, end - 0.022, end, fy); Lay(o, paint * 0.70, paint * (0.25 * lamp), a);
    }
    else if (kind > 8.5 && kind < 9.5)                                        // paper screen: two leaves, wooden grid seen against the light
    {
        float leaf = S.x > 1.0 ? S.x * 0.5 : S.x, x = pb.x - leaf * floor(pb.x / leaf), nx = max(2.0, floor(leaf / 0.24 + 0.5)), ny = max(2.0, floor(S.y / 0.27 + 0.5)), gxw = abs(fract(x / leaf * nx + 0.5) - 0.5) * leaf / nx, gyw = abs(fract(pb.y / S.y * ny + 0.5) - 0.5) * S.y / ny;
        float bar = max(Between(gxw, -1.0, 0.0045, fx), Between(gyw, -1.0, 0.0045, fy)), stile = max(1.0 - Between(x, 0.026, leaf - 0.026, fx), 1.0 - Between(pb.y, 0.05, S.y - 0.035, fy)), wood = max(bar, stile);
        vec3 paper = mix(vec3(0.90, 0.88, 0.81), vec3(0.86, 0.79, 0.64), h2 * h2); Lay(o, paper, vec3(1.0, 0.97, 0.88) * (lamp * 0.86), 1.0); Lay(o, vec3(0.52, 0.40, 0.27), vec3(0.20, 0.13, 0.07) * lamp, wood);
    }
    else if (kind > 9.5 && kind < 10.5)                                       // vertical blind, vanes of 10 cm
    {
        float x = pb.x / 0.10, s = fract(x), n = floor(x); float turn = 0.80 + 0.12 * sin(n * 2.4 + h1 * 20.0), calm = saturate(fx / 0.10 * 1.6 - 0.35), gap = mix(Between(s, 0.92 - 0.10 * h2, 1.0, fx / 0.10), 0.10, calm);
        vec3 paint = mix(vec3(0.84, 0.83, 0.78), IW_CLOTH[int(hue)], 0.30); Lay(o, paint * mix(turn * (0.86 + 0.18 * s), 0.85, calm), paint * (lamp * (0.34 + 0.30 * s) * turn), 1.0 - gap);
    }
    else if (kind > 13.5 && kind < 14.5)                                      // short curtain on a rod across the lower float, a frill at the top
    {
        float top = S.y * (0.46 + 0.10 * h2), frill = S.y - 0.20; vec4 t1 = ClothAt(1.0, vec2(pc.x / 0.9 + h1, pc.y / top), gx / vec2(0.9, top), gy / vec2(0.9, top)), t2 = ClothAt(1.0, vec2(pc.x / 0.9, (pc.y - frill) / 0.24), gx / vec2(0.9, 0.24), gy / vec2(0.9, 0.24));
        float up = step(top, pc.y); t = up > 0.5 ? t2 : t1; vec3 print = mix(vec3(0.94, 0.93, 0.89), cloth, 0.55 * t.b); a = max(Between(pc.y, -1.0, top, fy), Between(pc.y, frill + 0.014 * sin(pc.x * 42.0), 9.0, fy)) * min(1.0, t.a + 0.22);
        Lay(o, print * t.r, print * (t.g * lamp * 0.72), a); a = Between(pc.y, top - 0.006, top + 0.008, fy); Lay(o, vec3(0.55, 0.50, 0.42), vec3(0.10, 0.09, 0.07), a);
    }

    // ------------------------------------------------------------------ on the sill, between glass and curtain
    if (thing > 0.5 && !frosted)
    {
        vec2 pt = P + slope * (z0 + 0.07); float group = room < 1.5 || room > 3.5 && room < 5.5 ? 0.0 : room < 3.5 || room > 9.5 && room < 11.5 ? 1.0 : room < 8.5 ? 2.0 : 3.0, big = S.y > 1.5 ? 1.45 : 1.0;
        for (int i = 0; i < 2; i++)
        {
            float place = S.x < 1.3 ? (S.x - 0.8 * big) * 0.5 : i == 0 ? 0.02 + (S.x * 0.5 - 0.8 * big) * h2 : S.x * 0.5 + (S.x * 0.5 - 0.8 * big) * h4, one = group * 4.0 + mod(thing - 1.0 + (i == 0 ? 0.0 : 1.0 + floor(h1 * 1.99)), 4.0);
            vec2 g = (pt - vec2(place, 0.0)) / (vec2(0.8, 0.5) * big); if (i == 1 && (S.x < 1.3 || fract(h3 * 4.0) > 0.55)) continue;
            float in_ = step(abs(g.x - 0.5), 0.49) * step(abs(g.y - 0.49), 0.49); g.x = fract(h2 * 3.0 + i * 0.5) > 0.5 ? 1.0 - g.x : g.x;
            vec4 s = tex2Dgrad(_ThingTex, (vec2(mod(one, 4.0), 3.0 - floor(one * 0.25)) + clamp(g, 0.006, 0.994)) * 0.25, gx / (vec2(3.2, 2.0) * big), gy / (vec2(3.2, 2.0) * big));
            Lay(o, s.rgb, s.rgb * 0.10, s.a * in_);
        }
    }
    // the crescent lock on the meeting stile, 4 cm behind the glass, a finger's breadth of it beside the stile
    if (S.x > 0.85 && S.y > 0.6 && !frosted && pane < 2.5 && (room < 11.5 || room > 13.5))
    {
        vec2 pl = P + slope * (z0 + 0.045) - vec2(S.x * 0.5, S.y > 1.5 ? 0.92 : S.y * 0.44); vec2 k1 = pl / vec2(0.030, 0.040), k2 = (pl - vec2(0.008, 0.040)) / vec2(0.010, 0.034); float lock = saturate((1.0 - min(dot(k1, k1), dot(k2, k2))) * 0.012 / max(fp, 0.0008) + 0.2);
        Lay(o, vec3(0.52, 0.52, 0.50) * (0.75 + 6.0 * pl.y), vec3(0.10, 0.10, 0.10), lock * step(min(dot(k1, k1), dot(k2, k2)), 1.0));
    }
    float deep = saturate(1.0 - 0.5 * abs(slope.x)); Lay(o, board * (0.42 + 0.30 * deep), board * (lamp * 0.62), casing * (frosted ? 0.0 : 1.0));

    // ------------------------------------------------------------------ frosted panes: light without a picture, bottles at the foot as spots
    if (frosted || P.y < low)
    {
        vec4 g = ClothAt(6.0, Again(P), gx / 0.5, gy / 0.5); float grain = kind > 11.5 && kind < 12.5 || low > 0.0 ? g.g : g.r;
        vec3 back = vec3(0.47, 0.51, 0.48) * (0.80 + 0.12 * h1 + 0.10 * P.y / S.y); vec3 lit3 = mix(vec3(1.0, 1.0, 1.0), board * 1.5, 0.12) * (0.52 + 0.55 * lamp);
        if (thing > 0.5)
        {
            vec2 pt = P + slope * (z0 + 0.10), gt = (pt - vec2((S.x - 0.8) * h2, 0.0)) / vec2(0.8, 0.5); float one = 4.0 + mod(thing + floor(h1 * 2.99), 4.0);
            vec4 s = tex2Dlod(_ThingTex, vec4((vec2(mod(one, 4.0), 3.0 - floor(one * 0.25)) + clamp(gt, 0.06, 0.94)) * 0.25, 0.0, 3.6)); float in2 = saturate(s.a * 1.3) * saturate(8.0 - 8.0 * abs(gt.x - 0.5) * 2.0) * saturate((1.0 - gt.y) * 6.0) * step(0.0, gt.y);
            back = mix(back, s.rgb * 0.72 + 0.08, in2 * 0.62); lit3 = mix(lit3, lit3 * (s.rgb * 0.55 + 0.05), in2 * 0.75);
        }
        float side = Between(P.y, -1.0, low > 0.0 ? low : 99.0, fy); Lay(o, back * (0.78 + 0.44 * grain), lit3 * (0.86 + 0.28 * grain), side); o.sharp = mix(o.sharp, 0.0, side); o.mirror = mix(o.mirror, 0.62, side);
        if (kind > 12.5 && kind < 13.5)                                       // wire in the glass, meshes of 5 cm standing on their corners
        {
            vec2 w = vec2(P.x + P.y, P.x - P.y) / 0.0707; w = abs(fract(w) - 0.5) * 0.05; float wire = max(saturate(1.0 - w.x / max(0.0007, fp)), saturate(1.0 - w.y / max(0.0007, fp))) * saturate(0.0011 / max(fp, 0.0011));
            Lay(o, vec3(0.20, 0.20, 0.19), vec3(0.12, 0.12, 0.12), wire * 0.8);
        }
    }

    // ------------------------------------------------------------------ before the glass
    if (blind)
    {
        // reeds on threads: what lies behind shows through at a quarter; beside the glass there is only wall
        float on = Between(P.x + slope.x * z0, 0.0, S.x, fx) * Between(P.y + slope.y * z0, 0.0, S.y, fy); o.body = mix(vec3(0.16, 0.15, 0.14), o.body, on); o.glow *= on;
        t = ClothAt(7.0, Again(P), gx / 0.5, gy / 0.5); vec3 reed = mix(vec3(0.80, 0.68, 0.45), vec3(0.62, 0.52, 0.38), h2);
        vec3 warm = o.glow * 0.30 + vec3(1.0, 0.82, 0.50) * (0.16 * lamp * on * t.g); Lay(o, reed * t.r, warm, t.a); Lay(o, vec3(0.30, 0.22, 0.15), vec3(0.02, 0.015, 0.01), t.b); o.mirror = 0.0; o.sharp = 0.0;
    }
    else if (pane > 0.5)
    {
        // the net: light passes it twice by day, once at night (18 mesh lets two thirds through); older ones are green or grey, newer ones black
        vec3 net = mix(vec3(0.05, 0.05, 0.05), vec3(0.27, 0.30, 0.27), step(0.45, h1)); float slack = 1.0 + 0.05 * sin(P.x * 7.0 + h2 * 9.0) * sin(P.y * 5.0 + h3 * 9.0);
        o.body = o.body * 0.74 + net * (0.34 * slack); o.glow *= 0.80; o.mirror *= pane > 1.5 ? 0.0 : 0.66;
    }
    return o;
}

// What a pane mirrors besides the sky: the other side of the street (metres to it: across) as the picture _StreetTex shows it, and the wires before the sky. rgb = what stands there,
// a = share of open sky. It stands where the mirrored ray meets a plane, so it slides along the glass as one walks. day, night: 1 in that scene, both 0 = dusk.
vec4 FacingRow(vec3 w, vec3 r, vec3 t1, vec3 n1, float across, float fp, float dist, float day, float night)
{
    float lean = max(-dot(r, n1), 0.06), away = across / lean; vec3 h = w + r * away; float f = max(fp * (1.0 + away / dist) / sqrt(lean), 0.002), row = floor(dot(w, n1) / 7.0 + 0.31), u = dot(h, t1) / 40.0 + 0.37 * row, v = (h.y + 0.4) * 0.1;
    float lod = clamp(log2(f * 51.2), 0.0, 6.0), m = 0.0012 * exp2(lod), at = clamp(v, m, 1.0 - m) * 0.5; vec4 s = tex2Dlod(_StreetTex, vec4(u, 0.5 + at, 0.0, lod)); vec3 lamps = tex2Dlod(_StreetTex, vec4(u, at, 0.0, lod)).rgb;
    float house = floor(fract(u) * 5.0 + 0.04) + 3.0 * row; float on = step(night > 0.5 ? 0.62 : 0.25, fract(sin(house * 12.9898 + 4.1) * 437.585)), open = 1.0 - s.a * saturate((1.0 - v) * 40.0);
    vec3 col = day > 0.5 ? s.rgb * 0.92 : s.rgb * mix(vec3(0.19, 0.16, 0.16), vec3(0.045, 0.05, 0.06), night) + lamps * (on * mix(0.64, 0.56, night));
    float half_ = across * 0.55 / max(-dot(r, n1), 0.06), y = w.y + r.y * half_, z = dot(w + r * half_, t1), fw = max(fp * (1.0 + half_ / dist), 0.004), sag = 0.35 * cos(z * 0.19);
    float wire = max(saturate(1.0 - abs(y - 6.1 + sag) / (0.02 + fw)) * saturate(0.03 / fw), max(saturate(1.0 - abs(y - 6.35 + sag * 0.9) / (0.012 + fw)) * saturate(0.016 / fw), saturate(1.0 - abs(y - 7.4 + sag * 0.7) / (0.014 + fw)) * saturate(0.02 / fw)));
    open *= 1.0 - 0.75 * wire; return vec4(col, open);
}

// share of the light a pane throws back (x: one minus the cosine of the angle; g: head on, 0.08 for one pane, 0.15 for two), as a factor on Gamma values
float GlassShare(float x, float g) { return pow(g + (1.0 - g) * pow(x, 3.8), 0.4545); }

// How a pane hangs: slope of its normal to the right and up. Every sash is tilted a little differently (tilt: degrees), sealed double panes are sucked in or blown out by the weather
// (their mirror pictures pinch in the middle of the pane), older glass has slow waves. Far away, where a pane is a few pixels, it hangs straight: no sparkle.
vec2 PaneBend(vec2 q, vec2 S, vec3 c, vec3 t1, float fp, float tilt)
{
    float two = S.x > 0.85 ? 2.0 : 1.0, leaf = min(floor(q.x * two), two - 1.0); vec2 w = vec2(S.x / two, S.y), e = vec2(q.x * two - leaf, q.y) - 0.5; vec3 at = c + t1 * ((leaf - 0.5) * w.x * (two - 1.0)); float near_ = saturate(2.0 - fp * 22.0);
    vec2 hang = vec2(sin(dot(at, vec3(2.1, 5.3, 1.7))), sin(dot(at, vec3(1.3, -3.7, 2.9)))) * (tilt * 0.01745), bow = e * (0.022 * sin(dot(at, vec3(1.9, 2.7, -1.3))));
    vec2 wave = vec2(0.0011 * sin(q.y * S.y * 13.0 + at.x * 5.0), 0.0016 * sin(q.y * S.y * 21.0 + at.z * 3.0 + q.x * 2.0)); return (hang + bow + wave) * near_;
}

// the lamp of the street in the glass at dusk and at night: baked = light on the pane, to = main direction it comes from (length: how much of it), r = mirrored ray.
// The lamp is a flat box, float a metre long and a hand high, some eight metres away, with a little haze round it.
vec3 PaneLamp(vec3 baked, vec3 to, vec3 r)
{
    float len = length(to); vec3 e = r - to / max(len, 1e-3); float side = sqrt(max(dot(e, e) - e.y * e.y, 0.0)); float spot = smoothstep(0.044, 0.030, side) * smoothstep(0.0115, 0.0060, abs(e.y)) + 0.10 * exp(-dot(e, e) * 900.0);
    float luma = dot(baked, vec3(0.299, 0.587, 0.114)); return baked / max(luma, 1e-3) * (spot * step(0.0, dot(r, to)) * saturate(len * 2.2 - 0.5) * saturate(luma * 7.0 - 0.15) * 2.4);
}
// ---- end of the generated part
uniform vec4 _TintA, _TintB; uniform float _Glass;
void main()          // surf (IW_ROOM), LightingIwPane and LightingIwPane_GI of IwWindow.shader; uv = place on the glass, uv1 = recipe (vertex part of shaders.glsl)
{
    vec2 cell = floor(uv1 + 0.5), q = uv; vec4 tint = (cell.x + 128 > 127.5 ? _TintB : _TintA) * vec4(_EmissionColor, 1); vec2 ax = dFdx(q), ay = dFdy(q); vec3 T, B; frame(T, B); vec2 S = floor(vec2(length(T), length(B)) * 40 + 0.5) / 40;
    vec3 t1 = normalize(T), b1 = normalize(B), n1 = normalize(cross(t1, b1)), v = normalize(rel), c = wp + T * (0.5 - q.x) + B * (0.5 - q.y), ng = normalize(vn); if (dot(v, n1) < 0) n1 = -n1; float day = saturate(_IwSkyMirror.y * 20 - 2.5);
    vec3 d = vec3(dot(v, t1), dot(v, b1), max(dot(v, n1), 0.02)); vec2 gx = ax * S, gy = ay * S; float dist = length(rel), fp = max(length(gx), length(gy)), lit = saturate(dot(_EmissionColor, vec3(1)) * 4);
    IwLook w = LookIn(cell, q, S, d, c, gx, gy, dist, _IwSkyMirror.w, lit); vec2 hang = PaneBend(q, S, c, t1, fp, _Tilt); vec3 n = normalize(-n1 + (t1 * hang.x + b1 * hang.y) * w.sharp), r = reflect(v, normalize(-n1 + t1 * hang.x + b1 * hang.y));
    float smoo = mix(0.35, _Glossiness, w.sharp); vec3 glow = w.glow * tint.rgb * _RoomGain; vec4 facing = FacingRow(wp, r, t1, n1, _Across, fp, dist, day, _IwSkyMirror.w); facing.a = mix(0.55, facing.a, w.sharp);
    vec2 e = q - vec2(0.5 + 0.35 * sin(dot(c, vec3(0.7, 1.9, 1.1))), 0.55); glow += w.body * vec3(1.0, 0.74, 0.44) * (_Within * smoothstep(0.90, 0.96, Wave01(c, vec3(1.7, 0.9, -1.3), 2.2)) * (1 - day) * (0.35 + 0.9 * exp(-5 * dot(e, e))));
    Light l = fetchLight(ng); vec3 gd = baked(l, n, ng), lamp = PaneLamp(gd, l.dir, reflect(v, n)) * (1 - day), k = standard(w.body, 0, smoo, n, -v, l, gd);
    float f = GlassShare(1 - saturate(dot(n, -v)), _Glass), key = mix(mix(0.317, 0.275, _IwSkyMirror.w), 1.6, day), seen = saturate(dot(gd, LUMA) / max(_IwSkyMirror.y, 1e-3)), rr = 1 - smoo;
    vec3 sky = refl(reflect(v, n), rr * (1.7 - 0.7 * rr) * _IwSkyMirror.z) * (_IwSkyMirror.x * key), m = (mix(facing.rgb * (0.35 + 0.65 * seen), sky * sqrt(seen), facing.a) + lamp) * w.mirror;
    frag = vec4(Pow3(Pow3((k + glow) * (1 - 0.8 * f * f), 2.2) + Pow3(m * f, 2.2), 0.4545), 1);
}
#else
float Wave(vec3 c, vec3 k, float ph) { return 0.5 + 0.5 * sin(dot(c, k) + ph); }
vec3 sgn(vec3 d) { return vec3(d.x < 0 ? -1 : 1, d.y < 0 ? -1 : 1, d.z < 0 ? -1 : 1); }
vec3 Goods(vec2 cell, float x, float y, vec2 gx, vec2 gy)
{
    vec2 k = vec2(_ShopPic.y / 1.15, _ShopPic.w) / _Panes.zw, u = (cell + vec2(_ShopPic.x + _ShopPic.y * fract(x / 1.15), _ShopPic.z + _ShopPic.w * saturate(y))) / _Panes.zw; vec3 g = textureGrad(_EmissionMap, u, gx * k, gy * k).rgb; return g * (0.3 + 0.8 * g);
}
#ifdef HALL
float Hall01(float n) { return fract(sin(n * 12.9898 + 4.1) * 437.585); }
float HallLamp(float bay, float row) { return step(0.58 * _IwSkyMirror.w, Hall01(bay * 1.7 + row * 5.3 + 2)); }
vec3 HallFar(vec3 h, float ax, float y, float amb)
{
    float bay = floor(ax / 3), x = ax - bay * 3 - 1.5, q = Hall01(bay + 71), e = abs(x), lum = amb * (0.7 + 0.3 * HallLamp(bay, 1));
    if (q < 0.16 && e < 1.42 && y < 2.5) h = (y < 1.0 ? vec3(0.30, 0.21, 0.14) * (fract(x * 2.2) < 0.06 ? 0.75 : 1.0) : y < 1.06 ? vec3(0.62, 0.56, 0.47) : vec3(0.36, 0.36, 0.34) * (0.72 + 0.28 * fract(y * 9))) * (0.62 * lum);
    else if (q >= 0.16 && q < 0.40 && e < 0.52 && y < 1.62 && y > 0.12)
    {
        vec2 k = floor(vec2(x * 4.8, y * 2.6)), r = vec2(x * 4.8, y * 2.6) - k; float c = Hall01(k.x * 5 + k.y * 3 + bay); bool leaf = abs(r.x - 0.5) < 0.42 && r.y < 0.74 && c > 0.15;
        h = (leaf ? vec3(0.35 + 0.45 * c, 0.42 + 0.3 * fract(c * 5), 0.30 + 0.45 * fract(c * 9)) : vec3(0.16, 0.15, 0.14)) * (0.5 * lum);
    }
    else if (q >= 0.40 && q < 0.52 && e < 0.46 && y < 1.72)
    {
        float v = y - 0.90, w = v < 0.10 ? 0.34 - v * 0.5 : v < 0.30 ? 0.27 - 0.35 * v : 0.36 - 0.68 * v; bool lord = Hall01(bay + 90) > 0.5; h = vec3(0.44, 0.33, 0.17) * (0.45 + 0.55 * saturate(v * 1.5));
        if (v < 0.46 && e < w) { bool gold = (e < 0.10 - v * 0.16 && v < 0.36) || (v > 0.24 && abs(e - (0.44 - v) * 0.30) < 0.012); h = gold ? vec3(0.46, 0.36, 0.20) : (lord ? vec3(0.06, 0.07, 0.10) : vec3(0.34, 0.05, 0.06)) * (fract(e * 9 + v * 4) < 0.22 ? 0.55 : 1.0); }
        vec2 hd = vec2(x * x, v - 0.505); if (hd.x * 1.15 + (v - 0.53) * (v - 0.53) < 0.0085 || (lord && e < 0.018 && v > 0.55 && v < 0.72)) h = vec3(0.03);
        if (hd.x * 1.3 + hd.y * hd.y < 0.0046 && v < 0.55 - hd.x * 3) h = vec3(0.74, 0.68, 0.60); if (e > 0.43 || v < 0 || abs(v - 0.79) < 0.03) h = vec3(0.10, 0.07, 0.05);
    }
    float d = abs(ax - floor(ax / 6 + 0.5) * 6); if (d < 0.26) h = vec3(0.60, 0.56, 0.50) * ((0.16 + 0.42 * sqrt(saturate(1 - d * d / 0.068))) * lum * (0.75 + 0.06 * y) * (y < 0.14 ? 0.35 : 1.0)); return h;
}
vec3 HallNear(vec3 h, float ax, float y, float amb)
{
    float bay = floor(ax / 3), x = ax - bay * 3 - 1.5, q = Hall01(bay + 11), w = Hall01(bay + 53), e = abs(x + 0.3), lum = amb * (0.65 + 0.35 * HallLamp(bay, 0));
    if (q < 0.62 && e < 1.05 && ((y > 0.36 && y < 0.47) || (y > 0.52 && y < 0.86 && abs(fract((x + 0.3) / 0.7 + 0.5) - 0.5) < 0.475) || (abs(e - 0.82) < 0.03 && y < 0.40))) h = (w > 0.5 ? vec3(0.16, 0.27, 0.26) : vec3(0.30, 0.17, 0.11)) * ((y > 0.83 || (y > 0.435 && y < 0.47) ? 1.28 : 0.56) * lum);
    if (q > 0.93 && y < 0.62 && abs(x + 0.5) < 0.03 + 0.17 * (1 - y / 0.62)) h = vec3(0.72, 0.56, 0.06) * (0.8 * lum);
    if (w > 0.78) { float p = abs(x - 1.1), t = (y - 1.02) / 0.66; if (y < 0.40 && p < 0.15 + 0.05 * y) h = vec3(0.24, 0.22, 0.20) * (0.6 * lum); if (y > 0.36 && p < 0.40 * sqrt(saturate(1 - t * t)) * (0.72 + 0.28 * sin(y * 41 + x * 23))) h = vec3(0.07, 0.15, 0.06) * ((0.55 + 0.9 * saturate(y - 0.6)) * lum); }
    return h;
}
#endif
void main()
{
    vec3 alb = texture(_MainTex, uv).rgb * _Color.rgb, flatEm = texture(_EmissionMap, uv).rgb, ng = normalize(vn), V = normalize(-rel); Light l = fetchLight(ng);
    vec2 ax = dFdx(uv), ay = dFdy(uv); vec3 T, B; frame(T, B); vec2 pane = floor(uv * _Panes.xy), pc = (pane + 0.5) / _Panes.xy; vec3 c = wp + T * (pc.x - uv.x) + B * (pc.y - uv.y);
    float near_ = saturate(2 - 40 * length(max(abs(ax), abs(ay)) * _Panes.xy)); vec2 hang = tan(radians(_Tilt)) * near_ * sin(vec2(dot(c, vec3(2.1, 5.3, 1.7)), dot(c, vec3(1.3, -3.7, 2.9))));
    float lt = length(T), lb = length(B); vec3 t1 = T / max(lt, 1e-5), b1 = B / max(lb, 1e-5), n1 = normalize(cross(t1, b1)), v = normalize(rel); if (dot(v, n1) < 0) n1 = -n1; vec3 d = vec3(dot(v, t1), dot(v, b1), max(dot(v, n1), 0.02));
    vec3 n2 = normalize(-n1 + t1 * hang.x + b1 * hang.y), r = reflect(v, n2), opp = wp + r * (_Across / max(-dot(r, n1), 0.08)); vec2 hs = opp.xz / 8.7, hk = floor(hs); float h = fract(sin(dot(hk, vec2(12.9898, 78.233))) * 437.585);
    float roof = 4.6 + 4.4 * h + (fract(h * 7.3) > 0.45 ? 1.7 * (1 - abs(2 * (hs.x - hk.x) - 1)) : 0.0), open = smoothstep(-0.03 * _Across, 0.03 * _Across, opp.y - roof), share = mix(0.55, 1.15, Wave(c, vec3(2.3, 4.1, 1.9), 1.3)) + 0.9 * smoothstep(0.93, 0.97, Wave(c, vec3(-1.1, 2.9, 3.3), 0.4));
    float Mirror = min(share * mix(0.4, 1.0, open), 1 / max(mirrorShare(saturate(-dot(v, n2))), 0.01));
#ifdef SHOP
    vec2 cell = floor(uv * _Panes.zw), q = uv * _Panes.zw - cell, S = vec2(lt, lb) / _Panes.zw;
    if (S.y > 1.2)
    {
        vec3 org = vec3(q.x * S.x, q.y * S.y + 0.25, 0); float H = max(2.6, S.y + 0.35), D = 3.4, tz = D / d.z, ty = ((d.y > 0 ? H : 0.0) - org.y) / (abs(d.y) < 1e-3 ? 1e-3 : d.y), t = min(tz, ty); vec3 p = org + d * t, g = org + d * (1.5 / d.z), h; vec2 dx = dFdx(q * S), dy = dFdy(q * S); dx.y /= 2; dy.y /= 2;
        float ux = abs(fract(p.x / S.x) - 0.5) * S.x; if (t == tz) h = p.y < 2.05 ? Goods(cell, p.x, p.y / 2.05, dx, dy) * (0.74 + 0.18 * p.y) : vec3(0.62, 0.61, 0.58);
        else if (d.y > 0) h = vec3(0.56, 0.56, 0.54) * (0.8 + 0.7 * exp(-ux * 3)) + vec3(1.1, 1.1, 1.05) * step(ux, 0.075) * step(fract(p.z / 1.35), 0.88); else h = vec3(0.40, 0.38, 0.35) * (0.75 + 0.5 * exp(-ux * 2.5));
        bool shelf = abs(fract(g.x / S.x) - 0.5) < 0.36 && g.y < 1.28 && g.y > 0 && t > 1.5 / d.z; if (shelf) h = g.y > 1.22 ? vec3(0.5, 0.5, 0.48) : Goods(cell, g.x + 0.6, g.y / 1.9, dx, dy) * (0.50 + 0.22 * g.y);
        float pane01 = saturate(max(flatEm.r, flatEm.g) * 30), far = saturate((max(length(dFdx(q * S)), length(dFdy(q * S))) - 0.08) * 12); alb *= mix(1.0, 0.12, pane01 * (1 - far)); flatEm = mix(h * (_RoomGain * pane01), flatEm, far);
    }
#endif
#ifdef HALL
    {
        vec2 m = uv * (round(vec2(lt, lb) * 2) * 0.5); vec3 R = vec3(1e4, 4.3, 6.5); float y = m.y - floor(m.y / R.y) * R.y; vec3 inv = 1 / (abs(d) + 1e-4) * sgn(d); float ty = ((d.y > 0 ? R.y : 0.0) - y) * inv.y, tz = R.z * inv.z, t = min(ty, tz); vec3 p = vec3(m.x, y, 0) + d * t, h;
        vec2 g = vec2(fract(p.x / 3) * 3 - 1.5, fract(p.z / 2.1) * 2.1 - 1.05); float amb = 1 - 0.42 * _IwSkyMirror.w, on = HallLamp(floor(p.x / 3), floor(min(p.z, 6.2) / 2.1));
        if (t == tz)
        {
            float k = floor(p.x / 6), r = Hall01(k), s = Hall01(k + 37), bx = p.x - k * 6, dx = bx - 0.7 - 1.2 * s, wx = bx - 3.6 - 1.3 * r; vec3 a = p.y < 0.92 ? vec3(0.50, 0.43, 0.35) : p.y < 0.98 ? vec3(0.30, 0.25, 0.20) : vec3(0.72, 0.67, 0.58);
            if (r > 0.42 && abs(dx) < 0.92 && p.y < 2.12) a = abs(abs(dx) - 0.46) < 0.44 ? vec3(0.30, 0.22, 0.16) : vec3(0.12, 0.10, 0.09);
            if (s > 0.3 && abs(wx) < 0.45 + 0.5 * s && abs(p.y - 1.62) < 0.34 + 0.2 * r) { vec2 c1 = floor(vec2(wx * 3.1, p.y * 2.4)), c2 = vec2(wx * 3.1, p.y * 2.4) - c1 - 0.5; float n = Hall01(c1.x + 7 * c1.y + k * 3); a = n > 0.45 && abs(c2.x) < 0.36 && abs(c2.y) < 0.38 ? vec3(0.80, 0.77, 0.68) * (0.6 + 0.5 * n) : vec3(0.26, 0.33, 0.29); }
            h = a * (amb * (0.34 + 0.16 * p.y / R.y) + 0.16 * on * exp(-g.x * g.x * 1.5) * saturate(p.y / R.y * 2 - 1)); if (r > 0.7 && abs(dx) < 0.24 && abs(p.y - 2.42) < 0.095) h = abs(dx + 0.1) < 0.05 && abs(p.y - 2.42) < 0.06 ? vec3(0.75, 0.95, 0.80) : vec3(0.05, 0.62, 0.30);
        }
        else if (d.y > 0) h = vec3(0.42, 0.40, 0.36) * (0.55 * amb + 0.5 * on * exp(-dot(g, g) * 2.5)) + mix(vec3(0.10, 0.10, 0.09), vec3(1.7, 1.55, 1.3), on) * (1 - smoothstep(0.12, 0.17, length(g)));
        else { float k = floor(p.x / 3); h = vec3(0.34, 0.30, 0.25) * (0.30 * amb + 0.55 * on * exp(-dot(g, g) * 1.6)) * (1 - 0.55 * step(Hall01(k + 11), 0.62) * saturate(1.25 - abs(p.x - k * 3 - 1.2)) * saturate(1.5 - abs(p.z - 1.9) * 3)); }
        h *= exp(-t * 0.02); vec3 q2 = vec3(m.x, y, 0) + d * (3.5 / d.z), q1 = vec3(m.x, y, 0) + d * (1.9 / d.z); if (q2.y > 0 && q2.y < R.y) h = HallFar(h, q2.x, q2.y, amb); if (q1.y > 0 && q1.y < 1.72) h = HallNear(h, q1.x, q1.y, amb);
        float far = saturate((max(length(dFdx(m)), length(dFdy(m))) - 0.10) * 8), frame_ = step(min(fract(uv.x * 2), 1 - fract(uv.x * 2)), 0.012); alb *= mix(0.25, 1.0, frame_); flatEm = mix(h * _RoomGain, vec3(0.32, 0.30, 0.26) * (_RoomGain * amb), far) * (1 - frame_);
    }
#endif
    vec3 gd = baked(l, n2, ng); frag = mirrored(standard(alb, _Metallic, _Glossiness, n2, V, l, gd), 1, n2, V, _Glossiness, Mirror, gd, vec3(1)); frag.rgb += flatEm * _EmissionColor;
}
#endif
