# portre.py'nin çektiği beş kareden karakter kartlarının yüzlerini keser: Art\Ui\T_Yuz_<Ad>.png. Sonra editörde: import yuzler; yuzler.load()
param([string]$Ad="") # tek karakter çekildiyse adı: ilk kare onundur
$proje=(Resolve-Path "$PSScriptRoot\..").Path; New-Item -ItemType Directory -Force "$proje\Art\Ui" | Out-Null; Add-Type -AssemblyName System.Drawing
# ad, sol, üst, boy: 1920x1080 karede
$kesim=@(@('Keloglan',505,250,740),@('Hoca',604,192,836),@('Battal',465,105,836),@('Attila',570,225,800),@('Yeniceri',420,78,900))
foreach($k in 0..4){ $kim,$sol,$ust,$boy=$kesim[$k]; if($Ad -and $Ad -ne $kim){ continue }; $r=[Drawing.Image]::FromFile("$proje\Saved\Deneme\oyun_$(if($Ad){1}else{$k+1}).png"); $o=New-Object Drawing.Bitmap 512,512; $g=[Drawing.Graphics]::FromImage($o); $g.InterpolationMode='HighQualityBicubic'
 $g.DrawImage($r,(New-Object Drawing.Rectangle 0,0,512,512),(New-Object Drawing.Rectangle $sol,$ust,$boy,$boy),[Drawing.GraphicsUnit]::Pixel); $o.Save("$proje\Art\Ui\T_Yuz_$kim.png"); $g.Dispose(); $o.Dispose(); $r.Dispose(); "T_Yuz_$kim" }