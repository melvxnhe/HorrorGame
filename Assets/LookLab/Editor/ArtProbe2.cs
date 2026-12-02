using UnityEditor; using UnityEngine; using System.Linq;
namespace LookLab.EditorTools {
public static class ArtProbe2 {
  public static void LampBatch() {
    var go = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/LookLab/Art/Models/desk_lamp_arm_01/desk_lamp_arm_01_1k.fbx");
    foreach (var r in go.GetComponentsInChildren<Renderer>(true)) {
      var mf = r.GetComponent<MeshFilter>(); var smr = r as SkinnedMeshRenderer;
      Debug.Log("FTF-PROBE " + r.GetType().Name + " " + r.name + " active=" + r.gameObject.activeSelf + " mats=" + string.Join(",", r.sharedMaterials.Select(m=>m.name).ToArray()) + " bounds=" + r.bounds.size.ToString("F3") + " c=" + r.bounds.center.ToString("F3") + " tris=" + ((mf!=null?mf.sharedMesh:smr.sharedMesh).triangles.Length/3) + " pos=" + r.transform.position + " scale=" + r.transform.lossyScale);
    }
    EditorApplication.Exit(0);
  }
}}
