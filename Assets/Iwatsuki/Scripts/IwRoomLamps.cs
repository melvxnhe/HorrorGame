// IwRoomLamps.cs  -  the lamp bodies of one room, for the pictures of them in polished things and window glass (shaders IW/Interior with _LAMPS and
// IW/InteriorGlass, IwRoomLamps.cginc; graphics loop r2, FR-350). Hands a small table to the shaders; it lights nothing. Built by
// GameAssembler.CafeLamps.cs from cafe.json ("lampImages"). One room at a time: the last one that was switched on.
// A lamp with `follow` is there while that light burns (wall switches, the corridor's sensor); `open` / `closed`: the two cafés of the night
// scene (CafeHours calls Show). Writes only when something changed; no allocation.
using System;
using UnityEngine;

namespace Iwatsuki
{
    [ExecuteAlways, DisallowMultipleComponent]
    public sealed class IwRoomLamps : MonoBehaviour
    {
        /// <summary>IW_ROOM_LAMPS of the shader.</summary>
        public const int Most = 40;

        [Serializable]
        public struct Lamp
        {
            public string name;
            public Vector3 at; public float radius;
            [Tooltip("Half the tube as a vector; zero = a ball.")] public Vector3 tube;
            [Tooltip("Cosine of the half angle of a can that shines straight down; -1 = seen from everywhere.")] public float cone;
            public Color color;
            [Tooltip("Floor plan from which it can be seen, axes of the room: x0, y0, x1, y1.")] public Vector4 box;
            public Light follow;
            public bool open, closed;
        }

        [Tooltip("Origin of the room's axes (world x, z), cosine and sine of its yaw.")] public Vector4 frame;
        public Lamp[] lamps = new Lamp[0];
        [Tooltip("The café is open (night scene: CafeHours).")] public bool open = true;
        [Tooltip("Brightness of the pictures while it is open: below 1 in the night scene, whose picture is turned up more than the evening's.")] public float openLook = 1f;

        static readonly int Pos = Shader.PropertyToID("_IwLampPos"), Axis = Shader.PropertyToID("_IwLampAxis"), Tint = Shader.PropertyToID("_IwLampColor"),
                            Box = Shader.PropertyToID("_IwLampBox"), Frame = Shader.PropertyToID("_IwLampFrame"), Count = Shader.PropertyToID("_IwLampCount");
        static IwRoomLamps on;
        readonly Vector4[] pos = new Vector4[Most], axis = new Vector4[Most], tint = new Vector4[Most], box = new Vector4[Most];
        int burning = -1;

        /// <summary>Lamps in the table now.</summary>
        public int Shown { get; private set; }

        void OnEnable() { on = this; Camera.onPreCull += Look; Refresh(); }
        void OnDisable()
        {
            Camera.onPreCull -= Look;
            if (on != this) return;
            on = null; Shader.SetGlobalFloat(Count, 0f);
        }
        void OnValidate() { if (isActiveAndEnabled) Refresh(); }

        /// <summary>The open or the closed café of the night scene.</summary>
        public void Show(bool isOpen) { if (open == isOpen) return; open = isOpen; if (isActiveAndEnabled) Refresh(); }

        void Look(Camera _) { if (on == this && Burning() != burning) Refresh(); }

        /// <summary>Which of the lamps with a switch burn, as bits (in the order of the list).</summary>
        int Burning()
        {
            int b = 0, k = 0;
            for (int i = 0; i < lamps.Length; i++)
            {
                var f = lamps[i].follow; if (f == null) continue;
                if (f.enabled && f.intensity > 0f && f.gameObject.activeInHierarchy) b |= 1 << (k & 31);
                k++;
            }
            return b;
        }

        /// <summary>Hands the lamps that burn now to the shaders.</summary>
        public void Refresh()
        {
            burning = Burning(); int n = 0; float look = open ? openLook : 1f;
            for (int i = 0; i < lamps.Length && n < Most; i++)
            {
                var l = lamps[i];
                if (!(open ? l.open : l.closed) || (l.follow != null && !(l.follow.enabled && l.follow.intensity > 0f && l.follow.gameObject.activeInHierarchy))) continue;
                pos[n] = new Vector4(l.at.x, l.at.y, l.at.z, l.radius); axis[n] = new Vector4(l.tube.x, l.tube.y, l.tube.z, l.cone);
                tint[n] = new Vector4(l.color.r * look, l.color.g * look, l.color.b * look, 0f); box[n] = l.box; n++;
            }
            Shown = n;
            Shader.SetGlobalVectorArray(Pos, pos); Shader.SetGlobalVectorArray(Axis, axis); Shader.SetGlobalVectorArray(Tint, tint); Shader.SetGlobalVectorArray(Box, box);
            Shader.SetGlobalVector(Frame, frame); Shader.SetGlobalFloat(Count, n);
        }
    }
}
