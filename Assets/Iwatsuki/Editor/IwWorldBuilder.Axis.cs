// IwWorldBuilder.Axis.cs  -  the axis self-check (WORLD.md "Coordinates"): IW_AxisProbe.fbx (Tools/world/unity/axis_probe.py) has its tip vertex,
// the vertex farthest from the origin, at Blender (10, 20, 3). Under the axis wrapper it must land at Unity (10, 3, 20) = world grid (x, y, z).
// Logs `FTF-CHECK world axis mapping: PASS|FAIL <found>`; on FAIL also the wrapper rotation that would pass (change IwWorldConfig.AxisWrapperEuler).
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        /// <summary>Returns the tip position found under the configured wrapper, or null when the probe is missing or unreadable.</summary>
        public static Vector3? FindAxisProbeTip(Quaternion wrapperRotation)
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(IwWorldConfig.AxisProbePath);
            if (model == null) return null;
            var wrap = new GameObject("AxisProbeCheck") { hideFlags = HideFlags.DontSave };
            wrap.transform.rotation = wrapperRotation;
            var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, wrap.transform);
            Vector3? best = null; float bestD = -1f;
            foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true))
            {
                var mesh = mf.sharedMesh; if (mesh == null || !mesh.isReadable) continue;
                foreach (var v in mesh.vertices)
                {
                    var w = mf.transform.TransformPoint(v);
                    if (w.sqrMagnitude > bestD) { bestD = w.sqrMagnitude; best = w; }
                }
            }
            Object.DestroyImmediate(wrap);
            return best;
        }

        static void CheckAxisMapping(Result res)
        {
            var want = IwWorldConfig.AxisProbeExpectedUnity;
            var found = FindAxisProbeTip(Quaternion.Euler(IwWorldConfig.AxisWrapperEuler));
            if (found == null)
            {
                Warn(res, "world axis mapping: probe " + IwWorldConfig.AxisProbePath + " missing or not readable (run Tools/world/unity/axis_probe.py; import rule sets Read/Write on it)");
                return;
            }
            bool pass = (found.Value - want).magnitude < 0.02f;
            Check(res, "world axis mapping", pass, V(found.Value) + " expected " + V(want) + " (wrapper euler " + V(IwWorldConfig.AxisWrapperEuler) + ")");
            if (pass) return;
            // suggest: the raw position without wrapper, then every axis-aligned rotation (24) that maps it onto the expected point
            var raw = FindAxisProbeTip(Quaternion.identity).Value;
            var angles = new[] { 0f, 90f, 180f, 270f };
            var hits = (from x in angles from y in angles from z in angles
                        let q = Quaternion.Euler(x, y, z)
                        where (q * raw - want).magnitude < 0.02f
                        select new Vector3(x, y, z)).ToList();
            Debug.LogError("FTF-CHECK world axis mapping: raw import puts the tip at " + V(raw) + "; " +
                           (hits.Count > 0 ? "set IwWorldConfig.AxisWrapperEuler = " + V(hits[0]) + " (all candidates: " + string.Join(" ", hits.Select(V).ToArray()) + ")"
                                           : "no rotation maps it: the import mirrors an axis (check bakeAxisConversion / the FBX export axes in wlib.export_fbx)"));
        }
    }
}
