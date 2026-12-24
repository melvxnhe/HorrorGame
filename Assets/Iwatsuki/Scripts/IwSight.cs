// IwSight.cs  -  can a point of the world be seen from another one, or is something in the way that really hides it? One answer for everything that
// waits until the player does not see it: vehicles that leave (IwTrafficSystem, 07-3, FR-131) and the café that closes (Game.CafeHours, CL-2).
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    public static class IwSight
    {
        static int mask;
        static readonly List<Material> mats = new List<Material>(16);

        /// <summary>Something between the two points hides one from the other. What does not hide (a fence, the café window, an invisible box) is looked
        /// through: on from 2 cm behind it. Vehicles never hide anything: they drive on. No allocation.</summary>
        public static bool Blocked(Vector3 from, Vector3 to)
        {
            if (mask == 0) mask = ~((1 << Mathf.Max(0, LayerMask.NameToLayer("Vehicle"))) | (1 << 2));   // not vehicles, not Ignore Raycast
            var d = to - from; float m = d.magnitude;
            if (m < 0.01f) return false;
            d /= m;
            for (int i = 0; i < 24 && m > 0.02f; i++)
            {
                RaycastHit h;
                if (!Physics.Raycast(from, d, out h, m, mask, QueryTriggerInteraction.Ignore)) return false;
                if (Hides(h)) return true;
                float step = h.distance + 0.02f; from += d * step; m -= step;
            }
            return false;
        }

        /// <summary>Does the thing this ray hit hide what is behind it (FR-131)? Only the opaque parts of the world meshes, whose colliders sit on their
        /// renderers. Not a chain-link or bar fence, not the café window (cutout and transparent materials; one wall chunk holds both kinds, so the
        /// triangle's sub-mesh decides); not a collider nothing is drawn on: the boxes under World/Boundaries, and the box round a small kit piece (a
        /// bicycle shelter, a clothes rack), which is larger than what one sees of it. No allocation.</summary>
        static bool Hides(RaycastHit h)
        {
            MeshRenderer r;
            if (!h.collider.TryGetComponent(out r)) return false;
            r.GetSharedMaterials(mats);
            var mc = h.collider as MeshCollider;
            var mesh = mc != null ? mc.sharedMesh : null;
            if (mesh != null && h.triangleIndex >= 0)
            {
                long at = h.triangleIndex * 3L;
                for (int i = 0; i < mesh.subMeshCount && i < mats.Count; i++) { long n = mesh.GetIndexCount(i); if (at < n) return Opaque(mats[i]); at -= n; }
            }
            for (int i = 0; i < mats.Count; i++) if (!Opaque(mats[i])) return false;
            return mats.Count > 0;
        }

        static bool Opaque(Material m) { return m != null && m.renderQueue < (int)UnityEngine.Rendering.RenderQueue.AlphaTest; }
    }
}
