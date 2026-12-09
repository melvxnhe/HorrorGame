// IwSpawnPoint.cs  -  a spawn / capture point of the layout (Assets/Iwatsuki/Layout/iwatsuki_layout.json "spawns", WORLD.md): the transform is
// the feet position with yaw = compass facing (0 = north = +Z, 90 = east = +X); the eye is eyeHeight above it. Pitch in degrees as the layout
// gives it: positive = looking UP (the layout's "mound" view uses +3 to see the retaining wall). Used by IwWorldCapture and by game code.
using UnityEngine;

namespace Iwatsuki
{
    public class IwSpawnPoint : MonoBehaviour
    {
        public string id = "origin";
        [Tooltip("Compass bearing the view faces, degrees (0 = north, 90 = east).")] public float facing;
        [Tooltip("Degrees, positive = up (layout convention).")] public float pitch;
        public float eyeHeight = 1.6f;
        [TextArea] public string note;

        public Vector3 Feet { get { return transform.position; } }
        public Vector3 Eye { get { return transform.position + Vector3.up * eyeHeight; } }
        /// <summary>Camera rotation for this view (Unity: positive X rotation looks down, hence -pitch).</summary>
        public Quaternion ViewRotation { get { return Quaternion.Euler(-pitch, facing, 0f); } }
    }
}
