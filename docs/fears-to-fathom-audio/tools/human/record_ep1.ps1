# Setup helper for record_ep1.md (T14). Creates C:\ftf_ep1, the log sheet and the 1 kHz -20 dBFS calibration tone (48 kHz, 24 bit mono WAV).
# Nothing is recorded or sent. Run: right-click > Run with PowerShell.
param([string]$Root = 'C:\ftf_ep1')
New-Item -ItemType Directory -Force -Path "$Root\wav","$Root\mkv" | Out-Null

$log = "$Root\e1_log.txt"
if (-not (Test-Path $log)) {
@"
date:
windows version:
game build: Fears to Fathom Ep 1 itch v1.1.2
resolution:
output device / format (48000 Hz 24 bit?):
enhancements off / spatial off (yes/no):
windows master % / mixer % game / OBS:
OBS version / audio source type / encoder:
mic model / windows level % / boost dB:
phone model / tone volume step / dB SPL:
--- per file: file | what happened | surprises | what you heard ---
"@ | Set-Content -Encoding UTF8 $log
}

# calibration tone: 1 kHz sine, peak -20 dBFS (0.1), 20 s, 48 kHz, 24 bit mono PCM, 0.5 s fade-in/out not applied (pure tone)
$sr = 48000; $secs = 20; $n = $sr * $secs; $amp = 0.1
$bytes = New-Object byte[] (44 + $n * 3)
$bw = [System.IO.BinaryWriter]::new([System.IO.MemoryStream]::new($bytes))
$bw.Write([Text.Encoding]::ASCII.GetBytes('RIFF')); $bw.Write([int](36 + $n * 3))
$bw.Write([Text.Encoding]::ASCII.GetBytes('WAVEfmt ')); $bw.Write([int]16); $bw.Write([int16]1); $bw.Write([int16]1)
$bw.Write([int]$sr); $bw.Write([int]($sr * 3)); $bw.Write([int16]3); $bw.Write([int16]24)
$bw.Write([Text.Encoding]::ASCII.GetBytes('data')); $bw.Write([int]($n * 3))
for ($i = 0; $i -lt $n; $i++) {
  $v = [int][math]::Round([math]::Sin(2 * [math]::PI * 1000 * $i / $sr) * $amp * 8388607)
  $bw.Write([byte]($v -band 255)); $bw.Write([byte](($v -shr 8) -band 255)); $bw.Write([byte](($v -shr 16) -band 255))
}
$bw.Flush()
[IO.File]::WriteAllBytes("$Root\cal_1khz_-20dBFS.wav", $bytes)
Write-Host "Created $Root (wav, mkv, e1_log.txt, cal_1khz_-20dBFS.wav). Next: section 2 of record_ep1.md."
