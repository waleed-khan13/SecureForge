$ErrorActionPreference='Stop'
function Record-Result([string]$msg){Add-Content -Path C:\Results\progress.txt -Value "$(Get-Date -Format T) $msg"}
try{
 $app=Join-Path $env:LOCALAPPDATA 'SecureForge4'
 Record-Result "Windows $([Environment]::OSVersion.Version) | clean $(!(Test-Path $app)) | D workspace $(Test-Path D:\SecureForge) | free $((Get-PSDrive C).Free)"
 $tools=Get-Command python.exe,node.exe,cargo.exe,java.exe,dotnet.exe,git.exe -ErrorAction SilentlyContinue
 Record-Result "Existing runtimes $($tools.Name -join ',')"
 & compact.exe /C /Q /I "$env:LOCALAPPDATA" *>C:\Results\compression.txt
 $p=Start-Process C:\Package\Setup.exe -ArgumentList '/quiet' -PassThru -WindowStyle Hidden
 while(!$p.HasExited){Start-Sleep -Seconds 6;if(Test-Path "$env:TEMP\SecureForge4-setup.log"){Copy-Item "$env:TEMP\SecureForge4-setup.log" C:\Results\setup.log -Force}}
 Record-Result "Setup $($p.ExitCode)"
 if(Test-Path "$env:TEMP\SecureForge4-setup.log"){Copy-Item "$env:TEMP\SecureForge4-setup.log" C:\Results\setup.log -Force}
 if($p.ExitCode){throw "Installation failed"}
 $exe=Join-Path $app 'SecureForge.exe'
 Set-Location $app
$ErrorActionPreference="Continue"
 & "$app\tools\phpstan\runtime\php.exe" -v *>C:\Results\php.log
 & "$app\tools\phpstan\runtime\php.exe" "$app\tools\phpstan\phpstan.phar" analyse --no-progress --error-format=json --level=4 (Get-ChildItem "$app\fixtures" -Recurse -Filter *.php|Select-Object -First 1).FullName *>C:\Results\phpstan.log
$ErrorActionPreference="Stop"
 function Run-Checks {
  $p=Start-Process $exe -ArgumentList '--test-local-fixtures' -PassThru -WindowStyle Hidden -RedirectStandardOutput C:\Results\report.json -RedirectStandardError C:\Results\runner.log
  if(!$p.WaitForExit(1300000)){throw "Timed out"}
  $p.Refresh();Record-Result "Runner $($p.ExitCode)"
  $file=Get-ChildItem "$app\reports\*.json"|Sort-Object Name|Select-Object -Last 1
  if(!$file){throw "No report"}
  Copy-Item $file.FullName C:\Results\verified.json -Force
  $r=Get-Content $file.FullName -Raw -Encoding UTF8|ConvertFrom-Json
  $ok=@($r.scans|Where-Object status -eq Completed)
  Record-Result "Completed $($ok.Count)/$($r.scans.Count)"
  $r.scans |Format-Table name,status|Out-String|Set-Content C:\Results\checks.txt
  $p=Start-Process $exe -ArgumentList '--smoke-ui' -WindowStyle Hidden -PassThru -RedirectStandardOutput C:\Results\ui.log -RedirectStandardError C:\Results\ui-error.log
  Start-Sleep 10; Get-Process SecureForge,msedgewebview2 -ErrorAction SilentlyContinue|Format-Table Name,CPU,MainWindowTitle|Out-File C:\Results\windows.txt; if(!$p.HasExited){$null=$p.Handle}; if($p.WaitForExit(240000)){Record-Result "Desktop $($p.ExitCode)"}else{Record-Result 'Desktop timeout'}
  Get-Process SecureForge,msedgewebview2 -ErrorAction SilentlyContinue|Format-Table Name,CPU,MainWindowTitle|Out-File C:\Results\end.txt
  & "$app\runtime\node\node.exe" "$app\src\pdf.cjs" $file.BaseName "Windows Sandbox" *>C:\Results\print.log
  $pdf=Get-ChildItem "$app\reports\*.pdf"|Sort-Object Name|Select-Object -Last 1
  if($pdf){Copy-Item $pdf.FullName C:\Results\sandbox.pdf -Force;Record-Result "PDF $($pdf.Length)"}
  elseif($LASTEXITCODE){Record-Result "PDF failed"}
 }
 Run-Checks
 $probe=Join-Path $env:TEMP 'sf-test-input'
 New-Item -ItemType Directory -Path "$probe\.next" -Force | Out-Null
 'const demo = 1' |Set-Content "$probe\sample.js" -Encoding Ascii
 'function unfinished( {' |Set-Content "$probe\.next\generated.js" -Encoding Ascii
 '{"name":"sample","version":"1.0.0","lockfileVersion":3,"packages":{"":{"name":"sample","version":"1.0.0","dependencies":{"lodash":"4.17.21"}},"node_modules/lodash":{"version":"4.17.21"}}}'|Set-Content "$probe\package-lock.json" -Encoding Ascii
 $python="$app\tools\bandit\Scripts\python.exe"
 $lintArgs=@('-I','src\adapters.py','eslint',$probe,'static',"$app\tools\eslint\node_modules\eslint\bin\eslint.js")
 $ErrorActionPreference='Continue'
 $normal=& $python @lintArgs 2>C:\Results\default-stream.txt
 $generated=& $python @lintArgs --generated 2>C:\Results\extra-stream.txt
 $ErrorActionPreference='Stop'
 if($normal.Trim() -ne '[]' -or $generated -notmatch 'ESLint parser' -or !(Select-String -Path C:\Results\default-stream.txt -SimpleMatch 'sample.js' -Quiet)){throw 'ESLint scope or progress failed'}
 Record-Result 'PASS ESLint active file, build exclusion and opt-in'
 $env:LOCALAPPDATA="$app\cache"
 $ErrorActionPreference='Continue'
 & "$app\tools\osv-scanner\osv-scanner.exe" scan source --offline --offline-vulnerabilities --format json -L "$probe\package-lock.json" 2>C:\Results\npm-log.txt >C:\Results\npm.json
 $rc=$LASTEXITCODE
 $ErrorActionPreference='Stop'
 if($rc -notin 0,1 -or !(Select-String -Path C:\Results\npm-log.txt -Pattern 'found [1-9]' -Quiet)){throw "npm offline check failed ($rc)"}
 Record-Result "PASS offline npm lookup (exit $rc)"
 if(!(Select-String -Path C:\Results\ui.log -SimpleMatch 'Native UI smoke: true' -Quiet)){throw 'Desktop smoke failed'}
 if(!(Test-Path C:\Results\sandbox.pdf)){throw 'PDF missing'}
 $result=Get-Content C:\Results\verified.json -Raw -Encoding UTF8|ConvertFrom-Json
 if($result.scans.Count -ne 24 -or @($result.scans|Where-Object status -ne 'Completed').Count){throw 'Expected 24 completed checks'}
 foreach($name in 'react-hooks','next-eslint','typescript-eslint','oxlint'){
  if(!($result.scans | Where-Object {$_.name -eq $name -and $_.items.Count -gt 0})){throw "No sample diagnostic for $name"}
 }
 Record-Result "PASS 24 checks and web diagnostics"
 Record-Result "Finished"
}catch{Record-Result "$_ at $($_.InvocationInfo.ScriptLineNumber)"}
