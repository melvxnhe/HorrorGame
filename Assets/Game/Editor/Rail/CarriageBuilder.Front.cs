// CarriageBuilder.Front.cs  -  the car from outside where the player stands beside it (graphics round 2, P8): the side skin with its drawn steel,
// stripes, rubbers and dirt (picture "side"), the rounded cab front with raked windscreen, lamps, destination and apron (picture "cab_front").
// The front is one smooth patch: Front(e, s, y) gives the point of the face at arc length s across the car (0 = middle) and height y, so lamps
// and display lie on the curve. The pictures are drawn by Tools/world/station/station_art.py: outside().
using System.Collections.Generic;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class CarriageBuilder
    {
        internal sealed partial class MeshKit
        {
            /// <summary>Smooth patch over points p[i, j] with uvs; normals are the mean of the faces round a point, turned to `want`.</summary>
            public void Patch(Vector3[,] p, Vector2[,] uv, Vector3 want)
            {
                int a = p.GetLength(0), b = p.GetLength(1); var n = new Vector3[a, b]; int first = V.Count; float flip = 0f;
                for (int i = 0; i + 1 < a; i++) for (int j = 0; j + 1 < b; j++)
                    {
                        Vector3 f = Vector3.Cross(p[i + 1, j + 1] - p[i, j], p[i, j + 1] - p[i + 1, j]);
                        n[i, j] += f; n[i + 1, j] += f; n[i, j + 1] += f; n[i + 1, j + 1] += f; flip += Vector3.Dot(f, want);
                    }
                float s = flip < 0f ? -1f : 1f;
                for (int i = 0; i < a; i++) for (int j = 0; j < b; j++) { V.Add(p[i, j]); N.Add((n[i, j] * s).normalized); U.Add(uv[i, j]); }
                for (int i = 0; i + 1 < a; i++) for (int j = 0; j + 1 < b; j++)
                    {
                        int q = first + i * b + j, r = q + b; bool up = Vector3.Dot(Vector3.Cross(V[r] - V[q], V[r + 1] - V[q]), N[q]) >= 0f;
                        if (up) { T[Sub].Add(q); T[Sub].Add(r); T[Sub].Add(r + 1); T[Sub].Add(q); T[Sub].Add(r + 1); T[Sub].Add(q + 1); }
                        else { T[Sub].Add(q); T[Sub].Add(r + 1); T[Sub].Add(r); T[Sub].Add(q); T[Sub].Add(q + 1); T[Sub].Add(r + 1); }
                    }
            }
        }

        // ------------------------------------------------------------------ side skin
        const float SidePic = 2.41f, SidePicLo = 1.0f, SidePicH = 2.6f;                // "side": from a door's middle to the middle of the window beside it, 1.0 .. 3.6 m
        const float CabSkinEnd = HalfBody - 0.5f, CabRoofEnd = HalfBody - 0.9f;       // where the rounded front takes over from the side and from the roof

        /// <summary>The steel at distance d from the middle of the door, height y.</summary>
        static Vector2 SideUV(float d, float y) { return ArtUV("side", d / SidePic, Mathf.Clamp01((y - SidePicLo) / SidePicH)); }

        /// <summary>From where to where the picture runs on the half e of the car: x (without sign) and the distance from the door's middle.</summary>
        static List<Vector2> SideRun(CarOptions o, int e)
        {
            var l = new List<Vector2> { new Vector2(0f, SidePic), new Vector2(2.41f, 0f), new Vector2(4.82f, SidePic), new Vector2(7.23f, 0f) };
            if (o.Cab(e)) { l.Add(new Vector2(8.01f, 0.78f)); l.Add(new Vector2(CabSkinEnd, 0.78f)); return l; }
            float w0 = 0f, w1 = 0f; foreach (var w in Windows(o)) if (Mathf.Min(e * w.x, e * w.y) > 7.23f) { w0 = Mathf.Min(e * w.x, e * w.y); w1 = Mathf.Max(e * w.x, e * w.y); }
            l.Add(new Vector2(8.03f, 0.80f)); l.Add(new Vector2(w0, 0.87f)); l.Add(new Vector2(w1, 2.36f)); l.Add(new Vector2(w1 + 0.045f, 2.405f)); l.Add(new Vector2(HalfBody, 2.405f));
            return l;
        }

        static void SideSkin(MeshKit k, CarOptions o, int s, List<Rect> holes)
        {
            float z = s * HalfW; Vector3 want = new Vector3(0, 0, s); Vector2 rub = UV(Cell.Rubber), seam = UV(Cell.Bogie);
            var all = new List<Rect>(holes);
            var cab = new List<Rect>(); for (int e = -1; e <= 1; e += 2) if (o.Cab(e)) cab.Add(e > 0 ? Rect.MinMaxRect(8.74f, 2.06f, 9.16f, 2.96f) : Rect.MinMaxRect(-9.16f, 2.06f, -8.74f, 2.96f));
            all.AddRange(cab);
            for (int e = -1; e <= 1; e += 2)
            {
                var run = SideRun(o, e);
                for (int i = 0; i + 1 < run.Count; i++)
                {
                    Vector2 a = run[i], b = run[i + 1]; float x0 = Mathf.Min(e * a.x, e * b.x), x1 = Mathf.Max(e * a.x, e * b.x); if (x1 - x0 < 1e-3f) continue;
                    var inside = new List<Rect>(); foreach (var h in all) inside.Add(h.xMax < x0 || h.xMin > x1 ? Rect.MinMaxRect(x0 - 1f, h.yMin, x0, h.yMax) : h);       // its heights split every piece: no T-joints
                    Grid(k, x0, x1, SkinBottom, SideTop, inside, null, (x, y) => new Vector3(x, y, z), (x, y, xm, ym) => SideUV(Mathf.Lerp(a.y, b.y, Mathf.InverseLerp(a.x, b.x, e * x)), y), want);
                }
            }
            foreach (var r in cab)          // the crew's door: dark pane 2 cm back in its rubber, the gap round the door, a grab rail on either side
            {
                float zi = s * (HalfW - 0.02f), zf = z + s * 0.002f;
                k.Quad(new Vector3(r.xMin, r.yMin, zi), new Vector3(r.xMax, r.yMin, zi), new Vector3(r.xMax, r.yMax, zi), new Vector3(r.xMin, r.yMax, zi), UV(Cell.CabBlack), want);
                k.Box(new Vector3(r.xMin, r.yMin, Mathf.Min(zi, z)), new Vector3(r.xMax, r.yMax, Mathf.Max(zi, z)), rub, rub, rub, rub, rub, rub, 1 | 2 | 4 | 8, true);
                foreach (float x in new[] { r.xMin - 0.07f, r.xMax + 0.07f })
                {
                    k.Quad(new Vector3(x - 0.006f, 1.10f, zf), new Vector3(x + 0.006f, 1.10f, zf), new Vector3(x + 0.006f, 3.10f, zf), new Vector3(x - 0.006f, 3.10f, zf), seam, want);
                    float xr = x + Mathf.Sign(x - r.center.x) * 0.035f; if (Mathf.Abs(xr) > CabSkinEnd - 0.02f) continue;
                    k.Cyl(new Vector3(xr, 1.35f, z + s * 0.045f), new Vector3(xr, 2.45f, z + s * 0.045f), 0.011f, 5, UV(Cell.SteelRail));
                    foreach (float y in new[] { 1.38f, 2.42f }) k.Box(new Vector3(xr - 0.008f, y - 0.008f, Mathf.Min(z, z + s * 0.045f)), new Vector3(xr + 0.008f, y + 0.008f, Mathf.Max(z, z + s * 0.045f)), UV(Cell.SteelRail), 4 | 8 | 1 | 2);
                }
                k.Quad(new Vector3(r.xMin - 0.07f, 3.095f, zf), new Vector3(r.xMax + 0.07f, 3.095f, zf), new Vector3(r.xMax + 0.07f, 3.107f, zf), new Vector3(r.xMin - 0.07f, 3.107f, zf), seam, want);
            }
            // what kind of train it is, over a window in the middle of the car; amber on black
            Vector3 right = new Vector3(-s, 0, 0), c = new Vector3(-s * 3.98f, 3.135f, z + s * 0.004f);
            k.Quad(c - right * 0.36f - Vector3.up * 0.105f, c + right * 0.36f - Vector3.up * 0.105f, c + right * 0.36f + Vector3.up * 0.105f, c - right * 0.36f + Vector3.up * 0.105f, UV(Cell.CabBlack), want);
            Picture(k, c + want * 0.003f, right, Vector3.up, 0.62f, 0.177f, "dest_led");
        }

        // ------------------------------------------------------------------ cab front
        // half outline of the face seen from above: x beyond HalfBody and z; the other half mirrors it
        static readonly Vector2[] FrontHalf = { new Vector2(0.115f, 0f), new Vector2(0.105f, 0.36f), new Vector2(0.075f, 0.74f), new Vector2(0.015f, 1.10f), new Vector2(-0.075f, 1.285f), new Vector2(-0.235f, 1.383f), new Vector2(-0.50f, 1.40f) };
        static float[] s_arc;
        static float[] FrontArc { get { if (s_arc == null) { s_arc = new float[FrontHalf.Length]; for (int i = 1; i < s_arc.Length; i++) s_arc[i] = s_arc[i - 1] + (FrontHalf[i] - FrontHalf[i - 1]).magnitude; } return s_arc; } }
        static float FrontWidth { get { return 2f * FrontArc[FrontArc.Length - 1]; } }

        /// <summary>Point of the cab front at end e: arc length s from the middle (its sign = the sign of z), height y; `off` metres in front of it.</summary>
        static Vector3 Front(int e, float s, float y, float off = 0f)
        {
            float a = Mathf.Abs(s); int i = 0; while (i + 2 < FrontArc.Length && a > FrontArc[i + 1]) i++;
            Vector2 q = Vector2.LerpUnclamped(FrontHalf[i], FrontHalf[i + 1], (a - FrontArc[i]) / (FrontArc[i + 1] - FrontArc[i]));
            float face = Mathf.Clamp01((q.x + 0.5f) / 0.5f), rake = y > 1.95f ? 0.155f * (y - 1.95f) : 0.35f * Mathf.Pow(Mathf.Max(0f, 1.42f - y), 2f);       // windscreen leans back, chin draws in
            return new Vector3(e * (HalfBody + q.x - face * rake + off), y, Mathf.Sign(s) * q.y);
        }

        static Vector2 FrontUV(int e, float s, float y) { return ArtUV("cab_front", Mathf.Clamp01(0.5f + e * s / FrontWidth), Mathf.Clamp01((y - SidePicLo) / SidePicH)); }

        static void CabFront(MeshKit k, int e)
        {
            Vector3 want = new Vector3(e, 0, 0); int half = FrontHalf.Length - 1, cols = 2 * half + 1;
            System.Func<int, float> S = i => (i < half ? -1f : 1f) * FrontArc[Mathf.Abs(i - half)];
            // face from the floor to the eave, then rounded back into the roof
            float[] ys = { SkinBottom, 1.20f, 1.45f, 1.95f, 2.65f, SideTop - 0.12f, SideTop }; const int cap = 4;
            var p = new Vector3[cols, ys.Length + cap]; var uv = new Vector2[cols, ys.Length + cap];
            for (int i = 0; i < cols; i++)
            {
                float s = S(i);
                for (int j = 0; j < ys.Length; j++) { p[i, j] = Front(e, s, ys[j]); uv[i, j] = FrontUV(e, s, ys[j]); }
                Vector3 top = p[i, ys.Length - 1]; float z = top.z, yr = RoofY(Mathf.Abs(z));
                for (int c = 1; c <= cap; c++)
                {
                    float t = c * Mathf.PI * 0.5f / cap;
                    p[i, ys.Length - 1 + c] = new Vector3(Mathf.Lerp(top.x, e * CabRoofEnd, 1f - Mathf.Cos(t)), Mathf.Lerp(SideTop, yr, Mathf.Sin(t)), z); uv[i, ys.Length - 1 + c] = FrontUV(e, s, SideTop);
                }
            }
            k.Patch(p, uv, want);
            // apron under the floor, drawn in and open for the coupler; underside
            var q = new Vector3[cols, 3]; var qu = new Vector2[cols, 3]; float[] qy = { 0.36f, 0.62f, SkinBottom }, qx = { -0.16f, -0.10f, -0.05f };
            for (int i = 0; i < cols; i++) for (int j = 0; j < 3; j++) { Vector3 f = p[i, 0]; float w = Mathf.Clamp01((Mathf.Abs(f.x) - CabSkinEnd) / 0.2f); q[i, j] = new Vector3(f.x + e * qx[j] * w, qy[j] + (Mathf.Abs(f.z) > 1.3f ? 0.10f * (2 - j) * 0.5f : 0f), f.z * 0.985f); qu[i, j] = UV(Cell.Underfloor); }
            k.Patch(q, qu, want);
            for (int i = 0; i + 1 < cols; i++) k.Quad(p[i, 0], p[i + 1, 0], new Vector3(e * CabSkinEnd, SkinBottom, p[i + 1, 0].z), new Vector3(e * CabSkinEnd, SkinBottom, p[i, 0].z), UV(Cell.Underfloor), Vector3.down);
            // anti-climber: three ribs over the coupler; coupler head
            for (int r = 0; r < 3; r++) k.Box(new Vector3(e * (HalfBody - 0.15f), 1.025f + r * 0.042f, -0.86f), new Vector3(e * (HalfBody + 0.105f), 1.047f + r * 0.042f, 0.86f), UV(Cell.StainlessDark), (e > 0 ? 1 : 2) | 4 | 8 | 16 | 32);
            float xc = e * RailLayout.CarLength * 0.5f;
            k.Box(new Vector3(e * (HalfBody - 0.2f), 0.70f, -0.11f), new Vector3(xc - e * 0.05f, 0.92f, 0.11f), UV(Cell.Bogie)); k.Box(new Vector3(xc - e * 0.08f, 0.66f, -0.16f), new Vector3(xc, 0.96f, 0.02f), UV(Cell.Underfloor));
            // destination in the mask, lenses in the housings (the Lamps meshes glow in front of them)
            FrontQuad(k, e, -0.42f, 0.42f, 3.055f, 3.285f, 0.024f, "dest_led", want);       // flat, the glass is not
            foreach (float s in new[] { -1f, 1f })
            {
                foreach (float h in HeadS) Disc(k, e, s * h, LampY, LampR + 0.012f, 0.004f, UV(Cell.HeadLens));
                FrontQuad(k, e, s * TailS0, s * TailS1, LampY - 0.045f, LampY + 0.045f, 0.004f, null, want);
            }
        }

        /// <summary>A flat piece on the face between two arcs; picture or the tail lens.</summary>
        static void FrontQuad(MeshKit k, int e, float s0, float s1, float y0, float y1, float off, string id, Vector3 want)
        {
            if (e * (s1 - s0) < 0f) { float t = s0; s0 = s1; s1 = t; }      // s0 = left for the one who looks at it
            Vector3 a = Front(e, s0, y0, off), b = Front(e, s1, y0, off), c = Front(e, s1, y1, off), d = Front(e, s0, y1, off);
            if (id == null) k.Quad(a, b, c, d, UV(Cell.TailLens), want); else k.Quad(a, b, c, d, ArtUV(id, 0, 0), ArtUV(id, 1, 0), ArtUV(id, 1, 1), ArtUV(id, 0, 1), want);
        }

        static void Disc(MeshKit k, int e, float s, float y, float r, float off, Vector2 uv)
        {
            const int n = 12; Vector3 c = Front(e, s, y, off);
            for (int i = 0; i < n; i++)
            {
                float a = i * Mathf.PI * 2f / n, b = (i + 1) * Mathf.PI * 2f / n;
                k.Tri(c, Front(e, s + Mathf.Cos(a) * r, y + Mathf.Sin(a) * r, off), Front(e, s + Mathf.Cos(b) * r, y + Mathf.Sin(b) * r, off), uv, new Vector3(e, 0, 0));
            }
        }

        static float RoofY(float z)
        {
            for (int i = 0; i + 1 < RoofProfile.Length; i++) if (z >= RoofProfile[i + 1].x) return Mathf.Lerp(RoofProfile[i].y, RoofProfile[i + 1].y, Mathf.InverseLerp(RoofProfile[i].x, RoofProfile[i + 1].x, z));
            return RoofCrown;
        }

        // lamps in the drawn housings (|s| 0.46 .. 1.12, y 1.505 .. 1.735): two round head lamps outside, the tail lamp a bar inside
        const float LampY = 1.62f, LampR = 0.062f, TailS0 = 0.51f, TailS1 = 0.69f;
        static readonly float[] HeadS = { 0.83f, 1.005f };

        static MeshKit LampMesh(int e, bool head)
        {
            var k = new MeshKit(1);
            foreach (float s in new[] { -1f, 1f })
                if (head) foreach (float h in HeadS) Disc(k, e, s * h, LampY, LampR, 0.010f, new Vector2(0.5f, 0.5f));
                else
                {
                    float a = s * (TailS0 + 0.01f), b = s * (TailS1 - 0.01f);
                    k.Quad(Front(e, a, LampY - 0.035f, 0.010f), Front(e, b, LampY - 0.035f, 0.010f), Front(e, b, LampY + 0.035f, 0.010f), Front(e, a, LampY + 0.035f, 0.010f), new Vector2(0.5f, 0.5f), new Vector3(e, 0, 0));
                }
            return k;
        }
    }
}
