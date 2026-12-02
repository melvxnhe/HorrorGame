// LookRoiMarker.cs  -  demo only. Marks a world-space box that the capture tool projects to a screen rectangle
// (ROI for Tools/look_check.py, sidecar JSON). The box is the transform's local unit cube scaled by `size`.
using UnityEngine;

namespace LookLab
{
    public enum RoiKind { DarkFlat, VerticalEdge, HorizontalEdge, FlatField }

    public class LookRoiMarker : MonoBehaviour
    {
        public RoiKind kind = RoiKind.DarkFlat;
        [Tooltip("Capture pose this ROI applies to (name of a child of CapturePoses).")]
        public string pose = "";
        [Tooltip("Box size in metres (local axes).")]
        public Vector3 size = Vector3.one;

        public Vector3[] Corners()
        {
            var c = new Vector3[8]; int i = 0;
            for (int x = -1; x <= 1; x += 2)
                for (int y = -1; y <= 1; y += 2)
                    for (int z = -1; z <= 1; z += 2)
                        c[i++] = transform.TransformPoint(new Vector3(x * size.x * 0.5f, y * size.y * 0.5f, z * size.z * 0.5f));
            return c;
        }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = Color.cyan; Gizmos.matrix = transform.localToWorldMatrix; Gizmos.DrawWireCube(Vector3.zero, size);
        }
    }
}
