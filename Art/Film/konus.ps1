# Replikleri bilgisayardaki Turkce Windows sesiyle (Tolga) ham olarak okutur. Internet gerekmez.
#   Art\Film\konus.ps1 -Cikti <klasor>     replikler.json -> <klasor>\<ad>.wav; duyguyu sonra ses.py verir
param([Parameter(Mandatory=$true)][string]$Cikti,[string]$Ses='Tolga')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.DataReader,Windows.Storage.Streams,ContentType=WindowsRuntime]
$gorev=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Result($islem,[Type]$tur){ $t=$gorev.MakeGenericMethod($tur).Invoke($null,@($islem)); $null=$t.Wait(30000); $t.Result }
New-Item -ItemType Directory -Force $Cikti | Out-Null
$okuyan=New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$kim=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object { $_.DisplayName -match $Ses } | Select-Object -First 1
if(-not $kim){ throw "Ses bulunamadi: $Ses" }
$okuyan.Voice=$kim
$liste=[IO.File]::ReadAllText("$PSScriptRoot\replikler.json",[Text.Encoding]::UTF8) | ConvertFrom-Json
foreach($satir in $liste.PSObject.Properties){
 $soz=[Security.SecurityElement]::Escape($satir.Value.soz)
 $ssml="<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='tr-TR'><prosody rate='$($satir.Value.hiz)' pitch='$($satir.Value.perde)'>$soz</prosody></speak>"
 $akis=Wait-Result ($okuyan.SynthesizeSsmlToStreamAsync($ssml)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
 $okur=New-Object Windows.Storage.Streams.DataReader ($akis.GetInputStreamAt(0)); $boy=[uint32]$akis.Size
 $null=Wait-Result ($okur.LoadAsync($boy)) ([uint32]); $bayt=New-Object byte[] $boy; $okur.ReadBytes($bayt)
 [IO.File]::WriteAllBytes("$Cikti\$($satir.Name).wav",$bayt); "$($satir.Name)  $([int]($boy/1kb)) KB"
}
"ses: $($kim.DisplayName) $($kim.Language)"
