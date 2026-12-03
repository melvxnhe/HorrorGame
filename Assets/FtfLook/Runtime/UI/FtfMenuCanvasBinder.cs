// FtfMenuCanvasBinder.cs  -  puts the main-menu canvas on Screen Space - Camera: Render Camera = the menu camera, plane distance just
// beyond its near plane (near + 0.04; the original is 0.34 with near 0.3), so scene geometry cannot cover it and the canvas is
// rendered INTO the picture and smeared by the look (§8.2 "Canvas setup", §10.6 step 2). Call Bind(camera) again after a rig switch.
using UnityEngine;

[RequireComponent(typeof(Canvas))]
[DisallowMultipleComponent]
public class FtfMenuCanvasBinder : MonoBehaviour
{
    public Camera targetCamera;
    [Tooltip("Plane distance = camera near clip + this (§10.6 step 2: 0.34 vs 0.3).")]
    public float beyondNear = FtfUiStyle.MenuPlaneBeyondNear;
    [Tooltip("Bind to Camera.main in Start when no camera is assigned.")]
    public bool bindMainCameraOnStart = true;

    public static float PlaneDistanceFor(float nearClip, float beyond) { return nearClip + beyond; }

    void Start()
    {
        if (targetCamera == null && bindMainCameraOnStart) targetCamera = Camera.main;
        if (targetCamera != null) Bind(targetCamera);
    }

    public void Bind(Camera cam)
    {
        targetCamera = cam;
        var canvas = GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceCamera;
        canvas.worldCamera = cam;
        if (cam != null) canvas.planeDistance = PlaneDistanceFor(cam.nearClipPlane, beyondNear);
    }
}
