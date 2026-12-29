# Cekilen son kalite karelerden kontrol sayfasi: Art\Film\bak.ps1 -Cekim k_yuz,k_yazma -Adet 4 [-Sutun 2]  ->  Saved\Fragman\bak.jpg
param([Parameter(Mandatory=$true)][string[]]$Cekim,[int]$Adet=4,[int]$Sutun=2)
$proje=Split-Path (Split-Path $PSScriptRoot); Add-Type -AssemblyName System.Drawing; $sec=@()
foreach($c in $Cekim){ $k=@(Get-ChildItem "$proje\Saved\Fragman\kare\$c" -File -ErrorAction SilentlyContinue | Sort-Object Name); if($k.Count -lt 2){ "$c yok"; continue }; "$c $($k.Count) kare, en kucuk $([math]::Round(($k | Measure-Object Length -Minimum).Minimum/1KB)) KB"; for($i=0;$i -lt $Adet;$i++){ $sec+=$k[[int][math]::Round(($k.Count-2)*($i+.5)/$Adet)] } }
if(-not $sec.Count){ exit 1 }
$w=[int](1800/$Sutun); $h=[int]($w*1072/2560); $b=New-Object Drawing.Bitmap ($w*$Sutun),([int]($h*[math]::Ceiling($sec.Count/$Sutun))); $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $f=New-Object Drawing.Font 'Segoe UI',11
for($i=0;$i -lt $sec.Count;$i++){ $r=[Drawing.Image]::FromFile($sec[$i].FullName); $x=($i%$Sutun)*$w; $y=[int]([math]::Floor($i/$Sutun)*$h); $g.DrawImage($r,[int]$x,$y,$w,$h); $g.DrawString("$($sec[$i].Directory.Name) $($sec[$i].BaseName)",$f,[Drawing.Brushes]::White,[int]$x+6,$y+4); $r.Dispose() }
$b.Save("$proje\Saved\Fragman\bak.jpg",[Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $b.Dispose()
