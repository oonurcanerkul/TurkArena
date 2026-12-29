# Üç yüzü aynı anda yaralar ve yan yana önizleme çıkarır: Art\Film\yara.ps1 [-Kim hoca]
param([string[]]$Kim=@('keloglan','hoca','battal'),[int]$EnCok=100,[string]$Blender="$env:ProgramFiles\Blender Foundation\Blender 5.3\blender.exe")
$proje=(Resolve-Path "$PSScriptRoot\..\..").Path; $k="$proje\Saved\Fragman"; $b=Get-Date
$isler=foreach($w in $Kim){ Start-Process $Blender -ArgumentList "-b --factory-startup -P `"$PSScriptRoot\yara.py`" -- `"$($k.Replace('\','/'))`" $w" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$k\yuz_$w\cikti.txt" -RedirectStandardError "$k\yuz_$w\hata.txt" }
foreach($p in $isler){ $kalan=[math]::Max(1,$EnCok-((Get-Date)-$b).TotalSeconds); if(-not $p.WaitForExit([int]($kalan*1000))){ "SURUYOR $($p.Id)" } }
"$([int]((Get-Date)-$b).TotalSeconds) sn"; foreach($w in $Kim){ Get-Content "$k\yuz_$w\cikti.txt","$k\yuz_$w\hata.txt" | Select-String 'KATMAN|YARA|Error|line \d' | Select-Object -Last 6 | ForEach-Object Line }
Add-Type -AssemblyName System.Drawing; $son=New-Object Drawing.Bitmap 1500,650; $g=[Drawing.Graphics]::FromImage($son); $i=0
foreach($w in 'keloglan','hoca','battal'){ $f="$k\yuz_$w\bak.png"; if(Test-Path $f){ $r=[Drawing.Image]::FromFile($f); $g.DrawImage($r,$i*500,0,500,650); $r.Dispose() }; $i++ }
$son.Save("$k\yuzler.jpg",[Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $son.Dispose()
