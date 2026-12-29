# Bir macin sesini kaydeder (menu, giris, dovus): Saved\Deneme\mac.wav. Penceresiz ve yuzde bes sesle acilir. Editor kapaliyken calistir. Menu muzigi: -Betik muzik.py
param([string]$Betik="mac_ses.py",[string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9")
$proje=Split-Path (Split-Path $PSScriptRoot); $cikti="$proje\Saved\Deneme"; New-Item -ItemType Directory -Force $cikti | Out-Null
Get-ChildItem $cikti -File | Where-Object {$_.Name -match '^(sonuc\.txt|kayit\.txt|mac\.wav)$'} | Remove-Item -Force -Confirm:$false
$wav="$proje\Saved\BouncedWavFiles\mac.wav"; if(Test-Path $wav){ Remove-Item $wav -Force -Confirm:$false } # Unreal kaydi hep buraya yazar
$oyun=Start-Process "$Motor\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList ('"'+$proje+'\TurkArena.uproject" -game -RenderOffscreen -windowed -ForceRes -ResX=1280 -ResY=720 -unattended -nosplash -EnablePython -ini:Engine:[Audio]:UnfocusedVolumeMultiplier=0.05 -abslog="'+$cikti+'\kayit.txt" -ExecCmds="py '+("$PSScriptRoot\$Betik".Replace('\','/'))+'"') -WindowStyle Hidden -PassThru
if(-not $oyun.WaitForExit(150000)){ Stop-Process -Id $oyun.Id -Force; 'SURE ASIMI' }
Get-Content "$cikti\sonuc.txt" -Encoding UTF8 | Where-Object {$_ -match 'HATA|Error|AN |BITTI|SURE'}
if(Test-Path $wav){ Copy-Item $wav "$cikti\mac.wav"; "kayit $([int]((Get-Item $wav).Length/1MB)) MB" }else{ 'KAYIT YOK' }
exit 0
