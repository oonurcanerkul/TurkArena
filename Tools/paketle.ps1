# Bağımsız oyunu çıkarır: Oyun\Windows\TurkArena.exe. Editör kapalı olmalı. İlk sefer uzun, sonrakiler birkaç dakika sürer.
param([string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9",[string]$Tur='Shipping')
$proje=(Resolve-Path "$PSScriptRoot\..").Path; $kayit="$proje\Saved\3-paket.txt"; $basla=Get-Date
New-Item -ItemType Directory -Force "$proje\Saved" | Out-Null
& "$Motor\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$proje\TurkArena.uproject" -noP4 -platform=Win64 "-clientconfig=$Tur" -build -cook -stage -pak -iostore -package -archive "-archivedirectory=$proje\Oyun" -map=/Engine/Maps/Entry+/Game/Arena/Maps/Galata -nocompileeditor -nodebuginfo -unattended -utf8output *> $kayit
$kod=$LASTEXITCODE; "paket kodu $kod, $([int]((Get-Date)-$basla).TotalMinutes) dk, kayit $kayit"
if($kod -ne 0){ Select-String -Path $kayit -Pattern 'Error:|ERROR:|error C' | Select-Object -First 12 | ForEach-Object { $_.Line.Substring(0,[math]::Min(260,$_.Line.Length)) } }
exit $kod