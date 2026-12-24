// GameAssembler.Phone.cs  -  step "Phone" of the game assembly (Phase C, PLAN C3 / C7; owner phone): GameRuntime/Phone with the
// PhoneController, its canvas and the four apps (ことづて, スキマ, みちしるべ, のりば; the 4th is the scooter rental, SC2) built by PhoneUiBuilder, the content JSON
// (Assets/Game/Content), the feed media, the day or night map picture, the FtfNotification banner (FtfLook prefab instance) and the
// T1 notification cue. Registers GameRoot.Phone. The EventSystem is made by the menus step (it checks there is exactly one).
using System.Collections.Generic;
using System.IO;
using FtfAudio.EditorTools;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.Video;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string PhoneContentDir = "Assets/Game/Content";
        public const string PhoneIconsDir = "Assets/Game/Art/Phone/Icons";
        public const string PhoneMapDir = "Assets/Game/Art/Map";
        public const string PhoneBannerPrefab = "Assets/FtfLook/UI/Prefabs/FtfNotification.prefab";
        const string InterDir = "Assets/FtfLook/UI/FontAssets/";

        static partial void StepPhone(Ctx c)
        {
            var t = c.Child("Phone");
            for (int i = t.childCount - 1; i >= 0; i--) Object.DestroyImmediate(t.GetChild(i).gameObject);
            var pc = t.GetComponent<PhoneController>();
            if (pc == null) pc = t.gameObject.AddComponent<PhoneController>();

            // ---- skin
            pc.skin = LoadPhoneSkin();
            c.Check("phone: fonts loaded (Inter regular / medium / bold)", pc.skin.font != null && pc.skin.fontMedium != null && pc.skin.fontBold != null,
                (pc.skin.font != null) + "/" + (pc.skin.fontMedium != null) + "/" + (pc.skin.fontBold != null));
            int missing = 0; foreach (var f in typeof(PhoneSkin).GetFields()) if (f.FieldType == typeof(Sprite) && f.GetValue(pc.skin) == null) missing++;
            c.Check("phone: icon sprites loaded", missing == 0, missing + " missing (Tools/game/clips/make_icons.py)");

            // ---- content
            pc.messagesJson = AssetDatabase.LoadAssetAtPath<TextAsset>(PhoneContentDir + "/messages.json");
            pc.feedJson = AssetDatabase.LoadAssetAtPath<TextAsset>(PhoneContentDir + "/feed.json");
            pc.placesJson = AssetDatabase.LoadAssetAtPath<TextAsset>(PhoneContentDir + "/places.json");
            pc.walkGraphJson = AssetDatabase.LoadAssetAtPath<TextAsset>(PhoneContentDir + "/walkgraph.json");
            c.Check("phone: content JSON present", pc.messagesJson != null && pc.feedJson != null && pc.placesJson != null && pc.walkGraphJson != null,
                (pc.messagesJson != null) + "/" + (pc.feedJson != null) + "/" + (pc.placesJson != null) + "/" + (pc.walkGraphJson != null));

            // ---- UI (share.json first: the のりば label, letter and accent come from ShareContent.Current)
            var shareJson = AssetDatabase.LoadAssetAtPath<TextAsset>(ShareJsonPath);
            ShareContent.Load(shareJson != null ? shareJson.text : null);
            pc.night = c.night;
            PhoneUiBuilder.Build(pc);
            c.Check("phone: canvas and four apps built (Noriba at index 3, key 4)", pc.canvas != null && pc.apps != null && pc.apps.Length == 4 && pc.apps[3] is ShareApp,
                pc.apps != null ? pc.apps.Length : 0);

            // ---- feed media (stills now, WebM clips later: same path field)
            var feedApp = pc.GetComponentInChildren<FeedApp>(true);
            if (feedApp != null)
            {
                var feed = PhoneContent.Parse<FeedFile>(pc.feedJson);
                var paths = new List<string>(); var stills = new List<Texture2D>(); var videos = new List<VideoClip>();
                int absent = 0;
                foreach (var clip in feed.clips)
                {
                    if (clip == null || clip.media == null || string.IsNullOrEmpty(clip.media.path)) continue;
                    string ap = "Assets/Game/" + clip.media.path;
                    var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(ap);
                    var vid = AssetDatabase.LoadAssetAtPath<VideoClip>(ap);
                    if (tex == null && vid == null) { absent++; c.Warn("phone: feed media missing " + ap); }
                    paths.Add(clip.media.path); stills.Add(tex); videos.Add(vid);
                }
                feedApp.mediaPaths = paths.ToArray(); feedApp.stills = stills.ToArray(); feedApp.videos = videos.ToArray();
                c.Check("phone: feed media resolved", absent == 0, (paths.Count - absent) + "/" + paths.Count);
            }

            // ---- map
            var mapApp = pc.GetComponentInChildren<MapApp>(true);
            if (mapApp != null)
            {
                // only the picture of the scene's time: a reference to the other one would load it, too (22 MB)
                var picture = AssetDatabase.LoadAssetAtPath<Texture2D>(PhoneMapDir + (c.night ? "/map_night.png" : "/map_day.png"));
                mapApp.mapDay = c.night ? null : picture; mapApp.mapNight = c.night ? picture : null;
                mapApp.night = c.night;
                c.Check("phone: map picture of the scene's time present, the other one not loaded", picture != null && (mapApp.mapDay == null) != (mapApp.mapNight == null), picture != null ? picture.name : "missing");
                mapApp.busTimetable = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Iwatsuki/Layout/iwatsuki_buses.json");     // transit B1
                c.Check("phone: bus timetable wired (transit B1)", mapApp.busTimetable != null && mapApp.busStrip != null, (mapApp.busTimetable != null) + "/" + (mapApp.busStrip != null));
            }

            // ---- banner + T1 cue
            var bannerPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PhoneBannerPrefab);
            if (bannerPrefab != null)
            {
                var go = (GameObject)PrefabUtility.InstantiatePrefab(bannerPrefab, t);
                go.name = "PhoneNotification";
                pc.banner = go.GetComponentInChildren<FtfNotificationBanner>(true);
                BannerFit(pc.banner);
            }
            c.Check("phone: notification banner wired", pc.banner != null, PhoneBannerPrefab);
            pc.notificationCue = AssetDatabase.LoadAssetAtPath<FtfAudioCue>(FtfAudioPresetBuilder.CuePath("FtfCue_Notification"));
            if (pc.notificationCue == null) c.Warn("phone: FtfCue_Notification not found (message sound plays only through FtfUiAudio)");

            c.game.Phone = pc;
            c.Check("phone: registered as GameRoot.Phone", c.game.Phone == pc, t.name);
            c.Log("phone: " + c.root.name + "/Phone (canvas order 30, " + (c.night ? "night" : "day") + " map, carrier " + pc.carrierName + ")");
        }

        /// <summary>Inter TMP assets from FtfLook (Japanese comes in through GameFonts' run-time fallback) and the icon sprites.</summary>
        public static PhoneSkin LoadPhoneSkin()
        {
            var s = new PhoneSkin
            {
                font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(InterDir + "Inter-Regular SDF.asset"),
                fontMedium = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(InterDir + "Inter-Medium SDF.asset"),
                fontBold = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(InterDir + "Inter-Bold SDF.asset"),
            };
            foreach (var f in typeof(PhoneSkin).GetFields())
            {
                if (f.FieldType != typeof(Sprite)) continue;
                f.SetValue(s, AssetDatabase.LoadAssetAtPath<Sprite>(PhoneIconsDir + "/" + PhoneIconFile(f.Name) + ".png"));
            }
            return s;
        }

        /// <summary>PhoneSkin field name -> icon file (make_icons.py): round22 -> ph_round22, heartOutline -> ph_heart_outline.</summary>
        public static string PhoneIconFile(string field)
        {
            var sb = new System.Text.StringBuilder("ph_");
            foreach (char ch in field) { if (char.IsUpper(ch)) { sb.Append('_'); sb.Append(char.ToLowerInvariant(ch)); } else sb.Append(ch); }
            return sb.ToString();
        }

        /// <summary>Banner instance (prefab overrides, FtfLook untouched): title and message preview are one line ending in "..." (the
        /// whole text is in the messenger) instead of running off the right edge; the header names our messenger instead of the
        /// Look Lab placeholder (UI stress test, C-50).</summary>
        public static void BannerFit(FtfNotificationBanner b)
        {
            if (b == null) return;
            foreach (var t in new[] { b.titleText, b.bodyText })
            {
                if (t == null) continue;
                t.textWrappingMode = TextWrappingModes.NoWrap; t.overflowMode = TextOverflowModes.Ellipsis;
            }
            // title 24 high around the same centre (was 20): a contact name with Japanese (fallback line 1.45 em) is not cut to "..."
            if (b.titleText != null) { var r = b.titleText.rectTransform; r.anchoredPosition = new Vector2(r.anchoredPosition.x, -46f); r.sizeDelta = new Vector2(r.sizeDelta.x, 24f); }
            var label = b.banner != null ? b.banner.Find("Label") : null;
            var lt = label != null ? label.GetComponent<TMP_Text>() : null;
            if (lt != null) lt.text = "MESSAGES";
        }
    }
}
