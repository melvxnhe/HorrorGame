// PostProcessingV2.Stubs.cs  -  SIGNATURES ONLY of com.unity.postprocessing 3.5.4 (PPv2) as used by FtfLook / LookLab, for the offline
// compile check (Tools/world/unity/compile_check.sh). Never part of the Unity project (lives under Tools/, not Assets/). Bodies are dummies.
// Written from the PPv2 3.x public API; a member missing here is a stub gap, not a project error.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace UnityEngine.Rendering.PostProcessing
{
    public abstract class ParameterOverride { public bool overrideState; }
    [Serializable] public class ParameterOverride<T> : ParameterOverride
    {
        public T value;
        public ParameterOverride() { }
        public ParameterOverride(T value) { this.value = value; }
        public ParameterOverride(T value, bool overrideState) { this.value = value; this.overrideState = overrideState; }
        public void Override(T x) { overrideState = true; value = x; }
        public static implicit operator T(ParameterOverride<T> prop) { return prop.value; }
    }
    [Serializable] public sealed class FloatParameter : ParameterOverride<float> { }
    [Serializable] public sealed class IntParameter : ParameterOverride<int> { }
    [Serializable] public sealed class BoolParameter : ParameterOverride<bool> { }
    [Serializable] public sealed class ColorParameter : ParameterOverride<Color> { }
    [Serializable] public sealed class Vector2Parameter : ParameterOverride<Vector2> { }
    [Serializable] public sealed class Vector4Parameter : ParameterOverride<Vector4> { }
    [Serializable] public sealed class TextureParameter : ParameterOverride<Texture> { }

    public enum AmbientOcclusionMode { ScalableAmbientObscurance, MultiScaleVolumetricObscurance }
    public enum AmbientOcclusionQuality { Lowest, Low, Medium, High, Ultra }
    [Serializable] public sealed class AmbientOcclusionModeParameter : ParameterOverride<AmbientOcclusionMode> { }
    [Serializable] public sealed class AmbientOcclusionQualityParameter : ParameterOverride<AmbientOcclusionQuality> { }

    public sealed class PostProcessRenderContext { public Camera camera; }

    [Serializable] public class PostProcessEffectSettings : ScriptableObject
    {
        public bool active = true;
        public BoolParameter enabled = new BoolParameter();
        public virtual bool IsEnabledAndSupported(PostProcessRenderContext context) { return false; }
        public void SetAllOverridesTo(bool state, bool excludeEnabled = true) { }
    }

    [Serializable] public sealed class AmbientOcclusion : PostProcessEffectSettings
    {
        public AmbientOcclusionModeParameter mode = new AmbientOcclusionModeParameter();
        public FloatParameter intensity = new FloatParameter();
        public ColorParameter color = new ColorParameter();
        public BoolParameter ambientOnly = new BoolParameter();
        public FloatParameter noiseFilterTolerance = new FloatParameter();
        public FloatParameter blurTolerance = new FloatParameter();
        public FloatParameter upsampleTolerance = new FloatParameter();
        public FloatParameter thicknessModifier = new FloatParameter();
        public FloatParameter directLightingStrength = new FloatParameter();
        public FloatParameter radius = new FloatParameter();
        public AmbientOcclusionQualityParameter quality = new AmbientOcclusionQualityParameter();
    }

    [Serializable] public sealed class Bloom : PostProcessEffectSettings
    {
        public FloatParameter intensity = new FloatParameter();
        public FloatParameter threshold = new FloatParameter();
        public FloatParameter softKnee = new FloatParameter();
        public FloatParameter clamp = new FloatParameter();
        public FloatParameter diffusion = new FloatParameter();
        public FloatParameter anamorphicRatio = new FloatParameter();
        public ColorParameter color = new ColorParameter();
        public BoolParameter fastMode = new BoolParameter();
        public TextureParameter dirtTexture = new TextureParameter();
        public FloatParameter dirtIntensity = new FloatParameter();
    }

    public sealed class PostProcessProfile : ScriptableObject
    {
        public List<PostProcessEffectSettings> settings = new List<PostProcessEffectSettings>();
        public bool isDirty;
        public T AddSettings<T>() where T : PostProcessEffectSettings { return null; }
        public PostProcessEffectSettings AddSettings(Type type) { return null; }
        public PostProcessEffectSettings AddSettings(PostProcessEffectSettings effect) { return null; }
        public void RemoveSettings<T>() where T : PostProcessEffectSettings { }
        public void RemoveSettings(Type type) { }
        public bool HasSettings<T>() where T : PostProcessEffectSettings { return false; }
        public bool HasSettings(Type type) { return false; }
        public T GetSetting<T>() where T : PostProcessEffectSettings { return null; }
        public bool TryGetSettings<T>(out T outSetting) where T : PostProcessEffectSettings { outSetting = null; return false; }
    }

    public sealed class PostProcessVolume : MonoBehaviour
    {
        public PostProcessProfile sharedProfile;
        public bool isGlobal;
        public float blendDistance;
        public float weight = 1f;
        public float priority;
        public PostProcessProfile profile { get { return null; } set { } }
        public bool HasInstantiatedProfile() { return false; }
    }

    public sealed class PostProcessResources : ScriptableObject { }

    public sealed class PostProcessLayer : MonoBehaviour
    {
        public enum Antialiasing { None, FastApproximateAntialiasing, SubpixelMorphologicalAntialiasing, TemporalAntialiasing }
        public Transform volumeTrigger;
        public LayerMask volumeLayer;
        public bool stopNaNPropagation = true;
        public bool finalBlitToCameraTarget;
        public Antialiasing antialiasingMode = Antialiasing.None;
        public bool breakBeforeColorGrading;
        public void Init(PostProcessResources resources) { }
        public void ResetHistory() { }
    }
}
