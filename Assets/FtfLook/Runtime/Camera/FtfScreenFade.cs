// FtfScreenFade.cs  -  the full-screen black used for rig switches and the scene-start fade-in (§8.2 "Transitions": a full-screen
// black image with linear alpha fades; 1 s for seat changes, 3 s at scene start).
// Drawing: IMGUI (OnGUI + GUI.DrawTexture of Texture2D.whiteTexture, GUI.depth very low = on top). IMGUI is rendered by Unity
// after every camera, i.e. AFTER all image effects (FtfRecipeLook, PPv2), and on top of Screen Space - Overlay canvases, which
// is exactly where the original's overlay black Image sits: the black stays pure black and is not smeared by the VHS chain, and
// it covers the overlay subtitles/prompts too. A uGUI Canvas+Image would need the UnityEngine.UI assembly in FtfLook.asmdef and
// a sorting-order fight with the game's own canvases; IMGUI needs no reference. Cost: nothing while alpha is 0 (OnGUI returns
// before touching the GUI); one quad while fading.
// Screen captures of a camera into a RenderTexture (LookCapture) do not include IMGUI, so captures never contain the fade.
using UnityEngine;

[DisallowMultipleComponent]
public class FtfScreenFade : MonoBehaviour
{
    [Tooltip("Fade colour (§8.2: black).")]
    public Color color = Color.black;
    [Range(0, 1)] [SerializeField] float alpha;

    /// <summary>0 = clear, 1 = fully black. Linear alpha as in the original.</summary>
    public float Alpha { get { return alpha; } set { alpha = Mathf.Clamp01(value); } }

    void OnGUI()
    {
        if (alpha <= 0f) return;
        if (Event.current.type != EventType.Repaint) return;
        GUI.depth = -32000;                       // drawn last
        var old = GUI.color;
        GUI.color = new Color(color.r, color.g, color.b, alpha * color.a);
        GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), Texture2D.whiteTexture, ScaleMode.StretchToFill, false);
        GUI.color = old;
    }
}
