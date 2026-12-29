# Fragmanin butun cekimlerini son kalitede ceker; bitmis cekimleri atlar, yarim kalani bastan alir. Editor ve oyun kapaliyken.
#   Art\Film\hepsi.ps1                 hepsi
#   Art\Film\hepsi.ps1 -Yer gol,sur    yalniz bu mekanlar
param([string[]]$Yer=@())
$proje=Split-Path (Split-Path $PSScriptRoot); $kare="$proje\Saved\Fragman\kare"; $bp="$env:ProgramFiles\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe"; $env:FILM_BEKLE='70'
$plan= & $bp "$PSScriptRoot\plan.py" liste | ForEach-Object { $a=$_ -split ' '; New-Object psobject -Property @{ad=$a[0];kare=[int]$a[1];yer=$a[2]} }
foreach($y in ($plan | ForEach-Object { $_.yer } | Select-Object -Unique)){ if($Yer.Count -and ($Yer -notcontains $y)){ continue }
 for($deneme=0;$deneme -lt 2;$deneme++){
  $kalan=@($plan | Where-Object { $_.yer -eq $y -and @(Get-ChildItem "$kare\$($_.ad)" -File -ErrorAction SilentlyContinue).Count -lt $_.kare } | ForEach-Object { $_.ad }); if(-not $kalan.Count){ break }
  $env:FILM_EK= if($deneme){ 'r.Streaming.PoolSize 1200;r.VolumetricFog.GridPixelSize 8;r.Lumen.Reflections.DownsampleFactor 2' } else { '' }       # ilk deneme ekran kartinin bellegine sigmadiysa ikincisi hafif
  "$(Get-Date -Format HH:mm:ss) $y : $($kalan -join ',')"; & "$PSScriptRoot\cek.ps1" -Cekim $kalan -Son -EnCok 3300 } }
"$(Get-Date -Format HH:mm:ss) TAMAM"
