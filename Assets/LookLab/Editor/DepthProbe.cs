// Editor-only probe used by FtfShaderCheck: logs what _CameraDepthTexture holds at OnRenderImage time.
using UnityEngine;
[ExecuteAlways]
public class DepthProbe : MonoBehaviour {
    void OnRenderImage(RenderTexture s, RenderTexture d) {
        var t = Shader.GetGlobalTexture("_CameraDepthTexture");
        Debug.Log("FTF-CHECK probe depthTex=" + (t ? t.name + " " + t.width + "x" + t.height + " " + t.GetType().Name : "null") + " mode=" + GetComponent<Camera>().depthTextureMode + " zbuf=" + Shader.GetGlobalVector("_ZBufferParams"));
        Graphics.Blit(s, d);
    }
}
