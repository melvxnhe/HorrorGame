# Audio settings and build facts, Fears to Fathom Episode 1 (free itch build v1.1.2)

Evidence key F. Source: `globalgamemanagers` (AudioManager, BuildSettings), `Managed/`, `Plugins/`. Read with UnityPy 1.25.4 (`tools/files/extract_clips.py`, `catalogue_sources.py`). CONFIRMED = seen in the files.

## Build facts (CONFIRMED)
- Unity 2018.4.14f1 (BuildSettings `m_Version`), Mono scripting backend (MonoBleedingEdge folder, `Assembly-CSharp.dll` in `Managed/`), Windows x64, Steamworks via `Plugins/steam_api64.dll` + `Facepunch.Steamworks.Win64.dll`. Release build, no VR devices, `boot.config`: `scripting-runtime-version=latest`.
- File dates 2021-07-11 (all files).

## AudioManager (`globalgamemanagers`, class 11) (CONFIRMED)
| Field | Value | Meaning |
|---|---|---|
| m_Volume | 1.0 | global volume |
| Rolloff Scale | 1.0 | default |
| Doppler Factor | 1.0 | default |
| Default Speaker Mode | 2 | Stereo (Unity `AudioSpeakerMode.Stereo`) |
| m_SampleRate | 0 | "use the output device rate" (default) |
| m_DSPBufferSize | 1024 | LIKELY the Unity default ("Default" DSP buffer size, 1024 samples); `m_RequestedDSPBufferSize` is 0 (no override) |
| m_RequestedDSPBufferSize | 0 | not overridden |
| m_VirtualVoiceCount | 512 | Unity default |
| m_RealVoiceCount | 32 | Unity default |
| m_SpatializerPlugin | "" (empty) | no spatializer selected |
| m_AmbisonicDecoderPlugin | "" (empty) | none |
| m_DisableAudio | false | audio on |
| m_VirtualizeEffects | true | Unity default |

All values are the Unity project defaults; nothing was customised. LIKELY: the output is therefore Unity's built-in FMOD-based engine with its default 3D panner (stereo panning, no HRTF).

## Middleware and plugin check (CONFIRMED unless marked)
- `Plugins/` holds only `steam_api64.dll`. No fmod/Wwise/bank files anywhere in the game folder.
- `Managed/`: no audio middleware DLL. Third-party DLLs: Facepunch.Steamworks, LeanCommon / LeanGUI / LeanTransition (Lean Transition asset), Unity.Postprocessing.Runtime, Unity.TextMeshPro, Unity.Analytics.DataPrivacy. `UnityEngine.AudioModule.dll` and `UnityEngine.UnityWebRequestAudioModule.dll` are the standard Unity modules.
- Byte-pattern search (`grep -a`) in `Assembly-CSharp.dll`, `Assembly-CSharp-firstpass.dll`, `LeanCommon.dll`, `globalgamemanagers` for: Spatializer, Resonance, SteamAudio, "Steam Audio", ONSP, FMOD, Wwise, AudioMixer, GetSpectrumData, GetOutputData, PlayClipAtPoint, PlayDelayed, PlayScheduled, AudioReverb, AudioListener.volume: 0 hits each. Hits: `PlayOneShot` 1 (in Assembly-CSharp), `Microphone` 1 (`StopMicrophone`, class `micInput`), `Oculus` 1 group = camera filters `CameraFilterPack_Oculus_NightVision/ThermaVision` (visual only, not audio).
- Class-id scan of every serialized file (id list of all objects): classes 240 AudioMixer, 241 AudioMixerController, 243 AudioMixerGroupController, 245 AudioMixerSnapshotController, 246/247/248 absent. Audio-related class ids present: 81 AudioListener (level0-2), 82 AudioSource (level0-2), 83 AudioClip (resources.assets, sharedassets0-2); 11 AudioManager only in globalgamemanagers. (Id 84 also occurs once; it is RenderTexture, not audio.) Zero mixers, zero mixer groups, zero reverb zones, zero audio filter components (AudioReverbFilter, Echo, Chorus, Distortion, LowPass, HighPass absent).
- All 85 AudioSources have `OutputAudioMixerGroup` = none (CONFIRMED). All have `Spatialize` = false, `BypassEffects/ListenerEffects/ReverbZones` = false.
- Third-party scripts seen on audio-relevant objects (MonoBehaviour class names): `FirstPersonAIO` (FPS controller asset with its own footstep clip sets), `ES3ReferenceMgr` (Easy Save 3 reference registry, holds 70 clip pointers per scene pair; not a play path), `LeanPlaySound` / `LeanPulse` (Lean Transition), `CameraFilterPack_*` (visual), `postVHSPro` (visual). No third-party audio manager script. CONFIRMED from script names; their roles are LIKELY.

## Counts (CONFIRMED; verified two ways, see `verification.md`)
| Class | resources.assets | sharedassets0 | sharedassets1 | sharedassets2 | globalgamemanagers | level0 | level1 | level2 | Total |
|---|---|---|---|---|---|---|---|---|---|
| AudioClip | 4 | 3 | 66 | 18 | 0 | 0 | 0 | 0 | 91 |
| AudioSource | 0 | 0 | 0 | 0 | 0 | 7 | 39 | 39 | 85 |
| AudioListener | 0 | 0 | 0 | 0 | 0 | 1 | 4 | 5 | 10 |
| AudioManager | | | | | 1 | | | | 1 |
| AudioMixer / ReverbZone / filters | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Scene list (BuildSettings, CONFIRMED)
| Build index | Serialized file | Scene asset path | Name |
|---|---|---|---|
| 0 | level0 | Assets/Scenes/main menu.unity | main menu |
| 1 | level1 | Assets/Scenes/Scene 1.unity | Scene 1 (the lit evening/day house) |
| 2 | level2 | Assets/Scenes/Scene 1 Dark.unity | Scene 1 Dark (same house at night, the scare sequence) |

Mapping levelN -> build index N is the standard Unity layout; it is consistent with the contents (level0 holds the menu button sounds and the menu music; level2 holds the jump-scare clips).

## Not done / open
- Three MonoBehaviours could not be deserialized by the type-tree generator (level1 path 10255, level2 path 10992, resources.assets path 437). Their AudioClip references, if any, are not in `clip_refs.csv`. Cause: UnityPy/TypeTreeGenerator size mismatch (two attempts: raw `read_typetree`, generator-based read). Impact: probably none (different class than the 600+ readable ones), but not proven.
- The typetree generator mis-reads the `m_Script` pointer of every MonoBehaviour; script identity is therefore read from the raw bytes (fixed layout). Other fields were spot-checked (clip arrays resolve to real clips).
