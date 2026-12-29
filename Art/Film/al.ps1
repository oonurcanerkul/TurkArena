# Fragman varlıklarını pencere açmadan Unreal'a alır (editör kapalıyken): Art\Film\al.ps1 -Is cikar,yara,kumas,durus,dunya
param([Parameter(Mandatory=$true)][string[]]$Is,[int]$EnCok=110,[string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9")
$proje=(Resolve-Path "$PSScriptRoot\..\..").Path; $cikti="$proje\Saved\Fragman"; New-Item -ItemType Directory -Force $cikti | Out-Null; Remove-Item "$cikti\al_gunluk.txt" -Force -Confirm:$false -ErrorAction SilentlyContinue
$env:FILM_IS=$Is -join ','; $b=Get-Date
$p=Start-Process "$Motor\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList ('"'+$proje+'\TurkArena.uproject" -run=pythonscript -script='+"$proje\Tools\film_al.py".Replace('\','/')+' -AllowCommandletRendering -unattended -nosplash -nosound -abslog="'+$cikti+'\al_motor.txt"') -WindowStyle Hidden -PassThru
if(-not $p.WaitForExit($EnCok*1000)){ "SURUYOR pid $($p.Id)" } else { "cikis $($p.ExitCode), $([int]((Get-Date)-$b).TotalSeconds) sn" }
Get-Content "$cikti\al_gunluk.txt" -Encoding UTF8 -ErrorAction SilentlyContinue | ForEach-Object { $_.Substring(0,[math]::Min(700,$_.Length)) }
Get-Content "$cikti\al_motor.txt" -ErrorAction SilentlyContinue | Select-String 'LogPython: Error|Fatal error|LogMaterial: Warning|Failed to compile' | Select-Object -Unique -First 12 | ForEach-Object { $_.Line.Substring(0,[math]::Min(260,$_.Line.Length)) }
exit 0
