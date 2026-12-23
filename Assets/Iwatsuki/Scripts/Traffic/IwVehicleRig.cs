// IwVehicleRig.cs  -  the moving parts of one vehicle prefab (Living Iwatsuki M3): wheel pivots, lamp material states, indicators, the
// night beam, a bicycle rider's legs and crank. Made by IwWorldBuilder.Traffic (editor); driven by IwTrafficSystem, which owns the
// simulation, so the rig has no Update of its own. No allocation at run time: every material array is made in the editor (lamp states)
// or once at pool time (paint).
using System;
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwVehicleRig : MonoBehaviour
    {
        [Serializable]
        public class LampSet
        {
            public Renderer renderer;
            // material arrays: [0] lamps off, [1] head + tail on (night), [2] brake (day), [3] head + tail + brake (night)
            public Material[] s0, s1, s2, s3;
            public int[] paintSlots = new int[0];
        }

        [Serializable] public struct PaintSlot { public Renderer renderer; public int index; }

        public int type;
        public float length = 4f, width = 1.7f, wheelbase = 2.5f, wheelRadius = 0.3f;
        public Transform[] wheels = new Transform[0];
        public bool[] wheelFront = new bool[0];
        public LampSet[] lamps = new LampSet[0];
        public PaintSlot[] paint = new PaintSlot[0];
        public Renderer[] indicatorsLeft = new Renderer[0], indicatorsRight = new Renderer[0];
        public GameObject nightFx;                 // headlight beam + road glow (additive), only at night and near
        public Transform body;                     // pitches a little on braking
        public Renderer[] riderRenderers = new Renderer[0];
        public PaintSlot[] riderTop = new PaintSlot[0];
        [Header("Transit (Design/Transit/RUNTIME_CONTRACT.md): set by the prefab builder on Veh_Taxi / Veh_Bus, null elsewhere")]
        public IwTaxiRig taxi;
        public IwBusRig bus;

        [Header("Bicycle")]
        public Transform crank;
        public Transform[] thigh = new Transform[0], shin = new Transform[0];
        public float thighLen = 0.44f, shinLen = 0.46f, crankLen = 0.17f;
        public float[] pedalX = new float[0];

        [NonSerialized] public float wheelAngle, crankAngle, pitch;
        [NonSerialized] public int lampState = -1, indState = -2;
        [NonSerialized] public bool fxOn, ridersOn = true;
        [NonSerialized] public int poolType = -1;
        [NonSerialized] public Vector3[] hipLocal;
        [NonSerialized] Material[][] paintArr;     // per paint slot: its renderer's material array (shared by slots of one renderer)

        public void Init()
        {
            paintArr = new Material[paint.Length][];
            for (int i = 0; i < paint.Length; i++)
            {
                var r = paint[i].renderer; if (r == null) continue;
                for (int j = 0; j < i; j++) if (paint[j].renderer == r && paintArr[j] != null) { paintArr[i] = paintArr[j]; break; }
                if (paintArr[i] == null) paintArr[i] = r.sharedMaterials;
            }
            if (thigh != null && thigh.Length > 0)
            {
                hipLocal = new Vector3[thigh.Length];
                for (int i = 0; i < thigh.Length; i++) hipLocal[i] = transform.InverseTransformPoint(thigh[i].position);
            }
        }

        /// <summary>Paints the body (cars, scooters): every paint slot, including the copies inside the lamp state arrays. No allocation after
        /// Init (the system repaints a pooled car each time it is spawned, review M5).</summary>
        public void ApplyPaint(Material m)
        {
            if (m == null) return;
            if (paintArr == null || paintArr.Length != paint.Length) Init();
            for (int i = 0; i < paint.Length; i++)
            {
                var p = paint[i];
                if (p.renderer == null || paintArr[i] == null) continue;
                bool inLamps = false;
                foreach (var l in lamps) if (l.renderer == p.renderer) inLamps = true;
                if (inLamps) continue;
                var arr = paintArr[i];
                if (p.index < arr.Length && arr[p.index] != m) { arr[p.index] = m; p.renderer.sharedMaterials = arr; }
            }
            foreach (var l in lamps)
                foreach (int i in l.paintSlots)
                {
                    if (i < l.s0.Length) l.s0[i] = m;
                    if (i < l.s1.Length) l.s1[i] = m;
                    if (i < l.s2.Length) l.s2[i] = m;
                    if (i < l.s3.Length) l.s3[i] = m;
                }
            lampState = -1;
        }

        static readonly int TopColorId = Shader.PropertyToID("_TopColor");

        /// <summary>The colour of the rider's shirt (the figures are one material each, shader Iwatsuki/Person: it tints only the shirt).</summary>
        public void ApplyRiderTop(Material m)
        {
            if (m == null || riderTop.Length == 0) return;
            var b = new MaterialPropertyBlock(); b.SetColor(TopColorId, m.color);
            foreach (var p in riderTop) if (p.renderer != null) p.renderer.SetPropertyBlock(b, p.index);
        }

        /// <summary>0 off, 1 head + tail, 2 brake, 3 head + tail + brake. Assigns only on change.</summary>
        public void SetLamps(int state)
        {
            if (state == lampState) return;
            lampState = state;
            for (int i = 0; i < lamps.Length; i++)
            {
                var l = lamps[i];
                if (l.renderer == null) continue;
                l.renderer.sharedMaterials = state == 0 ? l.s0 : state == 1 ? l.s1 : state == 2 ? l.s2 : l.s3;
            }
        }

        /// <summary>-1 left, +1 right, 2 both (hazards, Design/CarRides 6.1), 0 none; `lit` = the blink's on-half.</summary>
        public void SetIndicator(int side, bool lit)
        {
            int st = side == 0 || !lit ? 0 : side;
            if (st == indState) return;
            indState = st;
            for (int i = 0; i < indicatorsLeft.Length; i++) if (indicatorsLeft[i] != null) indicatorsLeft[i].enabled = st == -1 || st == 2;
            for (int i = 0; i < indicatorsRight.Length; i++) if (indicatorsRight[i] != null) indicatorsRight[i].enabled = st == 1 || st == 2;
        }

        public void SetFx(bool on)
        {
            if (nightFx == null || on == fxOn) return;
            fxOn = on; nightFx.SetActive(on);
        }

        public void SetRiders(bool on)
        {
            if (on == ridersOn) return;
            ridersOn = on;
            for (int i = 0; i < riderRenderers.Length; i++) if (riderRenderers[i] != null) riderRenderers[i].enabled = on;
        }

        /// <summary>Spins the wheels (and the crank of a bicycle) for distance ds; `pedalling` keeps the crank turning.</summary>
        public void Spin(float ds, bool pedalling, float dt)
        {
            if (wheelRadius > 0.01f) wheelAngle = (wheelAngle + ds / wheelRadius * Mathf.Rad2Deg) % 360f;
            var q = Quaternion.Euler(wheelAngle, 0f, 0f);
            for (int i = 0; i < wheels.Length; i++) if (wheels[i] != null) wheels[i].localRotation = q;
            if (crank != null)
            {
                if (pedalling) crankAngle = (crankAngle + ds / wheelRadius * Mathf.Rad2Deg / 2.4f) % 360f;   // gear ratio about 2.4
                crank.localRotation = Quaternion.Euler(crankAngle, 0f, 0f);
                Legs();
            }
        }

        /// <summary>Two-bone leg IK: hip fixed, foot on the pedal, knee forward (in the vehicle's side plane).</summary>
        void Legs()
        {
            if (thigh == null || shin == null || hipLocal == null || crank == null) return;
            var cl = transform.InverseTransformPoint(crank.position);
            for (int i = 0; i < thigh.Length && i < shin.Length; i++)
            {
                if (thigh[i] == null || shin[i] == null) continue;
                float a = (crankAngle + (i == 0 ? 0f : 180f)) * Mathf.Deg2Rad;
                // crank turns about the vehicle's x axis; a = 0 is straight up; forward is +z (local)
                var foot = new Vector3(i < pedalX.Length ? pedalX[i] : 0f, cl.y + Mathf.Cos(a) * crankLen, cl.z + Mathf.Sin(a) * crankLen);
                var hip = hipLocal[i];
                var d = foot - hip;
                float L = Mathf.Clamp(d.magnitude, 0.05f, thighLen + shinLen - 0.001f);
                d = d.normalized * L;
                // angle at the hip between the hip-foot line and the thigh (law of cosines)
                float cosA = (thighLen * thighLen + L * L - shinLen * shinLen) / (2f * thighLen * L);
                float ang = Mathf.Acos(Mathf.Clamp(cosA, -1f, 1f));
                // knee bends forward: rotate the hip-foot direction toward +z about the side axis
                var dirN = d / L;
                var side = Vector3.Cross(dirN, Vector3.forward); if (side.sqrMagnitude < 1e-6f) side = Vector3.right; side.Normalize();
                var thighDir = Quaternion.AngleAxis(-ang * Mathf.Rad2Deg, side) * dirN;
                if (thighDir.z < dirN.z) thighDir = Quaternion.AngleAxis(ang * Mathf.Rad2Deg, side) * dirN;
                var knee = hip + thighDir * thighLen;
                var rot = transform.rotation;
                thigh[i].rotation = rot * Quaternion.FromToRotation(Vector3.down, thighDir);
                shin[i].position = transform.TransformPoint(knee);
                shin[i].rotation = rot * Quaternion.FromToRotation(Vector3.down, (foot - knee).normalized);
            }
        }
    }
}
