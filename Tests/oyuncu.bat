@echo off
rem Denge ve acik olcumu: oyuncu.bat denge 2 800   ya da   oyuncu.bat bot 1 500
setlocal
cd /d "%~dp0.."
set "BIN=%TEMP%\turkarena-oyuncu"
if not exist "%BIN%" mkdir "%BIN%"
set "VS="
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath`) do set "VS=%%i"
if not defined VS echo Visual Studio bulunamadi. & exit /b 1
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /std:c++20 /O2 /EHsc /utf-8 /w /MP /FI cmath /Fo"%BIN%\\" /Fe"%BIN%\oyuncu.exe" Source\TurkArena\Combat\ArenaCombat.cpp Tests\oyuncu.cpp >"%BIN%\derleme.txt" 2>&1 || (type "%BIN%\derleme.txt" & exit /b 1)
"%BIN%\oyuncu.exe" %*
