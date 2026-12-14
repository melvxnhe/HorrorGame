@echo off
rem perf_walk.bat  -  automatic performance walk of the Iwatsuki game build (Living Iwatsuki M0, Design/TownLife/M0.md).
rem Put this file next to Iwatsuki.exe (the unzipped build) and double-click it. It walks the two walk routes in the evening
rem scene, then in the night scene (about 6 minutes each; do not touch mouse or keyboard), and writes the numbers to a folder
rem "perf_results" next to the exe: perf_summary_evening.json, perf_summary_night.json and one CSV per route.
rem Send the folder (or the two summary files) back in the thread. Your saves are never touched.
setlocal
cd /d "%~dp0"
if not exist "Iwatsuki.exe" (
  echo Iwatsuki.exe not found next to this file. Copy perf_walk.bat into the folder of the unzipped build.
  pause
  exit /b 2
)
set OUT=%~dp0perf_results
if not exist "%OUT%" mkdir "%OUT%"
echo Evening walk (about 6 minutes)...
start /wait "" "Iwatsuki.exe" -screen-fullscreen 1 -perfWalk "%OUT%" -perfScene evening -logFile "%OUT%\player_evening.log"
echo Night walk (about 6 minutes)...
start /wait "" "Iwatsuki.exe" -screen-fullscreen 1 -perfWalk "%OUT%" -perfScene night -logFile "%OUT%\player_night.log"
echo Done. Results are in %OUT%
explorer "%OUT%"
pause
