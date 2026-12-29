@echo off
rem C++ kodu degisince calistir. README 5. bolumdeki iki testi Visual Studio ve node ile yapar, yaklasik 20 saniye surer.
setlocal
cd /d "%~dp0.."
set "BIN=%TEMP%\turkarena-test"
if not exist "%BIN%" mkdir "%BIN%"
del /q "%BIN%\*.exe" 2>nul
set "VS="
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath`) do set "VS=%%i"
if not defined VS echo Visual Studio bulunamadi. & exit /b 1
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
set "CL_ALL=/nologo /std:c++20 /O2 /EHsc /utf-8 /w /MP"

echo 1/2 Dovus kurallari, eski surumle karsilastirma
cl %CL_ALL% /Fo"%BIN%\\" /Fe"%BIN%\kural.exe" Source\TurkArena\Combat\ArenaCombat.cpp Tests\parity.cpp >"%BIN%\kural.txt" 2>&1 || (type "%BIN%\kural.txt" & goto bad)
"%BIN%\kural.exe" >"%BIN%\c.txt" || goto bad
node Tests\parity.mjs >"%BIN%\j.txt" || goto bad
node Tests\compare.mjs "%BIN%\c.txt" "%BIN%\j.txt" || goto bad

echo 2/2 Taklit motorda 60 tam mac
cl %CL_ALL% /D_ALLOW_KEYWORD_MACROS /Dprivate=public /Dprotected=public /ITests\runtime /ISource\TurkArena /Fo"%BIN%\\" /Fe"%BIN%\oyun.exe" Source\TurkArena\ArenaFighter.cpp Source\TurkArena\ArenaFx.cpp Source\TurkArena\ArenaGameMode.cpp Source\TurkArena\ArenaHorde.cpp Source\TurkArena\ArenaHUD.cpp Source\TurkArena\ArenaWhip.cpp Source\TurkArena\ArenaSet.cpp Source\TurkArena\FighterLook.cpp Source\TurkArena\Combat\ArenaCombat.cpp Tests\play.cpp >"%BIN%\oyun.txt" 2>&1 || (type "%BIN%\oyun.txt" & goto bad)
"%BIN%\oyun.exe" || goto bad

echo.
echo TESTLER GECTI
exit /b 0

:bad
echo.
echo TEST BASARISIZ
exit /b 1