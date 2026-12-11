// MenuMonoDownmix.cs  -  Options > Audio > Mono audio (RESEARCH_MENUS C.5: helps single-sided hearing). Added at run time to the scene's ONE
// AudioListener object (audio rule 3) by MenuSettingsApplier the first time mono is switched on; it averages the channels of the
// listener's output. With mono off it returns at once and changes nothing, so the S§11.3 renders (made at defaults) are unaffected.
// Not AudioSettings.speakerMode = Mono: that needs AudioSettings.Reset, which stops every playing source.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class MenuMonoDownmix : MonoBehaviour
    {
        volatile bool mono;
        public bool Mono { get { return mono; } set { mono = value; } }

        void OnAudioFilterRead(float[] data, int channels)
        {
            if (!mono || channels < 2) return;
            float k = 1f / channels;
            for (int i = 0; i + channels <= data.Length; i += channels)
            {
                float s = 0f;
                for (int c = 0; c < channels; c++) s += data[i + c];
                s *= k;
                for (int c = 0; c < channels; c++) data[i + c] = s;
            }
        }
    }
}
