# Anlatıcı sözlerinin doğru okunuşu: Windows'un Türkçe sesi (Tolga) her sözü bir doğru, üç de bilerek bozuk ünlüyle okur. İnternet gerekmez.
#   Art\okunus.ps1 -Sozler <sozler.json> -Cikti <klasor>     anlatici_bitir.py bunlarla karşılaştırır
param([Parameter(Mandatory=$true)][string]$Sozler,[Parameter(Mandatory=$true)][string]$Cikti)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.DataReader,Windows.Storage.Streams,ContentType=WindowsRuntime]
$gorev=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Result($islem,[Type]$tur){ $t=$gorev.MakeGenericMethod($tur).Invoke($null,@($islem)); $null=$t.Wait(30000); $t.Result }
New-Item -ItemType Directory -Force $Cikti | Out-Null
$okuyan=New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$okuyan.Voice=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object { $_.DisplayName -match 'Tolga' } | Select-Object -First 1
$liste=[IO.File]::ReadAllText($Sozler,[Text.Encoding]::UTF8) | ConvertFrom-Json
foreach($satir in $liste.PSObject.Properties){
 $akis=Wait-Result ($okuyan.SynthesizeTextToStreamAsync($satir.Value)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
 $okur=New-Object Windows.Storage.Streams.DataReader ($akis.GetInputStreamAt(0)); $boy=[uint32]$akis.Size
 $null=Wait-Result ($okur.LoadAsync($boy)) ([uint32]); $bayt=New-Object byte[] $boy; $okur.ReadBytes($bayt); [IO.File]::WriteAllBytes("$Cikti\$($satir.Name).wav",$bayt) }
"$(@($liste.PSObject.Properties).Count) okunus"