# Açık editörde Python çalıştırır: Tools\editor\calistir.ps1 -Dosya C:\yol\x.py
# Betikte import yalnız en üstte dursun, uzun bekletme olmasın; son satırın değeri geri döner. Eklenti henüz yüklenmediyse bekleyip yeniden dener.
param([Parameter(Mandatory=$true)][string]$Dosya,[int]$Ust=3000,[int]$Tekrar=40)
$yol=(Resolve-Path $Dosya).Path
for($i=0;$i -lt $Tekrar;$i++){ $cevap=& node "$PSScriptRoot\kos.mjs" $yol $Ust; if("$cevap" -notmatch 'slow task|not found. Closest registered|ECONNREFUSED|fetch failed'){break}; Start-Sleep 3 }; $cevap
