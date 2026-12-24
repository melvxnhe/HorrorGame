// IwWorldBuilder.Beats.cs  -  the place-beat layer of a world scene (Living Iwatsuki M2, Design/TownLife/BUILD_PROMPT.md 6):
//   IwatsukiRuntime/Audio/Beats     IwBeatDirector (beats.json, the Beat_*.wav clips, the scene's listener, mixer group Positional)
//     Flicker_<beatId>              a TV-glow quad (IwBeatFlicker) at the "screen" of every beat with visual "tv_flicker": on a window or a TV set
// Generator code only, idempotent: PatchBeatsBatch replaces only the Beats object in the three baked scenes (no re-bake, like the town
// patch T-11); the full world build calls BuildBeats too. The quads cast and receive no shadows and are not lightmap static.
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        public const string BeatsDir = "Assets/Iwatsuki/Audio/Beats";
        public const string BeatsJsonPath = BeatsDir + "/beats.json";
        public const string BeatsFlickerMat = BeatsDir + "/BeatTvFlicker.mat";
        public const string BeatsObjectName = "Beats";

        public static void PatchBeatsBatch() { RunBatch(() => IwWorldConfig.All.Select(PatchBeats).ToList().All(ok => ok)); }

        static bool PatchBeats(IwTimeSet ts)
        {
            string path = IwWorldConfig.ScenePath(ts);
            if (!File.Exists(path)) { Debug.LogWarning("FTF-CHECK WARN beats patch: scene missing, skipped: " + path); return true; }
            var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
            var res = new Result();
            var rt = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "IwatsukiRuntime");
            Check(res, "beats patch " + ts.name + ": IwatsukiRuntime present", rt != null, scene.name);
            if (rt == null) return false;
            var audio = rt.transform.Find("Audio"); var al = rt.transform.Find("AudioListener");
            var audioRoot = audio != null ? audio.GetComponent<FtfAudioRoot>() : null;
            Check(res, "beats patch " + ts.name + ": Audio, AudioListener present", audio != null && al != null && audioRoot != null, (audio != null) + "/" + (al != null) + "/" + (audioRoot != null));
            if (audio == null || al == null || audioRoot == null) return false;
            BuildBeats(res, audio, ts, audioRoot, al);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
            AssetDatabase.SaveAssets();
            Debug.Log("FTF-BUILD beats patch " + ts.name + ": done, " + res.fails + " FAIL, " + res.warns + " WARN");
            return res.fails == 0;
        }

        /// <summary>FNV-1a of the id: the same seed on every runtime (string.GetHashCode is not, review M5).</summary>
        static int StableHash(string id)
        {
            unchecked { uint h = 2166136261; foreach (char c in id ?? "") { h ^= c; h *= 16777619; } return (int)(h & 0x7fffffff); }
        }

        static void BuildBeats(Result res, Transform audioParent, IwTimeSet ts, FtfAudioRoot audioRoot, Transform listener)
        {
            for (int i = audioParent.childCount - 1; i >= 0; i--) if (audioParent.GetChild(i).name == BeatsObjectName) Object.DestroyImmediate(audioParent.GetChild(i).gameObject);
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(BeatsJsonPath);
            Check(res, "beats: beats.json present", json != null, BeatsJsonPath);
            if (json == null) return;
            var go = new GameObject(BeatsObjectName); go.transform.SetParent(audioParent, false);
            var dir = go.AddComponent<IwBeatDirector>();
            dir.beatsJson = json; dir.listener = listener; dir.sceneKey = ts.name.ToLowerInvariant();
            dir.group = audioRoot != null ? audioRoot.Group("Positional") : null;
            Check(res, "beats: mixer group Positional", dir.group != null, dir.group != null ? "found" : "missing");
            dir.clips = AssetDatabase.FindAssets("t:AudioClip", new[] { BeatsDir }).Select(g => AssetDatabase.LoadAssetAtPath<AudioClip>(AssetDatabase.GUIDToAssetPath(g))).Where(c => c != null).OrderBy(c => c.name).ToArray();
            var file = JsonUtility.FromJson<BeatFile>(json.text);
            int missing = 0;
            foreach (var b in file.beats) foreach (var v in b.variations) if (!dir.clips.Any(c => c.name == v.clip)) { missing++; Debug.LogWarning("FTF-CHECK WARN beats: clip missing " + v.clip + " (" + b.id + ")"); }
            Check(res, "beats: every variation has a clip", missing == 0, missing + " missing of " + file.beats.Sum(b => b.variations.Length));

            var mat = AssetDatabase.LoadAssetAtPath<Material>(BeatsFlickerMat);
            if (mat == null) { mat = new Material(Shader.Find("Unlit/Color")) { color = Color.black }; AssetDatabase.CreateAsset(mat, BeatsFlickerMat); }
            var quad = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            var flick = new System.Collections.Generic.List<IwBeatFlicker>();
            foreach (var b in file.beats.Where(b => b.visual == "tv_flicker"))
            {
                var f = new GameObject("Flicker_" + b.id); f.transform.SetParent(go.transform, false);
                var e = b.screen; if (e == null || e.Length != 5) { Debug.LogWarning("FTF-CHECK WARN beats: " + b.id + " has no screen (place_beats.py SCREENS)"); Object.DestroyImmediate(f); continue; }
                float facing = b.facing;
                var fwd = new Vector3(Mathf.Sin(facing * Mathf.Deg2Rad), 0f, Mathf.Cos(facing * Mathf.Deg2Rad));
                f.transform.position = new Vector3(e[0], e[1], e[2]);               // on the window or the TV set itself
                f.transform.rotation = Quaternion.LookRotation(-fwd, Vector3.up);   // the quad's front faces the street
                f.transform.localScale = new Vector3(e[3], e[4], 1f);
                f.AddComponent<MeshFilter>().sharedMesh = quad;
                var mr = f.AddComponent<MeshRenderer>(); mr.sharedMaterial = mat; mr.enabled = false;      // IwBeatFlicker switches it on; pictures taken in the Editor showed a black board
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false;
                mr.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; mr.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
                GameObjectUtility.SetStaticEditorFlags(f, 0);
                var fl = f.AddComponent<IwBeatFlicker>(); fl.beatId = b.id; fl.target = mr; fl.sceneKey = dir.sceneKey; fl.seed = StableHash(b.id) & 0xffff;
                flick.Add(fl);
            }
            dir.flickers = flick.ToArray();
            Debug.Log("FTF-BUILD beats: " + ts.name + ", " + file.beats.Length + " beats, " + dir.clips.Length + " clips, " + flick.Count + " TV quads" + (file.placeholder ? " [placeholder data]" : ""));
        }
    }
}
