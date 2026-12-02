// FtfViewpointRig.cs  -  one fixed (or walking) viewpoint = one camera rig (§4.2 "each viewpoint is its own camera rig with its
// own effect components", §8.1, §10.4). The rig GameObject IS the camera: an instance/variant of FtfLookCamera.prefab plus this
// component (plus FtfHeadBob / FtfFovKick on the walking rig). FtfRigSwitcher keeps one rig active and SetActive()s the others
// off like the original (§10.4: all tagged MainCamera, SetActive switching).
//
// What it does
//  - FOV: fieldOfView = 55.4 sofa/desk, 60 bed and walking, 47.3 menu (§8.1).
//  - Hold-to-zoom (bed 40, sofa 30, desk 25; 0 = none, as on the walking camera): fov = Mathf.Lerp(fov, target, 5 * dt) every
//    frame, and back to the base FOV with the same Lerp when released (§8.1 "Zoom"). Exactly the report's formula, so it is
//    frame-rate dependent in the same way; FtfZoomMath.Step is that formula.
//  - Mouse look for seated/bed rigs inside a cone around the rest orientation (§8.1 "Mouse look": `axis x 80 x dt`,
//    clamped to a cone). FtfLook makes it frame-rate INDEPENDENT: LookDelta(counts) adds counts * 0.1333 deg
//    (= 0.1 legacy mouse sensitivity * 80 / 60 fps), i.e. the original's feel at 60 fps without the dt factor. The cone limits
//    are FtfLook choices (the report only says "a cone").
//  - Applies its preset through FtfLookCamera.Apply when activated (§4.2 / §10.5 per-rig presets).
// Input is NOT read here: the owner calls LookDelta(Vector2) and sets ZoomHeld.
// Works in edit mode too (deterministic checks): Activate() and Tick(dt) can be called by hand.
using UnityEngine;

[RequireComponent(typeof(Camera))]
[DisallowMultipleComponent]
[DefaultExecutionOrder(10)]
public class FtfViewpointRig : MonoBehaviour
{
    [Tooltip("Name shown by debug UI, e.g. Walking, Sofa, Desk, Bed, Menu.")]
    public string rigName = "Rig";
    [Tooltip("Look applied when the rig activates (lit variant).")]
    public FtfLookPreset preset;
    [Tooltip("Optional dark-scene variant (Walking: WalkingDark, seated: SeatedDarkNoGain, bed: DrowsyBedDark). Used after SetDark(true).")]
    public FtfLookPreset darkPreset;

    [Header("Field of view (§8.1)")]
    [Tooltip("Base FOV in degrees: 55.4 sofa/desk, 60 bed/walking, 47.3 menu.")]
    public float fieldOfView = 60f;
    [Tooltip("Hold-to-zoom target FOV: bed 40, sofa 30, desk 25; 0 = no zoom (walking camera).")]
    public float zoomFieldOfView = 0f;

    [Header("Mouse look cone (seated / bed; FtfLook limits, the report says only 'a cone')")]
    public bool lookEnabled = false;
    [Tooltip("Maximum yaw either side of the rest orientation, degrees.")] public float yawLimit = 55f;
    [Tooltip("Maximum pitch up or down from the rest orientation, degrees.")] public float pitchLimit = 35f;
    [Tooltip("Degrees per mouse count. 0.1333 = the original's `axis*80*dt` at 60 fps with 0.1 mouse sensitivity.")]
    public float degreesPerCount = FtfLookMath.DegreesPerCount;

    FtfLookCamera lookCam;
    FtfFovKick kick;
    Camera cam;
    Quaternion restRot;
    bool haveRest, dark;
    float yaw, pitch, currentFov;
    Vector2 pendingLook;

    public Camera Cam { get { EnsureInit(); return cam; } }
    public FtfLookCamera LookCamera { get { EnsureInit(); return lookCam; } }
    public bool ZoomHeld { get; set; }
    /// <summary>Zoomed or base FOV before the sprint kick is added.</summary>
    public float CurrentFov { get { return currentFov; } }
    public float Yaw { get { return yaw; } }
    public float Pitch { get { return pitch; } }
    public bool IsDark { get { return dark; } }
    public FtfLookPreset ActivePreset { get { return dark && darkPreset != null ? darkPreset : preset; } }

    void EnsureInit()
    {
        if (cam == null) cam = GetComponent<Camera>();
        if (lookCam == null) lookCam = GetComponent<FtfLookCamera>();
        if (kick == null) kick = GetComponent<FtfFovKick>();
        if (!haveRest) { restRot = transform.localRotation; haveRest = true; currentFov = fieldOfView; }
    }

    /// <summary>Accumulates a mouse delta in counts (Mouse.delta); applied in the next Tick. No effect when lookEnabled is false.</summary>
    public void LookDelta(Vector2 counts) { pendingLook += counts; }

    /// <summary>Called when this rig becomes the active one: look returns to the rest orientation, FOV to the base, preset applied.</summary>
    public void Activate()
    {
        EnsureInit();
        yaw = pitch = 0f; pendingLook = Vector2.zero; ZoomHeld = false;
        currentFov = fieldOfView;
        ApplyOrientation();
        ApplyPresetNow();
        ApplyFov();
    }

    public void SetDark(bool value)
    {
        EnsureInit();
        dark = value;
        var bob = GetComponent<FtfHeadBob>();
        if (bob != null) bob.SetNight(value);                    // §8.1: lateral 5 cm evening, 3 cm night
        ApplyPresetNow();
    }

    /// <summary>Applies any preset through FtfLookCamera (e.g. AwakeBed on the bed rig); does not change preset/darkPreset.</summary>
    public void ApplyPreset(FtfLookPreset p)
    {
        EnsureInit();
        if (p != null && lookCam != null) lookCam.Apply(p);
    }

    void ApplyPresetNow() { ApplyPreset(ActivePreset); }

    void OnEnable() { Activate(); }

    /// <summary>One frame: mouse look (every frame, §8.1) and the zoom Lerp.</summary>
    public void Tick(float dt)
    {
        EnsureInit();
        if (lookEnabled)
        {
            yaw = FtfLookMath.Clamp(yaw + pendingLook.x * degreesPerCount, yawLimit);
            pitch = FtfLookMath.Clamp(pitch - pendingLook.y * degreesPerCount, pitchLimit);   // mouse up = look up = negative pitch
            ApplyOrientation();
        }
        pendingLook = Vector2.zero;
        float target = (ZoomHeld && zoomFieldOfView > 0f) ? zoomFieldOfView : fieldOfView;
        currentFov = FtfZoomMath.Step(currentFov, target, dt);        // §8.1: Lerp(fov, target, 5 * dt)
        ApplyFov();
    }

    void ApplyOrientation()
    {
        if (lookEnabled) transform.localRotation = restRot * Quaternion.Euler(pitch, yaw, 0f);
    }

    void ApplyFov()
    {
        if (cam == null) return;
        cam.fieldOfView = currentFov + (kick != null ? kick.Offset : 0f);
    }

    void Update() { Tick(Time.deltaTime); }
    void LateUpdate() { ApplyFov(); }          // after FtfFovKick (execution order 10) so the same frame's kick is included
}
