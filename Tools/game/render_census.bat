@echo off
rem render_census.bat  -  measures what the graphics card has to do at 8 fixed places of the game (Game.RenderCensus, FR 12-6).
rem Put this file next to Iwatsuki.exe of the DEVELOPMENT build and double-click it. It runs twice, at 1920x1080 and at 2560x1440,
rem about 2 minutes each; do not touch mouse or keyboard. The picture stands still: that is right. Results go to the folder
rem "perf_results" next to the exe (census_1080p.json, census_1440p.json): send that folder back. Your saves are never touched.
setlocal
cd /d "%~dp0"
if not exist "Iwatsuki.exe" (
  echo Iwatsuki.exe not found next to this file. Copy render_census.bat into the folder of the unzipped build.
  pause
  exit /b 2
)
set OUT=%~dp0perf_results
if not exist "%OUT%" mkdir "%OUT%"
echo Measuring at 1920x1080...
start /wait "" "Iwatsuki.exe" -renderCensus "%OUT%\census_1080p.json" -censusRes 1920x1080 -censusFrames 60 -logFile "%OUT%\player_census_1080p.log"
if errorlevel 1 echo The 1920x1080 run ended with an error, please send the folder anyway.
echo Measuring at 2560x1440...
start /wait "" "Iwatsuki.exe" -renderCensus "%OUT%\census_1440p.json" -censusRes 2560x1440 -censusFrames 60 -logFile "%OUT%\player_census_1440p.log"
if errorlevel 1 echo The 2560x1440 run ended with an error, please send the folder anyway.
echo Done. Results are in %OUT%
explorer "%OUT%"
pause
