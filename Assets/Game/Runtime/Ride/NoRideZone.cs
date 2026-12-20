// NoRideZone.cs  -  a place the bike may not be ridden (or parked) (Design/Bike/PLAN.md "No-ride zones", BUILD_PROMPT 6.6, DECISIONS
// BK-7). An oriented box like Iwatsuki.IwIndoorZone, or a polygon (x/z pairs in world space, e.g. the Atago mound outline). No physics,
// no collider: BikeRider tests the bike's position against every enabled zone once a frame (a handful of zones, no allocation).
// Riding into a NoRide zone brakes the bike to 0 over 0.3 s, gets the player off and parks the bike just outside. A NoPark zone only
// refuses parking (zebra crossings, the level crossing, doorways). Every IwIndoorZone (the café, a home) also counts as NoRide.
// Built by GameAssembler.Bike from Assets/Game/Content/bike.json; a story can add one at run time.
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public enum RideZoneKind { NoRide = 0, NoPark = 1 }

    [ExecuteAlways]                     // registered in edit mode too (assembler checks, edit-mode tests); no Update
    [DisallowMultipleComponent]
    public sealed class NoRideZone : MonoBehaviour
    {
        public RideZoneKind kind = RideZoneKind.NoRide;
        [Tooltip("Box size in this transform's local axes (m), measured from the transform's y; ignored when outline is set.")]
        public Vector3 size = new Vector3(4f, 6f, 4f);
        [Tooltip("Optional polygon in world x/z (pairs). When set, the zone is the prism over it between y - 2 and y + size.y.")]
        public Vector2[] outline = new Vector2[0];
        [Tooltip("Prompt shown when the player is put on foot here (empty = the bike.json default).")]
        public string reason = "";
        [Tooltip("Only for motor vehicles (the rental e-scooter, Design/Scooter SC-6): the bike and walking ignore it.")]
        public bool motorOnly;

        /// <summary>True while the ridden vehicle has a motor (BikeRider sets it on getting on / off): motorOnly zones count.</summary>
        public static bool Motor;

        static readonly List<NoRideZone> all = new List<NoRideZone>();
        public static int Count { get { return all.Count; } }
        public static NoRideZone Get(int i) { return all[i]; }

        void OnEnable() { if (!all.Contains(this)) all.Add(this); }
        void OnDisable() { all.Remove(this); }

        public bool Contains(Vector3 world, float margin = 0f)
        {
            if (outline != null && outline.Length >= 3)
            {
                float y0 = transform.position.y;
                if (world.y < y0 - 2f || world.y > y0 + size.y) return false;
                return InPolygon(outline, world.x, world.z) || (margin > 0f && EdgeDistance(outline, world.x, world.z) < margin);
            }
            Vector3 p = transform.InverseTransformPoint(world);
            return Mathf.Abs(p.x) <= size.x * 0.5f + margin && Mathf.Abs(p.z) <= size.z * 0.5f + margin && p.y >= -2f && p.y <= size.y;
        }

        /// <summary>The nearest point just outside this zone (x/z), `gap` metres past the border, at the query point's height.</summary>
        public Vector3 NearestOutside(Vector3 world, float gap)
        {
            if (outline != null && outline.Length >= 3)
            {
                Vector2 q = new Vector2(world.x, world.z), best = q; float bd = float.MaxValue;
                for (int i = 0; i < outline.Length; i++)
                {
                    Vector2 a = outline[i], b = outline[(i + 1) % outline.Length];
                    Vector2 c = ClosestOnSegment(a, b, q); float d = (c - q).sqrMagnitude;
                    if (d < bd) { bd = d; best = c; }
                }
                Vector2 dir = best - q; if (!InPolygon(outline, q.x, q.y)) dir = -dir;
                if (dir.sqrMagnitude < 1e-6f) dir = Vector2.right;
                Vector2 o = best + dir.normalized * gap;
                return new Vector3(o.x, world.y, o.y);
            }
            Vector3 p = transform.InverseTransformPoint(world);
            float hx = size.x * 0.5f + gap, hz = size.z * 0.5f + gap;
            float dxp = hx - p.x, dxn = p.x + hx, dzp = hz - p.z, dzn = p.z + hz;
            float m = Mathf.Min(Mathf.Min(dxp, dxn), Mathf.Min(dzp, dzn));
            if (m == dxp) p.x = hx; else if (m == dxn) p.x = -hx; else if (m == dzp) p.z = hz; else p.z = -hz;
            Vector3 w = transform.TransformPoint(p); w.y = world.y;
            return w;
        }

        /// <summary>The first enabled zone of `kind` (NoPark also matches NoRide zones) that contains the point, or null.</summary>
        public static NoRideZone At(Vector3 world, RideZoneKind kind, float margin = 0f)
        {
            for (int i = 0; i < all.Count; i++)
            {
                var z = all[i];
                if (z == null || !z.isActiveAndEnabled) continue;
                if (kind == RideZoneKind.NoRide && z.kind != RideZoneKind.NoRide) continue;
                if (z.motorOnly && !Motor) continue;
                if (z.Contains(world, margin)) return z;
            }
            return null;
        }

        /// <summary>True when riding is not allowed at the point: a NoRide zone or an indoor zone (café, home).</summary>
        public static bool NoRideAt(Vector3 world) { return At(world, RideZoneKind.NoRide) != null || Iwatsuki.IwIndoorZone.Inside(world); }

        public static bool InPolygon(Vector2[] poly, float x, float z)
        {
            bool inside = false;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
            {
                Vector2 a = poly[i], b = poly[j];
                if (((a.y > z) != (b.y > z)) && (x < (b.x - a.x) * (z - a.y) / (b.y - a.y) + a.x)) inside = !inside;
            }
            return inside;
        }

        static float EdgeDistance(Vector2[] poly, float x, float z)
        {
            Vector2 q = new Vector2(x, z); float best = float.MaxValue;
            for (int i = 0; i < poly.Length; i++) best = Mathf.Min(best, (ClosestOnSegment(poly[i], poly[(i + 1) % poly.Length], q) - q).magnitude);
            return best;
        }

        static Vector2 ClosestOnSegment(Vector2 a, Vector2 b, Vector2 q)
        {
            Vector2 ab = b - a; float l = ab.sqrMagnitude;
            float t = l < 1e-8f ? 0f : Mathf.Clamp01(Vector2.Dot(q - a, ab) / l);
            return a + ab * t;
        }

#if UNITY_EDITOR
        void OnDrawGizmos()
        {
            Gizmos.color = kind == RideZoneKind.NoRide ? new Color(1f, 0.3f, 0.2f, 0.9f) : new Color(1f, 0.8f, 0.2f, 0.9f);
            if (outline != null && outline.Length >= 3)
            {
                float y = transform.position.y + 0.2f;
                for (int i = 0; i < outline.Length; i++)
                {
                    Vector2 a = outline[i], b = outline[(i + 1) % outline.Length];
                    Gizmos.DrawLine(new Vector3(a.x, y, a.y), new Vector3(b.x, y, b.y));
                }
                return;
            }
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawWireCube(new Vector3(0f, size.y * 0.5f, 0f), size);
        }
#endif
    }
}
