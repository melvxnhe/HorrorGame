// UGui.Stubs.cs  -  SIGNATURES ONLY of com.unity.ugui 2.0 (UnityEngine.UI, UnityEngine.EventSystems) as used by FtfLook.UI / FtfAudio /
// LookLab, for the offline compile check (Tools/world/unity/compile_check.sh). Never part of the Unity project. Bodies are dummies.
using System;
using UnityEngine;

namespace UnityEngine.EventSystems
{
    public abstract class UIBehaviour : MonoBehaviour { public virtual bool IsActive() { return false; } }
    public class BaseRaycaster : UIBehaviour { }
    public class BaseInputModule : UIBehaviour { }
    public class EventSystem : UIBehaviour { public static EventSystem current { get; set; } public GameObject currentSelectedGameObject { get { return null; } } public void SetSelectedGameObject(GameObject g) { } }
    public class PointerEventData { }
}

namespace UnityEngine.UI
{
    using UnityEngine.EventSystems;
    public abstract class Graphic : UIBehaviour
    {
        public virtual Color color { get; set; }
        public virtual bool raycastTarget { get; set; }
        public virtual Material material { get; set; }
        public Canvas canvas { get { return null; } }
        public RectTransform rectTransform { get { return null; } }
        public virtual Texture mainTexture { get { return null; } }
        public virtual void SetAllDirty() { }
        public virtual void SetVerticesDirty() { }
        public virtual void SetMaterialDirty() { }
        public virtual void SetLayoutDirty() { }
        public virtual void CrossFadeAlpha(float alpha, float duration, bool ignoreTimeScale) { }
        public virtual void CrossFadeColor(Color targetColor, float duration, bool ignoreTimeScale, bool useAlpha) { }
    }
    public abstract class MaskableGraphic : Graphic { public bool maskable { get; set; } }
    public class Image : MaskableGraphic
    {
        public enum Type { Simple, Sliced, Tiled, Filled }
        public enum FillMethod { Horizontal, Vertical, Radial90, Radial180, Radial360 }
        public enum OriginHorizontal { Left, Right }
        public Sprite sprite { get; set; }
        public Sprite overrideSprite { get; set; }
        public Type type { get; set; }
        public bool preserveAspect { get; set; }
        public bool fillCenter { get; set; }
        public FillMethod fillMethod { get; set; }
        public float fillAmount { get; set; }
        public int fillOrigin { get; set; }
        public float pixelsPerUnitMultiplier { get; set; }
        public void SetNativeSize() { }
    }
    public class RawImage : MaskableGraphic { public Texture texture { get; set; } public Rect uvRect { get; set; } }
    public class Text : MaskableGraphic { public virtual string text { get; set; } public Font font { get; set; } public int fontSize { get; set; } public TextAnchor alignment { get; set; } }
    public abstract class BaseMeshEffect : UIBehaviour { }
    public class Shadow : BaseMeshEffect { public Color effectColor { get; set; } public Vector2 effectDistance { get; set; } public bool useGraphicAlpha { get; set; } }
    public class Outline : Shadow { }
    public class CanvasScaler : UIBehaviour
    {
        public enum ScaleMode { ConstantPixelSize, ScaleWithScreenSize, ConstantPhysicalSize }
        public enum ScreenMatchMode { MatchWidthOrHeight, Expand, Shrink }
        public enum Unit { Centimeters, Millimeters, Inches, Points, Picas }
        public ScaleMode uiScaleMode { get; set; }
        public float referencePixelsPerUnit { get; set; }
        public float scaleFactor { get; set; }
        public Vector2 referenceResolution { get; set; }
        public ScreenMatchMode screenMatchMode { get; set; }
        public float matchWidthOrHeight { get; set; }
        public Unit physicalUnit { get; set; }
        public float fallbackScreenDPI { get; set; }
        public float defaultSpriteDPI { get; set; }
        public float dynamicPixelsPerUnit { get; set; }
    }
    public class GraphicRaycaster : BaseRaycaster
    {
        public enum BlockingObjects { None, TwoD, ThreeD, All }
        public bool ignoreReversedGraphics { get; set; }
        public BlockingObjects blockingObjects { get; set; }
    }
    public class RectMask2D : UIBehaviour { }
    public class Mask : UIBehaviour { public bool showMaskGraphic { get; set; } }
    public class LayoutElement : UIBehaviour { public float minWidth { get; set; } public float minHeight { get; set; } public float preferredWidth { get; set; } public float preferredHeight { get; set; } public bool ignoreLayout { get; set; } }
    public static class LayoutRebuilder { public static void ForceRebuildLayoutImmediate(RectTransform t) { } public static void MarkLayoutForRebuild(RectTransform t) { } }
}
