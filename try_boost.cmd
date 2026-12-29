@echo off
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
echo A = sample.py, B = sample_revision.py
echo Positive favors B. The margin is not a probability.
"%PY%" -B boost_rank.py sample.py sample_revision.py
pause
