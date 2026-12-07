# Generated audio: prompts and settings

Every file made with ElevenLabs (DECISIONS A1) has one entry here, so it can be made again; the same text is in its CREDITS.md row. Allowed only for narration, NPC voices, stingers and special one-off sounds (S§13).

Written by `Tools/elevenlabs/prompts_md.py` from `Tools/elevenlabs/generated_log.jsonl`. Do not edit by hand.

Regenerate: run the same request (`Tools/elevenlabs/sfx.py` / `tts.py` with the settings below), then the processing command. Sound Effects takes no seed, so a new call gives a new take of the same prompt; TTS with the same seed and settings is close but not guaranteed bit-identical.

## Committed assets

### `Assets/FtfAudio/Audio/Ambience/FtfDog_Distant_01.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:32:32Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 8.0, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `a59cba354965e2554e85d7d0d595847a9fdbf72c5bb4b2974ba396924b1e6757`, raw file `Tools/elevenlabs/raw/dog_a2.wav` (Git LFS)
- processing (2026-12-06T18:34:43Z): `Tools/elevenlabs/process.py event <raw> Assets/FtfAudio/Audio/Ambience/FtfDog_Distant_01.wav --fade-out 0.5`: mono = mean of channels; leading 46.0 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.5 s raised-cosine fade-out to silence; gain +22.96 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `bf603141de663c8912c5cddc721f97e805c9f3d5427c68df8d3068429f88380e`; measured: `{"length_s": 7.954, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -19.25, "k_level": -22.72}`

Text / prompt (exact):

```text
A single dog barking in the far distance outdoors in the evening, three or four faint distant barks with silent pauses between them, heard from inside a quiet house, no wind, no insects, no birds, no traffic
```

### `Assets/FtfAudio/Audio/Stingers/FtfEvent_GlassBreak.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:31:44Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `a3590897730937aeae64f8fd830133d10d3e3715e9d0fb01fe0cd43f460b2dca`, raw file `Tools/elevenlabs/raw/glass_a2.wav` (Git LFS)
- processing (2026-12-06T18:34:41Z): `Tools/elevenlabs/process.py event <raw> Assets/FtfAudio/Audio/Stingers/FtfEvent_GlassBreak.wav --fade-out 0.3`: mono = mean of channels; leading 0.0 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.3 s raised-cosine fade-out to silence; gain +0.96 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `32118bf32e3d3f8240ea059f3a5279871581210625e0cb6bc7c55c7a32f80d7b`; measured: `{"length_s": 5.0, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -23.46, "k_level": -25.92}`

Text / prompt (exact):

```text
A glass window pane is smashed in one instant hit: an abrupt sharp shatter with no build-up, then broken shards and fine glass debris rain down onto a wooden floor and settle slowly over four seconds, close, quiet room, no voices, no music
```

### `Assets/FtfAudio/Audio/Stingers/FtfEvent_WindowKnock.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:31:09Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 2.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `a089db125a5fdbd13e35d5c0b963be037a244e7b5d61cf55875bd8778dca14f5`, raw file `Tools/elevenlabs/raw/knock_a1.wav` (Git LFS)
- processing (2026-12-06T18:34:40Z): `Tools/elevenlabs/process.py event <raw> Assets/FtfAudio/Audio/Stingers/FtfEvent_WindowKnock.wav --fade-out 0.2 --start-db -30`: mono = mean of channels; leading 386.3 ms trimmed (start = first sample at sample peak -30 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.2 s raised-cosine fade-out to silence; gain +13.81 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `76bb77d9eb02b144feba938a713ab8e1e0cde9d3ef276b8957b2e9aa3d80bea5`; measured: `{"length_s": 1.614, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -22.64, "k_level": -25.68}`

Text / prompt (exact):

```text
Three firm knuckle knocks on a single glass window pane, sharp and close, equally loud, in a quiet house, dry, no voices, no music
```

### `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_01.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:29:35Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `94fb36b20971d8baa2e1b378084dad31c0736a36901a394bdb7d2ea958f75105`, raw file `Tools/elevenlabs/raw/big_d1.wav` (Git LFS)
- processing (2026-12-06T18:34:36Z): `Tools/elevenlabs/process.py sting <raw> Assets/FtfAudio/Audio/Stingers/FtfSting_Big_01.wav --fade-out 0.3`: mono = mean of channels; leading 6.1 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.3 s raised-cosine fade-out to silence; gain +1.56 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `9e75b572c2fade8264a591855fcaac12ab2f8f01958161ac783ad784efd185ef`; measured: `{"length_s": 4.994, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -17.4, "k_level": -22.77}`

Text / prompt (exact):

```text
Sudden shrill dissonant stab of screeching high violins and a struck metal bell for a horror jump scare, hits instantly at full volume with no build-up, thin and bright with no bass and no brass, clean and undistorted, then a long natural reverberation fading out over four seconds
```

### `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_02.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:29:19Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `e85e5bcd239ad5e88cbe9dec8d8741aa8687b6a32462b4b517e8e4e9b76b9e03`, raw file `Tools/elevenlabs/raw/big_c2.wav` (Git LFS)
- processing (2026-12-06T18:34:37Z): `Tools/elevenlabs/process.py sting <raw> Assets/FtfAudio/Audio/Stingers/FtfSting_Big_02.wav --fade-out 0.3`: mono = mean of channels; leading 97.3 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.3 s raised-cosine fade-out to silence; gain +1.12 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `12f3a5185d9972d2be0f884e47db429b99096e8f7111f816ac6f9a1ecebc4f9c`; measured: `{"length_s": 4.903, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -19.65, "k_level": -23.62}`

Text / prompt (exact):

```text
Sudden piercing dissonant brass and string stab for a horror jump scare, hits instantly at full volume with no build-up, bright and harsh, no bass, clean and undistorted, then a long natural reverberation fading out over four seconds
```

### `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_Layered.wav`

- layered from 2 generations (in layer order), each made again as below, then the processing command with the raw deliveries in that order

- layer 1: product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:29:35Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `94fb36b20971d8baa2e1b378084dad31c0736a36901a394bdb7d2ea958f75105`, raw file `Tools/elevenlabs/raw/big_d1.wav` (Git LFS)

Text / prompt of layer 1 (exact):

```text
Sudden shrill dissonant stab of screeching high violins and a struck metal bell for a horror jump scare, hits instantly at full volume with no build-up, thin and bright with no bass and no brass, clean and undistorted, then a long natural reverberation fading out over four seconds
```

- layer 2: product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:29:19Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `e85e5bcd239ad5e88cbe9dec8d8741aa8687b6a32462b4b517e8e4e9b76b9e03`, raw file `Tools/elevenlabs/raw/big_c2.wav` (Git LFS)

Text / prompt of layer 2 (exact):

```text
Sudden piercing dissonant brass and string stab for a horror jump scare, hits instantly at full volume with no build-up, bright and harsh, no bass, clean and undistorted, then a long natural reverberation fading out over four seconds
```

- processing (2026-12-06T23:23:19Z): `Tools/elevenlabs/process.py layer <raw1> <raw2> Assets/FtfAudio/Audio/Stingers/FtfSting_Big_Layered.wav --fade-out 0.3 --drive 0.76`: layer 1: read big_d1.wav (48000 Hz, 2 ch); mono = mean of channels; leading 6.1 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.3 s raised-cosine fade-out to silence; gain +1.56 dB to true peak -1.0 dBTP (no compression / EQ / reverb); layer 2: read big_c2.wav (48000 Hz, 2 ch); mono = mean of channels; leading 97.3 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.3 s raised-cosine fade-out to silence; gain +1.12 dB to true peak -1.0 dBTP (no compression / EQ / reverb); sum of the 2 layers from their trimmed starts (length 4.994 s); gain -2.29 dB to true peak -1.0 dBTP; static saturation y = tanh(0.76 * x / 0.883734) (memoryless; peak density +1.48 dB); gain +2.80 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `423a0ad05c93bf81dce76d018276097382966b901d38e86f58ab605267129f57`; measured: `{"length_s": 4.994, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -16.53, "k_level": -21.28}`

### `Assets/FtfAudio/Audio/Stingers/FtfSting_LowHit.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:30:24Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 4.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `cb3cff7d6cda91bfeb2d3f963d8a836cd1f27f26e93f8bd3b2664971834a1db3`, raw file `Tools/elevenlabs/raw/low_a2.wav` (Git LFS)
- processing (2026-12-06T18:34:40Z): `Tools/elevenlabs/process.py sting <raw> Assets/FtfAudio/Audio/Stingers/FtfSting_LowHit.wav --stereo --fade-out 0.3`: stereo kept; leading 14.0 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.3 s raised-cosine fade-out to silence; gain -0.85 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `a3a78bc3d5554aae58260aed95eade9da6836b7dfe2108fc50e127be0e370051`; measured: `{"length_s": 3.986, "channels": 2, "true_peak_dbtp": -1.02, "lufs_i": -20.06, "k_level": -22.54, "corr": 0.46}`

Text / prompt (exact):

```text
One sudden deep sub-bass boom for a horror scare, a single low cinematic impact with instant attack, dark with no high frequencies, wide stereo, followed by a very long slow low rumbling reverb tail in a huge empty space that is still audible after four seconds
```

### `Assets/FtfAudio/Audio/Stingers/FtfSting_Soft.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:30:52Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 12.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `e08812c6826f89926992297ab2896eea86ab18755f9810b6a3e472a98af6144d`, raw file `Tools/elevenlabs/raw/soft_a2.wav` (Git LFS)
- processing (2026-12-07T08:08:30Z): `Tools/elevenlabs/process.py sting <raw> Assets/FtfAudio/Audio/Stingers/FtfSting_Soft.wav --stereo --fade-out 1 --head-trim 0.25`: stereo kept; leading 0.0 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 1 s raised-cosine fade-out to silence; head trim: first 0.25 s of the trimmed sting cut off, 10 ms raised-cosine fade-in on the new start (AM4c RA-1); gain +0.09 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `10754beb2e96bf5bbba64598ed186b95703dbe0b4b4f2d7ed5370c0de9705ae4`; measured: `{"length_s": 11.75, "channels": 2, "true_peak_dbtp": -1.02, "lufs_i": -14.07, "k_level": -18.6, "corr": 0.463}`

Text / prompt (exact):

```text
Slow eerie orchestral string swell: one sustained dissonant violin and cello chord that fades in smoothly over one second, holds briefly, then decays slowly into silence over ten seconds, no hits, no percussion, no sudden accents, wide stereo
```

### `Assets/FtfAudio/Audio/UI/FtfUI_Notification.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:32:13Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 1.5, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `09c49c07c8b744697c13be0c21aaccbde7f9a653e94b35f62c12a748cd3629e3`, raw file `Tools/elevenlabs/raw/notif_a1.wav` (Git LFS)
- processing (2026-12-06T18:34:44Z): `Tools/elevenlabs/process.py event <raw> Assets/FtfAudio/Audio/UI/FtfUI_Notification.wav --fade-out 0.1`: mono = mean of channels; leading 21.0 ms trimmed (start = first sample at sample peak -50 dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS, 0.1 s raised-cosine fade-out to silence; gain +0.24 dB to true peak -1.0 dBTP (no compression / EQ / reverb); write 48 kHz 24-bit WAV
- asset sha256 `7554e39334449ab0a3e84f22ba4783655d8d1cc6a171c79c438495ee6c369ec4`; measured: `{"length_s": 1.459, "channels": 1, "true_peak_dbtp": -1.02, "lufs_i": -13.45, "k_level": -17.19}`

Text / prompt (exact):

```text
A soft short modern smartphone message notification: one gentle rounded two-tone chime, warm, quiet and clean, no voice
```

### `Assets/FtfAudio/Audio/Voice/FtfBody_Breath.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:33:28Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 1.5, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `488daff9f2961949e5b793a190eef45d5f5b7368686ad9a757b4ea6fbbe10635`, raw file `Tools/elevenlabs/raw/body_breath_a.wav` (Git LFS)
- processing (2026-12-06T22:16:10Z): `Tools/elevenlabs/process.py body <raw> Assets/FtfAudio/Audio/Voice/FtfBody_Breath.wav`: mono = mean of channels; trimmed to 0.150-1.480 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); padded with 0 ms / 50 ms of digital silence (the delivery had less than 50 ms lead / tail); gain +30.15 dB to K-weighted level -20.0 (ungated); write 48 kHz 24-bit WAV
- asset sha256 `3c1639bc2f34d9410c0daf836823c1074c016431629eb4ad85c007cc2dfe26c8`; measured: `{"length_s": 1.38, "channels": 1, "true_peak_dbtp": -6.07, "lufs_i": -18.76, "k_level": -20.0}`

Text / prompt (exact):

```text
One slow nervous breath of an adult person, a single inhale and exhale through the mouth, very close microphone, dry quiet room, no other sounds
```

### `Assets/FtfAudio/Audio/Voice/FtfBody_Gasp.wav`

- product: ElevenLabs Sound Effects, model: `eleven_text_to_sound_v3`, plan: creator, generation date (UTC): 2026-12-06T18:33:55Z
- settings: model id `eleven_text_to_sound_v3`, duration_seconds 1.0, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none)
- request: `/v1/sound-generation`, output_format wav_48000 (source 48000 Hz); raw delivery sha256 `fa2d3a8e01b14b8c3bc317c73795e1aa6a4545ab7179c828d6a1641d024ea78c`, raw file `Tools/elevenlabs/raw/body_gasp_c.wav` (Git LFS)
- processing (2026-12-06T18:34:53Z): `Tools/elevenlabs/process.py body <raw> Assets/FtfAudio/Audio/Voice/FtfBody_Gasp.wav`: mono = mean of channels; trimmed to 0.100-0.860 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); gain +1.39 dB to K-weighted level -20.0 (ungated); write 48 kHz 24-bit WAV
- asset sha256 `7c0360e018dfe2d0839ee85d3779a3ff9b8732760aec6b881b0872e0738dd810`; measured: `{"length_s": 0.76, "channels": 1, "true_peak_dbtp": -5.18, "lufs_i": -18.5, "k_level": -20.0}`

Text / prompt (exact):

```text
Close-up studio recording of a frightened person gasping once in shock: a quick loud sharp inhale through the open mouth, human voice, isolated, dry, no background noise
```

### `Assets/FtfAudio/Audio/Voice/FtfBody_Hmm.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:33:25Z
- settings: voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4301
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `86e79f111c3f572c6ce638efcf6cb33556c3479f09e49ebcacff1e75b74cf69a`, raw file `Tools/elevenlabs/raw/body_hmm_a.wav` (Git LFS)
- processing (2026-12-06T18:34:51Z): `Tools/elevenlabs/process.py body <raw> Assets/FtfAudio/Audio/Voice/FtfBody_Hmm.wav`: mono = mean of channels; trimmed to 0.000-0.420 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); gain +2.48 dB to K-weighted level -20.0 (ungated); write 48 kHz 24-bit WAV
- asset sha256 `4a2101cb94ec7d5b9bc861c41d1e033b1838c2c378da823c3fbdff2706b2f191`; measured: `{"length_s": 0.42, "channels": 1, "true_peak_dbtp": -4.37, "lufs_i": -19.79, "k_level": -20.0}`

Text / prompt (exact):

```text
Hmm.
```

### `Assets/FtfAudio/Audio/Voice/FtfNarr_01.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:32:56Z
- settings: voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4101
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `6af647c77cfe412d0629ad2dd1a9a13bed93897cfddd08c00d73a50dfc1007e3`, raw file `Tools/elevenlabs/raw/narr_01a.wav` (Git LFS)
- processing (2026-12-06T18:34:45Z): `Tools/elevenlabs/process.py narr <raw> Assets/FtfAudio/Audio/Voice/FtfNarr_01.wav`: mono = mean of channels; high-pass 80 Hz 12 dB/oct (Butterworth 2nd order); trimmed to 0.030-4.750 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); gain -1.65 dB (true-peak ceiling -3 dBTP; LUFS-I -23.0 would need -1.00 dB); write 48 kHz 24-bit WAV
- asset sha256 `c40df3f809fd4bcd594a951e841201918405d4333249c8b72fe0a39fd53c02b8`; measured: `{"length_s": 4.72, "channels": 1, "true_peak_dbtp": -3.02, "lufs_i": -23.66, "k_level": -23.83}`

Text / prompt (exact):

```text
The house is quieter than I remember. Just the hum of the fridge, and the clock in the hall.
```

### `Assets/FtfAudio/Audio/Voice/FtfNarr_02.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:32:58Z
- settings: voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4102
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `8779e58876294f6525372739c1a9e69572ac7850115c1542db13ba1600d4f5a7`, raw file `Tools/elevenlabs/raw/narr_02a.wav` (Git LFS)
- processing (2026-12-06T18:34:46Z): `Tools/elevenlabs/process.py narr <raw> Assets/FtfAudio/Audio/Voice/FtfNarr_02.wav`: mono = mean of channels; high-pass 80 Hz 12 dB/oct (Butterworth 2nd order); trimmed to 0.000-3.660 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); gain -0.76 dB (true-peak ceiling -3 dBTP; LUFS-I -23.0 would need -0.74 dB); write 48 kHz 24-bit WAV
- asset sha256 `37344da515b5a4aebf9265c5ae900bf405e8832b31b7925a0171c1947d8b06fc`; measured: `{"length_s": 3.66, "channels": 1, "true_peak_dbtp": -3.02, "lufs_i": -23.03, "k_level": -23.39}`

Text / prompt (exact):

```text
It's getting dark early. I should close the curtains before it gets late.
```

### `Assets/FtfAudio/Audio/Voice/FtfNarr_03.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:33:00Z
- settings: voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4103
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `790d30e690bce597dbc35edf570cf2411f3bf96413ef76773ca261f45eb88a46`, raw file `Tools/elevenlabs/raw/narr_03a.wav` (Git LFS)
- processing (2026-12-06T22:16:07Z): `Tools/elevenlabs/process.py narr <raw> Assets/FtfAudio/Audio/Voice/FtfNarr_03.wav`: mono = mean of channels; high-pass 80 Hz 12 dB/oct (Butterworth 2nd order); trimmed to 0.000-3.530 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); padded with 40 ms / 0 ms of digital silence (the delivery had less than 50 ms lead / tail); gain -1.86 dB to LUFS-I -23.0; write 48 kHz 24-bit WAV
- asset sha256 `5287545af80409200d6659728e53e60f31c38c31e19eec2ebad891ae058d744c`; measured: `{"length_s": 3.57, "channels": 1, "true_peak_dbtp": -3.88, "lufs_i": -23.0, "k_level": -23.34}`

Text / prompt (exact):

```text
Someone left the porch light on again. I'll switch it off before bed.
```

### `Assets/FtfAudio/Audio/Voice/FtfNarr_04.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:33:02Z
- settings: voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4104
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `328bd07fd241e8bbd247dea88c233e0b9216f69b275ac377af136e4fe950d9b8`, raw file `Tools/elevenlabs/raw/narr_04a.wav` (Git LFS)
- processing (2026-12-06T22:16:08Z): `Tools/elevenlabs/process.py narr <raw> Assets/FtfAudio/Audio/Voice/FtfNarr_04.wav`: mono = mean of channels; high-pass 80 Hz 12 dB/oct (Butterworth 2nd order); trimmed to 0.000-2.970 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); padded with 20 ms / 0 ms of digital silence (the delivery had less than 50 ms lead / tail); gain -1.75 dB (true-peak ceiling -3 dBTP; LUFS-I -23.0 would need -1.60 dB); write 48 kHz 24-bit WAV
- asset sha256 `d22f5a918e7c51cf19e34baa10802999fef7cdbe63fa8e0b2f6baf504b04e656`; measured: `{"length_s": 2.99, "channels": 1, "true_peak_dbtp": -3.02, "lufs_i": -23.15, "k_level": -23.43}`

Text / prompt (exact):

```text
Strange. I'm sure I locked the back door earlier this evening.
```

### `Assets/FtfAudio/Audio/Voice/FtfPhone_01.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:33:04Z
- settings: voice id `EXAVITQu4vr4xnSDxMaL`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4201
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `df4b990985ceba5c67beae1ae6de7ca05d480591275aad50cb213288df98d7a8`, raw file `Tools/elevenlabs/raw/phone_01a.wav` (Git LFS)
- processing (2026-12-06T18:34:49Z): `Tools/elevenlabs/process.py phone <raw> Assets/FtfAudio/Audio/Voice/FtfPhone_01.wav`: mono = mean of channels; band limit: soxr VHQ 48 k -> 8 kHz -> 48 kHz; band-pass 300-3400 Hz (Butterworth 4th order, zero phase); trimmed to 0.080-4.550 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); gain -4.51 dB to LUFS-I -23.0; write 48 kHz 24-bit WAV
- asset sha256 `424c73db0b717f803c19b36b9335ce1639798457f123338a576756b870328f5f`; measured: `{"length_s": 4.47, "channels": 1, "true_peak_dbtp": -6.21, "lufs_i": -23.0, "k_level": -23.13}`

Text / prompt (exact):

```text
Hi, it's me. Just checking you got home all right. Call me back when you can, okay?
```

### `Assets/FtfAudio/Audio/Voice/FtfPhone_02.wav`

- product: ElevenLabs TTS, model: `eleven_multilingual_v2`, plan: creator, generation date (UTC): 2026-12-06T18:33:06Z
- settings: voice id `EXAVITQu4vr4xnSDxMaL`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4202
- request: `/v1/text-to-speech/{voice_id}`, output_format pcm_48000 (source 48000 Hz); raw delivery sha256 `582ed316a4fecdb553761057b25b2b6852d9d642eb171a0251d1f22e61dac3f2`, raw file `Tools/elevenlabs/raw/phone_02a.wav` (Git LFS)
- processing (2026-12-06T22:16:09Z): `Tools/elevenlabs/process.py phone <raw> Assets/FtfAudio/Audio/Voice/FtfPhone_02.wav`: mono = mean of channels; band limit: soxr VHQ 48 k -> 8 kHz -> 48 kHz; band-pass 300-3400 Hz (Butterworth 4th order, zero phase); trimmed to 0.000-3.770 s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades); padded with 50 ms / 0 ms of digital silence (the delivery had less than 50 ms lead / tail); gain -4.40 dB to LUFS-I -23.0; write 48 kHz 24-bit WAV
- asset sha256 `e165244acb2f4ee6963ce06bd0b70bdd28abd112a864d359ce7ea6a60aa3f659`; measured: `{"length_s": 3.82, "channels": 1, "true_peak_dbtp": -4.29, "lufs_i": -23.0, "k_level": -23.38}`

Text / prompt (exact):

```text
Hey, sorry to call so late. Did you hear anything strange outside tonight?
```

## Every generation call

All billed calls in order, including candidates that were not kept (the raw deliveries of the takes that were kept are in `Tools/elevenlabs/raw/` (Git LFS, original names, sha256 above); the candidates that were not kept stay outside the repo).

| # | date (UTC) | product | model | settings | kept as | text / prompt |
|---|---|---|---|---|---|---|
| 1 | 2026-12-06T18:26:36Z | Sound Effects | `eleven_text_to_sound_v2` | model id `eleven_text_to_sound_v2`, duration_seconds 5.0, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none) | not kept | Sudden dissonant horror stinger: a sharp metallic impact with a shrill high string cluster screech, instant attack, bright and harsh, no bass boom, then a long natural reverberant decay that fades out to silence over four seconds |
| 2 | 2026-12-06T18:28:46Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | A sudden horror jump scare sting recorded in a large empty hall: one sharp dissonant hit of screeching high violins and a metal clang, clean and undistorted, followed by a long reverb tail that slowly dies away to silence over four seconds |
| 3 | 2026-12-06T18:28:50Z | Sound Effects | `eleven_text_to_sound_v2` | model id `eleven_text_to_sound_v2`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | Single dissonant orchestral stab for a horror scare: shrill high strings and piano cluster struck once, clean recording with headroom, no distortion, no low rumble, long hall reverb decaying smoothly for four seconds into silence |
| 4 | 2026-12-06T18:29:15Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | Horror jump scare hit: a sudden loud crash of a metal sheet struck once, together with a shrill dissonant violin screech, sharp instant attack with no build-up, clean recording without distortion, then a long hall reverb tail decaying to silence over four seconds |
| 5 | 2026-12-06T18:29:19Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_02.wav`, `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_Layered.wav` | Sudden piercing dissonant brass and string stab for a horror jump scare, hits instantly at full volume with no build-up, bright and harsh, no bass, clean and undistorted, then a long natural reverberation fading out over four seconds |
| 6 | 2026-12-06T18:29:35Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_01.wav`, `Assets/FtfAudio/Audio/Stingers/FtfSting_Big_Layered.wav` | Sudden shrill dissonant stab of screeching high violins and a struck metal bell for a horror jump scare, hits instantly at full volume with no build-up, thin and bright with no bass and no brass, clean and undistorted, then a long natural reverberation fading out over four seconds |
| 7 | 2026-12-06T18:30:15Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 4.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | A deep sub-bass impact boom for a horror scare: one sudden low thud like a huge drum struck once in a vast cavern, instant attack, dark with no high frequencies, wide stereo, long low rumbling reverb tail fading slowly to silence over four seconds |
| 8 | 2026-12-06T18:30:24Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 4.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Stingers/FtfSting_LowHit.wav` | One sudden deep sub-bass boom for a horror scare, a single low cinematic impact with instant attack, dark with no high frequencies, wide stereo, followed by a very long slow low rumbling reverb tail in a huge empty space that is still audible after four seconds |
| 9 | 2026-12-06T18:30:34Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 12.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | A soft eerie tonal sting for a horror game: a dissonant string chord swells in from silence over about one second, peaks after a second and a half, then slowly fades away over ten seconds, wide stereo, quiet and unsettling, no percussion, no melody |
| 10 | 2026-12-06T18:30:52Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 12.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Stingers/FtfSting_Soft.wav` | Slow eerie orchestral string swell: one sustained dissonant violin and cello chord that fades in smoothly over one second, holds briefly, then decays slowly into silence over ten seconds, no hits, no percussion, no sudden accents, wide stereo |
| 11 | 2026-12-06T18:31:09Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 2.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Stingers/FtfEvent_WindowKnock.wav` | Three firm knuckle knocks on a single glass window pane, sharp and close, equally loud, in a quiet house, dry, no voices, no music |
| 12 | 2026-12-06T18:31:12Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | A window pane shattering in a quiet room: the glass breaks suddenly with a sharp crash, then shards and small debris fall and tinkle onto a wooden floor and settle over several seconds, no voices, no music |
| 13 | 2026-12-06T18:31:44Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Stingers/FtfEvent_GlassBreak.wav` | A glass window pane is smashed in one instant hit: an abrupt sharp shatter with no build-up, then broken shards and fine glass debris rain down onto a wooden floor and settle slowly over four seconds, close, quiet room, no voices, no music |
| 14 | 2026-12-06T18:32:10Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 8.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | A dog barking far away outdoors on a calm suburban evening, a few distant barks echoing faintly across the neighbourhood with pauses between them, quiet and remote, no other sounds |
| 15 | 2026-12-06T18:32:13Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 1.5, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/UI/FtfUI_Notification.wav` | A soft short modern smartphone message notification: one gentle rounded two-tone chime, warm, quiet and clean, no voice |
| 16 | 2026-12-06T18:32:32Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 8.0, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Ambience/FtfDog_Distant_01.wav` | A single dog barking in the far distance outdoors in the evening, three or four faint distant barks with silent pauses between them, heard from inside a quiet house, no wind, no insects, no birds, no traffic |
| 17 | 2026-12-06T18:32:56Z | TTS | `eleven_multilingual_v2` | voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4101 | `Assets/FtfAudio/Audio/Voice/FtfNarr_01.wav` | The house is quieter than I remember. Just the hum of the fridge, and the clock in the hall. |
| 18 | 2026-12-06T18:32:58Z | TTS | `eleven_multilingual_v2` | voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4102 | `Assets/FtfAudio/Audio/Voice/FtfNarr_02.wav` | It's getting dark early. I should close the curtains before it gets late. |
| 19 | 2026-12-06T18:33:00Z | TTS | `eleven_multilingual_v2` | voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4103 | `Assets/FtfAudio/Audio/Voice/FtfNarr_03.wav` | Someone left the porch light on again. I'll switch it off before bed. |
| 20 | 2026-12-06T18:33:02Z | TTS | `eleven_multilingual_v2` | voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4104 | `Assets/FtfAudio/Audio/Voice/FtfNarr_04.wav` | Strange. I'm sure I locked the back door earlier this evening. |
| 21 | 2026-12-06T18:33:04Z | TTS | `eleven_multilingual_v2` | voice id `EXAVITQu4vr4xnSDxMaL`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4201 | `Assets/FtfAudio/Audio/Voice/FtfPhone_01.wav` | Hi, it's me. Just checking you got home all right. Call me back when you can, okay? |
| 22 | 2026-12-06T18:33:06Z | TTS | `eleven_multilingual_v2` | voice id `EXAVITQu4vr4xnSDxMaL`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4202 | `Assets/FtfAudio/Audio/Voice/FtfPhone_02.wav` | Hey, sorry to call so late. Did you hear anything strange outside tonight? |
| 23 | 2026-12-06T18:33:25Z | TTS | `eleven_multilingual_v2` | voice id `SAz9YHcvj6GT2YYXdXww`, model id `eleven_multilingual_v2`, stability 0.6, similarity_boost 0.75, style 0.0, speed 0.95, use_speaker_boost True, seed 4301 | `Assets/FtfAudio/Audio/Voice/FtfBody_Hmm.wav` | Hmm. |
| 24 | 2026-12-06T18:33:28Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 1.5, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Voice/FtfBody_Breath.wav` | One slow nervous breath of an adult person, a single inhale and exhale through the mouth, very close microphone, dry quiet room, no other sounds |
| 25 | 2026-12-06T18:33:31Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 1.0, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none) | not kept | An adult person's sudden short startled gasp, one sharp intake of breath, very close microphone, dry quiet room, no other sounds |
| 26 | 2026-12-06T18:33:55Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 1.0, prompt_influence 0.6, loop False, seed none (the Sound Effects API takes none) | `Assets/FtfAudio/Audio/Voice/FtfBody_Gasp.wav` | Close-up studio recording of a frightened person gasping once in shock: a quick loud sharp inhale through the open mouth, human voice, isolated, dry, no background noise |
| 27 | 2026-12-06T18:40:47Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | Sudden sharp dissonant metallic impact, bright, instant attack, a single hard strike on a large steel plate with a shrill metallic ring, no music, no build-up, no bass, clean and undistorted, long natural decaying reverb tail fading out over four seconds |
| 28 | 2026-12-06T18:40:58Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | Sudden sharp dissonant hit for a horror jump scare: a heavy metal pipe struck once together with a screeching dissonant violin cluster, percussive instant attack, no build-up, no music, no deep bass, warm mid-range rather than hissy, clean and undistorted, long natural decaying reverb tail fading out over four seconds |
| 29 | 2026-12-06T18:41:09Z | Sound Effects | `eleven_text_to_sound_v3` | model id `eleven_text_to_sound_v3`, duration_seconds 5.0, prompt_influence 0.5, loop False, seed none (the Sound Effects API takes none) | not kept | Sudden sharp dissonant metallic clang, like a heavy hammer striking a large cast-iron bell once, percussive instant attack, no build-up, no music, mid-range tone without hiss or sizzle and without deep bass, clean and undistorted, long natural ringing decay fading out over four seconds |
