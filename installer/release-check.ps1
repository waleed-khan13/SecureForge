# Run from the SecureForge root after assembling the candidate. Does not publish.
param([string]$ApprovalFile = 'work/portable/review/approvals.json')
$ErrorActionPreference='Stop'
$root=(Resolve-Path 'work/portable/in').Path
$issues=[Collections.Generic.List[string]]::new()
$hashes=@{}
foreach($file in 'app.zip','runtime.zip','scanners.zip','WebView2.exe','Setup.exe'){
 $hashes[$file]=(Get-FileHash -LiteralPath (Join-Path $root $file)).Hash
}
$approval=if(Test-Path -LiteralPath $ApprovalFile){Get-Content -LiteralPath $ApprovalFile -Raw|ConvertFrom-Json}
foreach($file in $hashes.Keys){
 if(!$approval -or $approval.hashes.$file -ne $hashes[$file]){$issues.Add("Missing matching review for $file")}
}
if(!$approval.reviewer -or !$approval.redistributionApproved -or $approval.redistributionApproved -isnot [bool]){$issues.Add('Redistribution review incomplete')}
if(!$approval.cleanInstall -or !$approval.upgrade -or !$approval.uninstall -or !$approval.liveClients){$issues.Add('Candidate acceptance evidence incomplete')}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$temp=Join-Path $env:TEMP ('sf-release-'+[guid]::NewGuid().ToString('N')+'.exe')
$zip=[IO.Compression.ZipFile]::OpenRead((Join-Path $root 'app.zip'))
try {
 [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry('SecureForge.exe'),$temp)
 $publisher=$null
 foreach($file in @($temp,(Join-Path $root 'Setup.exe'),(Join-Path $root 'WebView2.exe'))){
  $sig=Get-AuthenticodeSignature -LiteralPath $file
  $name=if($file -eq $temp){'SecureForge.exe'}else{Split-Path -Leaf $file}
  if($sig.Status -ne 'Valid'){$issues.Add("$name signature $($sig.Status)");continue}
  if($name -eq 'WebView2.exe'){
    if($sig.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation,'){$issues.Add('Unexpected WebView2 publisher')}
  }else{
    if(!$sig.TimeStamperCertificate){$issues.Add("$name lacks timestamp")}
    if($publisher -and $publisher -ne $sig.SignerCertificate.Thumbprint){$issues.Add('Publisher mismatch')}
    $publisher=$sig.SignerCertificate.Thumbprint
  }
 }
}finally{$zip.Dispose();if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp}}
$hashes|ConvertTo-Json|Set-Content work/portable/review/candidate-hashes.json
if($issues.Count){$issues;exit 1}
'Candidate checks passed. No publication performed.'
