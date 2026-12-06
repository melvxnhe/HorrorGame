// LookLabUiShowcase.cs  -  demo only. Public methods that show each UI style of FtfLook.UI (§8.2, §10.6) for captures and eyeballing; the
// F1 debug overlay (M5) calls them. No game logic: samples use our own placeholder wording (rule 5).
// Prefabs are instantiated on first use when no scene instance was assigned. The menu rig switch is optional and decoupled: it only
// happens when `rigSwitcher` and `menuRig` are assigned.
// Optional debug keys (Input System, DECISIONS D7): off by default; F2 HUD, F3 subtitle, F4 notification, F5 title card, F6 texting, F7 menu.
// AM4 (Lead AM3 condition 5, DECISIONS A87 proposal): every panel is instantiated and drawn once at start, OFF-SCREEN and silently (WarmPanels), so the first
// F4 / F5 / F6 / F7 is not a cold frame (first draw = a 0.16 s hitch under software GL; Unity hands audio commands to the audio thread at frame end, so the
// first notification sound came 161 ms after its key in the AM3 tour). Nothing is drawn on screen and no audio event is raised. -ftfNoUiWarm turns it off (A/B).
using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;

namespace LookLab
{
    public class LookLabUiShowcase : MonoBehaviour
    {
        [Header("Prefabs (Assets/FtfLook/UI/Prefabs)")]
        public GameObject hudPrefab, notificationPrefab, titleCardPrefab, textingPrefab, menuPrefab;

        [Header("Optional: menu rig (Menu look preset, FOV 47.3, §8.1)")]
        public FtfRigSwitcher rigSwitcher;
        public FtfViewpointRig menuRig;

        [Header("Debug keys")]
        public bool enableDebugKeys = false;

        [Header("Warm-up (AM4): instantiate and draw every panel once off-screen at start")]
        public bool warmPanelsAtStart = true;
        /// <summary>True once WarmPanels ran (the F1 overlay and the capture report read it).</summary>
        public bool Warmed { get; private set; }
        /// <summary>Real time WarmPanels took (s), for the log.</summary>
        public float WarmSeconds { get; private set; }

        [Header("Sample wording (placeholders)")]
        public string[] titleLines = { "LOOK LAB", "TEST CARD" };
        public string timeCaption = "Some time later...";
        public string notificationTitle = "Contact name";
        public string notificationBody = "Placeholder message text";

        /// <summary>Audio glue hooks (LookLabAudioGlue): raised in the call that does the visual, so the sound follows on the same frame (S§6.1). FtfLook.UI is not changed.</summary>
        public event System.Action NotificationShown;
        public event System.Action<bool> TextingChanged, TitleCardChanged;

        GameObject hud, notification, titleCard, texting, menu;
        public GameObject MenuObject { get { return menu; } }
        public FtfSubtitle Subtitle { get { return hud != null ? hud.GetComponentInChildren<FtfSubtitle>(true) : null; } }
        FtfViewpointRig rigBeforeMenu;
        bool hudOn, textingOn, menuOn;

        public bool HudVisible { get { return hudOn; } }
        public bool TextingVisible { get { return textingOn; } }
        public bool MenuVisible { get { return menuOn; } }

        static GameObject Make(ref GameObject slot, GameObject prefab, Transform parent)
        {
            if (slot == null && prefab != null) slot = Instantiate(prefab, parent);
            return slot;
        }

        /// <summary>Crosshair + interaction prompt + subtitle canvas on or off.</summary>
        public void ShowHud(bool on)
        {
            hudOn = on;
            if (on) Make(ref hud, hudPrefab, transform);
            if (hud != null) hud.SetActive(on);
        }

        /// <summary>Shows the sample subtitle line for the default 3 s (instant on/off, §8.2).</summary>
        public void ShowSubtitleSample()
        {
            ShowHud(true);
            var s = hud != null ? hud.GetComponentInChildren<FtfSubtitle>(true) : null;
            if (s != null) s.ShowSample();
        }

        public void SetCrosshairOverInteractable(bool over)
        {
            ShowHud(true);
            var c = hud != null ? hud.GetComponentInChildren<FtfCrosshair>(true) : null;
            if (c != null) c.overInteractable = over;
        }

        /// <summary>Slide-in 1 s, hold 5 s, slide-out 1 s (§8.2).</summary>
        public void ShowNotificationSample()
        {
            Make(ref notification, notificationPrefab, transform);
            if (notification == null) return;
            notification.SetActive(true);
            var n = notification.GetComponent<FtfNotificationBanner>();
            if (n != null) n.Show(notificationTitle, notificationBody);
            if (NotificationShown != null) NotificationShown();
        }

        /// <summary>Black card with the title lines typed at 0.05 s/char; a second call types the time caption (0.2 s/char).</summary>
        public void PlayTitleCard()
        {
            Make(ref titleCard, titleCardPrefab, transform);
            if (titleCard == null) return;
            titleCard.SetActive(true);
            var c = titleCard.GetComponent<FtfTitleCard>();
            if (c != null) c.Play(titleLines);
            if (TitleCardChanged != null) TitleCardChanged(true);
        }

        public void PlayTimeCaption()
        {
            Make(ref titleCard, titleCardPrefab, transform);
            if (titleCard == null) return;
            titleCard.SetActive(true);
            var c = titleCard.GetComponent<FtfTitleCard>();
            if (c != null) c.PlayTimeCaption(timeCaption);
        }

        public void HideTitleCard()
        {
            if (titleCard == null) return;
            var c = titleCard.GetComponent<FtfTitleCard>();
            if (c != null) c.Hide();
            if (TitleCardChanged != null) TitleCardChanged(false);
        }

        /// <summary>Static texting window mock over a blurred, darkened picture (§5, §8.2).</summary>
        public void ShowTextingWindow(bool on)
        {
            textingOn = on;
            if (on) Make(ref texting, textingPrefab, transform);
            if (texting != null) texting.SetActive(on);
            if (TextingChanged != null) TextingChanged(on);
        }

        /// <summary>
        /// Main-menu canvas (Screen Space - Camera). Binds it to the menu rig's camera (or Camera.main) and, if a rig switcher and menu rig are
        /// assigned, switches to the menu rig (and back when hidden). The Menu look preset comes from that rig (§4.2).
        /// </summary>
        public void ShowMenu(bool on)
        {
            menuOn = on;
            if (on)
            {
                Make(ref menu, menuPrefab, transform);
                if (menu == null) return;
                Camera cam = menuRig != null ? menuRig.Cam : Camera.main;
                var binder = menu.GetComponent<FtfMenuCanvasBinder>();
                if (binder != null && cam != null) binder.Bind(cam);
                menu.SetActive(true);
                if (rigSwitcher != null && menuRig != null && rigSwitcher.Active != menuRig) { rigBeforeMenu = rigSwitcher.Active; rigSwitcher.SwitchTo(menuRig); }
            }
            else
            {
                if (menu != null) menu.SetActive(false);
                if (rigSwitcher != null && rigBeforeMenu != null && rigSwitcher.Active == menuRig) rigSwitcher.SwitchTo(rigBeforeMenu);
                rigBeforeMenu = null;
            }
        }

        IEnumerator Start()
        {
            if (!warmPanelsAtStart || LookLabArgs.Has(System.Environment.GetCommandLineArgs(), "-ftfNoUiWarm")) yield break;
            yield return null;                                   // one frame: the scene's cameras, rigs and canvases are initialised
            WarmPanels();
        }

        /// <summary>
        /// Instantiates every panel prefab that is not there yet and draws each once into a temporary RenderTexture: the overlay panels through a
        /// disabled helper camera (their canvases are put on Screen Space - Camera for that one Render() and restored), the menu canvas through the
        /// menu rig's own camera with its look and post stack (rig object enabled with its Camera component disabled, rendered by hand, then restored).
        /// The panels end hidden and in their start state; no showcase event fires (no sound). Off-screen only: the screen, the look and the audio are unchanged.
        /// </summary>
        public void WarmPanels()
        {
            if (Warmed) return;
            float t0 = Time.realtimeSinceStartup;
            int w = Mathf.Max(64, Screen.width), h = Mathf.Max(64, Screen.height);
            var rt = RenderTexture.GetTemporary(w, h, 24);
            var camGo = new GameObject("LookLabUiWarmCam") { hideFlags = HideFlags.HideAndDontSave };
            camGo.transform.position = new Vector3(0f, -10000f, 0f);
            var cam = camGo.AddComponent<Camera>();
            cam.enabled = false; cam.targetTexture = rt; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black;
            const int warmLayer = 31;                            // an unused layer: the helper camera draws the panel being warmed and nothing of the scene
            cam.cullingMask = 1 << warmLayer;
            try
            {
                WarmOverlay(ref hud, hudPrefab, cam, warmLayer, p => { var sub = p.GetComponentInChildren<FtfSubtitle>(true); if (sub != null) sub.ShowSample(); },
                                                                p => { var sub = p.GetComponentInChildren<FtfSubtitle>(true); if (sub != null) sub.Hide(); });
                WarmOverlay(ref notification, notificationPrefab, cam, warmLayer, p => { var n = p.GetComponent<FtfNotificationBanner>(); if (n != null) n.Show(notificationTitle, notificationBody); },
                                                                p => { var n = p.GetComponent<FtfNotificationBanner>(); if (n != null) n.Hide(); });
                WarmOverlay(ref titleCard, titleCardPrefab, cam, warmLayer, p => { var c = p.GetComponent<FtfTitleCard>(); if (c != null) { c.Play(titleLines); c.Skip(); } },
                                                                p => { var c = p.GetComponent<FtfTitleCard>(); if (c != null) c.Hide(); });
                WarmOverlay(ref texting, textingPrefab, cam, warmLayer, null, null);
                WarmMenu(rt);
            }
            finally
            {
                cam.targetTexture = null;
                Destroy(camGo);
                RenderTexture.ReleaseTemporary(rt);
            }
            Warmed = true; WarmSeconds = Time.realtimeSinceStartup - t0;
            Debug.Log("LookLabUiShowcase: UI panels warmed off-screen in " + (WarmSeconds * 1000f).ToString("0") + " ms (AM4)");
        }

        static void SetLayers(Transform t, int layer, System.Collections.Generic.List<int> save)
        {
            if (save != null) save.Add(t.gameObject.layer);
            t.gameObject.layer = layer;
            for (int i = 0; i < t.childCount; i++) SetLayers(t.GetChild(i), layer, save);
        }

        static void RestoreLayers(Transform t, System.Collections.Generic.List<int> save, ref int i)
        {
            t.gameObject.layer = save[i++];
            for (int k = 0; k < t.childCount; k++) RestoreLayers(t.GetChild(k), save, ref i);
        }

        void WarmOverlay(ref GameObject slot, GameObject prefab, Camera cam, int layer, System.Action<GameObject> fill, System.Action<GameObject> reset)
        {
            bool existed = slot != null;
            Make(ref slot, prefab, transform);
            if (slot == null) return;
            bool wasActive = existed && slot.activeSelf;
            if (wasActive) return;                               // already shown: it is warm
            var layers = new System.Collections.Generic.List<int>();
            SetLayers(slot.transform, layer, layers);
            var canvases = slot.GetComponentsInChildren<Canvas>(true);
            var modes = new RenderMode[canvases.Length]; var cams = new Camera[canvases.Length]; var planes = new float[canvases.Length];
            for (int i = 0; i < canvases.Length; i++)
            {
                modes[i] = canvases[i].renderMode; cams[i] = canvases[i].worldCamera; planes[i] = canvases[i].planeDistance;
                if (canvases[i].isRootCanvas) { canvases[i].renderMode = RenderMode.ScreenSpaceCamera; canvases[i].worldCamera = cam; canvases[i].planeDistance = 1f; }
            }
            slot.SetActive(true);
            if (fill != null) fill(slot);
            Canvas.ForceUpdateCanvases();
            cam.Render();
            if (reset != null) reset(slot);
            slot.SetActive(false);
            for (int i = 0; i < canvases.Length; i++) { canvases[i].renderMode = modes[i]; canvases[i].worldCamera = cams[i]; canvases[i].planeDistance = planes[i]; }
            int k = 0; RestoreLayers(slot.transform, layers, ref k);
        }

        void WarmMenu(RenderTexture rt)
        {
            if (menu != null && menu.activeSelf) return;
            Make(ref menu, menuPrefab, transform);
            if (menu == null || menuRig == null || menuRig.Cam == null) return;
            var rigGo = menuRig.gameObject; var mc = menuRig.Cam;
            if (rigGo.activeSelf) return;                        // the menu rig is live: it is warm
            bool camOn = mc.enabled; var oldTarget = mc.targetTexture;
            mc.enabled = false;                                  // never a second camera on screen, never a second MainCamera
            rigGo.SetActive(true);
            var binder = menu.GetComponent<FtfMenuCanvasBinder>();
            var mcv = menu.GetComponent<Canvas>(); Camera oldCanvasCam = mcv != null ? mcv.worldCamera : null;
            if (binder != null) binder.Bind(mc);
            menu.SetActive(true);
            Canvas.ForceUpdateCanvases();
            mc.targetTexture = rt;
            mc.Render();
            mc.targetTexture = oldTarget;
            menu.SetActive(false);
            if (mcv != null && binder == null) mcv.worldCamera = oldCanvasCam;
            rigGo.SetActive(false);
            mc.enabled = camOn;
        }

        public void HideAll()
        {
            ShowHud(false); ShowTextingWindow(false); ShowMenu(false); HideTitleCard();
            if (notification != null) { var n = notification.GetComponent<FtfNotificationBanner>(); if (n != null) n.Hide(); }
        }

        void Update()
        {
            if (!enableDebugKeys) return;
            var k = Keyboard.current; if (k == null) return;
            if (LookLabKeys.Pressed(k, LookLabAction.UiHud)) ShowHud(!hudOn);
            if (LookLabKeys.Pressed(k, LookLabAction.UiSubtitle)) ShowSubtitleSample();
            if (LookLabKeys.Pressed(k, LookLabAction.UiNotification)) ShowNotificationSample();
            if (LookLabKeys.Pressed(k, LookLabAction.UiTitleCard)) PlayTitleCard();
            if (LookLabKeys.Pressed(k, LookLabAction.UiTexting)) ShowTextingWindow(!textingOn);
            if (LookLabKeys.Pressed(k, LookLabAction.UiMenu)) ShowMenu(!menuOn);
        }
    }
}
