// IwIndoorZone.cs  -  an oriented box that counts as "indoors" for the town sound layer (phase T, DECISIONS T-9). Placed by generator code
// (Game.EditorTools.GameAssembler.Cafe puts one over the café room); IwTownSoundscape tests the listener against every enabled zone at
// its 4 Hz tick and lowers the whole town layer (cicadas, bell, chime) by the profile's indoor dB. Unlike FtfAudioZone (world-axis box,
// S§4.3) this box follows the transform's rotation, because the café stands at 145 degrees and an axis-aligned box would cover the street.
// No physics, no colliders, no allocation per test.
using System.Collections.Generic;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public sealed class IwIndoorZone : MonoBehaviour
    {
        [Tooltip("Box size in this transform's local axes (m): x = width, y = height (from the transform's y up), z = depth.")]
        public Vector3 size = new Vector3(12f, 3.5f, 14f);

        [Tooltip("Added to the outdoor ambience bed while the listener is in this box (dB, 0 = unchanged). Buildings with walls about -12.")]
        public float bedOffsetDb = 0f;

        static readonly List<IwIndoorZone> all = new List<IwIndoorZone>();
        public static int Count { get { return all.Count; } }

        void OnEnable() { if (!all.Contains(this)) all.Add(this); }
        void OnDisable() { all.Remove(this); }

        /// <summary>True if the world point lies inside the box (x and z centred on the transform, y from the transform up to size.y).</summary>
        public bool Contains(Vector3 world)
        {
            Vector3 p = transform.InverseTransformPoint(world);       // the zone object is never scaled (builder sets scale 1)
            return Mathf.Abs(p.x) <= size.x * 0.5f && Mathf.Abs(p.z) <= size.z * 0.5f && p.y >= -0.5f && p.y <= size.y;
        }

        /// <summary>True if `world` is inside any enabled indoor zone.</summary>
        public static bool Inside(Vector3 world)
        {
            for (int i = 0; i < all.Count; i++) if (all[i] != null && all[i].Contains(world)) return true;
            return false;
        }

        /// <summary>Bed offset of the zone `world` is in; the strongest cut wins; 0 outside.</summary>
        public static float BedOffsetAt(Vector3 world)
        {
            float db = 0f;
            for (int i = 0; i < all.Count; i++) if (all[i] != null && all[i].bedOffsetDb < db && all[i].Contains(world)) db = all[i].bedOffsetDb;
            return db;
        }

#if UNITY_EDITOR
        void OnDrawGizmos()
        {
            Gizmos.color = new Color(0.3f, 0.9f, 0.5f, 0.9f);
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawWireCube(new Vector3(0f, size.y * 0.5f, 0f), size);
        }
#endif
    }
}
