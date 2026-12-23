// IwLevelCrossing.cs  -  the level crossing at P6 (Living Iwatsuki M4, BUILD_PROMPT 8.3): the two lamp sets (IwCrossingSignal, existing),
// the two barrier arms (pivot on the hinge, raised = UpAngle about the arm's own horizontal axis), the train-direction arrows and the
// bell (a looping 3D source at em_crossing). It only shows a state: IwTrainSystem computes it every frame from the plan and from
// where its trains really are (a train held for the player keeps the crossing closed). Story-neutral.
using System;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwLevelCrossing : MonoBehaviour
    {
        [Serializable]
        public struct Arm { public Transform pivot; public Vector3 axis; public float upAngle; public Collider blocker; }
        [Serializable]
        public struct Arrow { public Renderer renderer; public int index; public bool east; public Material on, off; }

        public IwCrossingSignal[] lamps = new IwCrossingSignal[0];
        public Arm[] arms = new Arm[0];
        public Arrow[] arrows = new Arrow[0];
        public AudioSource bell;
        [Tooltip("Arm angle rate limit (degrees per second) so a clock jump does not snap the arms; a town-clock jump does snap.")]
        public float maxArmSpeed = 30f;

        public bool BellOn { get; private set; }
        public float Down { get; private set; }
        public bool ArrowEast { get; private set; }
        public bool ArrowWest { get; private set; }
        public static IwLevelCrossing Current { get; private set; }

        float shownDown = -1f, bellVolume = -1f; int clockRev = -1;
        bool shownE, shownW;
        Material[][] arrowMats;

        void Awake() { Init(); }

        public void Init()
        {
            Current = this;
            if (bell != null && bellVolume < 0f) bellVolume = bell.volume;
            FtfAudioDevice.Keep(bell);
            // cache one material array per arrow renderer (all arrows on one renderer share it)
            arrowMats = new Material[arrows.Length][];
            for (int i = 0; i < arrows.Length; i++) if (arrows[i].renderer != null) arrowMats[i] = arrows[i].renderer.sharedMaterials;
            Show(false, 0f, false, false, true);
        }

        void OnDestroy() { if (Current == this) Current = null; }

        /// <summary>Applies a state (called by IwTrainSystem every frame). down: 0 arms up .. 1 arms down.</summary>
        public void Show(bool bellOn, float down, bool east, bool west, bool snap = false, float dt = -1f)
        {
            if (IwTownClock.Revision != clockRev) { clockRev = IwTownClock.Revision; snap = true; }
            if (bellOn != BellOn || snap)
            {
                BellOn = bellOn;
                for (int i = 0; i < lamps.Length; i++) if (lamps[i] != null && lamps[i].IsActive != bellOn) lamps[i].SetActive(bellOn);
                if (bell != null) { if (bellOn && !bell.isPlaying) bell.Play(); else if (!bellOn && bell.isPlaying) bell.Stop(); }
            }
            if (BellOn && bell != null) bell.volume = bellVolume * IwTownSoundscape.OutsideGain;      // quieter while the listener is indoors
            float target = Mathf.Clamp01(down);
            float d = snap || shownDown < 0f ? target : Mathf.MoveTowards(shownDown, target, maxArmSpeed / 90f * (dt < 0f ? Time.deltaTime : dt));
            if (!Mathf.Approximately(d, shownDown))
            {
                shownDown = d; Down = d;
                for (int i = 0; i < arms.Length; i++)
                {
                    var a = arms[i];
                    if (a.pivot == null) continue;
                    a.pivot.localRotation = Quaternion.AngleAxis((1f - d) * a.upAngle, a.axis);
                    if (a.blocker != null) a.blocker.enabled = d > 0.6f;
                }
            }
            if (east != shownE || west != shownW || snap)
            {
                shownE = east; shownW = west; ArrowEast = east; ArrowWest = west;
                for (int i = 0; i < arrows.Length; i++)
                {
                    var ar = arrows[i];
                    if (ar.renderer == null || arrowMats[i] == null) continue;
                    var mats = arrowMats[i];
                    mats[ar.index] = (ar.east ? east : west) ? ar.on : ar.off;
                    ar.renderer.sharedMaterials = mats;
                }
            }
        }
    }
}
