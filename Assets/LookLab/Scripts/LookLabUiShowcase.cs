// LookLabUiShowcase.cs  -  demo only. Public methods that show each UI style of FtfLook.UI (§8.2, §10.6) for captures and eyeballing; the
// F1 debug overlay (M5) calls them. No game logic: samples use our own placeholder wording (rule 5).
// Prefabs are instantiated on first use when no scene instance was assigned. The menu rig switch is optional and decoupled: it only
// happens when `rigSwitcher` and `menuRig` are assigned.
// Optional debug keys (Input System, DECISIONS D7): off by default; F2 HUD, F3 subtitle, F4 notification, F5 title card, F6 texting, F7 menu.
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
