# Oyunu ekranda pencere açmadan dener. Editör kapalıyken çalıştır; yarım ile iki dakika sürer.
#   Tests\oyun\dene.ps1 -Betik mac.py        menü, giriş, dövüş, kare hızı
#   Tests\oyun\dene.ps1 -Betik bitirici.py   maçın sonu ve bitirici
#   Tests\oyun\dene.ps1 -Betik arenalar.py   dört arena
#   Tests\oyun\dene.ps1 -Betik yakin.py      Keloğlan'ın yakın çekimleri
#   Tests\oyun\dene.ps1 -Betik kahraman.py   Hoca'yı menüden seçip klavyeyle oynar
#   Tests\oyun\dene.ps1 -Betik hiz.py -En 2560 -Boy 1600   hangi ayar kaç kare kazandırıyor
#   $env:PARCA='giris'; Tests\oyun\dene.ps1 -Betik hoca.py   Hoca'nın sahneleri (parçalar betiğin başında)
# Sonuç Saved\Deneme klasöründe: sonuc.txt, kayit.txt, oyun_1.png ve küçük oyun_1.jpg ...
param([string]$Betik='mac.py',[int]$En=1920,[int]$Boy=0,[int]$Kucuk=1400,[string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9")
if(-not $Boy){ $Boy=[int]($En*9/16) } # kendi ekranında denemek için: -En 2560 -Boy 1600
$proje=(Resolve-Path "$PSScriptRoot\..\..").Path; $cikti="$proje\Saved\Deneme"; $kare="$proje\Saved\Screenshots\WindowsEditor"
New-Item -ItemType Directory -Force $cikti | Out-Null
Get-ChildItem $cikti -File | Where-Object {$_.Name -match '^(oyun_\d+\.(png|jpg)|sonuc\.txt|kayit\.txt)$'} | Remove-Item -Force -Confirm:$false
$eski=@(Get-ChildItem $kare -Filter 'ScreenShot*.png' -ErrorAction SilentlyContinue | ForEach-Object Name); $basla=Get-Date
$oyun=Start-Process "$Motor\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -ArgumentList ('"'+$proje+'\TurkArena.uproject" -game -RenderOffscreen -windowed -ForceRes -ResX='+$En+' -ResY='+$Boy+' -nosound -unattended -nosplash -EnablePython -abslog="'+$cikti+'\kayit.txt" -ExecCmds="py '+("$PSScriptRoot\$Betik".Replace('\','/'))+'"') -WindowStyle Hidden -PassThru
if(-not $oyun.WaitForExit(200000)){ Stop-Process -Id $oyun.Id -Force; 'SURE ASIMI' }
"sure $([int]((Get-Date)-$basla).TotalSeconds) sn"
Get-Content "$cikti\sonuc.txt" -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object {$_ -match 'HIZ|HATA|BITTI|SURE|Error'}
Add-Type -AssemblyName System.Drawing; $sira=0
foreach($dosya in @(Get-ChildItem $kare -Filter 'ScreenShot*.png' -ErrorAction SilentlyContinue | Where-Object {$eski -notcontains $_.Name} | Sort-Object LastWriteTime)){
 $sira++; $resim=[Drawing.Image]::FromFile($dosya.FullName); $ufakBoy=[int]($Kucuk*$resim.Height/$resim.Width); $ufak=New-Object Drawing.Bitmap $Kucuk,$ufakBoy; $cizim=[Drawing.Graphics]::FromImage($ufak); $cizim.InterpolationMode='HighQualityBicubic'; $cizim.DrawImage($resim,0,0,$Kucuk,$ufakBoy)
 $ufak.Save("$cikti\oyun_$sira.jpg",[Drawing.Imaging.ImageFormat]::Jpeg); $cizim.Dispose(); $ufak.Dispose(); $resim.Dispose(); Move-Item $dosya.FullName "$cikti\oyun_$sira.png" -Force }
"goruntu $sira, klasor $cikti"
Get-Content "$cikti\kayit.txt" -ErrorAction SilentlyContinue | Select-String -Pattern 'Fatal|Ensure|missing usage|Assertion|LogStreaming: Error|LogLinker: Warning' | Select-Object -Unique -First 8 | ForEach-Object {$_.Line.Substring(0,[math]::Min(220,$_.Line.Length))}
exit 0
