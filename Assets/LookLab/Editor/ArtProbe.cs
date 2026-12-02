// ArtProbe.cs - logs what the sourced FBX models contain (material slot names, bounds, triangles, UV2). Dev aid for ArtImport.
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace LookLab.EditorTools
{
    public static class ArtProbe
    {
        public static void ProbeBatch()
        {
            foreach (var f in Directory.GetFiles("Assets/LookLab/Art/Models", "*.fbx", SearchOption.AllDirectories))
            {
                var path = f.Replace('\\', '/');
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                var imp = (ModelImporter)AssetImporter.GetAtPath(path);
                var sb = new System.Text.StringBuilder();
                sb.Append("FTF-PROBE " + path + " scale=" + imp.globalScale + " useFileScale=" + imp.useFileScale + " fileScale=" + imp.fileScale + " genUV2=" + imp.generateSecondaryUV);
                Bounds b = new Bounds(); bool first = true; int tris = 0;
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
                {
                    var mf = r.GetComponent<MeshFilter>();
                    var rb = r.bounds;
                    if (first) { b = rb; first = false; } else b.Encapsulate(rb);
                    tris += mf.sharedMesh.triangles.Length / 3;
                    sb.Append("\n   node " + r.name + " mats=[" + string.Join(",", r.sharedMaterials.Select(m => m != null ? m.name : "null").ToArray()) + "] uv2=" + (mf.sharedMesh.uv2.Length > 0) + " subs=" + mf.sharedMesh.subMeshCount);
                }
                sb.Append("\n   bounds size=" + b.size.ToString("F3") + " center=" + b.center.ToString("F3") + " tris=" + tris);
                Debug.Log(sb.ToString());
            }
            EditorApplication.Exit(0);
        }
    }
}

namespace LookLab.EditorTools
{
    public static class ArtProbeSheet
    {
        public static void SheetBatch()
        {
            var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene, UnityEditor.SceneManagement.NewSceneMode.Single);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(0.5f, 0.5f, 0.5f);
            var ld = new GameObject("L").AddComponent<Light>(); ld.type = LightType.Directional; ld.transform.rotation = Quaternion.Euler(40, 30, 0); ld.intensity = 1f;
            var camGo = new GameObject("C"); var cam = camGo.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.25f, 0.3f, 0.35f);
            var rt = new RenderTexture(384, 384, 24, RenderTextureFormat.ARGB32); cam.targetTexture = rt;
            Directory.CreateDirectory("Captures/probe");
            foreach (var f in Directory.GetFiles("Assets/LookLab/Art/Models", "*.fbx", SearchOption.AllDirectories))
            {
                var go = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(f.Replace('\\', '/')));
                Bounds b = new Bounds(); bool first = true;
                foreach (var r in go.GetComponentsInChildren<Renderer>()) { if (first) { b = r.bounds; first = false; } else b.Encapsulate(r.bounds); }
                float d = b.size.magnitude * 1.3f;
                camGo.transform.position = b.center + new Vector3(0.6f, 0.4f, -1f).normalized * d; camGo.transform.LookAt(b.center);
                cam.Render();
                var prev = RenderTexture.active; RenderTexture.active = rt;
                var t = new Texture2D(384, 384, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 384, 384), 0, 0); t.Apply(); RenderTexture.active = prev;
                File.WriteAllBytes("Captures/probe/" + Path.GetFileNameWithoutExtension(f) + ".png", t.EncodeToPNG());
                Object.DestroyImmediate(t); Object.DestroyImmediate(go);
            }
            EditorApplication.Exit(0);
        }
    }
}
