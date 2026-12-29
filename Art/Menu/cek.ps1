# Menü tasarımını resme çevirir: Art\Menu\cek.ps1 -Sayfa ahsap -Kareler <yazısız kareler ve yüzler> -Ahsap <meşe kaplama resmi> -Cikti <klasör>
param([string[]]$Sayfa=@('ahsap'),[string]$Kareler,[string]$Ahsap,[string]$Cikti,[int]$En=2560,[int]$Boy=1600)
$edge="${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"; New-Item -ItemType Directory -Force $Cikti | Out-Null; Add-Type -AssemblyName System.Drawing
$url={param($p) ([Uri]$p).AbsoluteUri}; $isler=@()
foreach($s in $Sayfa){ $png="$Cikti\$s.png"; if(Test-Path $png){ Remove-Item $png -Force -Confirm:$false }
 $adres="$(& $url "$PSScriptRoot\$s.html")?d=$(& $url $Kareler)&m=$(& $url $Ahsap)"
 $isler+=Start-Process $edge -ArgumentList @('--headless=new','--disable-gpu','--hide-scrollbars','--no-first-run','--allow-file-access-from-files',"--user-data-dir=`"$env:TEMP\turkarena-edge-$s`"",'--force-device-scale-factor=1',"--window-size=$En,$Boy",'--virtual-time-budget=30000','--timeout=60000',"--screenshot=`"$png`"","`"$adres`"") -PassThru -WindowStyle Hidden }
foreach($i in $isler){ if(-not $i.WaitForExit(80000)){ Stop-Process -Id $i.Id -Force; 'SURE ASIMI' } }
foreach($s in $Sayfa){ $png="$Cikti\$s.png"; if(-not (Test-Path $png)){ "$s YOK"; continue }; $r=[Drawing.Image]::FromFile($png); $o=New-Object Drawing.Bitmap 1600,([int](1600*$r.Height/$r.Width)); $g=[Drawing.Graphics]::FromImage($o); $g.InterpolationMode='HighQualityBicubic'; $g.DrawImage($r,0,0,$o.Width,$o.Height); $o.Save("$Cikti\$s.jpg",[Drawing.Imaging.ImageFormat]::Jpeg); "$s $($r.Width)x$($r.Height)"; $g.Dispose(); $o.Dispose(); $r.Dispose() }
exit 0
