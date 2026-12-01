// FtfRecipeLookFeature.cs  -  URP ScriptableRendererFeature, RenderGraph API (Unity 6000.0+, URP 17.x).
// Inserts VHS-A -> 8-bit point texture -> VHS-B -> gain AFTER URP's own post-processing (Bloom etc.), mirroring
// Ep1's order (PPv2 first, then the OnRenderImage chain). Screen Space - Overlay UI is drawn later and stays crisp.
// Original code for the research recipe. Not compiled here (no Unity available) - see the report, section 10.8.
// Revised after review: shader must be assigned in the inspector, material no longer leaks, runs once per camera stack.
using UnityEngine;
using UnityEngine.Experimental.Rendering;               // GraphicsFormat
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.RenderGraphModule.Util;    // RenderGraphUtils.BlitMaterialParameters / AddBlitPass
using UnityEngine.Rendering.Universal;

public class FtfRecipeLookFeature : ScriptableRendererFeature
{
    [System.Serializable]
    public class Settings
    {
        public Shader shader;                               // Hidden/FtfRecipe/LookURP
        public RenderPassEvent passEvent = RenderPassEvent.AfterRenderingPostProcessing;
        [Range(0, 0.1f)] public float grain = 0.016f;
        public int noiseLines = 240;
        [Range(0, 2)] public float jitterPx = 0.5f;
        public bool tears = true;
        [Range(0, 6)] public float bleedPx = 2.0f;
        public bool scaleBleedWithResolution = false;
        public float brightness = 1.3f;
    }
    public Settings settings = new Settings();
    Material material; FtfPass pass;

    public override void Create()
    {
        // Create() runs again on every inspector change: release the previous material first.
        if (material != null) CoreUtils.Destroy(material);
        // Assign the shader in the feature's inspector. Shader.Find would return null in a player build,
        // because an unreferenced Hidden shader is stripped.
        material = settings.shader != null ? CoreUtils.CreateEngineMaterial(settings.shader) : null;
        if (material == null) Debug.LogWarning("FtfRecipeLookFeature: assign Hidden/FtfRecipe/LookURP in the feature settings.");
        pass = new FtfPass(settings, material) { renderPassEvent = settings.passEvent };
    }

    public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
    {
        if (material == null) return;
        var cam = renderingData.cameraData.cameraType;
        if (cam != CameraType.Game && cam != CameraType.SceneView) return;
        if (!renderingData.cameraData.resolveFinalTarget) return;     // camera stacks: run once, on the last camera
        renderer.EnqueuePass(pass);
    }

    protected override void Dispose(bool disposing) { CoreUtils.Destroy(material); }

    class FtfPass : ScriptableRenderPass
    {
        readonly Settings s; readonly Material m;
        static readonly float[] TearProb = { 0.88f, 0.06f, 0.02f };
        public FtfPass(Settings s, Material m) { this.s = s; this.m = m; requiresIntermediateTexture = true; }

        static float H01(int a, int b) { unchecked { uint x = (uint)(a * 73856093 ^ b * 19349663); x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return (x >> 8) / 16777216f; } }

        public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
        {
            var resources = frameData.Get<UniversalResourceData>();
            if (resources.isActiveTargetBackBuffer) return;          // need an intermediate colour texture
            TextureHandle src = resources.activeColorTexture;
            TextureDesc desc = renderGraph.GetTextureDesc(src);
            int w = desc.width, h = desc.height, frame = Time.frameCount;

            // per-frame uniforms (material is owned by this feature; one camera assumed - see notes)
            m.SetVector("_FtfScreen", new Vector4(w, h, 1f / w, 1f / h));
            m.SetFloat("_FtfFrame", frame);
            m.SetFloat("_FtfJitterPx", s.jitterPx * Mathf.Sin(6.2831853f * H01(frame, 1)));
            m.SetFloat("_FtfGrain", s.grain); m.SetFloat("_FtfNoiseLines", s.noiseLines);
            m.SetFloat("_FtfBleed", s.scaleBleedWithResolution ? s.bleedPx * h / 1080f : s.bleedPx);
            m.SetFloat("_FtfBrightness", s.brightness);
            for (int j = 0; j < 3; j++)
            {
                Vector4 t = Vector4.zero;
                if (s.tears && H01(frame, 7919 * (j + 1)) < TearProb[j])
                {
                    int len = 5 + (int)(H01(frame, 31 + j) * 4f), r0 = (int)(H01(frame, 57 + j) * (h - len));
                    t = new Vector4(r0, len, Mathf.Max(r0 - (int)(H01(frame, 97 + j) * 5f), 0), 1);
                }
                m.SetVector("_FtfTear" + j, t);
            }

            // 8-bit UNorm, point-filtered intermediate = the original's texPass12 (clamp + 1/255 quantisation point)
            TextureDesc a = desc;
            a.name = "_FtfVhsA"; a.colorFormat = GraphicsFormat.R8G8B8A8_UNorm; a.depthBufferBits = DepthBits.None;
            a.filterMode = FilterMode.Point; a.wrapMode = TextureWrapMode.Clamp; a.msaaSamples = MSAASamples.None; a.clearBuffer = false;
            TextureHandle texA = renderGraph.CreateTexture(a);
            TextureDesc b = desc; b.name = "_FtfVhsB"; b.depthBufferBits = DepthBits.None; b.msaaSamples = MSAASamples.None; b.clearBuffer = false;
            TextureHandle texB = renderGraph.CreateTexture(b);
            TextureHandle texC = renderGraph.CreateTexture(b);

            renderGraph.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(src, texA, m, 0), "FtF VHS A");
            renderGraph.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(texA, texB, m, 1), "FtF VHS B");
            renderGraph.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(texB, texC, m, 2), "FtF Gain");
            resources.cameraColor = texC;                             // later passes / final blit read our result
        }
    }
}
