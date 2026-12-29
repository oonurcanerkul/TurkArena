# Seslerin gecikmesini ölçer: oyunu penceresiz, %5 sesle açar, çıkışını kaydeder, kayıttaki başlangıçları çağrı anlarıyla karşılaştırır. Editör kapalıyken çalıştır.
param([string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9")
$proje=(Resolve-Path "$PSScriptRoot\..\..").Path; $cikti="$proje\Saved\Deneme"; New-Item -ItemType Directory -Force $cikti | Out-Null
Get-ChildItem $cikti -File | Where-Object {$_.Name -match '^(sonuc\.txt|kayit\.txt)$'} | Remove-Item -Force -Confirm:$false
$wav="$proje\Saved\BouncedWavFiles\ses.wav"; if(Test-Path $wav){ Remove-Item $wav -Force -Confirm:$false } # Unreal kaydı hep buraya yazar
$oyun=Start-Process "$Motor\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList ('"'+$proje+'\TurkArena.uproject" -game -RenderOffscreen -windowed -ForceRes -ResX=1280 -ResY=720 -unattended -nosplash -EnablePython -ini:Engine:[Audio]:UnfocusedVolumeMultiplier=0.05 -abslog="'+$cikti+'\kayit.txt" -ExecCmds="py '+("$PSScriptRoot\ses.py".Replace('\','/'))+'"') -WindowStyle Hidden -PassThru
if(-not $oyun.WaitForExit(120000)){ Stop-Process -Id $oyun.Id -Force; 'SURE ASIMI' }
Get-Content "$cikti\sonuc.txt" -Encoding UTF8 | Where-Object {$_ -match 'HATA|Error|BITTI|SURE'}
if(-not (Test-Path $wav)){ 'KAYIT YOK'; Get-Content "$cikti\sonuc.txt" -Encoding UTF8 | Select-Object -Last 12; exit 0 }
$python=(Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\*\python\bin\python.exe","$Motor\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
& $python "$PSScriptRoot\ses_olc.py" $wav "$cikti\sonuc.txt" "$proje\Import\Sounds"
exit 0
