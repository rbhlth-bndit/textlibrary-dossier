@echo off
rem One gate. Every step must pass; one deliberately bad dossier must fail.
rem Interpreter resolution: this box exposes python only through the Windows
rem app-execution alias, which cmd's PATH does not always reach. Probe, then fall
rem back to the alias paths rather than assuming.
setlocal
cd /d "%~dp0"

set "PY="
if defined AE_PYTHON if exist "%AE_PYTHON%" set "PY=%AE_PYTHON%"
if not defined PY python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" set "PY=%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" set "PY=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if not defined PY (
  echo verify: no python interpreter found (set AE_PYTHON to one^)
  exit /b 1
)

"%PY%" tools\accept.py selftest || exit /b 1
"%PY%" tools\accept.py check examples\good.md || exit /b 1
"%PY%" tools\accept.py check examples\bad.md && exit /b 1
"%PY%" tools\accept.py check research\textlibrary-readme-v1.md || exit /b 1
"%PY%" tools\compression_law.py --check || exit /b 1
"%PY%" tools\stale_check.py || exit /b 1

echo verify: OK
