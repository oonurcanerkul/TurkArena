@echo off
setlocal
title Turk Arena kurulum
cd /d "%~dp0"
set "PROJE=%~dp0TurkArena.uproject"
set "BETIK=%~dp0Tools\import_assets.py"
set "KAYIT=%~dp0Saved\2-aktarim.txt"
echo.
echo  TURK ARENA - ilk kurulum
echo  Ilk seferde 10-40 dakika surebilir, pencereyi kapatma.
echo.
set "UE="
for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "REG_SZ"') do set "UE=%%b"
if defined UE if not exist "%UE%\Engine\Build\BatchFiles\Build.bat" set "UE="
rem Yeni Epic uygulamasi (0.139 ve sonrasi) motorun yolunu buraya yazar, varsayilan yeri kullanici klasorudur.
if not defined UE for /f "tokens=2,*" %%a in ('reg query "HKCU\SOFTWARE\Epic Games\Unreal Engine\Builds" /v 5.9 2^>nul ^| find "REG_SZ"') do set "UE=%%b"
if defined UE set "UE=%UE:/=\%"
if defined UE if not exist "%UE%\Engine\Build\BatchFiles\Build.bat" set "UE="
if not defined UE if exist "C:\Program Files\Epic Games\UE_5.9\Engine" set "UE=C:\Program Files\Epic Games\UE_5.9"
if not defined UE if exist "%USERPROFILE%\Epic Games\UE_5.9\Engine" set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not defined UE (
  echo  Unreal Engine 5.9 bulunamadi. Epic Games Launcher'dan kur, sonra bu dosyayi yeniden calistir.
  goto son
)
echo  Unreal: %UE%
set "VS="
set "PATH=%PATH%;%ProgramFiles(x86)%\Microsoft Visual Studio\Installer"
for /f "delims=" %%a in ('vswhere.exe -products * -version "[17.14,19.0)" -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2^>nul') do set "VS=%%a"
if not defined VS (
  echo  Visual Studio 2022 ve C++ parcalari bulunamadi. 2022 ise 17.14 ya da daha yeni olmali, 2026 da olur.
  echo  Indir: https://aka.ms/vs/17/release/vs_community.exe
  echo  Kurarken "C++ ile oyun gelistirme" ve "C++ ile masaustu gelistirme" kutularini isaretle.
  goto son
)
echo  Visual Studio: %VS%
if not exist Saved mkdir Saved
echo.
echo  [1/3] Oyun derleniyor...
call :derle
if not errorlevel 1 goto derlendi
echo  Ilk deneme olmadi, Unreal'in derleme hizlandiricisi kapatilip yeniden deneniyor...
copy /y "Saved\1-derleme.txt" "Saved\1-derleme-ilk.txt" >nul
if not exist "Saved\UnrealBuildTool" mkdir "Saved\UnrealBuildTool"
copy /y "Tools\BuildConfiguration.xml" "Saved\UnrealBuildTool\BuildConfiguration.xml" >nul
call :derle
if not errorlevel 1 goto derlendi
echo  DERLEME HATASI. Bana su iki dosyayi gonder: Saved\1-derleme.txt ve Saved\1-derleme-ilk.txt
findstr /i /c:"error" "Saved\1-derleme.txt"
goto son
:derlendi
echo  Tamam.
echo.
echo  [2/3] Modeller ve sesler aktariliyor...
call :aktar -run=pythonscript -script="%BETIK%"
if errorlevel 1 (
  echo  Ilk yol tam sonuc vermedi, editorle yeniden deneniyor...
  copy /y "Saved\2-aktarim.txt" "Saved\2-aktarim-ilk.txt" >nul
  call :aktar -ExecutePythonScript="%BETIK%"
)
if errorlevel 1 echo  Aktarim eksik kaldi. Bana su dosyayi gonder: Saved\2-aktarim.txt
findstr /c:"TURKARENA SONUC" /c:"TURKARENA HATA" "Saved\2-aktarim.txt"
echo.
echo  [3/3] Editor aciliyor. Acilinca ustteki yesil Play dugmesine bas.
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJE%"
:son
echo.
pause
exit /b

:derle
call "%UE%\Engine\Build\BatchFiles\Build.bat" TurkArenaEditor Win64 Development -Project="%PROJE%" -WaitMutex > "Saved\1-derleme.txt" 2>&1
exit /b %errorlevel%

:aktar
rem Kaydi Unreal kendisi yazar: sonuc satiri ekran ciktisinda yer almaz, cikti dosyasi da ikinci denemede kilitli kalabiliyor.
del "%KAYIT%" 2>nul
"%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJE%" %* -unattended -nosplash -abslog="%KAYIT%" >nul 2>&1
findstr /c:", 0 hatali" "Saved\2-aktarim.txt" >nul
exit /b %errorlevel%
