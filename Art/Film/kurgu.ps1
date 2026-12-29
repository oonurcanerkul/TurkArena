# Fragmani kurgular: kareler + yazi kartlari + alt yazilar + ses -> Fragman\TurkArena_Fragman.mp4
#   Art\Film\kurgu.ps1                tam boy (2560x1440)
#   Art\Film\kurgu.ps1 -Kucuk         telefon icin kucuk dosya (1600x900, 30 MB alti), tam boydan sonra calistirilir
#   Art\Film\kurgu.ps1 -Kare 30,400   yalniz bu kareleri resim olarak cikarir (Saved\Fragman\kurgu)
param([switch]$Kucuk,[int[]]$Kare=@())
$proje=Split-Path (Split-Path $PSScriptRoot); $yazi="$proje\Saved\Fragman\yazi"; New-Item -ItemType Directory -Force $yazi,"$proje\Fragman","$proje\Saved\Fragman\kurgu" | Out-Null
Add-Type -AssemblyName System.Drawing; $y=[IO.File]::ReadAllText("$PSScriptRoot\yazilar.json",[Text.Encoding]::UTF8) | ConvertFrom-Json
function New-TextImage($metin,$boy,$aralik,$stil,$renk,$yol,$en,$yuk){
 $b=New-Object Drawing.Bitmap $en,$yuk; $g=[Drawing.Graphics]::FromImage($b); $g.SmoothingMode='AntiAlias'; $g.TextRenderingHint='AntiAliasGridFit'; $f=New-Object Drawing.Font 'Constantia',$boy,$stil,([Drawing.GraphicsUnit]::Pixel); $bic=[Drawing.StringFormat]::GenericTypographic.Clone(); $bic.FormatFlags=$bic.FormatFlags -bor [Drawing.StringFormatFlags]::MeasureTrailingSpaces
 $gen=0; $w=@(); foreach($h in $metin.ToCharArray()){ $k=$g.MeasureString([string]$h,$f,4000,$bic).Width; $w+=$k; $gen+=$k+$aralik }; $gen-=$aralik; $x=($en-$gen)/2; $ust=($yuk-$f.GetHeight($g))/2; $firca=New-Object Drawing.SolidBrush $renk; $i=0
 foreach($h in $metin.ToCharArray()){ $g.DrawString([string]$h,$f,$firca,[single]$x,[single]$ust,$bic); $x+=$w[$i]+$aralik; $i++ }
 $b.Save($yol,[Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $b.Dispose() }
foreach($p in $y.kart.PSObject.Properties){ New-TextImage $p.Value[0] $p.Value[1] $p.Value[2] 'Regular' ([Drawing.Color]::FromArgb(255,226,190,128)) "$yazi\kart_$($p.Name).png" 2560 300 }
foreach($p in $y.alt.PSObject.Properties){ $n=0; foreach($m in $p.Value){ New-TextImage $m 50 1 'Italic' ([Drawing.Color]::FromArgb(255,232,226,214)) "$yazi\alt_$($p.Name)_$n.png" 2560 120; $n++ } }
$env:KURGU_KARE=$Kare -join ','; $env:KURGU_KUCUK=[int][bool]$Kucuk
$p=Start-Process "$env:ProgramFiles\Blender Foundation\Blender 5.3\blender.exe" -ArgumentList ('--background --factory-startup --python-exit-code 1 --python "'+$PSScriptRoot+'\kurgu.py"') -NoNewWindow -PassThru -RedirectStandardOutput "$proje\Saved\Fragman\kurgu\cikti.txt" -RedirectStandardError "$proje\Saved\Fragman\kurgu\hata.txt"
$null=$p.Handle; $p.ProcessorAffinity=[IntPtr]0x3F; $p.PriorityClass='BelowNormal'; $p.WaitForExit()          # butun cekirdeklerle govde 98 dereceye cikiyordu
Get-Content "$proje\Saved\Fragman\kurgu\cikti.txt" | Select-String 'KURGU' | ForEach-Object { $_.Line }; if($p.ExitCode){ "HATA $($p.ExitCode)"; Get-Content "$proje\Saved\Fragman\kurgu\hata.txt" -Tail 8 }