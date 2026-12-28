@echo off
setlocal
set "PYBOY=%~dp0..\..\.venv\Scripts\pyboy.exe"
set "ROM=%~dp0out\polishedcrystal-3.3.0-de-rc3.gbc"
if /i "%~1"=="RC2" set "ROM=%~dp0out\polishedcrystal-3.3.0-de-rc2.gbc"
if /i "%~1"=="RC1" set "ROM=%~dp0out\polishedcrystal-3.3.0-de.gbc"
if not exist "%PYBOY%" (
  echo PyBoy fehlt. Siehe l10n\README.md
  pause
  exit /b 1
)
if not exist "%ROM%" (
  echo Deutsche ROM 3.3.0 fehlt. Siehe l10n\README.md
  pause
  exit /b 1
)
echo A und S = A und B, Eingabe = Start, Ruecktaste = Select
"%PYBOY%" -s 4 "%ROM%"
if errorlevel 1 pause
