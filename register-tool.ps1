param(
 [Parameter(Mandatory)][ValidateSet('gitleaks','opengrep','osv-scanner','trivy')][string]$Name,
 [Parameter(Mandatory)][string]$Executable,
 [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$Sha256
)
$ErrorActionPreference='Stop'
$Name=$Name.ToLowerInvariant()
$source=(Resolve-Path -LiteralPath $Executable).Path
if((Get-FileHash -LiteralPath $source).Hash -ne $Sha256){throw 'Unexpected executable digest'}
$dir=Join-Path $PSScriptRoot "tools\$Name"
$dest=Join-Path $dir "$Name.exe"
$trust=Join-Path $PSScriptRoot 'trust.json'
$data=if(Test-Path $trust){Get-Content $trust -Raw | ConvertFrom-Json}else{[pscustomobject]@{}}
if(Test-Path $dest){throw 'Existing executable found. Review it before replacing.'}
New-Item -ItemType Directory -Path $dir -Force|Out-Null
Copy-Item -LiteralPath $source -Destination $dest
if((Get-FileHash -LiteralPath $dest).Hash -ne $Sha256){throw 'Copy verification failed'}
$data|Add-Member -NotePropertyName $Name -NotePropertyValue $Sha256.ToLowerInvariant() -Force
[IO.File]::WriteAllText($trust,($data|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
Write-Output "Registered $Name"
