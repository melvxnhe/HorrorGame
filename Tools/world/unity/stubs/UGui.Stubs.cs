// UGui.Stubs.cs  -  SIGNATURES ONLY of com.unity.ugui 2.0 (UnityEngine.UI, UnityEngine.EventSystems) as used by FtfLook.UI / FtfAudio /
// LookLab and (since 2026-12-13) the Game runtime (selectables, scroll rects, event interfaces, VertexHelper), for the offline compile check
// (Tools/world/unity/compile_check.sh). Never part of the Unity project. Bodies are dummies.
using System;
using UnityEngine;

namespace UnityEngine.EventSystems
{
    public abstract class UIBehaviour : MonoBehaviour { public virtual bool IsActive() { return false; } }
    public class BaseRaycaster : UIBehaviour { }
    public class BaseInputModule : UIBehaviour { public virtual Vector2 ConvertPointerEventScrollDeltaToTicks(Vector2 scrollDelta) { return default(Vector2); } }
    public class EventSystem : UIBehaviour
    {
        public static EventSystem current { get; set; }
        public GameObject currentSelectedGameObject { get { return null; } }
        public GameObject firstSelectedGameObject { get; set; }
        public bool sendNavigationEvents { get; set; }
        public int pixelDragThreshold { get; set; }
        public bool alreadySelecting { get { return false; } }
        public BaseInputModule currentInputModule { get { return null; } }
        public void SetSelectedGameObject(GameObject g) { }
        public void SetSelectedGameObject(GameObject g, BaseEventData e) { }
        public bool IsPointerOverGameObject() { return false; }
        public bool IsPointerOverGameObject(int pointerId) { return false; }
        public void RaycastAll(PointerEventData eventData, System.Collections.Generic.List<RaycastResult> raycastResults) { }
    }
    public struct RaycastResult { public GameObject gameObject { get; set; } public float distance; public Vector2 screenPosition; public bool isValid { get { return false; } } }
    public enum MoveDirection { Left, Up, Right, Down, None }
    public class AbstractEventData { public virtual bool used { get { return false; } } public virtual void Use() { } public virtual void Reset() { } }
    public class BaseEventData : AbstractEventData { public BaseEventData(EventSystem eventSystem) { } public GameObject selectedObject { get; set; } public BaseInputModule currentInputModule { get { return null; } } }
    public class AxisEventData : BaseEventData { public AxisEventData(EventSystem e) : base(e) { } public Vector2 moveVector { get; set; } public MoveDirection moveDir { get; set; } }
    public class PointerEventData : BaseEventData
    {
        public enum InputButton { Left, Right, Middle }
        public enum FramePressState { Pressed, Released, PressedAndReleased, NotChanged }
        public PointerEventData(EventSystem eventSystem) : base(eventSystem) { }
        public Vector2 position { get; set; }
        public Vector2 delta { get; set; }
        public Vector2 pressPosition { get; set; }
        public Vector2 scrollDelta { get; set; }
        public InputButton button { get; set; }
        public int clickCount { get; set; }
        public float clickTime { get; set; }
        public int pointerId { get; set; }
        public bool dragging { get; set; }
        public bool eligibleForClick { get; set; }
        public bool useDragThreshold { get; set; }
        public GameObject pointerEnter { get; set; }
        public GameObject pointerPress { get; set; }
        public GameObject rawPointerPress { get; set; }
        public GameObject pointerDrag { get; set; }
        public GameObject pointerClick { get; set; }
        public RaycastResult pointerCurrentRaycast { get; set; }
        public RaycastResult pointerPressRaycast { get; set; }
        public Camera enterEventCamera { get { return null; } }
        public Camera pressEventCamera { get { return null; } }
        public bool IsPointerMoving() { return false; }
        public bool IsScrolling() { return false; }
    }
    public interface IEventSystemHandler { }
    public interface IPointerEnterHandler : IEventSystemHandler { void OnPointerEnter(PointerEventData eventData); }
    public interface IPointerExitHandler : IEventSystemHandler { void OnPointerExit(PointerEventData eventData); }
    public interface IPointerDownHandler : IEventSystemHandler { void OnPointerDown(PointerEventData eventData); }
    public interface IPointerUpHandler : IEventSystemHandler { void OnPointerUp(PointerEventData eventData); }
    public interface IPointerClickHandler : IEventSystemHandler { void OnPointerClick(PointerEventData eventData); }
    public interface IPointerMoveHandler : IEventSystemHandler { void OnPointerMove(PointerEventData eventData); }
    public interface IInitializePotentialDragHandler : IEventSystemHandler { void OnInitializePotentialDrag(PointerEventData eventData); }
    public interface IBeginDragHandler : IEventSystemHandler { void OnBeginDrag(PointerEventData eventData); }
    public interface IDragHandler : IEventSystemHandler { void OnDrag(PointerEventData eventData); }
    public interface IEndDragHandler : IEventSystemHandler { void OnEndDrag(PointerEventData eventData); }
    public interface IDropHandler : IEventSystemHandler { void OnDrop(PointerEventData eventData); }
    public interface IScrollHandler : IEventSystemHandler { void OnScroll(PointerEventData eventData); }
    public interface IUpdateSelectedHandler : IEventSystemHandler { void OnUpdateSelected(BaseEventData eventData); }
    public interface ISelectHandler : IEventSystemHandler { void OnSelect(BaseEventData eventData); }
    public interface IDeselectHandler : IEventSystemHandler { void OnDeselect(BaseEventData eventData); }
    public interface IMoveHandler : IEventSystemHandler { void OnMove(AxisEventData eventData); }
    public interface ISubmitHandler : IEventSystemHandler { void OnSubmit(BaseEventData eventData); }
    public interface ICancelHandler : IEventSystemHandler { void OnCancel(BaseEventData eventData); }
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
        protected virtual void OnPopulateMesh(VertexHelper vh) { }
        public virtual bool Raycast(Vector2 sp, Camera eventCamera) { return false; }
    }
    public class VertexHelper : IDisposable
    {
        public int currentVertCount { get { return 0; } }
        public int currentIndexCount { get { return 0; } }
        public void Clear() { }
        public void AddVert(Vector3 position, Color32 color, Vector4 uv0) { }
        public void AddVert(Vector3 position, Color32 color, Vector4 uv0, Vector4 uv1, Vector3 normal, Vector4 tangent) { }
        public void AddVert(UIVertex v) { }
        public void AddTriangle(int idx0, int idx1, int idx2) { }
        public void AddUIVertexQuad(UIVertex[] verts) { }
        public void PopulateUIVertex(ref UIVertex vertex, int i) { }
        public void SetUIVertex(UIVertex vertex, int i) { }
        public void Dispose() { }
    }
    public struct Navigation
    {
        [Flags] public enum Mode { None = 0, Horizontal = 1, Vertical = 2, Automatic = 3, Explicit = 4 }
        public Mode mode { get; set; }
        public bool wrapAround { get; set; }
        public Selectable selectOnUp { get; set; }
        public Selectable selectOnDown { get; set; }
        public Selectable selectOnLeft { get; set; }
        public Selectable selectOnRight { get; set; }
        public static Navigation defaultNavigation { get { return default(Navigation); } }
    }
    public struct ColorBlock
    {
        public Color normalColor { get; set; }
        public Color highlightedColor { get; set; }
        public Color pressedColor { get; set; }
        public Color selectedColor { get; set; }
        public Color disabledColor { get; set; }
        public float colorMultiplier { get; set; }
        public float fadeDuration { get; set; }
        public static ColorBlock defaultColorBlock { get { return default(ColorBlock); } }
    }
    public class Selectable : UIBehaviour, IMoveHandler, IPointerDownHandler, IPointerUpHandler, IPointerEnterHandler, IPointerExitHandler, ISelectHandler, IDeselectHandler
    {
        public enum Transition { None, ColorTint, SpriteSwap, Animation }
        public static Selectable[] allSelectablesArray { get { return null; } }
        public Navigation navigation { get; set; }
        public Transition transition { get; set; }
        public ColorBlock colors { get; set; }
        public Graphic targetGraphic { get; set; }
        public Image image { get; set; }
        public bool interactable { get; set; }
        public virtual bool IsInteractable() { return false; }
        public virtual void Select() { }
        public Selectable FindSelectableOnUp() { return null; }
        public Selectable FindSelectableOnDown() { return null; }
        public Selectable FindSelectableOnLeft() { return null; }
        public Selectable FindSelectableOnRight() { return null; }
        public virtual void OnMove(AxisEventData eventData) { }
        public virtual void OnPointerDown(PointerEventData eventData) { }
        public virtual void OnPointerUp(PointerEventData eventData) { }
        public virtual void OnPointerEnter(PointerEventData eventData) { }
        public virtual void OnPointerExit(PointerEventData eventData) { }
        public virtual void OnSelect(BaseEventData eventData) { }
        public virtual void OnDeselect(BaseEventData eventData) { }
    }
    public class Button : Selectable, IPointerClickHandler, ISubmitHandler
    {
        public class ButtonClickedEvent : UnityEngine.Events.UnityEvent { }
        public ButtonClickedEvent onClick { get; set; }
        public virtual void OnPointerClick(PointerEventData eventData) { }
        public virtual void OnSubmit(BaseEventData eventData) { }
    }
    public class Toggle : Selectable, IPointerClickHandler, ISubmitHandler
    {
        public enum ToggleTransition { None, Fade }
        public class ToggleEvent : UnityEngine.Events.UnityEvent<bool> { }
        public ToggleTransition toggleTransition;
        public Graphic graphic;
        public ToggleEvent onValueChanged = new ToggleEvent();
        public ToggleGroup group { get; set; }
        public bool isOn { get; set; }
        public void SetIsOnWithoutNotify(bool value) { }
        public virtual void OnPointerClick(PointerEventData eventData) { }
        public virtual void OnSubmit(BaseEventData eventData) { }
    }
    public class ToggleGroup : UIBehaviour { public bool allowSwitchOff { get; set; } }
    public class Slider : Selectable, IDragHandler, IInitializePotentialDragHandler
    {
        public enum Direction { LeftToRight, RightToLeft, BottomToTop, TopToBottom }
        public class SliderEvent : UnityEngine.Events.UnityEvent<float> { }
        public RectTransform fillRect { get; set; }
        public RectTransform handleRect { get; set; }
        public Direction direction { get; set; }
        public float minValue { get; set; }
        public float maxValue { get; set; }
        public bool wholeNumbers { get; set; }
        public virtual float value { get; set; }
        public float normalizedValue { get; set; }
        public SliderEvent onValueChanged { get; set; }
        public virtual void SetValueWithoutNotify(float input) { }
        public virtual void OnDrag(PointerEventData eventData) { }
        public virtual void OnInitializePotentialDrag(PointerEventData eventData) { }
    }
    public class Scrollbar : Selectable { public float value { get; set; } public float size { get; set; } }
    public class ScrollRect : UIBehaviour, IBeginDragHandler, IDragHandler, IEndDragHandler, IScrollHandler, IInitializePotentialDragHandler
    {
        public enum MovementType { Unrestricted, Elastic, Clamped }
        public enum ScrollbarVisibility { Permanent, AutoHide, AutoHideAndExpandViewport }
        public class ScrollRectEvent : UnityEngine.Events.UnityEvent<Vector2> { }
        public RectTransform content { get; set; }
        public RectTransform viewport { get; set; }
        public bool horizontal { get; set; }
        public bool vertical { get; set; }
        public MovementType movementType { get; set; }
        public float elasticity { get; set; }
        public bool inertia { get; set; }
        public float decelerationRate { get; set; }
        public float scrollSensitivity { get; set; }
        public Scrollbar horizontalScrollbar { get; set; }
        public Scrollbar verticalScrollbar { get; set; }
        public Vector2 velocity { get; set; }
        public Vector2 normalizedPosition { get; set; }
        public float horizontalNormalizedPosition { get; set; }
        public float verticalNormalizedPosition { get; set; }
        public ScrollRectEvent onValueChanged { get; set; }
        public virtual void StopMovement() { }
        public virtual void OnBeginDrag(PointerEventData eventData) { }
        public virtual void OnDrag(PointerEventData eventData) { }
        public virtual void OnEndDrag(PointerEventData eventData) { }
        public virtual void OnScroll(PointerEventData data) { }
        public virtual void OnInitializePotentialDrag(PointerEventData eventData) { }
    }
    public abstract class MaskableGraphic : Graphic { public bool maskable { get; set; } }
    public class Image : MaskableGraphic
    {
        public enum Type { Simple, Sliced, Tiled, Filled }
        public enum FillMethod { Horizontal, Vertical, Radial90, Radial180, Radial360 }
        public enum OriginHorizontal { Left, Right }
        public enum Origin360 { Bottom, Right, Top, Left }
        public Sprite sprite { get; set; }
        public Sprite overrideSprite { get; set; }
        public Type type { get; set; }
        public bool preserveAspect { get; set; }
        public bool fillCenter { get; set; }
        public FillMethod fillMethod { get; set; }
        public float fillAmount { get; set; }
        public int fillOrigin { get; set; }
        public bool fillClockwise { get; set; }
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
    public class RectMask2D : UIBehaviour { public Vector4 padding { get; set; } public Vector2Int softness { get; set; } }
    public class Mask : UIBehaviour { public bool showMaskGraphic { get; set; } }
    public class LayoutElement : UIBehaviour { public float minWidth { get; set; } public float minHeight { get; set; } public float preferredWidth { get; set; } public float preferredHeight { get; set; } public bool ignoreLayout { get; set; } }
    public static class LayoutRebuilder { public static void ForceRebuildLayoutImmediate(RectTransform t) { } public static void MarkLayoutForRebuild(RectTransform t) { } }
}
