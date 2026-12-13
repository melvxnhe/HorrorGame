# Town audio: sourcing and licence evidence (phase T)

Sourcer report for `Design/TownAudio/PLAN.md` (row "Sourcer / licensing"). Searched 2026-12-13. The raw files are in
`Tools/town_audio/raw/` (one file per recording, untouched bytes as downloaded); `Tools/town_audio/raw/SOURCES.json` holds the same
data machine-readably (plus sha256, sha1, codec, byte size) and `Tools/town_audio/raw/fetch.sh` re-downloads exactly these files
and checks their sha256. Nothing here has been processed; nothing from the raw folder was ever executed.

## Licence rules applied

- CC0 / public domain first, then CC BY (any version, attribution required). No NC, ND, Sampling+, unclear licences, or anything
  ripped from games, films, YouTube or commercial libraries. CC BY-SA was not downloaded (only listed as last-resort leads below).
- Licence read on each file's own page (Freesound sound page, Commons file page incl. wikitext, iNaturalist sound record
  `license_code`). Multi-licensed Commons files: the CC BY option was chosen and is the one recorded.
- iNaturalist: only observations of quality grade "research" (species confirmed by the community) and sounds with
  `license_code` = `cc-by` (iNaturalist's CC BY is version 4.0; the required credit is the attribution string
  "(c) NAME, some rights reserved (CC BY)", copied into SOURCES.json `download_note`). No CC0 cicada sounds were found there.

## How the files were obtained

- **Wikimedia Commons**: original files from `upload.wikimedia.org`, no account. Commons throttles shared IPs hard
  (HTTP 429, `Retry-After: 600`), so `fetch.sh` waits between Commons files and retries with a long delay.
- **iNaturalist**: the original uploaded sound files from `static.inaturalist.org`, no account.
- **Freesound**: originals need a login, so these are the **HQ previews** (`cdn.freesound.org/previews/..-hq.ogg`, Ogg Vorbis
  about 190 kbps, same sample rate as the original, downloadable without an account). The licence of the sound covers the
  preview. The original format of each Freesound sound is in SOURCES.json `download_note`; if the sound designer wants an
  original (e.g. the 96 kHz / 24-bit masters), a human with a free Freesound account can download it from the page link.
- **xeno-canto**: has no Japanese cicada recordings (search for Tanna japonensis returns nothing; its API v2 is retired, v3 needs
  a key). Not used.

## Quality notes method

I cannot listen. "Audible" notes come from the uploader's description plus a spectrogram of the first 60 s of every file
(rendered with ffmpeg `showspectrumpic`) and measured numbers: integrated loudness (ffmpeg `ebur128`), and the share of
energy below 250 Hz (traffic / wind / handling indicator), 250 Hz-2 kHz (speech / engines), 2-12 kHz (cicadas). Species IDs are
the uploader's (Commons, Freesound) or community-confirmed (iNaturalist research grade); the spectrograms were checked for the
expected pattern (higurashi: harmonic stack at ~2.2/4.4 kHz in repeating phrases; aburazemi: broadband sizzle; minminzemi:
pulse trains at ~4-5 kHz; niiniizemi: continuous buzz at ~8 kHz; bells: fundamental below ~120 Hz with slow beating).
The sound designer should confirm by ear.

## First picks (summary)

| Kind | First pick | Licence | Length | Why |
|---|---|---|---|---|
| Higurashi | `higurashi_inaturalist_2077609.m4a`, Yoshihiro Tokue, Katsuura (Chiba) dawn | CC BY 4.0 | 70.2 s | Cleanest higurashi file: several individuals, clear phrases, almost no low-frequency noise, no voices. Alternative `higurashi_commons_16466424.ogg` (Σ64, 96 s) is longer but has strong rumble below 250 Hz. |
| Aburazemi | `aburazemi_inaturalist_1804904.mp3`, Timur Kalininsky, Sendai | CC BY 4.0 | 23.6 s | One close aburazemi, loud and clean, MP3 320 kbps; short, so it needs crossfade looping. The longer Commons take (ISAKA Yoji, 93 s, camera recording) is pending, see below. |
| Minminzemi | `minminzemi_commons_294285.ogg`, Fg2 | Public domain | 32.5 s | Only PD/CC0 species recording found; close, clear phrases, mono. Alternative `minminzemi_commons_20726207.ogg` (Σ64, 86 s, very clean low end, full song build-up). |
| Tsukutsukuboshi | `tsukutsukuboshi_inaturalist_1205611.mp3`, Timur Kalininsky, Shichigahama (Miyagi) | CC BY 4.0 | 67.3 s | Close, repeated full song cycles, clean low end. The three Σ64 Commons takes (36-62 s) are pending and may be better. |
| Niiniizemi | `niiniizemi_inaturalist_1544900.m4a`, IMORI MIHO, Tama (Tokyo) | CC BY 4.0 | 50.8 s | Longest clear niinii buzz downloaded; very quiet (-51 LUFS) and needs a high-pass. `niiniizemi_inaturalist_1544629.wav` (20 s) is louder and steadier. The Σ64 Commons take (37.5 s) is pending and is the likely better pick. |
| Mixed chorus | `chorus_freesound_79086.ogg`, markystar, Hie Jinja (Akasaka, Tokyo) | CC0 1.0 | 140.0 s | CC0, long, dense and steady, little low end, no voices noted. For an evening version: `chorus_freesound_320519.ogg` (xserra, Tokyo park evening, CC BY 4.0). For a street bed with cars: `chorus_freesound_244645.ogg` (Tasshi, CC0). |
| Temple bell | `bell_freesound_397352.ogg`, Vurca, bonsho at Hida no Sato (Takayama), outdoors | CC0 1.0 | 29.5 s | CC0, one strike outdoors, long decay with the bonsho beating; the tail is cut at 29.5 s (fade or extend) and the strike may clip. Cleanest alternative: `bell_freesound_843521.ogg` (Echograin, Zojo-ji, CC BY 4.0). Distance reference: `bell_freesound_514135.ogg` (CC0, Zenkoji bells far off at dawn). |
| Municipal evening chime | none | - | - | No CC0/PD outdoor recording with a melody I could name; see "Could not find". |

None of the species recordings is from Iwatsuki itself. The nearest: minminzemi from Kuki, Saitama (11 s, `minminzemi_inaturalist_806191.mp3`);
the Tama / Hachioji (western Tokyo) iNaturalist files; the Σ64 and ISAKA Yoji files from Kawasaki.

## Files per kind

Columns: Pick, file in `Tools/town_audio/raw/`, title on the source page, author, licence (linked to the licence text), length,
sample rate / channels as measured on the downloaded file, source page, direct download URL, what is audible. Rows marked
NOT DOWNLOADED are Commons files that the Commons throttle blocked (see "Pending"); their length is the one Commons states.

### Higurashi ヒグラシ (Tanna japonensis)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| **FIRST PICK** | `higurashi_inaturalist_2077609.m4a` | Tanna japonensis (research grade), observation 382684717, sound 2077609 | Yoshihiro Tokue (tokue) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 70.2 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/382684717) | [file](https://static.inaturalist.org/sounds/2077609.m4a) | Katsuura, Chiba, 2026-07-19 04:12 (dawn chorus). Several higurashi overlapping, clear 'kana-kana' phrases with harmonics at ~2.2/4.4/6.6/8.8 kHz; very little low-frequency noise (<250 Hz share -20 dB); no speech or traffic visible in the spectrogram; AAC, band-limited ~16 kHz. |
| alternative | `higurashi_commons_16466424.ogg` | Tanna japonensis v01.ogg | Σ64 (Commons user) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 96.3 s | 44100 Hz / 2 | [page](https://commons.wikimedia.org/wiki/File:Tanna_japonensis_v01.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/3/3b/Tanna_japonensis_v01.ogg) | Asao Ward, Kawasaki, 2011-07-17. Clean higurashi phrases repeating every ~6-7 s over 96 s (one or two individuals); strong low-frequency rumble (wind or distant traffic, <250 Hz carries ~40% of the energy) that a high-pass at ~1 kHz removes; Vorbis band-limited ~12 kHz; no speech visible. |
| backup only (low fidelity) | `higurashi_commons_1015861.ogg` | Higurashi 06c5856.ogg | ISAKA Yoji (Commons user Cory) | [CC BY 2.1 JP (file is multi-licensed CC BY 2.1 JP / GFDL / BSD; CC BY 2.1 JP chosen)](https://creativecommons.org/licenses/by/2.1/jp/deed.en) | 49.1 s | 7812 Hz / 1 | [page](https://commons.wikimedia.org/wiki/File:Higurashi_06c5856.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/b/b5/Higurashi_06c5856.ogg) | Higashitakane forest park, Kawasaki, 2006-08-01. Mono, 7.8 kHz sample rate: only the ~2.1 kHz lowest band survives, the 4+ kHz part of the call is missing. Author notes car noise, wind and a little talking at the start. |
| weak | `higurashi_inaturalist_1190790.wav` | Tanna japonensis (research grade), observation 239156137, sound 1190790 | WATANABE Hitoshi 渡辺仁 (tbc_watanabe) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 25.7 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/239156137) | [file](https://static.inaturalist.org/sounds/1190790.wav) | Tama, Tokyo, 2024-08-31 16:10. Distant higurashi under a dense broadband chorus / hiss (energy flat up to 20 kHz), probably other cicadas; 25.7 s. |

### Aburazemi アブラゼミ (Graptopsaltria nigrofuscata)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| **FIRST PICK** | `aburazemi_inaturalist_1804904.mp3` | Graptopsaltria nigrofuscata (research grade), observation 342841041, sound 1804904 | Timur Kalininsky (timur_kalininsky) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 23.6 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/342841041) | [file](https://static.inaturalist.org/sounds/1804904.mp3) | Aoba Ward, Sendai, 2021-08-15 14:35. One aburazemi very close: loud broadband 'jiii' sizzle 3-17 kHz, ending in the pulsed phrase; clean low end (<250 Hz -33 dB); no speech; MP3 320 kbps; 23.6 s (the iNaturalist file is shorter than its size suggested). |
| weak | `aburazemi_inaturalist_1196950.wav` | Graptopsaltria nigrofuscata (research grade), observation 240692634, sound 1196950 | WATANABE Hitoshi 渡辺仁 (tbc_watanabe) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 25.6 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/240692634) | [file](https://static.inaturalist.org/sounds/1196950.wav) | Tama, Tokyo, 2024-09-09 12:14. Quiet (-42 LUFS), distant; broad hiss/other insects 12-16 kHz; 25.6 s. |
| pending: likely first pick once fetched | `aburazemi_commons_2869239.ogg` (NOT DOWNLOADED) | Aburazemi 07z7315.ogg | ISAKA Yoji (Commons user Cory) | [CC BY 2.1 JP (file is multi-licensed CC BY 2.1 JP / GFDL / BSD; CC BY 2.1 JP chosen)](https://creativecommons.org/licenses/by/2.1/jp/deed.en) | 92.9 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Aburazemi_07z7315.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/d/d2/Aburazemi_07z7315.ogg) | Higashitakane forest park, Kawasaki, 2007-08-21; recorded with a FinePix camera's movie mode (expect limited fidelity); 92.9 s per Commons. Not measured (not downloaded). |
| pending (video, 13.8 MB) | `aburazemi_commons_51114348.webm` (NOT DOWNLOADED) | Large brown cicada (Graptopsaltria nigrofuscata) in Tokyo.webm | The Nature Box | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | 56.2 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Large_brown_cicada_(Graptopsaltria_nigrofuscata)_in_Tokyo.webm) | [file](https://upload.wikimedia.org/wikipedia/commons/6/61/Large_brown_cicada_%28Graptopsaltria_nigrofuscata%29_in_Tokyo.webm) | Kitanomaru Park, Chiyoda, Tokyo, 2016-09-04; video of a calling aburazemi, 56 s per Commons; audio track has to be extracted. Not measured (not downloaded). |

### Minminzemi ミンミンゼミ (Hyalessa maculaticollis)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| **FIRST PICK** | `minminzemi_commons_294285.ogg` | Musi.ogg | Fg2 (Commons/ja.wikipedia user; released into the public domain, {{PD-user\|Fg2}}) | [Public domain (PD-user: released by the author)](https://commons.wikimedia.org/wiki/Template:PD-user) | 32.5 s | 44100 Hz / 1 | [page](https://commons.wikimedia.org/wiki/File:Musi.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/3/36/Musi.ogg) | Japan (place not given). One minminzemi close and loud: clear repeated 'min-min-min-miin' phrases (main energy ~4-5 kHz), full band; some low-frequency noise (<250 Hz -17 dB); no speech visible; mono, 32.5 s. Public domain. |
| alternative (longer) | `minminzemi_commons_20726207.ogg` | Hyalessa maculaticollis v01.ogg | Σ64 (Commons user) | [CC BY 3.0 (file page also offers GFDL)](https://creativecommons.org/licenses/by/3.0/) | 85.9 s | 44100 Hz / 2 | [page](https://commons.wikimedia.org/wiki/File:Hyalessa_maculaticollis_v01.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/9/9b/Hyalessa_maculaticollis_v01.ogg) | Japan, 2012-08-10. One minminzemi building a full song over 86 s (pulse train accelerating to the 'miiin' climax), very clean low end (<250 Hz -33 dB); Vorbis band-limited ~15.5 kHz; no speech visible. |
| short reference (Saitama) | `minminzemi_inaturalist_806191.mp3` | Hyalessa maculaticollis (research grade), observation 181698384, sound 806191 | Takaaki Hattori (genjitsu) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 11.2 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/181698384) | [file](https://static.inaturalist.org/sounds/806191.mp3) | Washimiya, Kuki, Saitama, 2023-09-02 09:57. Minminzemi phrases with another cicada band at 8-9 kHz behind; only 11.2 s. |
| weak | `minminzemi_inaturalist_46802.mp3` | Hyalessa maculaticollis (research grade), observation 32408563, sound 46802 | Takaaki Hattori (genjitsu) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 35.3 s | 44100 Hz / 1 | [page](https://www.inaturalist.org/observations/32408563) | [file](https://static.inaturalist.org/sounds/46802.mp3) | Seto, Aichi, 2019-09-07 07:20. Faint distant minminzemi (-41 LUFS), mono, background noise; 35.3 s. |
| pending alternative | `minminzemi_commons_20726215.ogg` (NOT DOWNLOADED) | Hyalessa maculaticollis v02.ogg | Σ64 (Commons user) | [CC BY 3.0 (file page also offers GFDL)](https://creativecommons.org/licenses/by/3.0/) | 85.1 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Hyalessa_maculaticollis_v02.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/2/22/Hyalessa_maculaticollis_v02.ogg) | Japan, 2012-08-19; second minminzemi song by the same recordist as v01, 85 s per Commons. Not measured. |

### Tsukutsukuboshi ツクツクボウシ (Meimuna opalifera)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| **FIRST PICK** | `tsukutsukuboshi_inaturalist_1205611.mp3` | Meimuna opalifera (research grade), observation 242775973, sound 1205611 | Timur Kalininsky (timur_kalininsky) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 67.3 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/242775973) | [file](https://static.inaturalist.org/sounds/1205611.mp3) | Shichigahama, Miyagi, 2024-09-12 12:48. Close tsukutsukuboshi: repeated song cycles (dense pulse series with phrase changes visible around 25 s and 40 s) over 67 s; clean low end; MP3 320 kbps; no speech visible. |
| weak | `tsukutsukuboshi_inaturalist_2156747.m4a` | Meimuna opalifera (research grade), observation 399714122, sound 2156747 | Yoshihiro Tokue (tokue) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 55.1 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/399714122) | [file](https://static.inaturalist.org/sounds/2156747.m4a) | Utsunomiya, Tochigi, 2026-09-13 08:22. Faint song under low-frequency noise (traffic/wind dominant, <250 Hz ~ -1 dB); 55 s. |
| pending alternative | `tsukutsukuboshi_commons_16551813.ogg` (NOT DOWNLOADED) | Meimuna opalifera v01.ogg | Σ64 (Commons user) | [CC BY 3.0 (file page also offers GFDL)](https://creativecommons.org/licenses/by/3.0/) | 39.1 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Meimuna_opalifera_v01.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/3/3a/Meimuna_opalifera_v01.ogg) | Japan, 2011-09-18; tsukutsukuboshi song, 39 s per Commons. Not measured. |
| pending alternative | `tsukutsukuboshi_commons_16551814.ogg` (NOT DOWNLOADED) | Meimuna opalifera v02.ogg | Σ64 (Commons user) | [CC BY 3.0 (file page also offers GFDL)](https://creativecommons.org/licenses/by/3.0/) | 36.2 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Meimuna_opalifera_v02.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/e/e5/Meimuna_opalifera_v02.ogg) | Japan, 2011-09-18; tsukutsukuboshi song, 36 s per Commons. Not measured. |
| pending: candidate first pick (longest Commons take) | `tsukutsukuboshi_commons_16551840.ogg` (NOT DOWNLOADED) | Meimuna opalifera v03.ogg | Σ64 (Commons user) | [CC BY 3.0 (file page also offers GFDL)](https://creativecommons.org/licenses/by/3.0/) | 61.9 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Meimuna_opalifera_v03.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/8/8b/Meimuna_opalifera_v03.ogg) | Japan, 2011-09-18; tsukutsukuboshi song, 62 s per Commons. Not measured. |

### Niiniizemi ニイニイゼミ (Platypleura kaempferi)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| alternative | `niiniizemi_inaturalist_1544629.wav` | Platypleura kaempferi (research grade), observation 293262504, sound 1544629 | WATANABE Hitoshi 渡辺仁 (tbc_watanabe) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 20.0 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/293262504) | [file](https://static.inaturalist.org/sounds/1544629.wav) | Suwa shrine, Hachioji, Tokyo, 2025-06-28. Strong steady niinii buzz around 8 kHz; level jumps at ~1 s and ~16 s (recorder or edit); 20 s. |
| alternative | `niiniizemi_inaturalist_1544900.m4a` | Platypleura kaempferi (research grade), observation 293320827, sound 1544900 | IMORI MIHO (imori_miho) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 50.8 s | 44100 Hz / 1 | [page](https://www.inaturalist.org/observations/293320827) | [file](https://static.inaturalist.org/sounds/1544900.m4a) | Tama area, Tokyo, 2025-06-28 16:01. Clear continuous niinii buzz (7-10 kHz) in long phrases over 51 s; very quiet (-51 LUFS, needs gain), low-frequency rumble to filter; some other pulses at 4-6 kHz around 17 s; mono. |
| weak | `niiniizemi_inaturalist_1544132.wav` | Platypleura kaempferi (research grade), observation 293179641, sound 1544132 | WATANABE Hitoshi 渡辺仁 (tbc_watanabe) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 23.2 s | 44100 Hz / 2 | [page](https://www.inaturalist.org/observations/293179641) | [file](https://static.inaturalist.org/sounds/1544132.wav) | Tama, Tokyo, 2025-06-27. Faint call, handling clicks around 10-16 s, low-frequency dominant; 23 s. |
| pending: candidate first pick | `niiniizemi_commons_16466629.ogg` (NOT DOWNLOADED) | Platypleura kaempferi v01.ogg | Σ64 (Commons user) | [CC BY 3.0 (file page also offers GFDL)](https://creativecommons.org/licenses/by/3.0/) | 37.5 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:Platypleura_kaempferi_v01.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/d/d6/Platypleura_kaempferi_v01.ogg) | Japan, 2011-07-13; niiniizemi song, 37.5 s per Commons (same recordist as the higurashi/minmin/tsukutsuku files). Not measured. |

### Mixed Japanese summer cicada chorus (town / park)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| **FIRST PICK (mixed chorus)** | `chorus_freesound_79086.ogg` | AkasakaHieJinjaCicadas_4mics.wav | markystar | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 140.0 s | 44100 Hz / 2 | [page](https://freesound.org/people/markystar/sounds/79086/) | [file](https://cdn.freesound.org/previews/79/79086_384438-hq.ogg) | Hie Jinja shrine grounds, Akasaka, Tokyo. Dense mixed cicada chorus, steady over 140 s, little low-frequency noise; author mixed 4 mics and ran a compressor/limiter; no speech noted. |
| town street bed (CC0) | `chorus_freesound_244645.ogg` | 20140813hachimanyama_residential.mp3 | Tasshi | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 64.4 s | 44100 Hz / 1 | [page](https://freesound.org/people/Tasshi/sounds/244645/) | [file](https://cdn.freesound.org/previews/244/244645_2898499-hq.ogg) | Residential street, Hachimanyama, Tokyo, 2014-08-13 daytime (iPhone). Cicadas behind passing cars and a bicycle; quiet (-43 LUFS), mono; 64 s. |
| alternative (CC0) | `chorus_freesound_670520.ogg` | Cicadas in Japanese Park 20210826_132934.m4a | gaijinbuzz | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 43.0 s | 48000 Hz / 2 | [page](https://freesound.org/people/gaijinbuzz/sounds/670520/) | [file](https://cdn.freesound.org/previews/670/670520_12855464-hq.ogg) | Park in Japan, 2021-08-26 13:29 (phone recording). Dense chorus 4-16 kHz, almost no low-frequency noise; 43 s. |
| alternative (evening, CC BY) | `chorus_freesound_320519.ogg` | Tokyo-cicadas.wav | xserra | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 138.7 s | 44100 Hz / 2 | [page](https://freesound.org/people/xserra/sounds/320519/) | [file](https://cdn.freesound.org/previews/320/320519_43-hq.ogg) | Tokyo park, evening, 2013-08-18. Very loud dense chorus (-12 LUFS), wide band; no speech noted; 139 s. |
| alternative (CC BY) | `chorus_freesound_400179.ogg` | Summer Cicada | harrietniamh | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 50.5 s | 48000 Hz / 2 | [page](https://freesound.org/people/harrietniamh/sounds/400179/) | [file](https://cdn.freesound.org/previews/400/400179_4061049-hq.ogg) | Park in Tokyo, summer (Zoom H4n). Dense chorus, some low-frequency noise; 50 s. |
| alternative (long, CC BY) | `chorus_freesound_817737.ogg` | Cicadas in Nakameguro, Tokyo | naotokui | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 388.2 s | 96000 Hz / 2 | [page](https://freesound.org/people/naotokui/sounds/817737/) | [file](https://cdn.freesound.org/previews/817/817737_16419027-hq.ogg) | Meguro River, Nakameguro, Tokyo, from an office window. Very loud cicadas, distant traffic; 388 s. |
| weak | `chorus_freesound_483360.ogg` | Tokyo_Cicada.wav | sound pro | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 23.1 s | 48000 Hz / 2 | [page](https://freesound.org/people/sound%20pro/sounds/483360/) | [file](https://cdn.freesound.org/previews/483/483360_1368223-hq.ogg) | Tokyo, summer afternoon. Original is 6-channel 24-bit; the preview is a stereo downmix; quiet, low-frequency heavy (traffic/wind); 23 s. |
| not cicada chorus | `chorus_freesound_59903.ogg` | cicada.mp3 | matt1980 | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 61.1 s | 44100 Hz / 2 | [page](https://freesound.org/people/matt1980/sounds/59903/) | [file](https://cdn.freesound.org/previews/59/59903_60980-hq.ogg) | Outside Zaim art lab, Yokohama, after dusk. Dominated by one steady tone at ~5.5 kHz (one insect, not a higurashi pattern); 61 s. Kept only as a dusk reference. |

### Large bronze temple bell 梵鐘 (bonshō)

| Pick | File | Title | Author | Licence | Length | SR / ch | Page | Direct download | Audible (one line) |
|---|---|---|---|---|---|---|---|---|---|
| **FIRST PICK** | `bell_freesound_397352.ogg` | Montbell (Bonshō) von Japan | Vurca | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 29.5 s | 48000 Hz / 2 | [page](https://freesound.org/people/Vurca/sounds/397352/) | [file](https://cdn.freesound.org/previews/397/397352_3200265-hq.ogg) | Bonsho at Hida no Sato open-air village near Takayama, 2017-03. One strike, outdoors, long decay with the typical slow beating (~1.9 s) and fundamental below 120 Hz; still sounding when the file ends at 29.5 s (tail needs a fade); author mentions a tourist noise in the take (low-level broadband noise visible); decoded preview peaks at +1 dBFS (possible clipping in the strike). |
| alternative (cleanest) | `bell_freesound_843521.ogg` | BELLLrg_Temple_Japan_Tokyo_Zojo_Ji_Bell_Tower_VerdiMic_260101 | Echograin | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 32.3 s | 96000 Hz / 2 | [page](https://freesound.org/people/Echograin/sounds/843521/) | [file](https://cdn.freesound.org/previews/843/843521_275155-hq.ogg) | Zojo-ji bell tower, Tokyo (96 kHz original). One strike, very clean long decay with ~3.7 s beating over 32 s; no voices visible. |
| alternative | `bell_freesound_259997.ogg` | Large Hiroshima Peace Bell | SDLx | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 43.5 s | 96000 Hz / 2 | [page](https://freesound.org/people/SDLx/sounds/259997/) | [file](https://cdn.freesound.org/previews/259/259997_788333-hq.ogg) | Largest Hiroshima Peace Memorial Park peace bell, 2014-01. One strike, 43.5 s decay; decoded preview peaks at +1.5 dBFS (strike may be clipped). |
| alternative (two strikes) | `bell_freesound_462757.ogg` | 20180528 - Raigo-in temple bell.wav | LG | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 73.3 s | 48000 Hz / 2 | [page](https://freesound.org/people/LG/sounds/462757/) | [file](https://cdn.freesound.org/previews/462/462757_36188-hq.ogg) | Raigo-in temple, Ohara (Kyoto). Two strikes (0 s and ~40 s) of a smaller bell (faster beating), each ~40 s decay; 73 s. |
| alternative (CC0, short) | `bell_freesound_25822.ogg` | peace_bell_hiroshima.wav | Heigh-hoo | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 7.0 s | 44100 Hz / 2 | [page](https://freesound.org/people/Heigh-hoo/sounds/25822/) | [file](https://cdn.freesound.org/previews/25/25822_21830-hq.ogg) | Hiroshima Peace Memorial Park peace bell, 2006-10, a visitor rings it once; people walking around; the file stops after 7 s, so most of the decay is missing. (Same recording is on Commons as an original WAV: commons.wikimedia.org/wiki/File:25822_heigh-hoo_peace-bell-hiroshima.wav.) |
| distance reference | `bell_freesound_514135.ogg` | zenkojibells_norm.wav | earthmonkey1 | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 364.8 s | 44100 Hz / 2 | [page](https://freesound.org/people/earthmonkey1/sounds/514135/) | [file](https://cdn.freesound.org/previews/514/514135_976024-hq.ogg) | Sakaori, Yamanashi, about 6 AM, 2017-03. Rural ambience and birdsong; Zenkoji temple bells faint in the distance from ~1:30; 6 min. Useful as a reference for how a bell sounds far away, not as a clean one-shot. |
| backup (low fidelity) | `bell_commons_757740.ogg` | Bonsyou5599.ogg | Jnn (Commons user) | [CC BY 2.1 JP (file is multi-licensed CC BY 2.1 JP / CC BY-SA 1.0-4.0 / GFDL / FAL; CC BY 2.1 JP chosen)](https://creativecommons.org/licenses/by/2.1/jp/deed.en) | 29.9 s | 11024 Hz / 1 | [page](https://commons.wikimedia.org/wiki/File:Bonsyou5599.ogg) | [file](https://upload.wikimedia.org/wikipedia/commons/3/33/Bonsyou5599.ogg) | Chomei-ji, Omihachiman, Shiga, 2006. One strike at ~1.5 s, 30 s decay; mono 11 kHz (dull), handling/voice noise around 14-18 s. |
| pending (original WAV of bell_freesound_25822) | `bell_commons_117896019.wav` (NOT DOWNLOADED) | 25822 heigh-hoo peace-bell-hiroshima.wav | Heigh-hoo (Freesound user; Commons copy of freesound.org/s/25822) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | 7.0 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:25822_heigh-hoo_peace-bell-hiroshima.wav) | [file](https://upload.wikimedia.org/wikipedia/commons/4/42/25822_heigh-hoo_peace-bell-hiroshima.wav) | Original 44.1 kHz / 16-bit WAV of the Hiroshima peace bell take that is already here as a Freesound preview; 7 s. |
| pending alternative (video) | `bell_commons_171567796.webm` (NOT DOWNLOADED) | 岡寺の梵鐘（奈良・明日香村、2025年8月撮影）.webm | Shironsilentpond (Commons user) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 10.8 s (Commons) | not measured | [page](https://commons.wikimedia.org/wiki/File:%E5%B2%A1%E5%AF%BA%E3%81%AE%E6%A2%B5%E9%90%98%EF%BC%88%E5%A5%88%E8%89%AF%E3%83%BB%E6%98%8E%E6%97%A5%E9%A6%99%E6%9D%91%E3%80%812025%E5%B9%B48%E6%9C%88%E6%92%AE%E5%BD%B1%EF%BC%89.webm) | [file](https://upload.wikimedia.org/wikipedia/commons/3/34/%E5%B2%A1%E5%AF%BA%E3%81%AE%E6%A2%B5%E9%90%98%EF%BC%88%E5%A5%88%E8%89%AF%E3%83%BB%E6%98%8E%E6%97%A5%E9%A6%99%E6%9D%91%E3%80%812025%E5%B9%B48%E6%9C%88%E6%92%AE%E5%BD%B1%EF%BC%89.webm) | Okadera (Ryugai-ji), Asuka, Nara, 2025-08-03; a visitor rings the bonsho (inscription 1808); 10.8 s video, so the decay is cut short. Not measured. |

## Pending (found and licence-checked, not downloaded)

`upload.wikimedia.org` answered every request with HTTP 429 (`Retry-After: 600`, "too many requests" for the shared egress IP)
for more than 45 minutes after the first five Commons files came through, so the nine Commons files marked NOT DOWNLOADED above are
listed in `SOURCES.json` with `"downloaded": false`, the sha1 Commons publishes, and no measured values. `bash Tools/town_audio/raw/fetch.sh --pending`
downloads them (slowly, with retries) and checks them against that sha1; after that, add their sha256 / sr / channels to SOURCES.json
and let the sound designer re-judge the picks for aburazemi, tsukutsukuboshi and niiniizemi (the Σ64 takes are the same recordist
as the good higurashi and minminzemi files).

## Could not find

- **Municipal evening chime (防災行政無線, "yuyake koyake")**: no CC0 or public-domain *outdoor* recording with a melody I could
  name. Nothing downloaded. Leads, all rejected for this use:
  - Freesound 812140 "Hatoyama Chime 4:55pm" (mateo2322, CC0, 57.5 s, mono m4a, Hatoyama, Saitama): CC0 and outdoors, but the
    page does not name the melody and I could not confirm it from the web, so per the brief it was not downloaded. If the
    researcher can name Hatoyama's 16:55 melody, it can be fetched from https://freesound.org/people/mateo2322/sounds/812140/ .
  - Freesound 818324 "Late afternoon in Tsuki Park, Saitama City, Japan" (somewhereinjp, CC BY 4.0, 22.5 min, ORTF, 2025): the
    author says the five o'clock neighbourhood PA music is audible at about 5:30 into the file, in Saitama City (geotag
    35.8535, 139.6567, Urawa). Not CC0, so not downloaded for the chime; a useful *listening reference* for how the Saitama City
    chime carries outdoors (crows, children, vehicles also audible): https://freesound.org/people/somewhereinjp/sounds/818324/
  - Commons "Melody chime of Funabashi city at 1630.opus" (tagged public domain as a municipal work, PD-Japan-exempt): it is the
    city's source file, not an outdoor recording; melody "Nanatsu no ko"; the PD claim for a sound recording is doubtful. Not downloaded.
  - Commons "防災行政無線チャイム 岐阜県揖斐郡大野町 18 00 新音源「夕焼け小焼け」.webm" (CC BY 4.0): credited source is a YouTube
    channel, so it is a YouTube rip, and not CC0. Rejected.
  - Commons "Emergency broadcast in ... .opus" files (Uenohara, Kiho, Mihama, Tsu): spoken announcements, not melodies.
- **Higurashi at true dusk in a town**: the files are forest/park or dawn takes; no CC0 higurashi exists on Freesound or Commons.
- **CC0 species recordings**: apart from the PD minminzemi, every species-identified Japanese cicada recording found is CC BY
  (Commons, iNaturalist) or NC (rejected). Freesound has no species-labelled Japanese cicada under CC0/BY.
- **Long aburazemi / niiniizemi takes downloaded**: the downloaded ones are 23.6 s and 20-51 s; the longer Commons takes are pending.
- **A large bell recorded far away and clean**: only the CC0 Zenkoji distance take (faint, with birds) and close strikes; distance
  will have to be made in processing.

## Leads not downloaded (licence acceptable but weaker, or last-resort SA)

- CC BY-SA (last resort, NOT downloaded): Commons "Higurashi 20180728 1902.ogg" (あおもりくま, GFDL / CC BY-SA 3.0, Aomori, 22.9 s, 19:02);
  "Singing cicada audio.ogg" (Vitalie Ciubotaru, CC BY-SA 4.0, minminzemi in Shiki, Saitama, 35.9 s);
  "Japanese cicada (Meimuna opalifera).webm" (The Nature Box, CC BY-SA 3.0, Tokyo, 45.6 s video);
  "Cicada - Japan - August 2021.webm" (Nesnad, CC BY-SA 4.0, aburazemi, 25.7 s video).
- CC BY 4.0 videos too large to fetch under the throttle: Commons "Hyalessa maculaticollis in Tokyo 2016.webm" (The Nature Box,
  56.7 s, 49 MB), "Min-min cicada (Hyalessa maculaticollis).webm" (102.6 s, 124 MB), "Large brown cicada (Graptopsaltria
  nigrofuscata) in Tokyo 2016.webm" (68 s, 90 MB).
- iNaturalist (Japan, research grade, CC BY): dozens of sounds per species (399 sound files with a downloadable file across the
  five species); most are 10-30 s phone clips. Only the longest / clearest were taken (file sizes were checked first). Query used:
  `https://api.inaturalist.org/v1/observations?taxon_name=<species>&sounds=true&place_id=6737&sound_license=cc0,cc-by&quality_grade=research`.
- Freesound CC BY mixed choruses not taken: 162143 (MrAuralization, Kyoto near Fushimi Inari, railroad crossing), 76543 /
  76581 (volivieri, Enoshima / Kamakura, 96 kHz, birds, one bell, announcements), 317390 (markystar, Tokyo), 125742 (snotch,
  Sapporo), 582611-582614 (TribassMusicStudios, 96 kHz). CC0 not taken: 165564 (mekayama, temple, iPhone mono 24 s), 529759
  (takecha, ambulance), 546771 (speech).
- Freesound CC BY bells not taken: 516051 / 516052 (Filmscore, Byodo-In bonsho, but in Hawaii), 265168 (Thalamus_Lab).

## Rejected (licence)

BY-NC on Freesound: 80081 (Tsukutsukuboshi, Kyoto), 246561 (minminzemi), 866269 (Toyama school ground), 486628, 17582, 43791.
In the first 200 Japanese iNaturalist observations with sound per species (all quality grades), about 690 sounds are BY-NC,
BY-NC-SA or BY-NC-ND and about 50 carry no licence; none of those was used. Nothing ND,
Sampling+ or unlicensed was downloaded.

## Credits rows (for CREDITS.md, once the sound designer has chosen)

CREDITS.md format: `| Name | Source URL | Author | License | Retrieved | Used in |`. Each downloaded file's row can be filled
from SOURCES.json (`title`, `page_url`, `author`, `license` + `license_url`, retrieved 2026-12-13). Attribution wording to keep:
iNaturalist "(c) NAME, some rights reserved (CC BY)" plus the observation link; Commons author name as on the file page
(Σ64; ISAKA Yoji; Jnn); Freesound username plus sound page link. The CC0 / PD files need no attribution, but list them anyway
(hard rule 4).

## Repo notes for the lead

- `.gitattributes` tracks `*.wav *.mp3 *.ogg *.webm` with LFS but not `*.m4a`; three raw files are `.m4a` (2.5 MB together).
- Raw folder size: 58 MB downloaded (Commons pending files add about 6 MB, plus 14 MB if the aburazemi video is wanted).
- Tools used: curl, ffprobe / ffmpeg (spectrograms, loudness), Python with numpy run as `python3 -I` from `/tmp/sourcer/`.
