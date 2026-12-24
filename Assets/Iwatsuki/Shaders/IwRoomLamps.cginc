// IwRoomLamps.cginc  -  the lamps of a room, mirrored in lacquer, stone, brass, steel, tile and window glass (graphics loop r2, FR-350).
// Baked lamps have no picture in anything: a reflection probe shows them blurred and, for a lamp that hangs in the middle of the room, in the
// wrong place. Here every polished point looks for the lamps itself: a small table of the lamp bodies of one room (sphere or tube, set by
// IwRoomLamps.cs), the nearest point of each to the mirrored view ray, GGX. A picture of a lamp only: it lights nothing.
// The square root of the lobe is used throughout: Gamma project, as BRDF1_Unity_PBS does it.
#ifndef IW_ROOM_LAMPS_INCLUDED
#define IW_ROOM_LAMPS_INCLUDED

#define IW_ROOM_LAMPS 40
float4 _IwLampPos[IW_ROOM_LAMPS];     // world position, radius
float4 _IwLampAxis[IW_ROOM_LAMPS];    // half the tube as a vector (0 = a ball), cosine of the half angle of a can that shines straight down (-1 = seen from everywhere)
float4 _IwLampColor[IW_ROOM_LAMPS];   // colour as bright as the lamp looks
float4 _IwLampBox[IW_ROOM_LAMPS];     // the floor plan from which the lamp can be seen, in the axes of the room: x0, y0, x1, y1
float4 _IwLampFrame;                  // origin of the room's axes (world x, z), cosine and sine of its yaw
float _IwLampCount;

// p: the place, n: its normal, v: towards the eye
half3 IwRoomLamps (float3 p, float3 n, float3 v, half smoothness)
{
    float2 q = p.xz - _IwLampFrame.xy; q = float2(q.x * _IwLampFrame.z + q.y * _IwLampFrame.w, q.x * _IwLampFrame.w - q.y * _IwLampFrame.z);
    float rough = max(1 - smoothness, 0.05); rough *= rough;
    // no anti-aliasing in this game: where the normal turns within a pixel (the rim of a cup) the lobe is as wide as the turn
    float3 nx = ddx(n), ny = ddy(n);
    float a2 = min(rough * rough + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.12), 1);
    float3 r = reflect(-v, n); half3 sum = 0;
    [loop] for (int i = 0; i < (int)_IwLampCount; i++)
    {
        float4 box = _IwLampBox[i];
        if (q.x < box.x || q.y < box.y || q.x > box.z || q.y > box.w) continue;
        float3 l = _IwLampPos[i].xyz - p, tube = _IwLampAxis[i].xyz; float radius = _IwLampPos[i].w, tt = dot(tube, tube);
        float up = dot(r, tube), along = clamp((dot(r, l) * up - dot(l, tube)) / max(tt - up * up, 1e-4), -1, 1);
        l += tube * along;
        float3 off = dot(l, r) * r - l;                                                          // from the lamp to the ray
        float3 c = l + off * saturate(radius * rsqrt(max(dot(off, off), 1e-8)));
        float d2 = max(dot(c, c), 1e-4); c *= rsqrt(d2);
        float nl = dot(n, c); if (nl <= 0) continue;
        float nh = saturate(dot(n, normalize(c + v)));
        float lobe = a2 / (nh * nh * (a2 - 1) + 1);
        float size = radius * rsqrt(radius * radius + 4 * a2 * d2);                              // how much of the lobe the lamp fills
        size = tt > 0 ? sqrt(size) : size;
        float can = _IwLampAxis[i].w; can = can < -0.5 ? 1 : saturate((c.y - can) / (1.02 - can) * 4);
        half3 one = _IwLampColor[i].rgb * (lobe * size * can * saturate(nl * 12));
        sum += one * one;                                                                        // light adds up in squares, or forty faint tails become a grey veil on black things
    }
    return min(sqrt(sum), 6) * saturate((smoothness - 0.3) * 3.5);                               // on dull things the baked highlight says it all
}
#endif
