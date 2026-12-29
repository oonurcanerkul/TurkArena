# Editörü açar ve içindeki MCP sunucusu yanıt verene kadar bekler.
param([int]$EnCok=420,[string]$Motor="$env:USERPROFILE\Epic Games\UE_5.9")
$proje=(Resolve-Path "$PSScriptRoot\..\..").Path; $basla=Get-Date
function Get-Editor { Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | Where-Object {$_.CommandLine -match 'TurkArena\.uproject'} }
if(-not (Get-Editor)){ Start-Process "$Motor\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList ('"'+$proje+'\TurkArena.uproject"') }
while(((Get-Date)-$basla).TotalSeconds -lt $EnCok){
 $editor=Get-Editor; $soket=New-Object Net.Sockets.TcpClient; $acik=$false; try{ $acik=$soket.ConnectAsync('127.0.0.1',8000).Wait(700) -and $soket.Connected }catch{}; $soket.Close()
 if($acik){ "HAZIR $([int]((Get-Date)-$basla).TotalSeconds) sn, pid $($editor.ProcessId)"; exit 0 }
 if(-not $editor -and ((Get-Date)-$basla).TotalSeconds -gt 15){ 'EDITOR KAPANDI'; break }
 Start-Sleep 2 }
'HAZIR DEGIL'; Get-ChildItem "$proje\Saved\Logs" -Filter 'TurkArena*.log' | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | ForEach-Object { Get-Content $_.FullName -Tail 12 }
exit 0
