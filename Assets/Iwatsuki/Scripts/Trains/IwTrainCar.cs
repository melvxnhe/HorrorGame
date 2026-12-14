// IwTrainCar.cs  -  one train car instance (prefab built by IwWorldBuilder.Trains from Tools/world/trains/trains_build.py): its
// wheelsets (spun by the train system) and, on a cab car, the lamp renderers with three cached material sets
// (0 dark, 1 head lamps lit = leading cab, 2 tail lamps lit = trailing cab). No Update of its own.
using UnityEngine;

namespace Iwatsuki
{
    [DisallowMultipleComponent]
    public class IwTrainCar : MonoBehaviour
    {
        [System.Serializable]
        public struct LampSet { public Renderer renderer; public Material[] dark, head, tail; }

        public bool cab;
        public float wheelRadius = 0.43f;
        public Transform[] wheelsets = new Transform[0];
        public LampSet[] lamps = new LampSet[0];
        public float[] bogieZ = new float[0];     // bogie centres along the car (local z), for the crossing clatter
        int lampState = -1;

        public void SetLamps(int state)
        {
            if (state == lampState) return;
            lampState = state;
            for (int i = 0; i < lamps.Length; i++)
            {
                var l = lamps[i];
                if (l.renderer == null) continue;
                l.renderer.sharedMaterials = state == 1 ? l.head : state == 2 ? l.tail : l.dark;
            }
        }

        public void Spin(float angleDeg)
        {
            var q = Quaternion.Euler(angleDeg, 0f, 0f);
            for (int i = 0; i < wheelsets.Length; i++) wheelsets[i].localRotation = q;
        }
    }
}
