// PhoneRouteLine.cs  -  the route of みちしるべ drawn as a uGUI mesh (RP R4): a thick blue line (#2D7FF9) with a white casing and
// round joints, in the local pixel space of the map content (so it pans and zooms with the map picture). The mesh is rebuilt
// only when the route or the zoom changes (SetRoute / SetWidth), never per frame.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class PhoneRouteLine : MaskableGraphic
    {
        public Color fill = new Color(0x2D / 255f, 0x7F / 255f, 0xF9 / 255f, 1f);
        public Color casing = Color.white;
        [Tooltip("Line width in local units (the caller divides the on-screen width by the map zoom).")] public float width = 8f;
        public float casingExtra = 4f;
        readonly List<Vector2> pts = new List<Vector2>(64);

        public int PointCount { get { return pts.Count; } }

        public void SetRoute(List<Vector2> localPoints)
        {
            pts.Clear();
            if (localPoints != null) pts.AddRange(localPoints);
            SetVerticesDirty();
        }

        public void SetWidth(float w, float casingW)
        {
            if (Mathf.Approximately(w, width) && Mathf.Approximately(casingW, casingExtra)) return;
            width = w; casingExtra = casingW; SetVerticesDirty();
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (pts.Count < 2) return;
            Stroke(vh, width + 2f * casingExtra, casing);
            Stroke(vh, width, fill);
        }

        void Stroke(VertexHelper vh, float w, Color c)
        {
            float h = w * 0.5f;
            for (int i = 0; i + 1 < pts.Count; i++)
            {
                Vector2 a = pts[i], b = pts[i + 1], d = b - a;
                float L = d.magnitude; if (L < 1e-4f) continue;
                var n = new Vector2(-d.y, d.x) / L * h;
                Quad(vh, a - n, a + n, b + n, b - n, c);
            }
            for (int i = 0; i < pts.Count; i++) Disc(vh, pts[i], h, c);
        }

        static void Quad(VertexHelper vh, Vector2 p0, Vector2 p1, Vector2 p2, Vector2 p3, Color c)
        {
            int k = vh.currentVertCount;
            vh.AddVert(p0, c, Vector2.zero); vh.AddVert(p1, c, Vector2.zero); vh.AddVert(p2, c, Vector2.zero); vh.AddVert(p3, c, Vector2.zero);
            vh.AddTriangle(k, k + 1, k + 2); vh.AddTriangle(k, k + 2, k + 3);
        }

        static void Disc(VertexHelper vh, Vector2 p, float r, Color c)
        {
            const int N = 10;
            int k = vh.currentVertCount;
            vh.AddVert(p, c, Vector2.zero);
            for (int i = 0; i <= N; i++)
            {
                float a = i * Mathf.PI * 2f / N;
                vh.AddVert(p + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r, c, Vector2.zero);
                if (i > 0) vh.AddTriangle(k, k + i, k + i + 1);
            }
        }
    }
}
