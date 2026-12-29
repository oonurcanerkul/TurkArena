# Yalnız kod değişince: bağımsız oyunun .exe'sini yeniden derleyip hazır paketin içine koyar (içerik değiştiyse Tools\paketle.ps1 gerekir).
param([string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9")
$proje=(Resolve-Path "$PSScriptRoot\..").Path
$o=& "$Motor\Engine\Build\BatchFiles\Build.bat" TurkArena Win64 Shipping "-Project=$proje\TurkArena.uproject" -WaitMutex -NoHotReloadFromIDE; $o | Where-Object { $_ -match 'error|Result|failed' } | Select-Object -First 12
if($LASTEXITCODE -eq 0){ $yer=Get-ChildItem "$proje\Oyun" -Recurse -Filter 'TurkArena-Win64-Shipping.exe' | Select-Object -First 1; Copy-Item "$proje\Binaries\Win64\TurkArena-Win64-Shipping.exe" $yer.FullName -Force; "yerlesti: $($yer.FullName)" }