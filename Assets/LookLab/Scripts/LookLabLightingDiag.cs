// LookLabLightingDiag.cs  -  demo only (debug tooling). One-line description of the lighting state the renderer sees right now, logged the
// same way by the Editor capture and the player capture so that the two can be diffed: lightmaps (count, mode, texture formats), renderer
// lightmap indices, light baking outputs, ambient mode / colour / ambient probe, light probes, shadowmask mode, colour space.
// Also offers the controlled toggles used to isolate an Editor/player difference (lightmaps off, every light off).
using System.Globalization;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;

namespace LookLab
{
    public static class LookLabLightingDiag
    {
        static string F(float v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }

        public static string Describe()
        {
            var sb = new StringBuilder();
            sb.Append("colorSpace=").Append(QualitySettings.activeColorSpace);
            sb.Append(" shadowmaskMode=").Append(QualitySettings.shadowmaskMode).Append(" shadows=").Append(QualitySettings.shadows);
            sb.Append(" pixelLights=").Append(QualitySettings.pixelLightCount);
            var lm = LightmapSettings.lightmaps;
            sb.Append(" | lightmaps=").Append(lm != null ? lm.Length : -1).Append(" mode=").Append(LightmapSettings.lightmapsMode);
            if (lm != null)
                for (int i = 0; i < lm.Length; i++)
                {
                    var d = lm[i];
                    sb.Append(" [").Append(i).Append(" light=").Append(d.lightmapColor != null ? d.lightmapColor.graphicsFormat + " " + d.lightmapColor.width + "x" + d.lightmapColor.height + " mip" + d.lightmapColor.mipmapCount : "null");
                    sb.Append(" dir=").Append(d.lightmapDir != null ? d.lightmapDir.graphicsFormat.ToString() : "null");
                    sb.Append(" mask=").Append(d.shadowMask != null ? d.shadowMask.graphicsFormat.ToString() : "null").Append("]");
                }
            int withLm = 0, without = 0, staticGi = 0;
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                if (!r.enabled || !r.gameObject.activeInHierarchy) continue;
                if (r.lightmapIndex >= 0 && r.lightmapIndex < 0xFFFE) withLm++; else without++;
                if (r.lightProbeUsage != LightProbeUsage.Off) staticGi++;
            }
            sb.Append(" | renderers lightmapped=").Append(withLm).Append(" notLightmapped=").Append(without).Append(" probeUsers=").Append(staticGi);
            sb.Append(" | ambientMode=").Append(RenderSettings.ambientMode).Append(" ambientLight=").Append(RenderSettings.ambientLight).Append(" ambientIntensity=").Append(F(RenderSettings.ambientIntensity));
            var sh = RenderSettings.ambientProbe;
            sb.Append(" ambientProbe.L0=(").Append(F(sh[0, 0])).Append(",").Append(F(sh[1, 0])).Append(",").Append(F(sh[2, 0])).Append(")");
            var lp = LightmapSettings.lightProbes;
            sb.Append(" lightProbes=").Append(lp != null ? lp.count : -1);
            sb.Append(" reflProbes=").Append(Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None).Length);
            foreach (var rp in Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None))
            {
                var t = rp.texture;
                sb.Append(" [probe ").Append(rp.name).Append(" en=").Append(rp.enabled).Append(" mode=").Append(rp.mode).Append(" int=").Append(F(rp.intensity))
                  .Append(" box=").Append(rp.boxProjection).Append(" tex=").Append(t != null ? t.graphicsFormat + " " + t.width : "null")
                  .Append(" hdr=").Append(rp.textureHDRDecodeValues).Append("]");
            }
            var dr = ReflectionProbe.defaultTexture;
            sb.Append(" defaultReflTex=").Append(dr != null ? dr.name + " " + dr.graphicsFormat + " " + dr.width : "null").Append(" defaultHdr=").Append(ReflectionProbe.defaultTextureHDRDecodeValues);
            sb.Append(" skybox=").Append(RenderSettings.skybox != null ? RenderSettings.skybox.name : "null");
            sb.Append(" defaultReflection=").Append(RenderSettings.defaultReflectionMode).Append(" reflIntensity=").Append(F(RenderSettings.reflectionIntensity));
            sb.Append(" | lights:");
            foreach (var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
            {
                if (!l.enabled || !l.gameObject.activeInHierarchy) continue;
                var bo = l.bakingOutput;
                sb.Append(" ").Append(l.type).Append("(").Append(F(l.intensity)).Append(" shadows=").Append(l.shadows)
                  .Append(" baked=").Append(bo.isBaked).Append(" ").Append(bo.lightmapBakeType).Append(" ").Append(bo.mixedLightingMode)
                  .Append(" mask=").Append(bo.occlusionMaskChannel).Append(")");
            }
            return sb.ToString();
        }

        /// <summary>Controlled toggles: removes the lightmaps (renderers fall back to probes/ambient) and/or disables every light.
        /// Returns an undo action.</summary>
        public static System.Action Apply(bool lightmapsOff, bool lightsOff, bool reflOff = false)
        {
            var probes = Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None);
            var probeWas = new bool[probes.Length]; float reflWas = RenderSettings.reflectionIntensity;
            for (int i = 0; i < probes.Length; i++) { probeWas[i] = probes[i].enabled; if (reflOff) probes[i].enabled = false; }
            if (reflOff) RenderSettings.reflectionIntensity = 0f;
            var savedLm = LightmapSettings.lightmaps;
            var lights = Object.FindObjectsByType<Light>(FindObjectsSortMode.None);
            var was = new bool[lights.Length];
            for (int i = 0; i < lights.Length; i++) { was[i] = lights[i].enabled; if (lightsOff) lights[i].enabled = false; }
            if (lightmapsOff) LightmapSettings.lightmaps = new LightmapData[0];
            return () =>
            {
                if (lightmapsOff) LightmapSettings.lightmaps = savedLm;
                for (int i = 0; i < lights.Length; i++) if (lights[i] != null) lights[i].enabled = was[i];
                for (int i = 0; i < probes.Length; i++) if (probes[i] != null) probes[i].enabled = probeWas[i];
                RenderSettings.reflectionIntensity = reflWas;
            };
        }
    }
}
