// IwBusStop.cs  -  one community-bus stop pole in a world scene (Design/Transit/BUILD_PROMPT.md B1). Data only, written by
// IwWorldBuilder.Transit from iwatsuki_transit.json: which stop and direction, where the bus front stops on the lane, the bus
// heading there. Read by IwBusSystem (B2) and the map (the next departure).
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwBusStop : MonoBehaviour
    {
        [Tooltip("Stop id of iwatsuki_buses.json: museum | honcho3.")] public string stopId = "";
        [Tooltip("0 = towards 府内一丁目 (westbound), 1 = towards 慈恩寺観音 (eastbound).")] public int dir;
        public int stopNo;
        [Tooltip("Where the front of the bus stops, on the lane next to the pole (world).")] public Vector3 stopPoint;
        [Tooltip("Compass bearing of the bus while it stands at this stop.")] public float busHeading;
        [Tooltip("The pole has a bench (a waiting spot for the player).")] public bool bench;
        public Vector3 benchPoint;

        public Vector3 HeadingVector { get { float r = busHeading * Mathf.Deg2Rad; return new Vector3(Mathf.Sin(r), 0f, Mathf.Cos(r)); } }

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0f, 0.6f, 0.55f);
            Gizmos.DrawLine(transform.position, stopPoint);
            Gizmos.DrawWireSphere(stopPoint, 0.4f);
            Gizmos.DrawLine(stopPoint, stopPoint + HeadingVector * 3f);
        }
    }
}
