// FtfCrosshair.cs  -  white ring plus a grey dot that shows over interactables (§8.2 "Crosshair"). No raycast logic: whoever owns
// interaction sets `overInteractable`. Sizes: ring about 24 px at 1920 wide = 10 units of the 800 x 600 canvas (FtfUiStyle).
using UnityEngine;
using UnityEngine.UI;

[DisallowMultipleComponent]
public class FtfCrosshair : MonoBehaviour
{
    public Image ring;
    public Image dot;
    [SerializeField] bool m_OverInteractable;

    public bool overInteractable
    {
        get { return m_OverInteractable; }
        set { m_OverInteractable = value; Apply(); }
    }

    void Awake() { Apply(); }
    void OnValidate() { Apply(); }

    void Apply()
    {
        if (ring != null) ring.enabled = true;
        if (dot != null) dot.enabled = m_OverInteractable;
    }
}
