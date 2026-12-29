$ErrorActionPreference='Stop'
function Note($message){Add-Content C:\Results\cycle.txt "$(Get-Date -Format T) $message"}
function Setup-Check($options,$expect){
 $p=Start-Process C:\Package\Setup.exe -ArgumentList $options -WindowStyle Hidden -Wait -PassThru
 Note "$options exit $($p.ExitCode)"
 if($p.ExitCode -ne $expect){throw 'Unexpected exit code'}
}
try{
 if($env:USERNAME -ne 'WDAGUtilityAccount'){throw 'Disposable Sandbox required'}
 $app=Join-Path $env:LOCALAPPDATA SecureForge4
 if(Test-Path $app){throw 'Existing installation'}
 & compact.exe /C /Q /I "$env:LOCALAPPDATA" *>C:\Results\compression.txt
 $shortcut=Join-Path ([Environment]::GetFolderPath('Programs')) 'SecureForge 0.4.lnk'
 $key='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\SecureForge4'
 $folder=New-Item -ItemType Directory -Path "$app-saved-20261229084217\reports" -Force
 $saved=New-Item -ItemType File -Path (Join-Path $folder.FullName 'sample.txt') -Value 'PRESERVE'
 Note 'Simulated saved report folder in fresh guest'
 Setup-Check '/quiet' 0
 if(!(Test-Path "$app\SecureForge.exe") -or !(Test-Path $shortcut) -or !(Test-Path $key) -or (Get-Content $saved.FullName) -ne 'PRESERVE'){throw 'Reinstallation failed'}
 Note 'PASS installation alongside simulated backup'
}catch{Note "FAIL $_"}finally{Copy-Item "$env:TEMP\SecureForge4-setup.log" C:\Results\setup.log -ErrorAction SilentlyContinue}

