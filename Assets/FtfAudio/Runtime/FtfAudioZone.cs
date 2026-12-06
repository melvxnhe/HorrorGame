// FtfAudioZone.cs  -  axis-aligned box that sets the bed level Quiet / Loud (S§4.3). Tested against the LISTENER position by
// FtfAmbienceController every frame: no physics, no colliders, so it works in edit-mode checks too. A listener outside every
// Quiet zone is in the loud zone (the default).
using System.Collections.Generic;
using UnityEngine;

public enum FtfZoneLevel { Quiet, Loud }

[DisallowMultipleComponent]
public class FtfAudioZone : MonoBehaviour
{
    public FtfZoneLevel level = FtfZoneLevel.Quiet;
    [Tooltip("Box centre as an offset from this transform's position, metres (world axes: the box is not rotated).")]
    public Vector3 center = Vector3.zero;
    public Vector3 size = new Vector3(4f, 2.6f, 4f);

    static readonly List<FtfAudioZone> all = new List<FtfAudioZone>();
    public static IReadOnlyList<FtfAudioZone> All { get { return all; } }

    void OnEnable() { if (!all.Contains(this)) all.Add(this); }
    void OnDisable() { all.Remove(this); }

    public Vector3 WorldCenter { get { return transform.position + center; } }

    /// <summary>True if the world point lies inside the box (edges inclusive).</summary>
    public bool Contains(Vector3 p)
    {
        Vector3 c = WorldCenter, h = size * 0.5f;
        return Mathf.Abs(p.x - c.x) <= h.x && Mathf.Abs(p.y - c.y) <= h.y && Mathf.Abs(p.z - c.z) <= h.z;
    }

    /// <summary>The first enabled Quiet zone containing `p`, or null (= loud).</summary>
    public static FtfAudioZone FindQuiet(Vector3 p)
    {
        for (int i = 0; i < all.Count; i++) if (all[i] != null && all[i].level == FtfZoneLevel.Quiet && all[i].Contains(p)) return all[i];
        return null;
    }

    /// <summary>Static form of Contains: true if `p` is inside any enabled Quiet zone.</summary>
    public static bool InQuietZone(Vector3 p) { return FindQuiet(p) != null; }

    void OnDrawGizmos()
    {
        Gizmos.color = level == FtfZoneLevel.Quiet ? new Color(0.2f, 0.6f, 1f, 0.9f) : new Color(1f, 0.6f, 0.1f, 0.9f);
        Gizmos.DrawWireCube(WorldCenter, size);
    }
}
