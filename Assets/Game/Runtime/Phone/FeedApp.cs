// FeedApp.cs  -  スキマ (Sukima), the phone's short-video feed (PLAN 1 #7 / #9, C3; RP R3). Our own look: black, one warm
// accent (amber #FFB000), a katakana lettermark; never a note glyph, no cyan / magenta split, no "For You" label.
//   * vertical 9:16 clips inside the phone; mouse wheel or drag = next / previous with a 0.2 s snap; click = pause;
//     double-click or the heart = like (saved in PhoneSave.likedClips); comment sheet with the authored comments;
//   * the first and last clip answer a further step with a short bounce, a drag there with resistance (DECISIONS FR-107);
//   * right column: avatar, likes, comments, shares; bottom: @handle and how long ago it was posted, caption, place tag (pin icon + a real public place name);
//   * media: "video" = VideoPlayer into a RenderTexture, only while the app is visible (paused and released otherwise; ONE
//     player); "still" = a texture with a slow pan / zoom (cheap Ken Burns, ping-pong) and a small auto-exposure settle at
//     each loop start, so it reads as phone footage. With the phone in hand the clip keeps playing; the wheel steps clips and PhoneSelect likes (Town life M1).
// Needs the built-in module com.unity.modules.video in Packages/manifest.json (lead change, see Design/PhaseC/reports/phone.md).
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using UnityEngine.Video;

namespace Game
{
    public sealed class FeedApp : PhoneApp, IScrollHandler, IBeginDragHandler, IDragHandler, IEndDragHandler, IPointerClickHandler
    {
        public const float SnapSeconds = 0.2f;
        const float BounceSeconds = 0.26f, BounceUnits = 34f, EndResistance = 0.35f;
        /// <summary>App name on the feed and on link cards, in Latin letters (スキマ; phone text is English, C-52).</summary>
        public const string AppTitle = "Sukima";

        [Header("Media (wired by the assembler from feed.json; path = relative to Assets/Game/)")]
        public string[] mediaPaths = new string[0];
        public Texture2D[] stills = new Texture2D[0];
        public VideoClip[] videos = new VideoClip[0];

        [Header("Built objects")]
        public RectTransform clipArea;
        public RawImage clipA, clipB;
        public TextMeshProUGUI handle, caption, place, likeCount, commentCount, shareCount, avatarLetter, toast;
        public Image heartIcon, pausedIcon, bigHeart, progress, avatar;
        public Button likeButton, commentButton, shareButton;
        public RectTransform commentSheet, commentContent;
        public TextMeshProUGUI commentTitle;
        public Button commentClose;
        public PhoneSkin skin;

        readonly List<ClipDef> visibleClips = new List<ClipDef>(16);
        readonly Dictionary<string, Texture2D> stillByPath = new Dictionary<string, Texture2D>();
        readonly Dictionary<string, VideoClip> videoByPath = new Dictionary<string, VideoClip>();
        readonly List<TextMeshProUGUI> commentRows = new List<TextMeshProUGUI>(8);
        readonly List<Image> commentFaces = new List<Image>(8);
        VideoPlayer player;
        RenderTexture rt;
        int index;
        float clipT, snapT = -1f, snapDir, dragY, pendingClickT = -1f, heartT = -1f, toastT = -1f;
        float bounceT = -1f, bounceFrom, bounceKick;               // spring back to rest: from the drag's place, or a kick at the feed's end
        /// <summary>The clip springs back to its place (the end of the feed, or a drag let go too early).</summary>
        public bool Bouncing { get { return bounceT >= 0f; } }
        /// <summary>Index of the shown clip in the unlocked clips.</summary>
        public int Index { get { return index; } }
        public int ClipCount { get { return visibleClips.Count; } }
        bool paused, useMode;
        ClipDef current;

        // ------------------------------------------------------------------ build
        public static void BuildUi(FeedApp app, PhoneSkin skin)
        {
            app.skin = skin;
            var root = (RectTransform)app.transform;
            var bg = GameUi.Image("Bg", root, null, PhoneStyle.SkBg, true); GameUi.Stretch(bg.rectTransform);
            // the picture reaches up under the status bar (FR-372), like the apps it stands for
            app.clipArea = GameUi.Stretch(GameUi.Rect("ClipArea", root), 0f, 0f, 0f, -PhoneStyle.StatusH);
            app.clipArea.gameObject.AddComponent<RectMask2D>().padding = PhoneStyle.MaskSlop;
            app.clipA = GameUi.Raw("ClipA", app.clipArea, null, Color.white); GameUi.Stretch(app.clipA.rectTransform);
            app.clipB = GameUi.Raw("ClipB", app.clipArea, null, Color.white); GameUi.Stretch(app.clipB.rectTransform);
            app.clipB.gameObject.SetActive(false);
            // soft dark edges behind the texts, no bars over the picture
            var tshade = GameUi.Image("TopShade", root, skin.shade, new Color(0f, 0f, 0f, 0.55f));
            GameUi.TopStrip(tshade.rectTransform, -PhoneStyle.StatusH, 150f); tshade.rectTransform.localScale = new Vector3(1f, -1f, 1f);
            tshade.rectTransform.pivot = new Vector2(0.5f, 0f); tshade.rectTransform.anchoredPosition = new Vector2(0f, PhoneStyle.StatusH);   // turned over round its lower edge, which goes to the top of the screen (R4M-2)
            var bshade = GameUi.Image("BottomShade", root, skin.shade, new Color(0f, 0f, 0f, 0.78f)); GameUi.BottomStrip(bshade.rectTransform, 0f, 250f);
            // name of the app and the two tabs (our own words)
            var top = GameUi.TopStrip(GameUi.Rect("Top", root), 0f, 46f);
            var logo = GameUi.Text("Logo", top, skin.fontBold, 20f, PhoneStyle.SkAccent, TextAlignmentOptions.MidlineLeft, AppTitle);
            GameUi.Stretch(logo.rectTransform, 18f, 0f, 250f, 0f);
            var tab = GameUi.Text("TabPicks", top, skin.fontBold, 16f, Color.white, TextAlignmentOptions.Center, "Picks");
            GameUi.Place(tab.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-104f, 0f), new Vector2(60f, 26f));
            var under = GameUi.Image("TabLine", top, skin.round12, Color.white);
            GameUi.Place(under.rectTransform, new Vector2(1f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-134f, -15f), new Vector2(24f, 3f)); PhoneUiBuilder.Fine(under, 1.5f);
            var tab2 = GameUi.Text("TabFollowing", top, skin.fontMedium, 16f, new Color(1f, 1f, 1f, 0.68f), TextAlignmentOptions.Center, "Following");
            GameUi.Place(tab2.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-14f, 0f), new Vector2(84f, 26f));
            // who, what, where; single lines are 1.45 em high or more, the height of a line with a letter of the fallback font (C-51)
            var bottom = GameUi.BottomStrip(GameUi.Rect("Bottom", root), 0f, 150f);
            app.handle = GameUi.Text("Handle", bottom, skin.fontBold, 17f, Color.white, TextAlignmentOptions.MidlineLeft, "@handle");
            GameUi.TopStrip(app.handle.rectTransform, 10f, 28f); app.handle.rectTransform.offsetMin += new Vector2(18f, 0f); app.handle.rectTransform.offsetMax -= new Vector2(84f, 0f);
            app.handle.enableWordWrapping = false;
            app.caption = GameUi.Text("Caption", bottom, skin.font, 15f, new Color(1f, 1f, 1f, 0.95f), TextAlignmentOptions.TopLeft, "");
            GameUi.TopStrip(app.caption.rectTransform, 40f, 48f); app.caption.rectTransform.offsetMin += new Vector2(18f, 0f); app.caption.rectTransform.offsetMax -= new Vector2(84f, 0f);
            var pin = GameUi.Image("Pin", bottom, skin.pin, PhoneStyle.SkAccent);
            GameUi.Place(pin.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(17f, 20f), new Vector2(17f, 17f));
            app.place = GameUi.Text("Place", bottom, skin.fontMedium, 16f, new Color(1f, 1f, 1f, 0.85f), TextAlignmentOptions.MidlineLeft, "");
            GameUi.Place(app.place.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(39f, 16f), new Vector2(280f, 24f));
            app.place.enableWordWrapping = false;
            var track = GameUi.Image("Track", root, null, new Color(1f, 1f, 1f, 0.22f)); GameUi.BottomStrip(track.rectTransform, 0f, 3f);
            app.progress = GameUi.Image("Progress", root, null, new Color(1f, 0.69f, 0f, 0.95f));
            var prt = app.progress.rectTransform; prt.anchorMin = new Vector2(0f, 0f); prt.anchorMax = new Vector2(0f, 0f); prt.pivot = Vector2.zero;
            prt.anchoredPosition = Vector2.zero; prt.sizeDelta = new Vector2(0f, 3f);
            // right column
            var col = GameUi.Rect("Column", root);
            GameUi.Place(col, new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(-10f, 26f), new Vector2(60f, 298f));
            app.avatar = GameUi.Image("Avatar", col, skin.circle, PhoneStyle.SkAccent);
            GameUi.Place(app.avatar.rectTransform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), Vector2.zero, new Vector2(46f, 46f));
            var ring = GameUi.Image("Ring", app.avatar.transform, skin.ring, Color.white); GameUi.Stretch(ring.rectTransform, -3f, -3f, -3f, -3f);
            app.avatarLetter = GameUi.Text("Letter", app.avatar.transform, skin.fontBold, 20f, Color.white, TextAlignmentOptions.Center, "");
            GameUi.Stretch(app.avatarLetter.rectTransform);
            app.likeButton = ColumnButton(col, skin, skin.heart, 72f, out app.heartIcon, out app.likeCount);
            app.commentButton = ColumnButton(col, skin, skin.comment, 148f, out _, out app.commentCount);
            app.shareButton = ColumnButton(col, skin, skin.share, 224f, out _, out app.shareCount);
            // paused mark, like pop, toast
            app.pausedIcon = GameUi.Image("Paused", root, skin.play, new Color(1f, 1f, 1f, 0.75f));
            GameUi.Place(app.pausedIcon.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(70f, 70f));
            app.pausedIcon.gameObject.SetActive(false);
            app.bigHeart = GameUi.Image("BigHeart", root, skin.heart, PhoneStyle.SkAccent);
            GameUi.Place(app.bigHeart.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(120f, 120f));
            app.bigHeart.gameObject.SetActive(false);
            app.toast = GameUi.Text("Toast", root, skin.fontMedium, 15f, Color.white, TextAlignmentOptions.Center, "");
            GameUi.Place(app.toast.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -40f), new Vector2(300f, 30f));
            app.toast.gameObject.SetActive(false);
            // comment sheet
            app.commentSheet = GameUi.Rect("Comments", root);
            app.commentSheet.anchorMin = new Vector2(0f, 0f); app.commentSheet.anchorMax = new Vector2(1f, 0.62f);
            app.commentSheet.offsetMin = app.commentSheet.offsetMax = Vector2.zero;
            var cbg = GameUi.Image("Bg", app.commentSheet, skin.round22, GameUi.Hex("#18191B"), true); GameUi.Stretch(cbg.rectTransform, 0f, -30f, 0f, 0f);
            app.commentTitle = GameUi.Text("Title", app.commentSheet, skin.fontBold, 16f, Color.white, TextAlignmentOptions.Center, "Comments");
            GameUi.TopStrip(app.commentTitle.rectTransform, 12f, 28f);
            var grip = GameUi.Image("Grip", app.commentSheet, skin.round12, new Color(1f, 1f, 1f, 0.28f));
            GameUi.Place(grip.rectTransform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -6f), new Vector2(38f, 4f)); PhoneUiBuilder.Fine(grip, 2f);
            // 40 x 40 hit area (transparent) around the 24-unit icon: the icon alone was too small a target (UI stress test, C-49)
            app.commentClose = GameUi.Button("Close", app.commentSheet, null, new Color(1f, 1f, 1f, 0f));
            GameUi.Place((RectTransform)app.commentClose.transform, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-8f, -6f), new Vector2(40f, 40f));
            var closeIcon = GameUi.Image("Icon", app.commentClose.transform, skin.back, Color.white);
            GameUi.Place(closeIcon.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(20f, 20f));
            closeIcon.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
            var area = GameUi.Stretch(GameUi.Rect("List", app.commentSheet), 0f, 0f, 0f, 48f);
            var sr = area.gameObject.AddComponent<ScrollRect>();
            var vp = GameUi.Stretch(GameUi.Rect("Viewport", area)); vp.gameObject.AddComponent<RectMask2D>().padding = PhoneStyle.MaskSlop;
            var hit = GameUi.Image("Hit", vp, null, new Color(0f, 0f, 0f, 0f), true); GameUi.Stretch(hit.rectTransform);
            app.commentContent = GameUi.Rect("Content", vp);
            app.commentContent.anchorMin = new Vector2(0f, 1f); app.commentContent.anchorMax = new Vector2(1f, 1f); app.commentContent.pivot = new Vector2(0.5f, 1f);
            app.commentContent.offsetMin = new Vector2(0f, -10f); app.commentContent.offsetMax = Vector2.zero;
            sr.viewport = vp; sr.content = app.commentContent; sr.horizontal = false; sr.movementType = ScrollRect.MovementType.Clamped; sr.scrollSensitivity = 28f;
            app.commentSheet.gameObject.SetActive(false);
        }

        static Button ColumnButton(RectTransform col, PhoneSkin skin, Sprite icon, float y, out Image iconImage, out TextMeshProUGUI count)
        {
            var b = GameUi.Button("Btn", col, null, new Color(0f, 0f, 0f, 0f));
            GameUi.Place((RectTransform)b.transform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -y), new Vector2(56f, 66f));
            iconImage = GameUi.Image("Icon", b.transform, icon, Color.white);
            var drop = iconImage.gameObject.AddComponent<Shadow>(); drop.effectColor = new Color(0f, 0f, 0f, 0.35f); drop.effectDistance = new Vector2(0f, -1.5f);   // white on a bright sky
            GameUi.Place(iconImage.rectTransform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -4f), new Vector2(36f, 36f));
            count = GameUi.Text("Count", b.transform, skin.fontBold, PhoneStyle.MinText, Color.white, TextAlignmentOptions.Center, "0");
            GameUi.Place(count.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 2f), new Vector2(60f, 22f));   // 22: one line of Inter 15 is 18.2 high, a lower box drops the text
            count.enableWordWrapping = false;
            return b;
        }

        public override Color StatusBack { get { return new Color(0f, 0f, 0f, 0f); } }                   // the clip shows through

        static readonly Color[] Faces = { GameUi.Hex("#B5673B"), GameUi.Hex("#4F7A6B"), GameUi.Hex("#5C6F9E"), GameUi.Hex("#94556E"), GameUi.Hex("#8A7A3E"), GameUi.Hex("#5D5A66"), GameUi.Hex("#3F7C93") };
        /// <summary>The colour behind an account's letter: one of a few, always the same for a name.</summary>
        static Color FaceOf(string handle)
        {
            int h = 7; for (int i = 0; handle != null && i < handle.Length; i++) h = h * 31 + handle[i] & 0xffff;
            return Faces[h % Faces.Length];
        }
        static string LetterOf(string handle) { return handle != null && handle.Length > 1 ? handle.Substring(1, 1).ToUpperInvariant() : ""; }

        // ------------------------------------------------------------------ run time
        public override void Init(PhoneController pc)
        {
            base.Init(pc);
            for (int i = 0; i < mediaPaths.Length; i++)
            {
                if (i < stills.Length && stills[i] != null) stillByPath[mediaPaths[i]] = stills[i];
                if (i < videos.Length && videos[i] != null) videoByPath[mediaPaths[i]] = videos[i];
            }
            if (likeButton != null) likeButton.onClick.AddListener(() => { if (useMode) ToggleLike(); });
            if (commentButton != null) commentButton.onClick.AddListener(() => { if (useMode) OpenComments(); });
            if (shareButton != null) shareButton.onClick.AddListener(() => { if (useMode) Toast("Link copied"); });
            if (commentClose != null) commentClose.onClick.AddListener(() => commentSheet.gameObject.SetActive(false));
            if (handle != null) handle.richText = true;                                 // the time beside it is lighter
            RefreshVisible();
            index = Mathf.Clamp(Save.feedIndex, 0, Mathf.Max(0, visibleClips.Count - 1));
        }

        PhoneSave Save { get { return GameState.Data.phone; } }

        void RefreshVisible()
        {
            visibleClips.Clear();
            var f = phone != null ? phone.Feed : null; if (f == null) return;
            foreach (var c in f.clips)
                if (c != null && (string.IsNullOrEmpty(c.lockedUntilFlag) || GameState.Flag(c.lockedUntilFlag) != 0 || Save.unlockedClips.Contains(c.id)))
                    visibleClips.Add(c);
        }

        /// <summary>Town life M1: an unwatched clip with nearPlace moves to the next position while the player is within its
        /// nearRadius of that place (place_triggers.json). Only on raise, so the feed never reorders under the player's thumb.</summary>
        void PromoteNear()
        {
            Vector2 me;
            if (phone == null || phone.PlaceHooks == null || !phone.PlayerXZ(out me)) return;
            for (int i = 0; i < visibleClips.Count; i++)
            {
                var c = visibleClips[i];
                if (string.IsNullOrEmpty(c.nearPlace) || Save.watchedClips.Contains(c.id)) continue;
                var p = phone.PlaceHooks.Find(c.nearPlace);
                if (p == null || (me - new Vector2(p.x, p.z)).sqrMagnitude > c.nearRadius * c.nearRadius) continue;
                int target = Mathf.Min(index + 1, visibleClips.Count - 1);
                if (i == index || i == target) return;
                visibleClips.RemoveAt(i);
                if (i < index) { index--; target = index + 1; }
                visibleClips.Insert(Mathf.Min(target, visibleClips.Count), c);
                return;                                                              // one clip per raise
            }
        }

        public override void Rebind()
        {
            RefreshVisible();
            index = Mathf.Clamp(Save.feedIndex, 0, Mathf.Max(0, visibleClips.Count - 1));
            if (Visible) Bind(index, clipA);
        }

        public override void CaptureState() { Save.feedIndex = index; }

        protected override void OnShow()
        {
            RefreshVisible();
            PromoteNear();
            index = Mathf.Clamp(index, 0, Mathf.Max(0, visibleClips.Count - 1));
            paused = false; snapT = bounceT = -1f; clipB.gameObject.SetActive(false);
            clipA.rectTransform.anchoredPosition = Vector2.zero;
            commentSheet.gameObject.SetActive(false);
            Bind(index, clipA);
        }

        protected override void OnHide() { ReleaseVideo(); }

        /// <summary>Jumps to a clip (message link card). Unlocks it if it was hidden.</summary>
        public void ShowClip(string clipId)
        {
            if (!Save.unlockedClips.Contains(clipId)) Save.unlockedClips.Add(clipId);
            RefreshVisible();
            for (int i = 0; i < visibleClips.Count; i++) if (visibleClips[i].id == clipId) { index = i; break; }
            if (Visible) { snapT = bounceT = -1f; clipB.gameObject.SetActive(false); clipA.rectTransform.anchoredPosition = Vector2.zero; Bind(index, clipA); }
        }

        void Bind(int i, RawImage target)
        {
            current = i >= 0 && i < visibleClips.Count ? visibleClips[i] : null;
            clipT = 0f; paused = false;
            if (pausedIcon != null) pausedIcon.gameObject.SetActive(false);
            Save.feedIndex = i;
            if (current == null) { target.texture = null; handle.text = ""; caption.text = "No clips"; place.text = ""; return; }
            if (!Save.watchedClips.Contains(current.id)) Save.watchedClips.Add(current.id);
            hasPosted = PostedMinutes(current.posted, out postedAt); ageKey = -1;
            if (!hasPosted) handle.text = current.handle; else RefreshAge();
            caption.text = current.caption;
            place.text = current.place;
            avatarLetter.text = LetterOf(current.handle); avatar.color = FaceOf(current.handle);
            int n = current.comments != null ? current.comments.Length : 0;
            commentCount.text = Count(n);
            shareCount.text = Count(current.shares);
            RefreshLike();
            SetMedia(current, target);
        }

        // ---- the age beside the handle, by the game clock (R2P-7)
        bool hasPosted; double postedAt; int ageKey = -1;

        /// <summary>ClipDef.posted as minutes since the first day's 0:00; false when there is none (or it cannot be read).</summary>
        public static bool PostedMinutes(string posted, out double minutes)
        {
            System.DateTime d; minutes = 0;
            if (string.IsNullOrEmpty(posted) || !System.DateTime.TryParseExact(posted, "yyyy-MM-dd HH:mm", System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.None, out d)) return false;
            minutes = (d - Iwatsuki.IwCalendar.Date(0)).TotalMinutes;
            return true;
        }

        /// <summary>"now", "12m", "5h", "2d" for an age in minutes.</summary>
        public static string Age(int minutes)
        {
            return minutes < 1 ? "now" : minutes < 60 ? minutes + "m" : minutes < 1440 ? minutes / 60 + "h" : minutes / 1440 + "d";
        }

        // every frame while a clip shows; the text is built only when it changes
        void RefreshAge()
        {
            if (!hasPosted || current == null) return;
            var data = GameState.Data;
            int m = Mathf.Max(0, (int)(data.dayIndex * 1440.0 + data.clockMinutes - postedAt));
            int key = m < 60 ? m : m < 1440 ? 100 + m / 60 : 1000 + m / 1440;
            if (key == ageKey) return;
            ageKey = key;
            handle.text = current.handle + "<color=#FFFFFFB0>  ·  " + Age(m) + "</color>";
        }

        void SetMedia(ClipDef c, RawImage target)
        {
            VideoClip vc; Texture2D tex;
            if (c.media != null && c.media.type == "video" && videoByPath.TryGetValue(c.media.path, out vc))
            {
                EnsurePlayer();
                player.clip = vc;
                player.targetTexture = rt;
                target.texture = rt;
                player.Play();
                Texture2D poster;
                if (!string.IsNullOrEmpty(c.media.poster) && stillByPath.TryGetValue(c.media.poster, out poster) && !player.isPrepared) target.texture = poster;
            }
            else
            {
                if (player != null && player.isPlaying) player.Stop();
                target.texture = c.media != null && stillByPath.TryGetValue(c.media.path, out tex) ? tex : null;
            }
            UpdateUv(target, c, 0f);
        }

        void EnsurePlayer()
        {
            if (player == null)
            {
                player = gameObject.AddComponent<VideoPlayer>();
                player.playOnAwake = false; player.isLooping = true; player.renderMode = VideoRenderMode.RenderTexture;
                player.audioOutputMode = VideoAudioOutputMode.None;          // placeholder clips are silent; real clips: route to the mixer later
                player.skipOnDrop = true; player.waitForFirstFrame = true;
            }
            if (rt == null)
            {
                rt = new RenderTexture(540, 960, 0, RenderTextureFormat.ARGB32) { name = "SukimaClip", antiAliasing = 1, useMipMap = false, wrapMode = TextureWrapMode.Clamp, anisoLevel = 0 };
                rt.Create();
            }
        }

        void ReleaseVideo()
        {
            if (player != null) { player.Stop(); player.targetTexture = null; player.clip = null; }
            if (rt != null) { if (clipA.texture == rt) clipA.texture = null; if (clipB.texture == rt) clipB.texture = null; rt.Release(); Destroy(rt); rt = null; }
        }

        void OnDestroy() { ReleaseVideo(); }

        public override void OnPhoneState(PhoneState s)
        {
            if (s == PhoneState.Use) return;
            if (commentSheet != null) commentSheet.gameObject.SetActive(false);                 // comments only in Focus (TL M1)
            if (dragY != 0f && snapT < 0f) Bounce(DragOffset, 0f);                              // a drag cut short by lowering the phone
        }

        // ---- phone in hand (Town life M1): the wheel steps clips (down = next, as in Use), PhoneSelect likes; the heart carries the highlight
        public override void WalkScroll(int steps) { if (snapT < 0f && steps != 0) Step(steps < 0 ? 1 : -1); }
        public override void WalkSelect() { if (current != null) { phone.Tap(); ToggleLike(); } }
        public override GameObject WalkFocus() { return likeButton != null ? likeButton.gameObject : null; }

        /// <summary>The pause menu stops the clip (C1-A #6); Tick starts it again after the pause.</summary>
        public override void OnPause(bool p) { if (p && player != null && player.isPlaying) player.Pause(); }

        // ---- gamepad (C1-A #3): A on the like / comment / share column, the right stick steps clips (down = next, like the wheel)
        float padY;
        public override GameObject PadDefault()
        {
            if (commentSheet != null && commentSheet.gameObject.activeSelf) return commentClose != null ? commentClose.gameObject : null;
            return likeButton != null ? likeButton.gameObject : null;
        }

        public override void PadScroll(float y, float unscaledDt)
        {
            bool sheet = commentSheet != null && commentSheet.gameObject.activeSelf;
            if (!sheet && snapT < 0f)
            {
                if (y < -0.6f && padY >= -0.6f) Step(1);
                else if (y > 0.6f && padY <= 0.6f) Step(-1);
            }
            padY = y;
        }

        public override void Tick(float dt, bool use)
        {
            useMode = use;
            if (current == null) return;
            RefreshAge();
            // snap transition between two clips (0.2 s ease)
            if (snapT >= 0f)
            {
                snapT += dt / SnapSeconds;
                float e = GameUi.EaseOutCubic(snapT);
                float H = clipArea.rect.height;
                clipA.rectTransform.anchoredPosition = new Vector2(0f, Mathf.Lerp(dragY, snapDir * H, e));
                clipB.rectTransform.anchoredPosition = new Vector2(0f, Mathf.Lerp(dragY - snapDir * H, 0f, e));
                if (snapT >= 1f)
                {
                    var tmp = clipA; clipA = clipB; clipB = tmp;
                    clipB.gameObject.SetActive(false); clipA.rectTransform.anchoredPosition = Vector2.zero;
                    snapT = -1f; dragY = 0f;
                }
            }
            if (bounceT >= 0f)
            {
                bounceT += dt / BounceSeconds;
                float y = bounceT >= 1f ? 0f : Mathf.Lerp(bounceFrom, 0f, GameUi.EaseOutCubic(bounceT)) + bounceKick * Mathf.Sin(bounceT * Mathf.PI);
                clipA.rectTransform.anchoredPosition = new Vector2(0f, y);
                if (bounceT >= 1f) bounceT = -1f;
            }
            if (!paused) clipT += dt;
            if (pendingClickT >= 0f && (pendingClickT += dt) > 0.26f) { pendingClickT = -1f; TogglePause(); }
            var shown = snapT >= 0f ? clipB : clipA;
            if (current.media == null || current.media.type != "video" || player == null) UpdateUv(shown, current, clipT);
            float d = Mathf.Max(1f, current.duration);
            var prt = progress.rectTransform;
            prt.sizeDelta = new Vector2(clipArea.rect.width * Mathf.Repeat(clipT, d) / d, 3f);
            if (heartT >= 0f)
            {
                heartT += dt;
                float k = heartT < 0.15f ? heartT / 0.15f : 1f;
                bigHeart.rectTransform.localScale = Vector3.one * (0.6f + 0.5f * k);
                var c = bigHeart.color; c.a = Mathf.Clamp01(1.4f - heartT * 2f); bigHeart.color = c;
                if (heartT > 0.7f) { heartT = -1f; bigHeart.gameObject.SetActive(false); }
            }
            if (toastT >= 0f && (toastT += dt) > 1.2f) { toastT = -1f; toast.gameObject.SetActive(false); }
            if (player != null) { if (paused && player.isPlaying) player.Pause(); else if (!paused && !player.isPlaying && player.clip != null && current.media.type == "video") player.Play(); }
        }

        /// <summary>Cover-crop the 9:16 texture into the clip area; for stills, the slow pan / zoom (ping-pong) and the exposure settle.</summary>
        void UpdateUv(RawImage target, ClipDef c, float t)
        {
            var tex = target.texture;
            if (tex == null) return;
            float A = clipArea.rect.width / Mathf.Max(1f, clipArea.rect.height);
            float T = (float)tex.width / Mathf.Max(1, tex.height);
            float w = 1f, h = 1f;
            if (T > A) w = A / T; else h = T / A;
            float cx = 0.5f, cy = 0.5f, z = 1f, settle = 0f;
            var pan = c.media != null ? c.media.pan : null;
            if (pan != null && pan.Length >= 6 && c.media.type != "video")
            {
                float d = Mathf.Max(1f, c.duration);
                float k = Mathf.PingPong(t / d, 1f);
                k = GameUi.EaseInOut(k);
                cx = Mathf.Lerp(pan[0], pan[3], k); cy = Mathf.Lerp(pan[1], pan[4], k); z = Mathf.Max(1f, Mathf.Lerp(pan[2], pan[5], k));
                settle = Mathf.Exp(-Mathf.Repeat(t, 2f * d) * 2.5f) * 0.12f;
            }
            w /= z; h /= z;
            float x = Mathf.Clamp(cx - w * 0.5f, 0f, 1f - w), y = Mathf.Clamp(cy - h * 0.5f, 0f, 1f - h);
            target.uvRect = new Rect(x, y, w, h);
            float b = 1f - settle;
            target.color = new Color(b, b, b, 1f);
        }

        // ------------------------------------------------------------------ input (Use mode only)
        public void OnScroll(PointerEventData e)
        {
            if (!useMode || commentSheet.gameObject.activeSelf || snapT >= 0f) return;
            if (e.scrollDelta.y < -0.01f) Step(1); else if (e.scrollDelta.y > 0.01f) Step(-1);
        }

        public void OnBeginDrag(PointerEventData e) { if (useMode && snapT < 0f) { dragY = 0f; bounceT = -1f; } }

        public void OnDrag(PointerEventData e)
        {
            if (!useMode || snapT >= 0f) return;
            var s = phone.phoneRoot.lossyScale.y; if (s <= 0f) s = 1f;
            dragY += e.delta.y / s / (phone.canvas != null ? phone.canvas.scaleFactor : 1f);
            clipA.rectTransform.anchoredPosition = new Vector2(0f, DragOffset);
        }

        /// <summary>Where the dragged clip stands: past the first or last clip it follows only a part of the way.</summary>
        float DragOffset { get { return (dragY > 0f && index >= visibleClips.Count - 1) || (dragY < 0f && index <= 0) ? dragY * EndResistance : dragY; } }

        void Bounce(float from, float kick) { bounceFrom = from; bounceKick = kick; bounceT = 0f; dragY = 0f; }

        public void OnEndDrag(PointerEventData e)
        {
            if (!useMode || snapT >= 0f) return;
            if (dragY > 70f && index < visibleClips.Count - 1) Step(1, true);
            else if (dragY < -70f && index > 0) Step(-1, true);
            else Bounce(DragOffset, 0f);
        }

        public void OnPointerClick(PointerEventData e)
        {
            if (!useMode || e.dragging || e.button != PointerEventData.InputButton.Left) return;
            phone.Tap();
            if (e.clickCount >= 2) { pendingClickT = -1f; if (!IsLiked()) ToggleLike(); Pop(); }
            else pendingClickT = 0f;
        }

        /// <summary>Next (+1) or previous (-1) clip with the 0.2 s snap. Wheel down / drag up = next. No clip there: a short bounce.</summary>
        public void Step(int dir, bool fromDrag = false)
        {
            int next = index + dir;
            if (next < 0 || next >= visibleClips.Count)
            {
                if (bounceT < 0f && current != null) Bounce(0f, dir * BounceUnits);
                return;
            }
            if (!fromDrag) dragY = 0f;
            bounceT = -1f;
            index = next;
            float H = clipArea.rect.height;
            clipB.gameObject.SetActive(true);
            clipB.rectTransform.anchoredPosition = new Vector2(0f, dragY - dir * H);
            Bind(index, clipB);                 // B = the incoming clip; A (old) moves out, then the two swap (Tick)
            snapDir = dir; snapT = 0f;
            commentSheet.gameObject.SetActive(false);
        }

        void TogglePause() { paused = !paused; pausedIcon.gameObject.SetActive(paused); }

        bool IsLiked() { return current != null && Save.likedClips.Contains(current.id); }

        void ToggleLike()
        {
            if (current == null) return;
            if (IsLiked()) Save.likedClips.Remove(current.id); else { Save.likedClips.Add(current.id); Pop(); }
            RefreshLike();
        }

        void RefreshLike()
        {
            bool liked = IsLiked();
            heartIcon.sprite = liked ? skin.heart : skin.heartOutline;
            heartIcon.color = liked ? PhoneStyle.SkAccent : Color.white;
            likeCount.text = Count(current.likes + (liked ? 1 : 0));
        }

        void Pop() { heartT = 0f; bigHeart.gameObject.SetActive(true); }

        void Toast(string s) { toast.text = s; toast.gameObject.SetActive(true); toastT = 0f; }

        void OpenComments()
        {
            if (current == null) return;
            int n = current.comments != null ? current.comments.Length : 0;
            commentTitle.text = n == 1 ? "1 comment" : n + " comments";
            // active BEFORE the rows are made and measured: a TMP made under an inactive parent has not run Awake and measures its
            // text 10x too small, so the first opening showed the comments squashed to nothing (UI stress test)
            commentSheet.gameObject.SetActive(true);
            float y = 10f;
            for (int i = 0; i < n; i++)
            {
                while (commentRows.Count <= i)
                {
                    var t = GameUi.Text("Comment" + commentRows.Count, commentContent, skin.font, 15f, Color.white, TextAlignmentOptions.TopLeft, "");
                    t.richText = true;
                    var r = t.rectTransform; r.anchorMin = new Vector2(0f, 1f); r.anchorMax = new Vector2(1f, 1f); r.pivot = new Vector2(0.5f, 1f);
                    var face = GameUi.Image("Face", r, skin.circle, Color.grey);                       // left of the text, moves with its row
                    GameUi.Place(face.rectTransform, new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(-12f, -2f), new Vector2(34f, 34f));
                    var letter = GameUi.Text("Letter", face.transform, skin.fontBold, PhoneStyle.MinText, Color.white, TextAlignmentOptions.Center, "");
                    GameUi.Stretch(letter.rectTransform);
                    commentRows.Add(t); commentFaces.Add(face);
                }
                var row = commentRows[i];
                row.gameObject.SetActive(true);
                var cm = current.comments[i];
                row.text = "<color=#C9C9C9><b>" + Escape(cm.handle) + "</b></color>\n" + Escape(cm.text);
                commentFaces[i].color = FaceOf(cm.handle); commentFaces[i].GetComponentInChildren<TextMeshProUGUI>(true).text = LetterOf(cm.handle);
                float w = commentContent.rect.width > 10f ? commentContent.rect.width - 82f : 334f;
                float h = row.GetPreferredValues(row.text, w, 0f).y;
                row.rectTransform.offsetMin = new Vector2(62f, -y - h); row.rectTransform.offsetMax = new Vector2(-20f, -y);
                y += Mathf.Max(h, 38f) + 16f;
            }
            for (int i = n; i < commentRows.Count; i++) commentRows[i].gameObject.SetActive(false);
            commentContent.sizeDelta = new Vector2(commentContent.sizeDelta.x, y);
            commentSheet.gameObject.SetActive(true);
        }

        static string Escape(string s) { return string.IsNullOrEmpty(s) ? "" : s.Replace("<", "‹").Replace(">", "›"); }

        public static string Count(int n)
        {
            // English short counts (C-52): 1,243 / 12.4K / 1.2M
            if (n >= 1000000) return (n / 1000000f).ToString("0.#", System.Globalization.CultureInfo.InvariantCulture) + "M";
            if (n >= 10000) return (n / 1000f).ToString("0.#", System.Globalization.CultureInfo.InvariantCulture) + "K";
            return n.ToString("#,0", System.Globalization.CultureInfo.InvariantCulture);
        }
    }
}
