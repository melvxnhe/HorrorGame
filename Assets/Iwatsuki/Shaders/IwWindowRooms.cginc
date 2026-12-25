// IwWindowRooms.cginc  -  what one sees through the glass of a house: insect screen or bamboo blind, the pane, things on the sill, the wooden casing, lace and curtains, blinds, paper screens,
// and a room behind them. Used by IwWindow.shader (IW_ROOM), for dark and for lit windows alike: the picture of a window is the same by day, in the evening and at night, only its lamp
// changes, so nobody hangs other curtains between two scenes. Research and numbers: Design/AssetQuality/buildings/research/F4_F8_openings_fittings.md, 1.4 to 1.7.
//
// A pane says what it is with its own texture coordinates (bldg/windows.py, pane_uv): whole numbers of 1/32 = the recipe of the window, the rest = the place on its glass.
//   u: room 0-15, + 16 x colour of the cloth 0-7, + 128 x the other lamp colour of the material
//   v: cloth 0-15, + 16 x what stands on the sill 0-3, + 64 x the pane (0 glass, 1 insect screen before the glass, 2 screen alone = window open, 3 bamboo blind before the window)
// 16-bit numbers hold that exactly (the player keeps texture coordinates in 16 bits) as long as a corner lies at a twelfth of the window. The vertex shader takes it apart.
//
// One source for engine and house lab: Tools/world/lab/port_windows.py turns this file into GLSL. So: no vector from one number, no swizzle of a number, pow of a colour through Pow3.
#ifndef IW_WINDOW_ROOMS_INCLUDED
#define IW_WINDOW_ROOMS_INCLUDED

sampler2D _RoomTex;       // 4 x 4 rooms, each seen from its open front (textures/win_rooms.py): back wall 0.62 of the picture
sampler2D _ClothTex;      // 4 x 2 cloths (textures/win_cloth.py): r = light from the front, g = light through it, b = print and threads, a = how much it covers
sampler2D _ThingTex;      // 4 x 4 things of 0.8 x 0.5 m (textures/win_sill.py)
sampler2D _StreetTex;     // the other side of a street, 40 x 10 m (textures/win_street.py): upper half by day, a = something stands there; lower half its lit windows and porch lamps

struct IwLook
{
    half3 body;           // colour in the light of the street
    half3 glow;           // light of the room, 1 = its lamp
    half sharp;           // 1 clear glass, 0 frosted
    half mirror;          // share of the mirror that is left (screens, blinds, open windows)
};

static const half3 IW_CLOTH[8] = { half3(0.84, 0.80, 0.70), half3(0.74, 0.65, 0.52), half3(0.50, 0.38, 0.29), half3(0.54, 0.60, 0.44),
                                   half3(0.47, 0.56, 0.66), half3(0.77, 0.58, 0.55), half3(0.63, 0.63, 0.62), half3(0.30, 0.34, 0.45) };
// mean light of a lit window by its cloth: what the light bake and the light on the wall round it take (window: FLAT in bldg/windows.py is the same row)
static const half IW_FLAT[16] = { 1.00, 0.92, 0.95, 0.88, 0.62, 1.00, 0.80, 0.90, 0.90, 1.05, 0.85, 1.20, 1.15, 1.15, 0.95, 1.05 };

half3 Pow3(half3 c, half e) { return pow(max(c, half3(0.0, 0.0, 0.0)), half3(e, e, e)); }
// 0-1 from the place of a window; a slow wave instead of a hash, so rounding cannot make a window flicker between two choices
half Wave01(float3 c, float3 k, float ph) { return 0.5 + 0.5 * sin(dot(c, k) + ph); }
// 1 between a and b, edges soft over one pixel (f = metres per pixel)
half Between(float x, float a, float b, float f) { return saturate((x - a) / f + 0.5) * saturate((b - x) / f + 0.5); }

void Lay(inout IwLook o, half3 front, half3 through, half a) { o.body = lerp(o.body, front, a); o.glow = lerp(o.glow, through, a); }

// The room as its picture shows it: the eye's ray meets floor, ceiling or a wall, and the point is looked up where the camera of the picture saw it.
half3 RoomBehind(float3 org, float3 d, float3 R, float room, half flip, float fp, float dist)
{
    float3 inv = 1.0 / max(abs(d), float3(1e-4, 1e-4, 1e-4));
    float tx = (d.x > 0.0 ? R.x - org.x : org.x) * inv.x, ty = (d.y > 0.0 ? R.y - org.y : org.y) * inv.y, tz = R.z * inv.z;
    float t = max(0.0, min(tx, min(ty, tz))); float3 p = org + d * t;
    float s = 0.62 / (0.62 + 0.38 * saturate(p.z / R.z)); float2 u = 0.5 + (p.xy / R.xy - 0.5) * s; u.x = flip > 0.5 ? 1.0 - u.x : u.x;
    float lod = clamp(log2(max(fp * (1.0 + t / dist) * 512.0 * s / R.x, 1.0)), 0.0, 5.0), m = 0.004 * exp2(lod);
    float2 at = (float2(fmod(room, 4.0), 3.0 - floor(room * 0.25)) + clamp(u, m, 1.0 - m)) * 0.25;
    return tex2Dlod(_RoomTex, float4(at, 0.0, lod)).rgb;
}

// One cell of the cloth picture, repeated sideways; u in cells, gx and gy its steps from pixel to pixel
half4 ClothAt(float cell, float2 u, float2 gx, float2 gy)
{
    float2 at = float2((fmod(cell, 4.0) + frac(u.x)) * 0.25, (1.0 - floor(cell * 0.25) + clamp(u.y, 0.006, 0.994)) * 0.5);
    return tex2Dgrad(_ClothTex, at, gx * float2(0.25, 0.5), gy * float2(0.25, 0.5));
}

// Place in a cell of 0.5 x 0.5 m that goes on for ever: side by side, and upwards there and back (a cell has no neighbour above it).
float2 Again(float2 p)
{
    return float2(p.x * 2.0, 1.0 - abs(frac(p.y) * 2.0 - 1.0));
}

// A hanging curtain between x0 and x1 metres (soft, slightly waving edges); folds are pressed together where it is drawn aside.
half4 Hanging(float cell, float2 p, float x0, float x1, float width, float height, float2 gx, float2 gy, float shift, float fx, inout half a)
{
    float sway = 0.012 * sin(p.y * 4.1 + shift * 9.0) * saturate(1.3 - p.y / height); float2 k = float2(1.0 / width, 1.0 / height);
    half4 t = ClothAt(cell, float2((p.x - x0) * k.x + shift, p.y * k.y), gx * k, gy * k); a = Between(p.x, x0 + sway, x1 + sway, max(fx, 0.004)); return t;
}

// q: place on the glass of the whole window (0-1, right and up as seen from the street); S: its size in metres; d: the eye's ray (x right, y up, z into the house);
// c: middle of the window in the world; gx, gy: q x S from pixel to pixel; dist: metres to the eye
IwLook LookIn(float2 cell, float2 q, float2 S, float3 d, float3 c, float2 gx, float2 gy, float dist, half night, half lit)
{
    IwLook o; float iu = floor(cell.x + 128.5), iv = floor(cell.y + 128.5);
    float room = fmod(iu, 16.0), hue = fmod(floor(iu / 16.0), 8.0), kind = fmod(iv, 16.0), thing = fmod(floor(iv / 16.0), 4.0), pane = floor(iv / 64.0);
    half h1 = Wave01(c, float3(0.61, 0.83, 0.47), 0.3), h2 = Wave01(c, float3(-0.37, 1.31, 0.71), 1.9), h3 = Wave01(c, float3(1.13, -0.67, 0.89), 4.2), h4 = Wave01(c, float3(0.23, 0.31, -0.29), 2.6);
    bool blind = pane > 2.5; float2 P = q * S, slope = d.xy / d.z; float fx = abs(gx.x) + abs(gy.x), fy = abs(gx.y) + abs(gy.y), fp = max(fx, fy);
    float z0 = blind ? 0.22 : pane > 0.5 ? 0.03 : 0.0;                       // this surface stands so far before the glass
    float zi = z0 + 0.115; float2 pin = P + slope * zi;                       // the inner face of the wall
    half3 wall = half3(0.0, 0.0, 0.0);

    // ------------------------------------------------------------------ the room
    bool frosted = kind > 10.5 && kind < 13.5; float low = kind > 14.5 ? S.y * 0.42 : -1.0;                // 15: the lower part frosted, as in the garden doors of the seventies
    float high = room > 11.5 && room < 13.5 ? 2.6 : 2.4; float3 R = float3(max(S.x + 0.9, 3.1 + 1.3 * h1), high, 2.7 + 1.1 * h2);
    float foot = max(0.03, 2.03 - S.y); float3 org = float3(clamp(pin.x, 0.0, S.x) + (R.x - S.x) * (0.12 + 0.76 * h3), clamp(foot + pin.y, 0.02, high - 0.02), 0.0);
    half3 r = RoomBehind(org, d, R, room, frac(h1 * 7.0) > 0.5 ? 1.0 : 0.0, fp, dist); half hot = smoothstep(0.90, 1.0, r.g);
    o.glow = r * (0.74 + 0.36 * h4) * (1.0 + 0.9 * hot); o.body = min(r, half3(0.55, 0.55, 0.55)) * half3(0.235, 0.24, 0.25); o.sharp = 1.0; o.mirror = 1.0;
    // light of the ceiling lamp on the plane of the curtains: brightest up in the middle of the room, not in the middle of the window
    float3 v = float3(R.x * 0.5 - org.x, high - 0.2 - org.y, R.z * 0.5); float vv = dot(v, v); half lamp = (0.40 + 1.45 * v.z / (vv * sqrt(vv))) * (0.80 + 0.36 * h4);
    // the casing: 11 cm of board between glass and room, seen from the side
    half casing = 1.0 - Between(pin.x, 0.0, S.x, fx) * Between(pin.y, 0.0, S.y, fy); half3 board = hue > 5.5 || room > 11.5 ? half3(0.72, 0.71, 0.68) : lerp(half3(0.50, 0.37, 0.24), half3(0.66, 0.55, 0.40), h2);

    // ------------------------------------------------------------------ cloth, blinds, paper: 5 to 14 cm behind the glass
    float2 pc = P + slope * (z0 + 0.14), pb = P + slope * (z0 + 0.06); half a = 0.0; half4 t;
    half3 cloth = IW_CLOTH[(int)hue], through = Pow3(cloth, 1.35) * 1.12; through = lerp(through, dot(through, half3(0.3, 0.59, 0.11)) * half3(1.0, 1.0, 1.0), 0.25); half thick = frac(h2 * 5.0) > 0.72 ? 0.16 : 1.0;      // one drape in four lets no light through
    if (kind > 0.5 && kind < 5.5 || kind > 14.5)
    {
        bool lace = kind > 1.5 && (kind < 3.5 || kind > 4.5), shut = kind > 3.5 && kind < 4.5 || lit * night * step(0.34, frac(h3 * 3.0)) > 0.5 && kind < 3.5;      // at ten the drapes of a lit room are drawn
        if (lace)
        {
            float w = 1.55; t = ClothAt(kind > 4.5 && kind < 5.5 ? 1.0 : h1 > 0.72 ? 2.0 : 0.0, float2(pc.x / w + h2, pc.y / (S.y + 0.03)), gx / float2(w, S.y), gy / float2(w, S.y));
            half3 net = lerp(half3(0.95, 0.95, 0.93), half3(0.93, 0.88, 0.76), step(0.8, h4)); half cover = t.a * lerp(1.0, 0.80, lit);
            Lay(o, net * (t.r * (1.0 + 0.10 * t.b)), net * (t.g * lamp * 0.62), cover);
        }
        float wide = shut ? 0.5 * S.x + 0.004 + 0.02 * h1 : kind > 2.5 && kind < 3.5 ? S.x * (0.34 + 0.2 * h2) : 0.13 + 0.17 * h2 * min(1.0, S.x), other = shut ? 0.5 * S.x + 0.012 * h2 : kind > 2.5 && kind < 3.5 ? 0.10 : 0.11 + 0.15 * h1 * min(1.0, S.x);
        if (kind < 4.5)
        {
            float cellOf = shut || wide > 0.4 ? (h4 > 0.5 ? 3.0 : 4.0) : 5.0, folds = shut || wide > 0.4 ? 0.95 : wide; float2 e = frac(h3 * 5.0) > 0.5 ? float2(wide, other) : float2(other, wide);
            half b1 = 0.0, b2 = 0.0; half4 t1 = Hanging(cellOf, pc, -0.2, e.x, folds + (cellOf > 4.5 ? 0.2 : 0.0), S.y + 0.04, gx, gy, 0.0, fx, b1), t2 = Hanging(cellOf, pc, S.x - e.y, S.x + 0.2, folds + (cellOf > 4.5 ? 0.2 : 0.0), S.y + 0.04, gx, gy, 0.0, fx, b2);
            t = b2 > b1 ? t2 : t1; a = max(b1, b2); half print = 1.0 - 0.22 * t.b * step(0.55, frac(h4 * 6.0));
            Lay(o, cloth * (t.r * print), through * (t.g * lamp * 0.74 * thick * print), a);
        }
    }
    else if (kind > 5.5 && kind < 7.5)                                        // venetian blind, 25 mm slats; 7: drawn up half way, a little crooked
    {
        float end = kind > 6.5 ? S.y * (0.30 + 0.34 * h2) + (pb.x - S.x * 0.5) * (0.10 * h3 - 0.04) : -1.0, y = pb.y / 0.0235, s = frac(y), wide = fy / 0.0235; half calm = saturate(wide * 1.6 - 0.35);
        half slat = lerp(0.70 + 0.30 * s, 0.85, calm), gap = lerp(1.0 - Between(s, 0.0, 0.80 + 0.10 * h1, wide + 0.05), 0.14, calm), cord = Between(abs(frac(pb.x / 0.55 + 0.21) - 0.5) * 0.55, -1.0, 0.0022, fx + 0.001);
        half3 paint = lerp(half3(0.86, 0.86, 0.83), IW_CLOTH[(int)hue], hue > 3.5 && hue < 5.5 ? 0.55 : 0.12); a = saturate((pb.y - end) / max(fy, 0.002) + 0.5);
        Lay(o, paint * (slat * (1.0 - 0.25 * cord)), paint * (lamp * (0.20 + 0.34 * s)), a * (1.0 - gap)); a = Between(pb.y, end - 0.018, end + 0.004, fy); Lay(o, paint * 0.62, paint * (0.10 * lamp), a);
    }
    else if (kind > 7.5 && kind < 8.5)                                        // roller screen
    {
        float end = S.y * (0.10 + 0.42 * h3); half3 paint = lerp(half3(0.88, 0.87, 0.82), IW_CLOTH[(int)hue], 0.45); a = saturate((pb.y - end) / max(fy, 0.002) + 0.5);
        Lay(o, paint * (0.90 + 0.04 * sin(pb.y * 3.0 + h1 * 6.0)), paint * (lamp * 0.72), a); a = Between(pb.y, end - 0.022, end, fy); Lay(o, paint * 0.70, paint * (0.25 * lamp), a);
    }
    else if (kind > 8.5 && kind < 9.5)                                        // paper screen: two leaves, wooden grid seen against the light
    {
        float leaf = S.x > 1.0 ? S.x * 0.5 : S.x, x = pb.x - leaf * floor(pb.x / leaf), nx = max(2.0, floor(leaf / 0.24 + 0.5)), ny = max(2.0, floor(S.y / 0.27 + 0.5)), gxw = abs(frac(x / leaf * nx + 0.5) - 0.5) * leaf / nx, gyw = abs(frac(pb.y / S.y * ny + 0.5) - 0.5) * S.y / ny;
        half bar = max(Between(gxw, -1.0, 0.0045, fx), Between(gyw, -1.0, 0.0045, fy)), stile = max(1.0 - Between(x, 0.026, leaf - 0.026, fx), 1.0 - Between(pb.y, 0.05, S.y - 0.035, fy)), wood = max(bar, stile);
        half3 paper = lerp(half3(0.90, 0.88, 0.81), half3(0.86, 0.79, 0.64), h2 * h2); Lay(o, paper, half3(1.0, 0.97, 0.88) * (lamp * 0.86), 1.0); Lay(o, half3(0.52, 0.40, 0.27), half3(0.20, 0.13, 0.07) * lamp, wood);
    }
    else if (kind > 9.5 && kind < 10.5)                                       // vertical blind, vanes of 10 cm
    {
        float x = pb.x / 0.10, s = frac(x), n = floor(x); half turn = 0.80 + 0.12 * sin(n * 2.4 + h1 * 20.0), calm = saturate(fx / 0.10 * 1.6 - 0.35), gap = lerp(Between(s, 0.92 - 0.10 * h2, 1.0, fx / 0.10), 0.10, calm);
        half3 paint = lerp(half3(0.84, 0.83, 0.78), IW_CLOTH[(int)hue], 0.30); Lay(o, paint * lerp(turn * (0.86 + 0.18 * s), 0.85, calm), paint * (lamp * (0.34 + 0.30 * s) * turn), 1.0 - gap);
    }
    else if (kind > 13.5 && kind < 14.5)                                      // short curtain on a rod across the lower half, a frill at the top
    {
        float top = S.y * (0.46 + 0.10 * h2), frill = S.y - 0.20; half4 t1 = ClothAt(1.0, float2(pc.x / 0.9 + h1, pc.y / top), gx / float2(0.9, top), gy / float2(0.9, top)), t2 = ClothAt(1.0, float2(pc.x / 0.9, (pc.y - frill) / 0.24), gx / float2(0.9, 0.24), gy / float2(0.9, 0.24));
        half up = step(top, pc.y); t = up > 0.5 ? t2 : t1; half3 print = lerp(half3(0.94, 0.93, 0.89), cloth, 0.55 * t.b); a = max(Between(pc.y, -1.0, top, fy), Between(pc.y, frill + 0.014 * sin(pc.x * 42.0), 9.0, fy)) * min(1.0, t.a + 0.22);
        Lay(o, print * t.r, print * (t.g * lamp * 0.72), a); a = Between(pc.y, top - 0.006, top + 0.008, fy); Lay(o, half3(0.55, 0.50, 0.42), half3(0.10, 0.09, 0.07), a);
    }

    // ------------------------------------------------------------------ on the sill, between glass and curtain
    if (thing > 0.5 && !frosted)
    {
        float2 pt = P + slope * (z0 + 0.07); float group = room < 1.5 || room > 3.5 && room < 5.5 ? 0.0 : room < 3.5 || room > 9.5 && room < 11.5 ? 1.0 : room < 8.5 ? 2.0 : 3.0, big = S.y > 1.5 ? 1.45 : 1.0;
        for (int i = 0; i < 2; i++)
        {
            float place = S.x < 1.3 ? (S.x - 0.8 * big) * 0.5 : i == 0 ? 0.02 + (S.x * 0.5 - 0.8 * big) * h2 : S.x * 0.5 + (S.x * 0.5 - 0.8 * big) * h4, one = group * 4.0 + fmod(thing - 1.0 + (i == 0 ? 0.0 : 1.0 + floor(h1 * 1.99)), 4.0);
            float2 g = (pt - float2(place, 0.0)) / (float2(0.8, 0.5) * big); if (i == 1 && (S.x < 1.3 || frac(h3 * 4.0) > 0.55)) continue;
            half in_ = step(abs(g.x - 0.5), 0.49) * step(abs(g.y - 0.49), 0.49); g.x = frac(h2 * 3.0 + i * 0.5) > 0.5 ? 1.0 - g.x : g.x;
            half4 s = tex2Dgrad(_ThingTex, (float2(fmod(one, 4.0), 3.0 - floor(one * 0.25)) + clamp(g, 0.006, 0.994)) * 0.25, gx / (float2(3.2, 2.0) * big), gy / (float2(3.2, 2.0) * big));
            Lay(o, s.rgb, s.rgb * 0.10, s.a * in_);
        }
    }
    // the crescent lock on the meeting stile, 4 cm behind the glass, a finger's breadth of it beside the stile
    if (S.x > 0.85 && S.y > 0.6 && !frosted && pane < 2.5 && (room < 11.5 || room > 13.5))
    {
        float2 pl = P + slope * (z0 + 0.045) - float2(S.x * 0.5, S.y > 1.5 ? 0.92 : S.y * 0.44); float2 k1 = pl / float2(0.030, 0.040), k2 = (pl - float2(0.008, 0.040)) / float2(0.010, 0.034); half lock = saturate((1.0 - min(dot(k1, k1), dot(k2, k2))) * 0.012 / max(fp, 0.0008) + 0.2);
        Lay(o, half3(0.52, 0.52, 0.50) * (0.75 + 6.0 * pl.y), half3(0.10, 0.10, 0.10), lock * step(min(dot(k1, k1), dot(k2, k2)), 1.0));
    }
    half deep = saturate(1.0 - 0.5 * abs(slope.x)); Lay(o, board * (0.42 + 0.30 * deep), board * (lamp * 0.62), casing * (frosted ? 0.0 : 1.0));

    // ------------------------------------------------------------------ frosted panes: light without a picture, bottles at the foot as spots
    if (frosted || P.y < low)
    {
        half4 g = ClothAt(6.0, Again(P), gx / 0.5, gy / 0.5); half grain = kind > 11.5 && kind < 12.5 || low > 0.0 ? g.g : g.r;
        half3 back = half3(0.47, 0.51, 0.48) * (0.80 + 0.12 * h1 + 0.10 * P.y / S.y); half3 lit3 = lerp(half3(1.0, 1.0, 1.0), board * 1.5, 0.12) * (0.52 + 0.55 * lamp);
        if (thing > 0.5)
        {
            float2 pt = P + slope * (z0 + 0.10), gt = (pt - float2((S.x - 0.8) * h2, 0.0)) / float2(0.8, 0.5); float one = 4.0 + fmod(thing + floor(h1 * 2.99), 4.0);
            half4 s = tex2Dlod(_ThingTex, float4((float2(fmod(one, 4.0), 3.0 - floor(one * 0.25)) + clamp(gt, 0.06, 0.94)) * 0.25, 0.0, 3.6)); half in2 = saturate(s.a * 1.3) * saturate(8.0 - 8.0 * abs(gt.x - 0.5) * 2.0) * saturate((1.0 - gt.y) * 6.0) * step(0.0, gt.y);
            back = lerp(back, s.rgb * 0.72 + 0.08, in2 * 0.62); lit3 = lerp(lit3, lit3 * (s.rgb * 0.55 + 0.05), in2 * 0.75);
        }
        half side = Between(P.y, -1.0, low > 0.0 ? low : 99.0, fy); Lay(o, back * (0.78 + 0.44 * grain), lit3 * (0.86 + 0.28 * grain), side); o.sharp = lerp(o.sharp, 0.0, side); o.mirror = lerp(o.mirror, 0.62, side);
        if (kind > 12.5 && kind < 13.5)                                       // wire in the glass, meshes of 5 cm standing on their corners
        {
            float2 w = float2(P.x + P.y, P.x - P.y) / 0.0707; w = abs(frac(w) - 0.5) * 0.05; half wire = max(saturate(1.0 - w.x / max(0.0007, fp)), saturate(1.0 - w.y / max(0.0007, fp))) * saturate(0.0011 / max(fp, 0.0011));
            Lay(o, half3(0.20, 0.20, 0.19), half3(0.12, 0.12, 0.12), wire * 0.8);
        }
    }

    // ------------------------------------------------------------------ before the glass
    if (blind)
    {
        // reeds on threads: what lies behind shows through at a quarter; beside the glass there is only wall
        half on = Between(P.x + slope.x * z0, 0.0, S.x, fx) * Between(P.y + slope.y * z0, 0.0, S.y, fy); o.body = lerp(half3(0.16, 0.15, 0.14), o.body, on); o.glow *= on;
        t = ClothAt(7.0, Again(P), gx / 0.5, gy / 0.5); half3 reed = lerp(half3(0.80, 0.68, 0.45), half3(0.62, 0.52, 0.38), h2);
        half3 warm = o.glow * 0.30 + half3(1.0, 0.82, 0.50) * (0.16 * lamp * on * t.g); Lay(o, reed * t.r, warm, t.a); Lay(o, half3(0.30, 0.22, 0.15), half3(0.02, 0.015, 0.01), t.b); o.mirror = 0.0; o.sharp = 0.0;
    }
    else if (pane > 0.5)
    {
        // the net: light passes it twice by day, once at night (18 mesh lets two thirds through); older ones are green or grey, newer ones black
        half3 net = lerp(half3(0.05, 0.05, 0.05), half3(0.27, 0.30, 0.27), step(0.45, h1)); half slack = 1.0 + 0.05 * sin(P.x * 7.0 + h2 * 9.0) * sin(P.y * 5.0 + h3 * 9.0);
        o.body = o.body * 0.74 + net * (0.34 * slack); o.glow *= 0.80; o.mirror *= pane > 1.5 ? 0.0 : 0.66;
    }
    return o;
}

// What a pane mirrors besides the sky: the other side of the street (metres to it: across) as the picture _StreetTex shows it, and the wires before the sky. rgb = what stands there,
// a = share of open sky. It stands where the mirrored ray meets a plane, so it slides along the glass as one walks. day, night: 1 in that scene, both 0 = dusk.
half4 FacingRow(float3 w, float3 r, float3 t1, float3 n1, float across, float fp, float dist, half day, half night)
{
    float lean = max(-dot(r, n1), 0.06), away = across / lean; float3 h = w + r * away; float f = max(fp * (1.0 + away / dist) / sqrt(lean), 0.002), row = floor(dot(w, n1) / 7.0 + 0.31), u = dot(h, t1) / 40.0 + 0.37 * row, v = (h.y + 0.4) * 0.1;
    float lod = clamp(log2(f * 51.2), 0.0, 6.0), m = 0.0012 * exp2(lod), at = clamp(v, m, 1.0 - m) * 0.5; half4 s = tex2Dlod(_StreetTex, float4(u, 0.5 + at, 0.0, lod)); half3 lamps = tex2Dlod(_StreetTex, float4(u, at, 0.0, lod)).rgb;
    float house = floor(frac(u) * 5.0 + 0.04) + 3.0 * row; half on = step(night > 0.5 ? 0.62 : 0.25, frac(sin(house * 12.9898 + 4.1) * 437.585)), open = 1.0 - s.a * saturate((1.0 - v) * 40.0);
    half3 col = day > 0.5 ? s.rgb * 0.92 : s.rgb * lerp(half3(0.19, 0.16, 0.16), half3(0.045, 0.05, 0.06), night) + lamps * (on * lerp(0.64, 0.56, night));
    float half_ = across * 0.55 / max(-dot(r, n1), 0.06), y = w.y + r.y * half_, z = dot(w + r * half_, t1), fw = max(fp * (1.0 + half_ / dist), 0.004), sag = 0.35 * cos(z * 0.19);
    half wire = max(saturate(1.0 - abs(y - 6.1 + sag) / (0.02 + fw)) * saturate(0.03 / fw), max(saturate(1.0 - abs(y - 6.35 + sag * 0.9) / (0.012 + fw)) * saturate(0.016 / fw), saturate(1.0 - abs(y - 7.4 + sag * 0.7) / (0.014 + fw)) * saturate(0.02 / fw)));
    open *= 1.0 - 0.75 * wire; return half4(col, open);
}

// share of the light a pane throws back (x: one minus the cosine of the angle; g: head on, 0.08 for one pane, 0.15 for two), as a factor on Gamma values
half GlassShare(half x, half g) { return pow(g + (1.0 - g) * pow(x, 3.8), 0.4545); }

// How a pane hangs: slope of its normal to the right and up. Every sash is tilted a little differently (tilt: degrees), sealed double panes are sucked in or blown out by the weather
// (their mirror pictures pinch in the middle of the pane), older glass has slow waves. Far away, where a pane is a few pixels, it hangs straight: no sparkle.
float2 PaneBend(float2 q, float2 S, float3 c, float3 t1, float fp, half tilt)
{
    float two = S.x > 0.85 ? 2.0 : 1.0, leaf = min(floor(q.x * two), two - 1.0); float2 w = float2(S.x / two, S.y), e = float2(q.x * two - leaf, q.y) - 0.5; float3 at = c + t1 * ((leaf - 0.5) * w.x * (two - 1.0)); half near_ = saturate(2.0 - fp * 22.0);
    float2 hang = float2(sin(dot(at, float3(2.1, 5.3, 1.7))), sin(dot(at, float3(1.3, -3.7, 2.9)))) * (tilt * 0.01745), bow = e * (0.022 * sin(dot(at, float3(1.9, 2.7, -1.3))));
    float2 wave = float2(0.0011 * sin(q.y * S.y * 13.0 + at.x * 5.0), 0.0016 * sin(q.y * S.y * 21.0 + at.z * 3.0 + q.x * 2.0)); return (hang + bow + wave) * near_;
}

// the lamp of the street in the glass at dusk and at night: baked = light on the pane, to = main direction it comes from (length: how much of it), r = mirrored ray.
// The lamp is a flat box, half a metre long and a hand high, some eight metres away, with a little haze round it.
half3 PaneLamp(half3 baked, float3 to, float3 r)
{
    float len = length(to); float3 e = r - to / max(len, 1e-3); float side = sqrt(max(dot(e, e) - e.y * e.y, 0.0)); half spot = smoothstep(0.044, 0.030, side) * smoothstep(0.0115, 0.0060, abs(e.y)) + 0.10 * exp(-dot(e, e) * 900.0);
    half luma = dot(baked, half3(0.299, 0.587, 0.114)); return baked / max(luma, 1e-3) * (spot * step(0.0, dot(r, to)) * saturate(len * 2.2 - 0.5) * saturate(luma * 7.0 - 0.15) * 2.4);
}
#endif
