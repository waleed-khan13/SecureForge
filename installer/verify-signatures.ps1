param(
 [Parameter(Mandatory)][string]$Application,
 [Parameter(Mandatory)][string]$Setup,
 [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{40}$')][string]$ExpectedThumbprint
)
$ErrorActionPreference='Stop'
$versions=@()
foreach($path in @($Application,$Setup)){
 $file=Get-Item -LiteralPath $path
 $signature=Get-AuthenticodeSignature -LiteralPath $file.FullName
 if($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate){throw "Missing valid timestamped signature on $path"}
 if($signature.SignerCertificate.Thumbprint -ne $ExpectedThumbprint){throw "Unexpected signing certificate on $path"}
 if($file.VersionInfo.ProductName -cne 'SecureForge' -or !$file.VersionInfo.ProductVersion){throw "Unexpected product metadata on $path"}
 $versions+=$file.VersionInfo.ProductVersion
}
if($versions[0] -ne $versions[1]){throw 'Product version mismatch'}
if((Get-FileHash -LiteralPath $Application).Hash -eq (Get-FileHash -LiteralPath $Setup).Hash){throw 'Expected two distinct artifacts'}
'Verified SecureForge signatures and product metadata'
