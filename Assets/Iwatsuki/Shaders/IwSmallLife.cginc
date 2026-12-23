// IwSmallLife.cginc  -  clock and wind of the small life of the town (graphics loop r2, P10; DECISIONS FR-380). Everything that moves here reads the
// one global vector of IwWind.cs, _IwWind: xy = where the wind blows to (x, z), z = strength 0..1, w = seconds of game time. So laundry, banners and
// insects move in the same breath as the leaves, and a paused game stands still. In the editor and in the capture tool the vector is 0: then
// everything holds one fixed moment of a light breeze (a picture is the same on every run, and cloth does not hang like a board in it).
#ifndef IW_SMALL_LIFE_INCLUDED
#define IW_SMALL_LIFE_INCLUDED
#include "UnityCG.cginc"

float4 _IwWind;

inline float LifeTime () { return _IwWind.w > 0 ? _IwWind.w : 37.4; }
inline float LifeWind () { return _IwWind.w > 0 ? _IwWind.z : 0.55; }
inline float2 LifeWindDir () { return _IwWind.w > 0 ? _IwWind.xy : float2(-0.83, 0.56); }

// Small things fade out before their LODGroup ends them; quality Low halves its distances (QualitySettings.lodBias), IwSmallLife.cs passes the share on.
float _IwLifeReach;
inline float LifeReach () { return _IwLifeReach > 0 ? _IwLifeReach : 1; }

inline float Hash1 (float n) { return frac(sin(n * 12.9898) * 43758.5453); }
inline float2 Hash2 (float n) { return frac(sin(float2(n * 12.9898, n * 78.233 + 3.1)) * float2(43758.5453, 24634.6345)); }

// Pixels per metre at a distance (vertical), to keep tiny things at a size the grid of pixels can hold.
inline float PixelsPerMetre (float d) { return _ScreenParams.y * 0.5 * abs(UNITY_MATRIX_P._m11) / max(d, 0.05); }

// Ambient light of the place from the light probes, as the camera sees it (Gamma project).
inline half3 LifeProbe (half3 n) { return max(0, ShadeSH9(half4(n, 1))); }
#endif
