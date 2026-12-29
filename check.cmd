@echo off
cd /d "%~dp0"
set "PYTHON_EXE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PYTHON_EXE%" set "PYTHON_EXE=python"
"%PYTHON_EXE%" -B analyzer.py sample.py
echo Single function
"%PYTHON_EXE%" -B features.py sample.py
echo Revision differences
"%PYTHON_EXE%" -B features.py sample.py sample_revision.py
"%PYTHON_EXE%" -B -m unittest -v
pause

