@echo off
rem Oyunu acar. Bagimsiz oyun yoksa once onu cikarir (ilk seferde 15-30 dakika surebilir).
cd /d "%~dp0"
if exist "Oyun\Windows\TurkArena.exe" goto ac
echo  Oyun henuz paketlenmemis. Simdi cikariliyor, pencereyi kapatma.
powershell -NoProfile -ExecutionPolicy Bypass -File "Tools\paketle.ps1"
if not exist "Oyun\Windows\TurkArena.exe" (
  echo  Paket cikmadi. Kayit: Saved\3-paket.txt
  pause
  exit /b 1
)
:ac
start "" "Oyun\Windows\TurkArena.exe"