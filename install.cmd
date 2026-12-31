@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
python -B -c "import sys, tkinter; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 (
  if /i "%~1"=="--install" (
    python -B -X utf8 "%~dp0install.py" --install
    exit /b
  )
  start "" pythonw.exe -B -X utf8 "%~dp0install.py"
  exit /b
)
py -3 -B -c "import sys, tkinter; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 (
  if /i "%~1"=="--install" (
    py -3 -B -X utf8 "%~dp0install.py" --install
    exit /b
  )
  start "" pyw.exe -3 -B -X utf8 "%~dp0install.py"
  exit /b
)
echo Install Python 3.10 or later with Tcl/Tk and pip, then try again.
if /i not "%~1"=="--install" pause
exit /b 1
