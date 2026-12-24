// IwMaterialLooks.cs  -  looks laid over the material registries: Tools/world/materials/looks/*.json. The registries themselves are written by the Blender
// generators (one owner per name); a look only replaces single fields of an entry, so a generator run never loses them. FR-164.
//   { "note": "...", "rules": [ { "match": ["IW_Car_Body*", "IW_Car_Trim"], "set": { "shader": "Iwatsuki/Paint", "props": { "_Dirt": 0.7 } } } ] }
// Rules apply in file and list order, later ones win; "props" are merged, every other field is replaced. A rule that matches nothing is a WARN.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public static class IwMaterialLooks
    {
        public const string Dir = IwWorldConfig.RegistryDir + "/looks";

        class Rule { public string file; public string[] match; public Dictionary<string, object> set; public int hits; }
        static List<Rule> rules;

        /// <summary>Reads the look files again (IwMaterialBuilder.LoadRegistry, once per run).</summary>
        public static void Load(List<string> problems)
        {
            rules = new List<Rule>();
            if (!Directory.Exists(Dir)) return;
            foreach (var file in Directory.GetFiles(Dir, "*.json").OrderBy(f => f, StringComparer.Ordinal))
            {
                try
                {
                    foreach (var o in J.A(J.O(IwJson.Parse(File.ReadAllText(file))), "rules"))
                    {
                        var d = J.O(o);
                        rules.Add(new Rule { file = Path.GetFileName(file), match = J.A(d, "match").OfType<string>().ToArray(), set = J.O(J.Get(d, "set")) });
                    }
                }
                catch (Exception e) { problems?.Add("look file " + file + " unreadable: " + e.Message); }
            }
        }

        static bool Matches(string rule, string name)
        {
            return rule.EndsWith("*", StringComparison.Ordinal) ? name.StartsWith(rule.Substring(0, rule.Length - 1), StringComparison.Ordinal) : rule == name;
        }

        /// <summary>The registry entry with every matching look laid over it (a copy; the entry itself when none matches).</summary>
        public static Dictionary<string, object> Over(string name, Dictionary<string, object> entry)
        {
            var r = entry;
            foreach (var u in rules ?? new List<Rule>())
            {
                if (!u.match.Any(m => Matches(m, name))) continue;
                u.hits++;
                if (ReferenceEquals(r, entry)) r = new Dictionary<string, object>(entry);
                foreach (var kv in u.set)
                {
                    var add = kv.Key == "props" ? J.O(kv.Value) : null; var had = add != null ? J.O(J.Get(r, "props")) : null;
                    if (had == null) { r[kv.Key] = kv.Value; continue; }
                    var both = new Dictionary<string, object>(had); foreach (var p in add) both[p.Key] = p.Value;
                    r["props"] = both;
                }
            }
            return r;
        }

        public static IEnumerable<string> Unused() { return (rules ?? new List<Rule>()).Where(u => u.hits == 0).Select(u => u.file + ": " + string.Join(", ", u.match)); }
    }
}
