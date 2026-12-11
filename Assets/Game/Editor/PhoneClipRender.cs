// PhoneClipRender.cs  -  batch stub for the real スキマ clips (PLAN C7). Not run in Phase C (the feed uses the stills of
// Tools/game/clips/make_stills.py); this is how real clips will be made:
//   1. Tools/unity/run_method.sh Game.EditorTools.PhoneClipRender.RenderBatch   opens each clip's world scene (evening / night /
//      day), places a PhoneClipCamera with the shot below (path points, look targets, length) and writes PNG frames to
//      Temp/phone_clips/<clip id>/frame_00000.png ... (540x960, 30 fps, fixed steps; the world's post stack is not on this
//      camera: phone footage gets its own look in step 2).
//   2. Tools/game/clips/encode_clips.sh Temp/phone_clips   gives the frames the phone look (the same gamma lift, gain, noise
//      and soft re-compression as make_stills.py) and encodes 540x960 30 fps VP8 WebM to Assets/Game/Art/Phone/Feed/<id>.webm.
//   3. feed.json: media.type "video", media.path "Art/Phone/Feed/<id>.webm"; the assembler resolves VideoClips by the same path.
// The shots are placeholders (positions on the walk routes of the layout, WORLD.md); the story clip sk_corner needs a real shot
// written for it by the story owner.
using System;
using System.IO;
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
