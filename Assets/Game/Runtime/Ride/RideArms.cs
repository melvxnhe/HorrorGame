// RideArms.cs  -  the player's own arms on a handlebar, bike and rental scooter (DECISIONS FR-520; finding R5V-1). Three parts per arm:
//   hand       a child of the steer pivot: it stays on the grip and turns with it, no code per frame
//   upper arm  hangs at the shoulder, which stays where it is in the vehicle; when the bar takes the hand further away than the arm is
//              long, the shoulder comes forward along the arm by what is missing, as a rider leans (softly, so the elbow never snaps)
//   forearm    from the elbow to the wrist; the elbow bends to the side it has in the pose (out and down)
// The two bones are the law of cosines of IwVehicleRig.Legs(). Everything is in the vehicle's own space, so lean, slope and distance from
// the origin of the world play no part. Tools/world/people/people.py reach() is the same maths for the generators and for
// check_figures.py. Set() after every change of the bar; no allocation.
using System;
using UnityEngine;

namespace Game
{
    [Serializable]
    public sealed class RideArms
    {
        [Serializable]
        public struct Arm
        {
            [Tooltip("Pivots at wrist (under the steer pivot), elbow and shoulder (straight under the vehicle); no turn with the bar straight.")] public Transform hand, fore, upper;
            [Tooltip("The joints with the bar straight, vehicle space (\"arms\" in the JSON beside the model).")] public Vector3 shoulder, elbow, wrist;
        }

        public Arm[] sides = new Arm[0];

        /// <summary>Forearms and upper arms to where the bar has the hands now. steer = the steer pivot, a child of the vehicle's root.</summary>
        public void Set(Transform steer)
        {
            if (steer == null) return;
            Vector3 at = steer.localPosition; Quaternion bar = steer.localRotation;
            for (int i = 0; i < sides.Length; i++)
            {
                var a = sides[i];
                if (a.fore == null || a.upper == null) continue;
                Vector3 wrist = at + bar * (a.wrist - at), shoulder, elbow;
                Reach(a.shoulder, a.elbow, a.wrist, wrist, out shoulder, out elbow);
                a.upper.localPosition = shoulder; a.upper.localRotation = Quaternion.FromToRotation(a.elbow - a.shoulder, elbow - shoulder);
                a.fore.localPosition = elbow; a.fore.localRotation = Quaternion.FromToRotation(a.wrist - a.elbow, wrist - elbow);
            }
        }

        const float Straight = 0.998f;                       // share of the whole arm that it stretches to

        /// <summary>Shoulder and elbow for a wrist at `now`; the first three are the pose with the bar straight.</summary>
        public static void Reach(Vector3 shoulder, Vector3 elbow, Vector3 wrist, Vector3 now, out Vector3 s, out Vector3 e)
        {
            Vector3 side = elbow - shoulder, d = now - shoulder;
            float l1 = side.magnitude, l2 = (wrist - elbow).magnitude, rest = (wrist - shoulder).magnitude, len = d.magnitude;
            s = shoulder;
            if (len > rest)
            {
                float soft = (l1 + l2) * Straight - rest;
                len = rest + soft * (1f - Mathf.Exp(-(len - rest) / soft));
                Vector3 fwd = (wrist - shoulder) / rest;
                float a = Vector3.Dot(d, fwd);
                s += fwd * (a - Mathf.Sqrt(Mathf.Max(a * a - d.sqrMagnitude + len * len, 0f)));
                d = now - s;
            }
            d /= len;
            side = (side - d * Vector3.Dot(side, d)).normalized;
            float c = Mathf.Clamp((l1 * l1 + len * len - l2 * l2) / (2f * l1 * len), -1f, 1f);
            e = s + (d * c + side * Mathf.Sqrt(1f - c * c)) * l1;
        }
    }
}
