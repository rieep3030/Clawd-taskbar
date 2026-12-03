@echo off
rem Build Clawd taskbar (run on Windows)
rem Requires: Python 3.10+, Inno Setup 6 (ISCC.exe)
setlocal
cd /d "%~dp0"

echo [1/4] Install build dependencies
python -m pip install --upgrade PySide6 pyinstaller || goto :error

echo [2/4] Build main exe (dist\ClawdTaskbar)
python -m PyInstaller --noconfirm --clean --windowed --name ClawdTaskbar --icon icon.ico pet.py || goto :error

echo [3/4] Build hook exe (dist\clawd_hook)
python -m PyInstaller --noconfirm --clean --windowed --name clawd_hook --icon icon.ico clawd_hook.py || goto :error

echo [4/4] Build installer (output\)
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" (
  echo ISCC.exe not found. Install Inno Setup 6 or 7, or edit the ISCC path in build.bat.
  goto :error
)
"%ISCC%" installer.iss || goto :error

echo.
echo Done: installer is in the output folder.
exit /b 0

:error
echo.
echo Build failed. See the error output above.
exit /b 1
