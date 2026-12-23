// MessengerApp.cs  -  ことづて (Kotozute), the phone's messenger (PLAN 1 #7, C3; RP R2). Our own look: a paper background,
// slate header, white incoming bubbles and apricot sent bubbles (not the FTF pair #0980FF / #F3F3F3), no brand colour.
//   * thread list with unread badges; conversation view with bubbles, a typing indicator ("..." for clamp(0.8 + 0.035 * chars,
//     1, 4) s, MessengerModel), 既読 under the player's sent messages once the contact has read them, link cards to スキマ clips;
//   * a reply sheet with the 2-3 authored choices; the chosen reply is typed into the input bar at 30 characters per second,
//     then sent (no free typing, RP R2). Phone in hand (Town life M1): the wheel moves an amber highlight over the thread rows or the
//     reply choices (else it scrolls the thread), PhoneSelect opens / sends; PhoneSelect in a thread without choices goes back to the list.
//     With a question open (DECISIONS FR-106) the wheel goes one step past the last choice to Back, and past the first one up into the
//     messages (no highlight, PhoneSelect does nothing there); down again at their end returns to the first choice.
// Rows are pooled and laid out by hand (no layout groups); the view rebuilds only when the model changes.
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    public sealed class MessengerApp : PhoneApp
    {
        public const float ReplyCharsPerSecond = 30f;
        /// <summary>App name in the header, in Latin letters (ことづて; phone text is English, C-52).</summary>
        public const string AppTitle = "Kotozute";
        const float Pad = 14f, BubbleMax = 278f, TextSize = 18f, SheetHeight = 3f * 46f + 34f;

        [Header("Built objects (PhoneUiBuilder / BuildUi)")]
        public TextMeshProUGUI title, headerLetter;
        public Image headerFace;
        public Button backButton;
        public RectTransform listView, listContent, threadView, threadContent, replySheet, inputBar;
        public ScrollRect listScroll, threadScroll;
        public TextMeshProUGUI inputText;
        public Button[] choiceButtons = new Button[0];
        public TextMeshProUGUI[] choiceTexts = new TextMeshProUGUI[0];
        public PhoneSkin skin;

        public string OpenThreadId { get; private set; }

        MessengerModel M { get { return phone != null ? phone.Messages : null; } }
        bool dirty = true;
        readonly List<string> visible = new List<string>(8);
        readonly List<Row> rows = new List<Row>(16);
        readonly List<ListRow> listRows = new List<ListRow>(8);
        Msg choiceMsg, typingMsg; MsgChoice typingChoice; string typingThread; float typed, sendWait; bool useMode;
        float dotsT;
        Row typingRow;
        char[] typingBuf = new char[64];                 // reply text + caret, filled once per choice (no string per frame, C1-A #15)
        int typingShown = -1;

        sealed class Row { public RectTransform rt; public Image avatar, bubble; public TextMeshProUGUI avatarLetter, text, meta; public RectTransform card; public Button cardButton; public TextMeshProUGUI cardText; public string clipId; public Image[] dots; }
        sealed class ListRow { public RectTransform rt; public Button button; public Image avatar, badge; public TextMeshProUGUI letter, name, preview, badgeText; public string threadId; }

        // ------------------------------------------------------------------ build (edit mode via PhoneUiBuilder)
        public static void BuildUi(MessengerApp app, PhoneSkin skin)
        {
            app.skin = skin;
            var root = (RectTransform)app.transform;
            var bg = GameUi.Image("Bg", root, null, PhoneStyle.MsgBg, true); GameUi.Stretch(bg.rectTransform);
            var header = GameUi.TopStrip(GameUi.Rect("Header", root), 0f, 54f);
            var hb = GameUi.Image("Bg", header, null, PhoneStyle.MsgAccent); GameUi.Stretch(hb.rectTransform);
            var back = GameUi.Button("Back", header, skin.back, Color.white);
            GameUi.Place((RectTransform)back.transform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(10f, 0f), new Vector2(26f, 26f));
            app.backButton = back;
            var title = GameUi.Text("Title", header, skin.fontBold, 20f, Color.white, TextAlignmentOptions.MidlineLeft, AppTitle);
            GameUi.Stretch(title.rectTransform, 48f, 0f, 16f, 0f);
            app.title = title;
            app.headerFace = GameUi.Image("Face", header, skin.circle, Color.gray);                       // who is on the other end, in a conversation
            GameUi.Place(app.headerFace.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(44f, 0f), new Vector2(36f, 36f));
            app.headerLetter = GameUi.Text("Letter", app.headerFace.transform, skin.fontBold, 16f, Color.white, TextAlignmentOptions.Center, "");
            GameUi.Stretch(app.headerLetter.rectTransform);
            app.headerFace.gameObject.SetActive(false);

            // thread list
            app.listView = GameUi.Stretch(GameUi.Rect("List", root), 0f, 0f, 0f, 54f);
            app.listScroll = Scroll(app.listView, out app.listContent);
            // conversation
            app.threadView = GameUi.Stretch(GameUi.Rect("Thread", root), 0f, 0f, 0f, 54f);
            var conv = GameUi.Stretch(GameUi.Rect("Conversation", app.threadView), 0f, 58f, 0f, 0f);
            app.threadScroll = Scroll(conv, out app.threadContent);
            // input bar (shows the reply being typed)
            app.inputBar = GameUi.BottomStrip(GameUi.Rect("InputBar", app.threadView), 0f, 58f);
            var ib = GameUi.Image("Bg", app.inputBar, null, Color.white); GameUi.Stretch(ib.rectTransform);
            var field = GameUi.Image("Field", app.inputBar, skin.round22, GameUi.Hex("#EFEBE4"));
            GameUi.Stretch(field.rectTransform, 12f, 8f, 62f, 8f);
            var top = GameUi.Image("Line", app.inputBar, null, new Color(0f, 0f, 0f, 0.07f)); GameUi.TopStrip(top.rectTransform, 0f, 1f);
            app.inputText = GameUi.Text("Text", field.transform, skin.font, 16f, PhoneStyle.MsgMeta, TextAlignmentOptions.MidlineLeft, "Message");
            GameUi.Stretch(app.inputText.rectTransform, 14f, 0f, 10f, 0f);
            app.inputText.enableWordWrapping = false; app.inputText.overflowMode = TextOverflowModes.Masking;
            var send = GameUi.Image("Send", app.inputBar, skin.circle, PhoneStyle.MsgAccent);
            GameUi.Place(send.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-12f, 0f), new Vector2(40f, 40f));
            var arrow = GameUi.Image("Arrow", send.transform, skin.share, Color.white);
            GameUi.Place(arrow.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-1.5f, -1f), new Vector2(20f, 20f));
            // reply sheet with up to 3 choices
            app.replySheet = GameUi.BottomStrip(GameUi.Rect("ReplySheet", app.threadView), 58f, SheetHeight);
            var rs = GameUi.Image("Bg", app.replySheet, null, GameUi.Hex("#E9E4DB"), true); GameUi.Stretch(rs.rectTransform);
            var rl = GameUi.Image("Line", app.replySheet, null, new Color(0f, 0f, 0f, 0.07f)); GameUi.TopStrip(rl.rectTransform, 0f, 1f);
            var hint = GameUi.Text("Hint", app.replySheet, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.MsgMeta, TextAlignmentOptions.MidlineLeft, "Reply");
            GameUi.TopStrip(hint.rectTransform, 4f, 24f); hint.rectTransform.offsetMin += new Vector2(16f, 0f);
            app.choiceButtons = new Button[3]; app.choiceTexts = new TextMeshProUGUI[3];
            for (int i = 0; i < 3; i++)
            {
                var b = GameUi.Button("Choice" + i, app.replySheet, skin.round22, Color.white);
                var brt = (RectTransform)b.transform;
                brt.anchorMin = new Vector2(0f, 1f); brt.anchorMax = new Vector2(1f, 1f); brt.pivot = new Vector2(0.5f, 1f);
                brt.offsetMin = new Vector2(12f, -30f - (i + 1) * 46f + 6f); brt.offsetMax = new Vector2(-12f, -30f - i * 46f);
                var tx = GameUi.Text("Text", b.transform, skin.fontMedium, 16f, PhoneStyle.MsgAccent, TextAlignmentOptions.MidlineLeft, "");
                GameUi.Stretch(tx.rectTransform, 16f, 0f, 12f, 0f);
                app.choiceButtons[i] = b; app.choiceTexts[i] = tx;
            }
            app.replySheet.gameObject.SetActive(false);
            app.threadView.gameObject.SetActive(false);
        }

        static ScrollRect Scroll(RectTransform area, out RectTransform content)
        {
            var sr = area.gameObject.AddComponent<ScrollRect>();
            var vp = GameUi.Stretch(GameUi.Rect("Viewport", area));
            vp.gameObject.AddComponent<RectMask2D>().padding = PhoneStyle.MaskSlop;
            var hit = GameUi.Image("Hit", vp, null, new Color(0f, 0f, 0f, 0f), true); GameUi.Stretch(hit.rectTransform);
            content = GameUi.Rect("Content", vp);
            content.anchorMin = new Vector2(0f, 1f); content.anchorMax = new Vector2(1f, 1f); content.pivot = new Vector2(0.5f, 1f);
            content.offsetMin = new Vector2(0f, -10f); content.offsetMax = Vector2.zero;
            sr.viewport = vp; sr.content = content; sr.horizontal = false; sr.vertical = true;
            sr.movementType = ScrollRect.MovementType.Clamped; sr.scrollSensitivity = 28f; sr.inertia = true; sr.decelerationRate = 0.12f;
            return sr;
        }

        // ------------------------------------------------------------------ run time
        public override void Init(PhoneController pc)
        {
            base.Init(pc);
            if (backButton != null) backButton.onClick.AddListener(CloseThread);
            for (int i = 0; i < choiceButtons.Length; i++)
            {
                int k = i;
                if (choiceButtons[i] != null) choiceButtons[i].onClick.AddListener(() => Choose(k));
            }
            if (M != null) M.Changed += () => dirty = true;
            ShowList();
        }

        protected override void OnShow() { dirty = true; if (OpenThreadId == null) FirstRow(); }
        protected override void OnHide() { CancelTyping(); }

        public override void Rebind() { CancelTyping(); OpenThreadId = null; ShowList(); dirty = true; }

        public override void OnPhoneState(PhoneState s) { dirty = true; }

        // ------------------------------------------------------------------ phone in hand (Town life M1)
        int walkIndex;                                   // list: the row; question open: -1 = in the messages, 0.. = the choices, then Back
        bool rowsBound;                                  // the highlight stays on its thread when the list changes its order
        void FirstRow() { walkIndex = 0; rowsBound = false; }
        int ChoiceCount { get { return Mathf.Min(choiceMsg.choices.Length, choiceButtons.Length); } }
        bool ChoicesShown { get { return OpenThreadId != null && choiceMsg != null && typingChoice == null; } }

        public override GameObject WalkFocus()
        {
            if (listView == null || M == null) return null;
            if (OpenThreadId == null)
            {
                int n = 0;
                for (int i = 0; i < listRows.Count; i++) if (listRows[i].rt.gameObject.activeSelf) n++;
                if (n == 0) return null;
                walkIndex = Mathf.Clamp(walkIndex, 0, n - 1);
                return listRows[walkIndex].button.gameObject;
            }
            if (!ChoicesShown || replySheet == null || !replySheet.gameObject.activeSelf) return null;
            walkIndex = Mathf.Clamp(walkIndex, -1, ChoiceCount);
            var b = walkIndex < 0 ? null : walkIndex == ChoiceCount ? backButton : choiceButtons[walkIndex];
            return b != null ? b.gameObject : null;
        }

        public override void WalkScroll(int steps)
        {
            if (steps == 0 || listView == null) return;
            if (OpenThreadId == null) { walkIndex -= steps; WalkFocus(); return; }                       // wheel down = next row
            if (ChoicesShown)
            {
                bool history = Overflow > 1f;
                if (walkIndex >= 0) { walkIndex = Mathf.Clamp(walkIndex - steps, history ? -1 : 0, ChoiceCount); if (walkIndex >= 0) return; }
                else if (!history || (steps < 0 && threadContent.anchoredPosition.y >= Overflow - 4f)) { walkIndex = 0; return; }
            }
            if (threadScroll != null) threadScroll.velocity = new Vector2(0f, -steps * 1200f);           // wheel up = earlier messages
        }

        /// <summary>How much taller the messages are than their view (0 or less = nothing to scroll).</summary>
        float Overflow { get { return threadContent != null && threadScroll != null && threadScroll.viewport != null ? threadContent.rect.height - threadScroll.viewport.rect.height : 0f; } }

        public override void WalkSelect()
        {
            if (listView == null || M == null) return;
            if (OpenThreadId == null)
            {
                var f = WalkFocus(); if (f == null) return;
                var tid = listRows[walkIndex].threadId; walkIndex = 0; OpenThread(tid);
                return;
            }
            if (ChoicesShown)
            {
                if (walkIndex < 0) return;                                                               // reading the messages
                bool back = walkIndex >= ChoiceCount;
                if (back) CloseThread(); else Choose(walkIndex, true);
                walkIndex = 0; return;
            }
            if (typingChoice == null) { walkIndex = 0; CloseThread(); }
        }

        public void OpenThread(string id)
        {
            CancelTyping();
            OpenThreadId = id; walkIndex = 0;
            listView.gameObject.SetActive(false);
            threadView.gameObject.SetActive(true);
            backButton.gameObject.SetActive(true);
            var t = M.Thread(id);
            title.text = t != null ? t.contact : "";
            HeaderFor(t);
            if (M != null) M.MarkThreadRead(id);
            dirty = true;
            scrollToEnd = true;
        }

        public void CloseThread()
        {
            CancelTyping();
            OpenThreadId = null;
            ShowList();
        }

        void ShowList()
        {
            if (listView == null) return;
            listView.gameObject.SetActive(true);
            threadView.gameObject.SetActive(false);
            backButton.gameObject.SetActive(false);
            title.text = AppTitle;
            HeaderFor(null);
            FirstRow();
            dirty = true;
        }

        /// <summary>The header of a conversation has the contact's face between the arrow and the name.</summary>
        void HeaderFor(MsgThread t)
        {
            if (headerFace == null) return;                                                            // a scene built before FR-372
            headerFace.gameObject.SetActive(t != null);
            title.rectTransform.offsetMin = new Vector2(t != null ? 90f : 20f, 0f);
            if (t != null) { headerFace.color = PhoneContent.ParseColor(t.avatarColor, Color.gray); headerLetter.text = t.avatarLetter; }
        }

        public override Color StatusBack { get { return PhoneStyle.MsgAccent; } }

        bool scrollToEnd;

        public override void Tick(float dt, bool use)
        {
            useMode = use;
            if (M == null) return;
            if (OpenThreadId != null && phone.State != PhoneState.Down) M.MarkThreadRead(OpenThreadId);
            if (dirty) { dirty = false; Rebuild(); }
            // reply typing (30 chars/s), then send
            if (typingChoice != null)
            {
                string full = typingChoice.replyText ?? "";
                if (typed < full.Length)
                {
                    typed = Mathf.Min(full.Length, typed + ReplyCharsPerSecond * dt);
                    int n = Mathf.FloorToInt(typed);
                    if (n != typingShown)
                    {   // the buffer holds the reply; the caret overwrites position n (the previous caret position gets its letter back)
                        if (typingShown >= 0 && typingShown < full.Length) typingBuf[typingShown] = full[typingShown];
                        typingBuf[n] = '|'; typingShown = n;
                        inputText.SetCharArray(typingBuf, 0, n + 1);
                    }
                }
                else if ((sendWait += dt) > 0.3f)
                {
                    var c = typingChoice; var m = typingMsg; var th = typingThread;
                    CancelTyping();
                    M.Answer(th, m.id, c.id);
                    scrollToEnd = true;
                }
            }
            // typing dots
            if (typingRow != null && typingRow.rt.gameObject.activeSelf)
            {
                dotsT += dt;
                for (int i = 0; i < typingRow.dots.Length; i++)
                {
                    float a = 0.35f + 0.65f * Mathf.Clamp01(Mathf.Sin((dotsT * 5f) - i * 0.9f) * 0.5f + 0.5f);
                    var c = typingRow.dots[i].color; c.a = a; typingRow.dots[i].color = c;
                }
            }
            if (replySheet != null) replySheet.gameObject.SetActive(phone.State != PhoneState.Down && choiceMsg != null && typingChoice == null && OpenThreadId != null);
        }

        void Choose(int i) { Choose(i, false); }

        void Choose(int i, bool walking)
        {
            if ((!useMode && !walking) || choiceMsg == null || typingChoice != null || i >= choiceMsg.choices.Length) return;
            typingChoice = choiceMsg.choices[i]; typingMsg = choiceMsg; typingThread = OpenThreadId; typed = 0f; sendWait = 0f;
            dirty = true;                                                                                // the room of the reply sheet goes
            string full = typingChoice.replyText ?? "";
            if (typingBuf.Length < full.Length + 1) typingBuf = new char[full.Length + 1];
            full.CopyTo(0, typingBuf, 0, full.Length); typingBuf[full.Length] = '|'; typingShown = -1;
            inputText.color = PhoneStyle.MsgInText;
            replySheet.gameObject.SetActive(false);
        }

        void CancelTyping()
        {
            typingChoice = null; typingMsg = null; typed = 0f; sendWait = 0f; typingShown = -1;
            if (inputText != null) { inputText.text = "Message"; inputText.color = PhoneStyle.MsgMeta; }
        }

        // ------------------------------------------------------------------ gamepad (C1-A #3)
        public override GameObject PadDefault()
        {
            if (listView == null) return null;
            if (OpenThreadId == null)
            {
                for (int i = 0; i < listRows.Count; i++) if (listRows[i].rt.gameObject.activeSelf) return listRows[i].button.gameObject;
                return null;
            }
            if (replySheet != null && replySheet.gameObject.activeSelf && choiceButtons.Length > 0 && choiceButtons[0] != null && choiceButtons[0].gameObject.activeSelf)
                return choiceButtons[0].gameObject;
            return backButton != null ? backButton.gameObject : null;
        }

        public override void PadScroll(float y, float unscaledDt)
        {
            if (Mathf.Abs(y) < 0.2f) return;
            var sr = OpenThreadId != null ? threadScroll : listScroll;
            if (sr != null) sr.velocity = new Vector2(0f, -y * 900f);           // stick up = earlier messages
        }

        // ------------------------------------------------------------------ layout
        void Rebuild()
        {
            if (OpenThreadId == null) RebuildList(); else RebuildThread();
        }

        void RebuildList()
        {
            string keep = rowsBound && walkIndex >= 0 && walkIndex < listRows.Count ? listRows[walkIndex].threadId : null;
            M.VisibleThreads(visible);
            if (keep != null) walkIndex = Mathf.Max(0, visible.IndexOf(keep));
            rowsBound = true;
            float y = 0f, h = 84f;
            for (int i = 0; i < visible.Count; i++)
            {
                var r = ListRowAt(i);
                var t = M.Thread(visible[i]);
                r.threadId = visible[i];
                r.rt.gameObject.SetActive(true);
                r.rt.anchoredPosition = new Vector2(0f, -y);
                r.avatar.color = PhoneContent.ParseColor(t.avatarColor, Color.gray);
                r.letter.text = t.avatarLetter;
                r.name.text = t.contact;
                r.preview.text = M.LastText(t.id);
                int un = M.UnreadCount(t.id);
                r.badge.gameObject.SetActive(un > 0);
                r.badgeText.text = un.ToString();
                r.preview.color = un > 0 ? PhoneStyle.MsgInText : PhoneStyle.MsgMeta;                 // a new message stands out also without its number
                y += h;
            }
            for (int i = visible.Count; i < listRows.Count; i++) listRows[i].rt.gameObject.SetActive(false);
            listContent.sizeDelta = new Vector2(listContent.sizeDelta.x, Mathf.Max(y, 10f));
        }

        ListRow ListRowAt(int i)
        {
            while (listRows.Count <= i)
            {
                var r = new ListRow();
                var b = GameUi.Button("Row" + listRows.Count, listContent, null, PhoneStyle.MsgRow);
                r.button = b; r.rt = (RectTransform)b.transform;
                r.rt.anchorMin = new Vector2(0f, 1f); r.rt.anchorMax = new Vector2(1f, 1f); r.rt.pivot = new Vector2(0.5f, 1f);
                r.rt.sizeDelta = new Vector2(0f, 83f);
                var line = GameUi.Image("Line", r.rt, null, PhoneStyle.MsgDivider);
                line.rectTransform.anchorMin = new Vector2(0f, 0f); line.rectTransform.anchorMax = new Vector2(1f, 0f); line.rectTransform.pivot = new Vector2(0.5f, 1f);
                line.rectTransform.offsetMin = new Vector2(82f, -1f); line.rectTransform.offsetMax = new Vector2(0f, 0f);
                r.avatar = GameUi.Image("Avatar", r.rt, skin.circle, Color.gray);
                GameUi.Place(r.avatar.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(16f, 0f), new Vector2(52f, 52f));
                r.letter = GameUi.Text("Letter", r.avatar.transform, skin.fontBold, 20f, Color.white, TextAlignmentOptions.Center, "");
                GameUi.Stretch(r.letter.rectTransform);
                r.name = GameUi.Text("Name", r.rt, skin.fontBold, 18f, PhoneStyle.MsgInText, TextAlignmentOptions.BottomLeft, "");
                r.name.rectTransform.anchorMin = new Vector2(0f, 0.5f); r.name.rectTransform.anchorMax = new Vector2(1f, 1f);
                r.name.rectTransform.offsetMin = new Vector2(82f, 1f); r.name.rectTransform.offsetMax = new Vector2(-50f, -10f);   // 30 high: the Japanese fallback line fits (UI stress test)
                r.name.enableWordWrapping = false;
                r.preview = GameUi.Text("Preview", r.rt, skin.font, 16f, PhoneStyle.MsgMeta, TextAlignmentOptions.TopLeft, "");
                r.preview.rectTransform.anchorMin = new Vector2(0f, 0f); r.preview.rectTransform.anchorMax = new Vector2(1f, 0.5f);
                r.preview.rectTransform.offsetMin = new Vector2(82f, 13f); r.preview.rectTransform.offsetMax = new Vector2(-50f, -2f);
                r.preview.enableWordWrapping = false;
                r.badge = GameUi.Image("Badge", r.rt, skin.circle, PhoneStyle.MsgBadge);
                GameUi.Place(r.badge.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-16f, 0f), new Vector2(24f, 24f));
                r.badgeText = GameUi.Text("Count", r.badge.transform, skin.fontBold, PhoneStyle.MinText, Color.white, TextAlignmentOptions.Center, "");
                GameUi.Stretch(r.badgeText.rectTransform);
                var rr = r;
                b.onClick.AddListener(() => { if (useMode) OpenThread(rr.threadId); });
                listRows.Add(r);
            }
            return listRows[i];
        }

        void RebuildThread()
        {
            var t = M.Thread(OpenThreadId);
            var ts = M.State(OpenThreadId, false);
            bool atEnd = Overflow <= 1f || threadContent.anchoredPosition.y >= Overflow - 40f;             // before the height changes
            float width = threadContent.rect.width > 10f ? threadContent.rect.width : PhoneStyle.Width - 2 * PhoneStyle.Bezel;
            float y = Pad;
            int n = 0;
            string prevFrom = null;
            if (ts != null)
            {
                for (int i = 0; i < ts.delivered.Count; i++)
                {
                    string id = ts.delivered[i];
                    string text, clip = null; bool incoming; string seenKey = null;
                    if (id.StartsWith(MessengerModel.ReplyPrefix, System.StringComparison.Ordinal))
                    {
                        string src = id.Substring(MessengerModel.ReplyPrefix.Length);
                        var c = M.ChoiceOf(src, M.AnswerOf(src));
                        if (c == null) continue;
                        text = c.replyText; incoming = false; seenKey = src;
                    }
                    else
                    {
                        var m = M.Message(id); if (m == null) continue;
                        text = m.text; incoming = m.Incoming; clip = string.IsNullOrEmpty(m.attachClip) ? null : m.attachClip;
                        if (!incoming) seenKey = m.id;
                    }
                    string from = incoming ? "them" : "me";
                    var row = RowAt(n++);
                    y += Layout(row, t, text, clip, incoming, from != prevFrom, seenKey != null && M.SeenByContact(OpenThreadId, seenKey), width, y, false);
                    prevFrom = from;
                }
            }
            // typing indicator
            if (M.TypingIn(OpenThreadId))
            {
                var row = RowAt(n++);
                y += Layout(row, t, "", null, true, prevFrom != "them", false, width, y, true);
                typingRow = row;
            }
            else typingRow = null;
            for (int i = n; i < rows.Count; i++) rows[i].rt.gameObject.SetActive(false);
            choiceMsg = M.OpenChoice(OpenThreadId);
            // the reply sheet lies over the end of the view: room for it, or the newest message is hidden behind it
            float sheet = choiceMsg != null && typingChoice == null ? SheetHeight : 0f;
            threadContent.sizeDelta = new Vector2(threadContent.sizeDelta.x, y + Pad + sheet);
            if (choiceMsg != null)
            {
                for (int i = 0; i < choiceButtons.Length; i++)
                {
                    bool on = i < choiceMsg.choices.Length;
                    choiceButtons[i].gameObject.SetActive(on);
                    if (on) choiceTexts[i].text = choiceMsg.choices[i].text;
                }
            }
            if (scrollToEnd || atEnd)
            {
                Canvas.ForceUpdateCanvases();
                threadScroll.verticalNormalizedPosition = 0f;
                scrollToEnd = false;
            }
        }

        float Layout(Row r, MsgThread t, string text, string clipId, bool incoming, bool firstOfRun, bool seen, float width, float y, bool typing)
        {
            r.rt.gameObject.SetActive(true);
            r.rt.anchoredPosition = new Vector2(0f, -y);
            float avatarW = incoming ? 44f : 0f;
            r.avatar.gameObject.SetActive(incoming && firstOfRun);
            if (incoming && firstOfRun) { r.avatar.color = PhoneContent.ParseColor(t.avatarColor, Color.gray); r.avatarLetter.text = t.avatarLetter; }
            r.text.gameObject.SetActive(!typing);
            for (int i = 0; i < r.dots.Length; i++) r.dots[i].gameObject.SetActive(typing);
            Vector2 tsz;
            if (typing) tsz = new Vector2(46f, 20f);
            else
            {
                r.text.text = text ?? "";
                r.text.color = incoming ? PhoneStyle.MsgInText : PhoneStyle.MsgOutText;
                tsz = r.text.GetPreferredValues(r.text.text, BubbleMax - 24f, 0f);
                tsz.x = Mathf.Min(tsz.x, BubbleMax - 24f);
            }
            bool card = !typing && clipId != null;
            float cardH = card ? 72f : 0f;
            float bw = Mathf.Max(tsz.x + 24f, card ? 236f : 0f), bh = tsz.y + 18f + (card ? cardH + 6f : 0f);
            if (string.IsNullOrEmpty(text) && card) bh = cardH + 12f;
            r.bubble.color = incoming ? PhoneStyle.MsgIn : PhoneStyle.MsgOut;
            var brt = r.bubble.rectTransform;
            brt.anchorMin = brt.anchorMax = new Vector2(incoming ? 0f : 1f, 1f);
            brt.pivot = new Vector2(incoming ? 0f : 1f, 1f);
            brt.anchoredPosition = new Vector2(incoming ? 10f + avatarW : -12f, 0f);
            brt.sizeDelta = new Vector2(bw, bh);
            var trt = r.text.rectTransform;
            trt.anchorMin = trt.anchorMax = new Vector2(0f, 1f); trt.pivot = new Vector2(0f, 1f);
            trt.anchoredPosition = new Vector2(12f, -9f); trt.sizeDelta = new Vector2(bw - 24f, tsz.y + 2f);
            r.card.gameObject.SetActive(card);
            r.clipId = clipId;
            if (card)
            {
                r.card.anchoredPosition = new Vector2(6f, -(bh - cardH - 6f));
                r.card.sizeDelta = new Vector2(bw - 12f, cardH);
                var clip = FindClip(clipId);
                r.cardText.text = clip != null ? clip.handle + "\n" + clip.caption : FeedApp.AppTitle;
            }
            r.meta.gameObject.SetActive(!incoming && seen);
            if (!incoming && seen)
            {
                var mrt = r.meta.rectTransform;
                mrt.anchorMin = mrt.anchorMax = new Vector2(1f, 1f); mrt.pivot = new Vector2(1f, 0f);
                mrt.anchoredPosition = new Vector2(-12f - bw - 6f, -bh); mrt.sizeDelta = new Vector2(44f, 20f);
            }
            r.rt.sizeDelta = new Vector2(0f, bh);
            return bh + (firstOfRun ? 10f : 6f);
        }

        ClipDef FindClip(string id)
        {
            var f = phone != null ? phone.Feed : null; if (f == null) return null;
            foreach (var c in f.clips) if (c != null && c.id == id) return c;
            return null;
        }

        Row RowAt(int i)
        {
            while (rows.Count <= i)
            {
                var r = new Row();
                r.rt = GameUi.Rect("Row" + rows.Count, threadContent);
                r.rt.anchorMin = new Vector2(0f, 1f); r.rt.anchorMax = new Vector2(1f, 1f); r.rt.pivot = new Vector2(0.5f, 1f);
                r.avatar = GameUi.Image("Avatar", r.rt, skin.circle, Color.gray);
                GameUi.Place(r.avatar.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(10f, 0f), new Vector2(36f, 36f));
                r.avatarLetter = GameUi.Text("Letter", r.avatar.transform, skin.fontBold, 16f, Color.white, TextAlignmentOptions.Center, "");
                GameUi.Stretch(r.avatarLetter.rectTransform);
                r.bubble = GameUi.Image("Bubble", r.rt, skin.round22, Color.white); PhoneUiBuilder.Fine(r.bubble, 12f * 12f / 18f); PhoneUiBuilder.Drop(r.bubble, 1.2f, 0.08f);
                r.text = GameUi.Text("Text", r.bubble.transform, skin.font, TextSize, PhoneStyle.MsgInText, TextAlignmentOptions.TopLeft, "");
                r.text.overflowMode = TextOverflowModes.Overflow;
                r.dots = new Image[3];
                for (int d = 0; d < 3; d++)
                {
                    var dot = GameUi.Image("Dot" + d, r.bubble.transform, skin.circle, PhoneStyle.MsgMeta);
                    GameUi.Place(dot.rectTransform, new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(17f + d * 14f, 0f), new Vector2(9f, 9f));
                    r.dots[d] = dot;
                }
                var cb = GameUi.Button("Card", r.bubble.transform, skin.round12, GameUi.Hex("#111111"));
                r.cardButton = cb; r.card = (RectTransform)cb.transform;
                r.card.anchorMin = r.card.anchorMax = new Vector2(0f, 1f); r.card.pivot = new Vector2(0f, 1f);
                var mark = GameUi.Text("Mark", r.card, skin.fontBold, 15f, PhoneStyle.SkAccent, TextAlignmentOptions.TopLeft, FeedApp.AppTitle);
                GameUi.Place(mark.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(10f, -6f), new Vector2(60f, 20f));
                var playIcon = GameUi.Image("Play", r.card, skin.play, PhoneStyle.SkAccent);
                GameUi.Place(playIcon.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-10f, 0f), new Vector2(22f, 22f));
                r.cardText = GameUi.Text("Text", r.card, skin.font, PhoneStyle.MinText, Color.white, TextAlignmentOptions.TopLeft, "");
                r.cardText.rectTransform.anchorMin = Vector2.zero; r.cardText.rectTransform.anchorMax = Vector2.one;
                r.cardText.rectTransform.offsetMin = new Vector2(10f, 4f); r.cardText.rectTransform.offsetMax = new Vector2(-40f, -26f);
                r.cardText.enableWordWrapping = false;
                var rr = r;
                cb.onClick.AddListener(() => { if (useMode && rr.clipId != null) phone.OpenClip(rr.clipId); });
                r.meta = GameUi.Text("Read", r.rt, skin.font, PhoneStyle.MinText, PhoneStyle.MsgMeta, TextAlignmentOptions.BottomRight, "Read");
                rows.Add(r);
            }
            return rows[i];
        }
    }
}
