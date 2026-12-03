@echo off
rem Player-side capture on the human's Windows PC (Direct3D 11): real player frames incl. real Screen Space - Overlay UI.
rem Usage:  Tools\windows_capture.bat <path\to\LookLab.exe> [outDir (default Captures\player_d3d11)]
rem Needs Python 3 with numpy and Pillow for the check (pip install numpy pillow). Run it from the repo root.
rem One player run per resolution; the window is started at exactly that size, so the monitor must be at least as large
rem (2560x1440 needs a 1440p or larger display; otherwise that run reports "resolution not reachable" and fails).
setlocal
set EXE=%~1
if "%EXE%"=="" (
  echo usage: %~nx0 path\to\LookLab.exe [outDir]
  exit /b 2
)
if not exist "%EXE%" (
  echo player not found: %EXE%
  exit /b 2
)
set OUT=%~2
if "%OUT%"=="" set OUT=Captures\player_d3d11
if not exist "%OUT%" mkdir "%OUT%"
set COMMIT=
for /f %%i in ('git rev-parse --short HEAD 2^>nul') do set COMMIT=%%i
rem provenance (DECISIONS LL17): "-dirty" when tracked files outside Captures\ differ from HEAD
if defined COMMIT (
  git status --porcelain --untracked-files=no -- . ":(exclude)Captures" 2>nul | findstr /r "." >nul && set COMMIT=%COMMIT%-dirty
)
set STATUS=0
for %%R in (1920x1080 2560x1440) do call :run %%R
echo.
echo === look_check ===
python Tools\look_check.py "%OUT%"
if errorlevel 1 set STATUS=1
echo.
echo result: exit code %STATUS%  (0 = every shot captured and every check passed)
exit /b %STATUS%

:run
for /f "tokens=1,2 delims=x" %%a in ("%1") do (
  set "W=%%a"
  set "H=%%b"
)
echo === player run %1 ===
start "" /wait "%EXE%" -screen-fullscreen 0 -screen-width %W% -screen-height %H% -logFile "%OUT%\player_%1.log" -ftfCapture "%OUT%" -ftfCaptureRes %1 -ftfCommit "%COMMIT%"
if errorlevel 1 (
  echo player run %1 FAILED - see %OUT%\player_%1.log
  set STATUS=1
)
goto :eof
