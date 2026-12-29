# Arayüz atlasını üretir: Art\Menu\atlas.ps1. Sonuç Art\Menu\doku\T_Arayuz.png ve Source\TurkArena\ArenaWords.inl; sonra editörde: import arayuz; arayuz.load()
param([string]$Yuzler="$PSScriptRoot\yuz")
$edge="${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"; $klasor="$PSScriptRoot\doku"; New-Item -ItemType Directory -Force $klasor | Out-Null
$dom="$env:TEMP\turkarena-atlas.txt"; $hata="$env:TEMP\turkarena-atlas-hata.txt"; if(Test-Path $dom){ Remove-Item $dom -Force -Confirm:$false }
$adres="$(([Uri]"$PSScriptRoot\atlas.html").AbsoluteUri)?y=$(([Uri]$Yuzler).AbsoluteUri)"
$is=Start-Process $edge -ArgumentList @('--headless=new','--disable-gpu','--no-first-run','--allow-file-access-from-files',"--user-data-dir=`"$env:TEMP\turkarena-edge-doku`"",'--window-size=1600,1600','--virtual-time-budget=30000','--dump-dom',"`"$adres`"") -PassThru -WindowStyle Hidden -RedirectStandardOutput $dom -RedirectStandardError $hata
if(-not $is.WaitForExit(60000)){ Stop-Process -Id $is.Id -Force; 'SURE ASIMI'; exit 1 }
$son=(Get-Date).AddSeconds(30); do { Start-Sleep -Milliseconds 300; $metin=''; try { $akis=New-Object IO.FileStream $dom,'Open','Read','ReadWrite'; $metin=(New-Object IO.StreamReader $akis).ReadToEnd(); $akis.Close() } catch {} } until($metin.Contains('</html>') -or (Get-Date) -gt $son) # tarayıcının alt süreçleri yazmayı biraz sonra bitirir
$a=$metin.IndexOf('{"png"'); $b=$metin.IndexOf('}</pre>'); if($a -lt 0 -or $b -lt 0){ 'ATLAS YOK'; $metin.Substring([math]::Max(0,$metin.Length-900)); Get-Content $hata | Select-String CONSOLE | Select-Object -First 5; exit 1 }
Add-Type -AssemblyName System.Web.Extensions; $oku=New-Object Web.Script.Serialization.JavaScriptSerializer; $oku.MaxJsonLength=[int]::MaxValue; $hepsi=$oku.DeserializeObject($metin.Substring($a,$b-$a+1))
[IO.File]::WriteAllBytes("$klasor\T_Arayuz.png",[Convert]::FromBase64String($hepsi['png'].Split(',')[1]))
$satir=@('// Art/Menu/atlas.ps1 üretir, elle değiştirme: yazı, tür, atlastaki yeri (x, y, en, boy), kalem noktasına uzaklığı (sol, üst), yazının eni, uzamayan köşe')
$satir+=$hepsi['rows'] | ForEach-Object { "{ TEXT(`"$($_[0])`"), EArenaWord::$($_[1]), $($_[2..9] -join ', ') }," }
$proje=Split-Path (Split-Path $PSScriptRoot); [IO.File]::WriteAllText("$proje\Source\TurkArena\ArenaWords.inl",($satir -join "`n")+"`n",(New-Object Text.UTF8Encoding $false))
Add-Type -AssemblyName System.Drawing; $r=[Drawing.Image]::FromFile("$klasor\T_Arayuz.png"); "atlas $($r.Width)x$($r.Height), $($hepsi['rows'].Count) parca"; $r.Dispose()
exit 0
