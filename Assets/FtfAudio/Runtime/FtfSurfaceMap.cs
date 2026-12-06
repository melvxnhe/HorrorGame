// FtfSurfaceMap.cs  -  PhysicMaterial -> FtfFootstepSet (S§5.2). Ep 1 matched `hit.collider.sharedMaterial` against per-surface lists and
// gave silent steps for unmapped colliders (KS§2.1, KS§2.4); ours falls back to `defaultSet` (Wood), never silent (F§16).
using System;
using UnityEngine;

[CreateAssetMenu(menuName = "FtfAudio/Surface Map", fileName = "FtfSurfaceMap")]
public class FtfSurfaceMap : ScriptableObject
{
    [Serializable]
    public struct Entry
    {
        public PhysicsMaterial material;
        public FtfFootstepSet set;
    }

    [Tooltip("Used when no hit below the feet has a mapped material (S§5.2: Wood).")]
    public FtfFootstepSet defaultSet;
    public Entry[] entries = new Entry[0];

    /// <summary>The set mapped to `m`, or null when `m` is null or not in the map.</summary>
    public FtfFootstepSet Find(PhysicsMaterial m)
    {
        if (m == null) return null;
        for (int i = 0; i < entries.Length; i++) if (entries[i].material == m) return entries[i].set;
        return null;
    }
}
