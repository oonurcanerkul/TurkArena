# Bağımsız oyunun hızını ekranda pencere açmadan ölçer (menü, iki giriş, dövüş). Önce Tools\paketle.ps1. Bir ölçüm yaklaşık 45 saniye.
#   Tests\oyun\olc.ps1                       kendi ekranında, Dengeli
#   Tests\oyun\olc.ps1 -Kalite 2 -En 1920 -Boy 1080
#   Tests\oyun\olc.ps1 -Sahne giris -Dene "esas;tuysuz:r.HairStrands.Enable 0"      donmuş sahnede ayarları karşılaştırır
param([int]$Kalite=1,[int]$En=2560,[int]$Boy=1600,[string]$Dene="",[ValidateSet("giris","dovus")][string]$Sahne="dovus",[int]$Kahraman=-1) # -Kahraman 3: Attila (menüdeki sıra, 0'dan başlar)
$proje=(Resolve-Path "$PSScriptRoot\..\..").Path; $dosya="$proje\Saved\Deneme\olcum-$Kalite.txt"
New-Item -ItemType Directory -Force "$proje\Saved\Deneme" | Out-Null; if(Test-Path $dosya){ Remove-Item $dosya }
$ek=if($Kahraman -ge 0){ " -TAKahraman=$Kahraman" } else { "" }; $ek+=if($Dene){ ' -TASahne={0} -TADene="{1}"' -f $Sahne,$Dene } else { "" }
$oyun=Start-Process "$proje\Oyun\Windows\TurkArena.exe" -ArgumentList "-TAOlcum=`"$dosya`" -TAKalite=$Kalite -RenderOffscreen -windowed -ForceRes -ResX=$En -ResY=$Boy -nosound -unattended$ek" -PassThru
$son=(Get-Date).AddSeconds(110); while(-not (Test-Path $dosya) -and (Get-Date) -lt $son){ Start-Sleep -Milliseconds 500 }
Start-Sleep -Seconds 2; Get-CimInstance Win32_Process -Filter "Name LIKE 'TurkArena%'" | Where-Object { $_.CommandLine -match 'TAOlcum' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
"${En}x$Boy"; if(Test-Path $dosya){ Get-Content $dosya -Encoding UTF8 } else { 'OLCUM YOK' }