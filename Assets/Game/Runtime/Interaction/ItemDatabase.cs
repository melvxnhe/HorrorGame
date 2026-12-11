// ItemDatabase.cs  -  pocket item definitions from Assets/Game/Content/items.json (Phase C, PLAN C2; RP R6). Loaded once from the
// TextAsset the Interactor carries (wired by GameAssembler.Interaction); unknown ids fall back to the id as the name.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    [Serializable]
    public class ItemDef
    {
        public string id = "", name = "", nameJa = "", description = "", transcript = "", inspectModel = "";
        public bool placeholder;
    }

    public static class ItemDatabase
    {
        [Serializable] class ItemList { public List<ItemDef> items = new List<ItemDef>(); }

        static Dictionary<string, ItemDef> map;
        static readonly List<ItemDef> list = new List<ItemDef>();

        public static bool Loaded { get { return map != null; } }
        public static IList<ItemDef> All { get { return list; } }

        /// <summary>Parses items.json; returns the number of items (0 and a warning on a bad file).</summary>
        public static int Load(string json)
        {
            map = new Dictionary<string, ItemDef>(); list.Clear();
            try
            {
                var l = JsonUtility.FromJson<ItemList>(json);
                if (l != null && l.items != null)
                    foreach (var d in l.items)
                        if (d != null && !string.IsNullOrEmpty(d.id) && !map.ContainsKey(d.id)) { map[d.id] = d; list.Add(d); }
            }
            catch (Exception e) { Debug.LogWarning("ItemDatabase: items.json unreadable: " + e.Message); }
            return list.Count;
        }

        public static void EnsureLoaded(TextAsset asset) { if (!Loaded && asset != null) Load(asset.text); }

        public static ItemDef Get(string id)
        {
            ItemDef d; return map != null && id != null && map.TryGetValue(id, out d) ? d : null;
        }
        public static bool Has(string id) { return Get(id) != null; }
        public static string NameOf(string id) { var d = Get(id); return d != null && !string.IsNullOrEmpty(d.name) ? d.name : id; }
    }
}
