// LookUiDemo.cs  -  demo only. The two test canvases for acceptance check (c), §10.6:
//   overlay canvas (Screen Space - Overlay, crisp) and camera canvas (Screen Space - Camera, smeared with the picture).
using TMPro;
using UnityEngine;

namespace LookLab
{
    public enum UiMode { None, Overlay, Camera }

    public class LookUiDemo : MonoBehaviour
    {
        public Canvas overlayCanvas;
        public Canvas cameraCanvas;
        public TMP_Text[] overlayTexts;
        public TMP_Text[] cameraTexts;

        public UiMode Mode { get; private set; }

        public void SetMode(UiMode mode)
        {
            Mode = mode;
            if (overlayCanvas) overlayCanvas.gameObject.SetActive(mode == UiMode.Overlay);
            if (cameraCanvas) cameraCanvas.gameObject.SetActive(mode == UiMode.Camera);
        }

        public TMP_Text[] ActiveTexts { get { return Mode == UiMode.Overlay ? overlayTexts : Mode == UiMode.Camera ? cameraTexts : new TMP_Text[0]; } }
    }
}
