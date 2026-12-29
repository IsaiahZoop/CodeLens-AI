@echo off
cd /d "%~dp0"
if not exist "dist\python\boost_model.json" (
  call npm.cmd run build
  if errorlevel 1 goto failed
)
call npm.cmd start -- --open
if errorlevel 1 goto failed
exit /b
:failed
echo Could not start the preview. If already running, visit http://127.0.0.1:4173/
pause
