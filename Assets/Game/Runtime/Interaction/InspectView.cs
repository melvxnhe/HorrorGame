// InspectView.cs  -  close look at an object (Phase C, PLAN C2; RESEARCH_PHONE_INTERACTION R5.8). A render copy of the object
// (its meshes and materials only, no scripts or colliders; baked lightmap index kept so it keeps its own light) moves from where the
// object is to 0.35 m in front of the camera in 0.25 s (ease-out). Behind it a flat black quad at 60 % dims the world (Game/InspectDim,
// ZTest Always / ZWrite On, the copy draws after it). Hold the left mouse button and move to rotate (pitch clamped to 80 degrees),
// wheel zooms 0.22-0.5 m, R shows the English transcript crisp on the overlay canvas, E (any key of Interact but that button) keeps the item when allowed,
// RMB / Q / Esc put it back (the copy returns in 0.25 s and the original shows again). Time keeps running (RP R5.8, as the phone).
// The original's renderers are hidden while the copy is out. Copies are scaled to a common size (bounding radius 9 cm) so a key and
// a notice board both fill the view. The gate (GameRoot.SetInspecting(false)) is released in LateUpdate of the closing frame so the
// Esc that closes the view does not also open the pause menu in the same frame.
// Gamepad (review C1-A #3): the right stick rotates (no button needed, the camera look is gated off), RT / LT zoom in / out continuously.
// Review C1-A: frozen while paused (#6), ignores the Esc that resumed the game (#5) and the dev console (#2), closes at once when the game
// leaves Playing / Paused (#7).
using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class InspectView : MonoBehaviour
    {
        public static InspectView I { get; private set; }

        [Header("Wiring (GameplayBuild.BuildInspect)")]
        public Shader dimShader;
        public CanvasGroup group;                    // overlay canvas root (hidden when closed)
        public TextMeshProUGUI titleText;
        public TextMeshProUGUI hintText;
        public GameObject transcriptPanel;
        public TextMeshProUGUI transcriptText;

        [Header("Numbers (RP R5.8)")]
        public float distance = 0.35f;
        public float minDistance = 0.22f, maxDistance = 0.5f;
        public float moveSeconds = 0.25f;
        public float pitchLimit = 80f;
        public float dimAlpha = 0.6f;
        public float targetRadius = 0.09f;
        public float rotateDegreesPerDegree = 2.5f;   // look degrees -> item degrees while dragging
        public float zoomStep = 0.03f;

        enum Phase { Closed, Opening, Open, Closing }
        Phase phase = Phase.Closed;
        Transform eye, source, pivot, dimQuad;
        Material dimMat;
        readonly List<Material> copyMats = new List<Material>();
        readonly List<Renderer> hiddenSource = new List<Renderer>();
        Vector3 startLocalPos; Quaternion startLocalRot, baseRot;
        float t, yaw, pitch, dist;
        bool canKeep, kept, releaseGate;
        int openedFrame;
        Func<bool> onKeep; Action onPutBack;
        string transcript;
        TMP_FontAsset titleLatin;

        public bool IsOpen { get { return phase != Phase.Closed; } }
        public bool TranscriptShown { get { return transcriptPanel != null && transcriptPanel.activeSelf; } }
        public Transform Copy { get { return pivot; } }

        void Awake() { I = this; if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); } }
        void OnDestroy() { if (I == this) I = null; Cleanup(); }

        [Tooltip("Gamepad trigger zoom speed (m/s at a full pull).")] public float padZoomSpeed = 0.35f;

        GameRoot hookedRoot;
        void OnEnable() { GameInput.DeviceChanged += WriteHint; GameSettings.Changed += WriteHint; Hook(); }
        void OnDisable() { GameInput.DeviceChanged -= WriteHint; GameSettings.Changed -= WriteHint; if (hookedRoot != null) { hookedRoot.ModeChanged -= OnModeChanged; hookedRoot = null; } }
        void Hook()
        {
            var r = GameRoot.I; if (r == hookedRoot) return;
            if (hookedRoot != null) hookedRoot.ModeChanged -= OnModeChanged;
            hookedRoot = r; if (r != null) r.ModeChanged += OnModeChanged;
        }
        void OnModeChanged(GameMode prev, GameMode next) { if (next != GameMode.Playing && next != GameMode.Paused) ForceClose(); }

        /// <summary>Opens the view for `model`. keep (may be null) runs when the player keeps it and returns false when the item could
        /// not be kept (pockets full: the view stays open); putBack runs when it was put back. itemId: a pocket item with an inspectModel
        /// in items.json is shown with that model instead of the simple one in the scene (FR-214).</summary>
        public void Open(Transform model, string title, string transcriptText, bool keepable, Func<bool> keep, Action putBack, Transform camera, string itemId = null)
        {
            if (IsOpen) Cleanup();
            eye = camera != null ? camera : FindEye();
            if (eye == null || model == null) { Debug.LogWarning("InspectView: no camera or model"); return; }
            source = model; canKeep = keepable && keep != null; onKeep = keep; onPutBack = putBack; kept = false;
            transcript = StripMark(transcriptText);
            var look = ItemModel(itemId);
            if (look == null) BuildCopy(model);
            else
            {
                look.position = model.position;
                BuildCopy(look); hiddenSource.Clear(); Kill(look.gameObject);
                foreach (var r in model.GetComponentsInChildren<MeshRenderer>(true)) if (r.enabled) { r.enabled = false; hiddenSource.Add(r); }
            }
            BuildDim();
            dist = distance; yaw = 0f; pitch = 0f; t = 0f; phase = Phase.Opening; openedFrame = Time.frameCount;
            if (GameRoot.I != null) GameRoot.I.SetInspecting(true);
            ShowUi(title);
        }

        /// <summary>The working texts end in a "(placeholder ...)" mark for the writers (DECISIONS C-4); the player never sees it (14-4).</summary>
        public static string StripMark(string s)
        {
            return System.Text.RegularExpressions.Regex.Replace(s ?? "", @"\s*[\(\[]placeholder[^\)\]]*[\)\]]\s*$", "", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
        }

        /// <summary>The item's own close-up model (Assets/Game/Resources/Items, built by ItemModelBuilder), its printed side up and its top edge
        /// away from the viewer, so that BuildCopy turns it upright; null when items.json names none.</summary>
        Transform ItemModel(string itemId)
        {
            var def = string.IsNullOrEmpty(itemId) ? null : ItemDatabase.Get(itemId);
            var prefab = def != null && !string.IsNullOrEmpty(def.inspectModel) ? Resources.Load<GameObject>(def.inspectModel) : null;
            return prefab != null ? Instantiate(prefab, eye.position, Quaternion.Euler(0f, eye.eulerAngles.y, 0f)).transform : null;
        }

        /// <summary>Opens a pocket item: its inspectModel prefab, else the scene object if it is in this scene, else a plain box.</summary>
        public void OpenItem(string itemId, Action putBack, Transform camera)
        {
            var def = ItemDatabase.Get(itemId);
            string title = def != null ? (string.IsNullOrEmpty(def.nameJa) ? def.name : def.name + "  " + def.nameJa) : itemId;
            Transform model = null; GameObject temp = null;
            var p = PickupItem.Find(itemId);
            if (p != null) model = p.transform;
            else
            {
                temp = GameObject.CreatePrimitive(PrimitiveType.Cube);
                foreach (var c in temp.GetComponentsInChildren<Collider>(true)) Kill(c);
                temp.transform.localScale = new Vector3(0.12f, 0.02f, 0.08f);
                var e = camera != null ? camera : FindEye();
                if (e != null) temp.transform.position = e.position + e.forward * 0.6f - e.up * 0.3f;
                model = temp.transform;
            }
            bool hiddenBefore = p != null && p.Taken;
            Open(model, title, ItemDatabase.TranscriptOf(itemId), false, null, putBack, camera, itemId);   // filled templates (taxi receipt, Design/Transit 10.5)
            if (temp != null) { hiddenSource.Remove(temp.GetComponent<MeshRenderer>()); Kill(temp); }
            if (hiddenBefore) hiddenSource.Clear();     // a taken pickup stays hidden
        }

        Transform FindEye()
        {
            var r = GameRoot.I;
            if (r != null && r.switcher != null && r.switcher.Active != null) return r.switcher.Active.transform;
            var c = Camera.main; return c != null ? c.transform : null;
        }

        void BuildCopy(Transform model)
        {
            var rends = model.GetComponentsInChildren<MeshRenderer>(true);
            Bounds b = new Bounds(model.position, Vector3.zero); bool any = false;
            foreach (var r in rends)
            {
                var f = r.GetComponent<MeshFilter>(); if (f == null || f.sharedMesh == null) continue;
                var wb = WorldBounds(f);                                   // from the mesh: also right for hidden (taken) renderers
                if (!any) { b = wb; any = true; } else b.Encapsulate(wb);
            }
            if (!any) b = new Bounds(model.position, Vector3.one * 0.1f);
            if (b.size.sqrMagnitude < 1e-8f) b.size = Vector3.one * 0.1f;
            pivot = new GameObject("InspectCopy").transform;
            pivot.SetPositionAndRotation(b.center, model.rotation);
            hiddenSource.Clear();
            foreach (var r in rends)
            {
                var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                var go = new GameObject(r.name);
                go.transform.SetParent(pivot, false);
                go.transform.position = r.transform.position; go.transform.rotation = r.transform.rotation;
                go.transform.localScale = r.transform.lossyScale;              // the pivot is unscaled (axis-aligned scale assumed)
                go.AddComponent<MeshFilter>().sharedMesh = mf.sharedMesh;
                var mr = go.AddComponent<MeshRenderer>();
                var src = r.sharedMaterials; var mats = new Material[src.Length];
                for (int i = 0; i < src.Length; i++)
                {
                    mats[i] = src[i] != null ? new Material(src[i]) : null;
                    if (mats[i] != null) { mats[i].renderQueue = 4000; copyMats.Add(mats[i]); }
                }
                mr.sharedMaterials = mats;
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false;
                mr.lightProbeUsage = r.lightProbeUsage;
                mr.lightmapIndex = r.lightmapIndex; mr.lightmapScaleOffset = r.lightmapScaleOffset;
                if (r.enabled) { r.enabled = false; hiddenSource.Add(r); }
            }
            // common size: bounding radius -> targetRadius
            float radius = Mathf.Max(1e-3f, b.extents.magnitude);
            float k = Mathf.Clamp(targetRadius / radius, 0.15f, 4f);
            copyRadius = radius; copyScale = k;
            pivot.SetParent(eye, true);
            startLocalPos = pivot.localPosition; startLocalRot = pivot.localRotation;
            scaleTarget = pivot.localScale * k; scaleStart = pivot.localScale;
            // presentation: flat things (paper) face the camera, others stay upright and turn their front to the camera
            Vector3 ext = b.extents; float min = Mathf.Min(ext.x, Mathf.Min(ext.y, ext.z)), max = Mathf.Max(ext.x, Mathf.Max(ext.y, ext.z));
            Quaternion inCam = Quaternion.Inverse(eye.rotation) * model.rotation;
            if (min < 0.25f * max && Mathf.Approximately(min, ext.y))
                baseRot = Quaternion.FromToRotation(inCam * Vector3.up, Vector3.back) * inCam;            // lying flat: face the viewer
            else
                baseRot = Quaternion.FromToRotation(inCam * Vector3.up, Quaternion.Inverse(eye.rotation) * Vector3.up) * inCam;   // keep world-up
        }
        Vector3 scaleStart, scaleTarget;
        float copyRadius, copyScale = 1f, dimBaseD, dimTan, dimAspect;

        static Bounds WorldBounds(MeshFilter f)
        {
            var mb = f.sharedMesh.bounds; var t = f.transform;
            var b = new Bounds(t.TransformPoint(mb.center), Vector3.zero);
            for (int i = 0; i < 8; i++)
                b.Encapsulate(t.TransformPoint(mb.center + Vector3.Scale(mb.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1))));
            return b;
        }

        void BuildDim()
        {
            if (dimShader == null) dimShader = Shader.Find("Game/InspectDim");
            if (dimShader == null) return;
            var q = GameObject.CreatePrimitive(PrimitiveType.Quad);
            var col = q.GetComponent<Collider>(); if (col != null) { if (Application.isPlaying) Destroy(col); else DestroyImmediate(col); }
            q.name = "InspectDim";
            dimQuad = q.transform;
            dimQuad.SetParent(eye, false);
            var cam = eye.GetComponent<Camera>();
            dimTan = Mathf.Tan((cam != null ? cam.fieldOfView : 60f) * 0.5f * Mathf.Deg2Rad);
            dimAspect = cam != null ? cam.aspect : 16f / 9f;
            dimBaseD = maxDistance + targetRadius * 2.5f;
            dimQuad.localRotation = Quaternion.identity;
            PlaceDim(dimBaseD);
            dimMat = new Material(dimShader); dimMat.renderQueue = 3990;
            dimMat.SetColor("_Color", new Color(0f, 0f, 0f, 0f));
            var mr = q.GetComponent<MeshRenderer>(); mr.sharedMaterial = dimMat;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false;
            mr.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
        }

        /// <summary>The backdrop writes depth, so it must stay behind the copy, also while the copy travels from far away.</summary>
        void PlaceDim(float d)
        {
            if (dimQuad == null) return;
            float h = 2f * d * dimTan * 1.3f;
            dimQuad.localPosition = new Vector3(0f, 0f, d);
            dimQuad.localScale = new Vector3(h * dimAspect, h, 1f);
        }

        void ShowUi(string title)
        {
            if (group == null) return;
            group.gameObject.SetActive(true); group.alpha = 1f;
            if (titleText != null) { if (titleLatin == null) titleLatin = titleText.font; GameplayFonts.Set(titleText, title, titleLatin); }
            if (transcriptPanel != null) transcriptPanel.SetActive(false);
            if (transcriptText != null) transcriptText.text = transcript;
            WriteHint();
        }

        public const float TranscriptMaxWidth = 480f, TranscriptPadX = 22f, TranscriptPadY = 16f;

        /// <summary>Shows or hides what the paper says. The panel is as wide as the longest line needs (at most TranscriptMaxWidth) and as high
        /// as the text; it is measured while it is shown (a text that was never active measures too small).</summary>
        public void ShowTranscript(bool on)
        {
            if (transcriptPanel == null) return;
            transcriptPanel.SetActive(on);
            if (!on || transcriptText == null || string.IsNullOrEmpty(transcriptText.text)) return;
            var r = (RectTransform)transcriptPanel.transform;
            float w = Mathf.Min(transcriptText.GetPreferredValues(transcriptText.text, float.PositiveInfinity, float.PositiveInfinity).x + 2f, TranscriptMaxWidth - 2f * TranscriptPadX);
            float h = transcriptText.GetPreferredValues(transcriptText.text, w, float.PositiveInfinity).y;
            r.sizeDelta = new Vector2(Mathf.Ceil(w + 2f * TranscriptPadX), Mathf.Ceil(h + 2f * TranscriptPadY));
        }

        /// <summary>The key line under the title; written again when the player changes between keyboard and pad (01-10) or binds a key in the pause menu over it (R5U-2).</summary>
        void WriteHint()
        {
            if (hintText == null || !IsOpen) return;
            GameInput.Ensure();
            string h = GameInput.PadActive ? MenuTexts.Key("Right stick", "Rotate") + MenuTexts.Gap + MenuTexts.Key("LT / RT", "Zoom") : MenuTexts.Key("Drag", "Rotate") + MenuTexts.Gap + MenuTexts.Key("Wheel", "Zoom");
            if (!string.IsNullOrEmpty(transcript)) h += MenuTexts.Gap + MenuTexts.Key(GameInput.KeyLabel(GameInput.Read), "Read");
            if (canKeep) h += MenuTexts.Gap + MenuTexts.Key(GameInput.PadActive ? GameInput.KeyLabel(GameInput.Interact) : KeyboardLabel(GameInput.Interact), "Keep");
            h += MenuTexts.Gap + MenuTexts.Key(GameInput.KeyLabel(GameInput.Back), "Put back");
            hintText.text = h;
        }

        /// <summary>First keyboard binding's display string (Interact is bound to E and the left mouse button; the hint shows E).</summary>
        static string KeyboardLabel(InputAction a)
        {
            if (a == null) return "?";
            for (int i = 0; i < a.bindings.Count; i++)
                if (a.bindings[i].effectivePath != null && a.bindings[i].effectivePath.StartsWith("<Keyboard>", StringComparison.Ordinal))
                    return a.GetBindingDisplayString(i);
            return GameInput.KeyLabel(a);
        }

        /// <summary>Keep (as E does). False if this item cannot be kept.</summary>
        public bool Keep()
        {
            if (!IsOpen || !canKeep) return false;
            if (onKeep == null || !onKeep()) return false;     // pockets full: the item stays in the view (the toast says why)
            kept = true; onKeep = null;
            hiddenSource.Clear();                 // the original stays hidden (it is in the pockets now)
            Close(true);
            return true;
        }

        /// <summary>Put back (as RMB / Q / Esc do): the copy returns, then the original shows again.</summary>
        /// <summary>Closes at once without the return move (a load, a scripted beat).</summary>
        public void ForceClose() { if (IsOpen) Close(true); }

        public void PutBack()
        {
            if (!IsOpen || phase == Phase.Closing) return;
            phase = Phase.Closing; t = 0f;
            if (transcriptPanel != null) transcriptPanel.SetActive(false);
        }

        void Close(bool immediate)
        {
            if (!immediate && phase != Phase.Closed) { PutBack(); return; }
            var cb = kept ? null : onPutBack;
            Cleanup();
            phase = Phase.Closed;
            if (group != null) { group.alpha = 0f; group.gameObject.SetActive(false); }
            releaseGate = true;
            if (cb != null) cb();
        }

        void Cleanup()
        {
            foreach (var r in hiddenSource) if (r != null) r.enabled = true;
            hiddenSource.Clear();
            if (pivot != null) Kill(pivot.gameObject);
            if (dimQuad != null) Kill(dimQuad.gameObject);
            foreach (var m in copyMats) if (m != null) Kill(m);
            copyMats.Clear();
            if (dimMat != null) Kill(dimMat);
            pivot = null; dimQuad = null; dimMat = null; source = null;
        }

        static void Kill(UnityEngine.Object o) { if (Application.isPlaying) Destroy(o); else DestroyImmediate(o); }

        void Update() { Hook(); Tick(Time.deltaTime); }

        /// <summary>One frame (Update calls it; tests call it directly).</summary>
        public void Tick(float dt)
        {
            if (phase == Phase.Closed || pivot == null) { if (phase != Phase.Closed) Close(true); return; }
            var root = GameRoot.I;
            if (root != null && root.Mode == GameMode.Paused) return;                  // C1-A #6: no rotate / zoom / read under the pause menu
            bool fresh = Time.frameCount == openedFrame && Application.isPlaying;
            if (phase == Phase.Opening || phase == Phase.Open)
            {
                if (phase == Phase.Opening) { t = Mathf.Min(1f, t + dt / moveSeconds); if (t >= 1f) phase = Phase.Open; }
                if (!fresh && GameInput.Asset != null && !GameRoot.DevConsoleOpen && !GameRoot.InputConsumedThisFrame) ReadInput(dt);
                if (phase == Phase.Closed) return;                                     // E kept it: the copy is gone already
            }
            else if (phase == Phase.Closing)
            {
                t = Mathf.Min(1f, t + dt / moveSeconds);
                if (t >= 1f) { Close(true); return; }
            }
            Pose();
        }

        void ReadInput(float dt)
        {
            if (GameInput.Back.WasPressedThisFrame() || GameInput.Pause.WasPressedThisFrame()) { PutBack(); return; }
            if (canKeep && GameInput.PressedBeside(GameInput.Interact, GameInput.Drag)) { Keep(); return; }      // every key of Interact but the one that turns the item (R3F-1)
            if (GameInput.Read.WasPressedThisFrame() && transcriptPanel != null && !string.IsNullOrEmpty(transcript)) ShowTranscript(!transcriptPanel.activeSelf);
            if (GameInput.Drag.IsPressed() || GameInput.FromPad(GameInput.Look))       // mouse: hold and drag; pad: the right stick alone
            {
                Vector2 d = GameInput.LookDegrees() * rotateDegreesPerDegree;
                yaw -= d.x;
                pitch = Mathf.Clamp(pitch + d.y, -pitchLimit, pitchLimit);
            }
            float z = GameInput.Zoom.ReadValue<float>();
            if (GameInput.FromPad(GameInput.Zoom)) dist = Mathf.Clamp(dist - z * padZoomSpeed * dt, minDistance, maxDistance);   // triggers: continuous
            else dist = Mathf.Clamp(dist - wheel.Step(z, Time.unscaledTime) * zoomStep, minDistance, maxDistance);
        }
        GameInput.Wheel wheel;

        void Pose()
        {
            float k;
            Vector3 targetPos = new Vector3(0f, 0f, dist);
            Quaternion targetRot = Quaternion.AngleAxis(pitch, Vector3.right) * Quaternion.AngleAxis(yaw, Vector3.up) * baseRot;
            if (phase == Phase.Closing) k = 1f - InteractionUtil.EaseOut(t);
            else k = InteractionUtil.EaseOut(phase == Phase.Opening ? t : 1f);
            pivot.localPosition = Vector3.Lerp(startLocalPos, targetPos, k);
            pivot.localRotation = Quaternion.Slerp(startLocalRot, targetRot, k);
            pivot.localScale = Vector3.Lerp(scaleStart, scaleTarget, k);
            float reach = pivot.localPosition.magnitude + copyRadius * Mathf.Lerp(1f, copyScale, k) * 1.5f + 0.05f;
            PlaceDim(Mathf.Max(dimBaseD, reach));
            if (dimMat != null) dimMat.SetColor("_Color", new Color(0f, 0f, 0f, dimAlpha * k));
        }

        void LateUpdate()
        {
            if (releaseGate) { releaseGate = false; if (GameRoot.I != null && phase == Phase.Closed) GameRoot.I.SetInspecting(false); }
        }

        /// <summary>Releases the gate now (tests in edit mode, where LateUpdate does not run).</summary>
        public void FlushGate() { LateUpdate(); }
    }
}
