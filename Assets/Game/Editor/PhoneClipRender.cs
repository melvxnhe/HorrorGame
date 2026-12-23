// PhoneClipRender.cs  -  batch stub for the real スキマ clips (PLAN C7). Not run in Phase C (the feed uses the stills of
// Tools/game/clips/make_stills.py); this is how real clips will be made:
//   1. Tools/unity/run_method.sh Game.EditorTools.PhoneClipRender.RenderBatch   opens each clip's world scene (evening / night /
//      day), places a PhoneClipCamera with the shot below (path points, look targets, length) and writes PNG frames to
//      Temp/phone_clips/<clip id>/frame_00000.png ... (540x960, 30 fps, fixed steps; the world's post stack is not on this
//      camera: phone footage gets its own look in step 2).
//   2. Tools/game/clips/encode_clips.sh Temp/phone_clips   gives the frames the phone look (the same gamma lift, gain, noise
//      and soft re-compression as make_stills.py) and encodes 540x960 30 fps VP8 WebM to Assets/Game/Art/Phone/Feed/<id>.webm.
//   3. feed.json: media.type "video", media.path "Art/Phone/Feed/<id>.webm"; the assembler resolves VideoClips by the same path.
// Stills (FR-373; what the feed shows today): Game.EditorTools.PhoneClipRender.StillsBatch [-stills <json>] [-iwOut <dir>] draws the views of
// Tools/game/clips/stills.json from the assembled, baked town scenes (no look filter, 1080x1920) into Temp/phone_stills; then
// Tools/game/clips/make_stills.py gives them the phone look.
// The shots are placeholders (positions on the walk routes of the layout, WORLD.md); the story clip sk_corner needs a real shot
// written for it by the story owner.
using System;
using System.IO;
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Game.EditorTools
{
    public static class PhoneClipRender
    {
        public const string OutDir = "Temp/phone_clips";

        public sealed class Shot
        {
            public string id, scene; public float seconds; public Vector3[] points, lookAt;
        }

        /// <summary>Placeholder shots (world metres, x east, z north, y up; eye height about 1.45 m, a phone held at chest height).</summary>
        public static readonly Shot[] Shots =
        {
            new Shot { id = "sk_dusk_walk", scene = "Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity", seconds = 8f,
                points = new[] { new Vector3(0f, 1.45f, 0f), new Vector3(30f, 1.45f, -4f), new Vector3(60f, 1.45f, -9f) },
                lookAt = new[] { new Vector3(60f, 2f, -9f), new Vector3(120f, 3f, -20f) } },
            new Shot { id = "sk_night_crossing", scene = "Assets/Iwatsuki/Scenes/Iwatsuki_Night.unity", seconds = 6f,
                points = new[] { new Vector3(222f, 1.45f, -36f), new Vector3(224f, 1.45f, -40f) },
                lookAt = new[] { new Vector3(229f, 2.5f, -43f) } },
        };

        // ------------------------------------------------------------------ stills
        /// <summary>One view of Tools/game/clips/stills.json: x / z in metres, eye height above the ground there (or absolute y when `y` &gt; 0).</summary>
        [Serializable] public sealed class Still { public string name, scene = "evening"; public float x, z, y, eye = 1.5f, yaw, pitch, roll, fov = 66f; }
        [Serializable] sealed class StillList { public Still[] items; }

        static string Arg(string name, string fallback)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return fallback;
        }

        public static void StillsBatch()
        {
            int code = 1;
            try { code = RenderStills(Arg("-stills", "Tools/game/clips/stills.json"), Arg("-iwOut", "Temp/phone_stills")) ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK phone stills exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static bool RenderStills(string listFile, string outDir)
        {
            var items = JsonUtility.FromJson<StillList>("{\"items\":" + File.ReadAllText(listFile) + "}").items;
            Directory.CreateDirectory(outDir);
            int n = 0;
            foreach (var key in new[] { "evening", "night", "day" })
            {
                bool any = false; foreach (var s in items) any |= s.scene == key;
                if (!any) continue;
                string path = "Assets/Iwatsuki/Scenes/Iwatsuki_" + char.ToUpperInvariant(key[0]) + key.Substring(1) + ".unity";
                if (!File.Exists(path)) { Debug.LogError("FTF-CHECK phone stills: FAIL scene missing " + path); return false; }
                EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
                IwEditorUtil.BindLightingNow();
                foreach (var sw in UnityEngine.Object.FindObjectsByType<LightSwitch>(FindObjectsInactive.Include, FindObjectsSortMode.None)) sw.ApplyNow();
                var em = UnityEngine.Object.FindFirstObjectByType<IwNightEmissives>();
                if (em != null) em.Apply(key == "night");
                foreach (var c in UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsSortMode.None)) c.enabled = false;
                Physics.SyncTransforms();
                var cam = new GameObject("PhoneStillCamera").AddComponent<Camera>();
                cam.enabled = false; cam.nearClipPlane = 0.05f; cam.farClipPlane = 600f; cam.renderingPath = RenderingPath.Forward; cam.allowHDR = false; cam.useOcclusionCulling = true;
                IwDrawDistance.SetDistances(IwDrawDistance.DefaultShadow, IwDrawDistance.DefaultDraw);
                IwDrawDistance.Apply(RenderSettings.sun); IwDrawDistance.Apply(cam);
                var rt = new RenderTexture(1080, 1920, 24, RenderTextureFormat.ARGB32) { name = "PhoneStillRT", antiAliasing = 1 };
                var tex = new Texture2D(1080, 1920, TextureFormat.RGB24, false);
                cam.targetTexture = rt; cam.aspect = 9f / 16f;
                foreach (var s in items)
                {
                    if (s.scene != key) continue;
                    RaycastHit h;
                    float g = Physics.Raycast(new Vector3(s.x, 12f, s.z), Vector3.down, out h, 20f, ~0, QueryTriggerInteraction.Ignore) ? h.point.y : 0f;
                    cam.transform.SetPositionAndRotation(new Vector3(s.x, s.y > 0f ? s.y : g + s.eye, s.z), Quaternion.Euler(s.pitch, s.yaw, s.roll));
                    cam.fieldOfView = s.fov;
                    cam.Render(); cam.Render();                                            // the first picture of a scene has no mip levels / shadows yet
                    var prev = RenderTexture.active; RenderTexture.active = rt;
                    tex.ReadPixels(new Rect(0, 0, 1080, 1920), 0, 0); tex.Apply(false); RenderTexture.active = prev;
                    File.WriteAllBytes(Path.Combine(outDir, s.name + ".png"), tex.EncodeToPNG());
                    n++; Debug.Log("FTF-CHECK phone stills " + s.name + ": PASS (" + key + ", ground " + g.ToString("F2") + ")");
                }
                cam.targetTexture = null; rt.Release(); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tex);
            }
            Debug.Log("FTF-CHECK phone stills: " + n + " -> " + outDir);
            return n > 0;
        }

        static int StableSeed(string id) { int h = 17; foreach (char ch in id) h = (h * 31 + ch) & 0xffff; return h % 251 + 1; }

        public static void RenderBatch()
        {
            int code = 1;
            try { code = RenderAll() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK phone clips exception: " + e); }
            EditorApplication.Exit(code);
        }

        public static bool RenderAll()
        {
            bool ok = true;
            foreach (var s in Shots)
            {
                if (!File.Exists(s.scene)) { Debug.LogWarning("FTF-CHECK WARN phone clips: scene missing " + s.scene); ok = false; continue; }
                EditorSceneManager.OpenScene(s.scene, OpenSceneMode.Single);
                var go = new GameObject("PhoneClipCamera_" + s.id);
                try
                {
                    var cc = go.AddComponent<PhoneClipCamera>();
                    cc.points = s.points; cc.lookAt = s.lookAt; cc.seconds = s.seconds; cc.seed = StableSeed(s.id);
                    int n = cc.RenderAll(Path.Combine(OutDir, s.id));
                    Debug.Log("FTF-CHECK phone clips " + s.id + ": PASS " + n + " frames -> " + OutDir + "/" + s.id);
                }
                catch (Exception e) { ok = false; Debug.LogError("FTF-CHECK phone clips " + s.id + ": FAIL " + e.Message); }
                finally { UnityEngine.Object.DestroyImmediate(go); }            // the scene is never saved
            }
            return ok;
        }
    }
}
