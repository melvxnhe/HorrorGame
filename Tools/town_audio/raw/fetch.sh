#!/usr/bin/env bash
# Re-downloads exactly the raw town-audio recordings listed in SOURCES.json and checks each sha256.
# Usage: bash Tools/town_audio/raw/fetch.sh   (files land next to this script; existing files with the right hash are kept)
# Notes: upload.wikimedia.org throttles shared IPs hard (HTTP 429, Retry-After 600); curl retries with a long delay.
# Freesound files are HQ previews (no login); if Freesound ever re-encodes a preview the hash check will fail loudly.
# The downloads are data: this script never executes them.
set -euo pipefail
cd "$(dirname "$0")"
fail=0
fetch() { local f="$1" sum="$2" url="$3"
  if [ -f "$f" ] && echo "$sum  $f" | sha256sum -c --status; then echo "ok    $f"; return; fi
  curl -fsSL --retry 6 --retry-delay 120 -A "town-audio-sourcing/1.0 (research script)" -o "$f.part" "$url" || { echo "FAIL  $f (download)"; fail=1; return; }
  if echo "$sum  $f.part" | sha256sum -c --status; then mv "$f.part" "$f"; echo "got   $f"; else echo "FAIL  $f (sha256 mismatch, kept as $f.part)"; fail=1; fi
  case "$url" in *upload.wikimedia.org*) sleep 60;; *) sleep 1;; esac
}
fetch 'higurashi_commons_16466424.ogg' a2e3e32db6ab8c8b0d8bb5d9e02ddbbf3493e5c2f5d207381f8457dfb34b658e 'https://upload.wikimedia.org/wikipedia/commons/3/3b/Tanna_japonensis_v01.ogg'
fetch 'higurashi_commons_1015861.ogg' e3ed5f72e564b19463b6623b50f63bbda21df86a48e3ba8ce310dcc29632c24e 'https://upload.wikimedia.org/wikipedia/commons/b/b5/Higurashi_06c5856.ogg'
fetch 'minminzemi_commons_294285.ogg' 64604718df011eb2cebf029a58ed6d0614be930d6de69dd7d64883a6a1ffb030 'https://upload.wikimedia.org/wikipedia/commons/3/36/Musi.ogg'
fetch 'minminzemi_commons_20726207.ogg' a43db3363bf829af3db9d4fbd576a778e20f47b1a2caf8cff8c7963ee5ea2547 'https://upload.wikimedia.org/wikipedia/commons/9/9b/Hyalessa_maculaticollis_v01.ogg'
fetch 'bell_commons_757740.ogg' 43c8d5904d8e9b4a6c27211ba28e7c57d8db641277f8aebaa2c0e8a59c888d07 'https://upload.wikimedia.org/wikipedia/commons/3/33/Bonsyou5599.ogg'
fetch 'higurashi_inaturalist_1190790.wav' 27120d1e14ae663b5d8c753fbc61085289136ce81f056573419750a8c1403128 'https://static.inaturalist.org/sounds/1190790.wav'
fetch 'higurashi_inaturalist_2077609.m4a' 882540495fead62ee10e160998927477ea03c70889f82a9bf0c294a352bd07bf 'https://static.inaturalist.org/sounds/2077609.m4a'
fetch 'aburazemi_inaturalist_1804904.mp3' 505ceb13c2d97b2757715e69cb86ea7008a9c9e78c0594d34595cde439fe769b 'https://static.inaturalist.org/sounds/1804904.mp3'
fetch 'aburazemi_inaturalist_1196950.wav' 69eccb29557ba9768c3712f39e83547813b53d3eafdb12235b7b6618c5126577 'https://static.inaturalist.org/sounds/1196950.wav'
fetch 'minminzemi_inaturalist_806191.mp3' 20161f4d3bc43aa4e5935a446230d13f15a83162e7982363601bd11ff7dcc2fa 'https://static.inaturalist.org/sounds/806191.mp3'
fetch 'minminzemi_inaturalist_46802.mp3' 952f5981836b2b000fbc1b2fac43a79eefafd6aef807595cc4691567fe1e78f1 'https://static.inaturalist.org/sounds/46802.mp3'
fetch 'tsukutsukuboshi_inaturalist_1205611.mp3' 0e7fa460922cb0e5ea266948e260ac0cd68e2b5afb949f5e21d897264e39c500 'https://static.inaturalist.org/sounds/1205611.mp3'
fetch 'tsukutsukuboshi_inaturalist_2156747.m4a' 587067f3f9607d268b94d80aefc47d63a71446e06dda0b7c0ed5b7ccd2e18754 'https://static.inaturalist.org/sounds/2156747.m4a'
fetch 'niiniizemi_inaturalist_1544132.wav' 4454396729d30874d04fbf63455369eec32324e471bb841d8d5b356dd3aa96f2 'https://static.inaturalist.org/sounds/1544132.wav'
fetch 'niiniizemi_inaturalist_1544629.wav' e0675c755b1c69f6309d83af007c5cb8672387d37770442eabf291b0dfce3107 'https://static.inaturalist.org/sounds/1544629.wav'
fetch 'niiniizemi_inaturalist_1544900.m4a' 13b3593c82996eafb2fe6c30c91358824c344fa050d2eb482a2cd3ca78574bba 'https://static.inaturalist.org/sounds/1544900.m4a'
fetch 'chorus_freesound_79086.ogg' 3de6c7aa0a254adfb9e2a6b2dd9c863f456b449d7d35d278db15798c723d983c 'https://cdn.freesound.org/previews/79/79086_384438-hq.ogg'
fetch 'chorus_freesound_244645.ogg' 85b0ecb63ed7611c0f8a2120e491756b9712ffcde03145b2e6ee02dd94f9b495 'https://cdn.freesound.org/previews/244/244645_2898499-hq.ogg'
fetch 'chorus_freesound_670520.ogg' 9fca49978edb0b88d43d0945d5294ce9d42a2dde0baa4af4b8b4d94940cdf02d 'https://cdn.freesound.org/previews/670/670520_12855464-hq.ogg'
fetch 'chorus_freesound_483360.ogg' c97c402b804d35fe0bc6772f17481db52869289a442241a16ddf21281ee2b028 'https://cdn.freesound.org/previews/483/483360_1368223-hq.ogg'
fetch 'chorus_freesound_320519.ogg' 5d278960ba3994dbe327b08db36f79b8bd5331bf84fdf9c5a66900cf570c54ca 'https://cdn.freesound.org/previews/320/320519_43-hq.ogg'
fetch 'chorus_freesound_400179.ogg' 68d79b240beded8f3981395addfabf206802c0e62597f46d268ac7d5bf0459ea 'https://cdn.freesound.org/previews/400/400179_4061049-hq.ogg'
fetch 'chorus_freesound_817737.ogg' 9d2cde2938e653b39774d0c0bc679bcd7f456a204c7043e0fa509056144d316b 'https://cdn.freesound.org/previews/817/817737_16419027-hq.ogg'
fetch 'chorus_freesound_59903.ogg' 1c48cf34433b7d2ed01c82d433e65082c2b52a8985759c84ce669b14f8bf4509 'https://cdn.freesound.org/previews/59/59903_60980-hq.ogg'
fetch 'bell_freesound_397352.ogg' ea306317f517afd597a777faa8827f45aacb9d45afc31a38c7ede976deaa0352 'https://cdn.freesound.org/previews/397/397352_3200265-hq.ogg'
fetch 'bell_freesound_514135.ogg' 6dce28a89f5ea914d45d95eb0663fdd54e167c1127a35d9d9ad5bdd310142880 'https://cdn.freesound.org/previews/514/514135_976024-hq.ogg'
fetch 'bell_freesound_843521.ogg' 33a7a09e2dbc869d0bfc8c9e1a2ecfcdaf708a89f07b6a8bf0a86411c777fedb 'https://cdn.freesound.org/previews/843/843521_275155-hq.ogg'
fetch 'bell_freesound_259997.ogg' 9d6abada1bbac20a76e0552f6255f295c74a728e628a08770ebfb63063116c4e 'https://cdn.freesound.org/previews/259/259997_788333-hq.ogg'
fetch 'bell_freesound_462757.ogg' e52a4abe6547be3b067cb791272de165cee922c89456befc7763d7a39db61af0 'https://cdn.freesound.org/previews/462/462757_36188-hq.ogg'
fetch 'bell_freesound_25822.ogg' fed45223bdee11800f2004136da2b74edbc75ea3526b75e6ce969ad1074c89bd 'https://cdn.freesound.org/previews/25/25822_21830-hq.ogg'

# Pending files (listed in SOURCES.json with downloaded=false): Commons throttled the sourcing session, so they were not
# downloaded or measured. Run with --pending to get them; they are checked against the sha1 that Commons publishes.
fetch_sha1() { local f="$1" sum="$2" url="$3"
  if [ -f "$f" ] && echo "$sum  $f" | sha1sum -c --status; then echo "ok    $f"; return; fi
  curl -fsSL --retry 6 --retry-delay 120 -A "town-audio-sourcing/1.0 (research script)" -o "$f.part" "$url" || { echo "FAIL  $f (download)"; fail=1; return; }
  if echo "$sum  $f.part" | sha1sum -c --status; then mv "$f.part" "$f"; echo "got   $f (pending file: add its sha256 to SOURCES.json)"; else echo "FAIL  $f (sha1 mismatch, kept as $f.part)"; fail=1; fi
  sleep 60
}
if [ "${1:-}" = "--pending" ]; then
  fetch_sha1 'aburazemi_commons_2869239.ogg' adf9ec648d3dfda0de326e6a0a7c97d414287ba2 'https://upload.wikimedia.org/wikipedia/commons/d/d2/Aburazemi_07z7315.ogg'
  fetch_sha1 'aburazemi_commons_51114348.webm' 2be8c3bad2e10a181db17bfcda2f3056feea0f6d 'https://upload.wikimedia.org/wikipedia/commons/6/61/Large_brown_cicada_%28Graptopsaltria_nigrofuscata%29_in_Tokyo.webm'
  fetch_sha1 'minminzemi_commons_20726215.ogg' ef252a0e2e02f63fdd38306ec1bb54eb0d5a215c 'https://upload.wikimedia.org/wikipedia/commons/2/22/Hyalessa_maculaticollis_v02.ogg'
  fetch_sha1 'tsukutsukuboshi_commons_16551813.ogg' 0c82c4ded4ce84d782d10fcdf15b650a0ed87392 'https://upload.wikimedia.org/wikipedia/commons/3/3a/Meimuna_opalifera_v01.ogg'
  fetch_sha1 'tsukutsukuboshi_commons_16551814.ogg' 0ef0450d79c58c7fc98758c1ea1959357fbffe00 'https://upload.wikimedia.org/wikipedia/commons/e/e5/Meimuna_opalifera_v02.ogg'
  fetch_sha1 'tsukutsukuboshi_commons_16551840.ogg' 58afba9fa9cb81ae2f9fc8c1aaa17fc63071389a 'https://upload.wikimedia.org/wikipedia/commons/8/8b/Meimuna_opalifera_v03.ogg'
  fetch_sha1 'niiniizemi_commons_16466629.ogg' 3f97b5922f0ce0695a621483fcd30109b3d16ead 'https://upload.wikimedia.org/wikipedia/commons/d/d6/Platypleura_kaempferi_v01.ogg'
  fetch_sha1 'bell_commons_117896019.wav' 526d4bed61a89c1b9457a9350a6cb3b3bbf1beb2 'https://upload.wikimedia.org/wikipedia/commons/4/42/25822_heigh-hoo_peace-bell-hiroshima.wav'
  fetch_sha1 'bell_commons_171567796.webm' 22910e8187864663e8d04209db2991bc124da5c0 'https://upload.wikimedia.org/wikipedia/commons/3/34/%E5%B2%A1%E5%AF%BA%E3%81%AE%E6%A2%B5%E9%90%98%EF%BC%88%E5%A5%88%E8%89%AF%E3%83%BB%E6%98%8E%E6%97%A5%E9%A6%99%E6%9D%91%E3%80%812025%E5%B9%B48%E6%9C%88%E6%92%AE%E5%BD%B1%EF%BC%89.webm'
fi
exit $fail
