# Offline archive build

This is a maintainer workflow for a populated local staging area. There is no publicly released all-in-one binary yet. Do not use the GitHub source archive as an installer.

1. Prepare and verify the dashboard payloads as described by the packaging scripts. Keep scanner and runtime archives, app.zip, WebView2.exe and both English help files in work/portable/in. Run installer/check-release.py against the reviewed dashboard ZIP before repacking.
2. Use a fresh output directory. Allow at least 12 GB of additional staging space. The compact workflow expects a compatible 7za.exe in work/compact/node_modules/7zip-bin/win/x64. The local evaluation used the npm package 7zip-bin 5.2.0 with lifecycle scripts disabled. Use a reviewed archiver and build only from trusted inputs.
3. Run the commands below from the repository root in PowerShell with Python 3.11+, .NET Framework and the Windows build prerequisites available.

~~~powershell
python installer/compact.py
if ($LASTEXITCODE) { throw 'Compression failed' }
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /out:work\compact\verify.exe /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll installer\VerifyCompact.cs work\compact\Manifest.cs
if ($LASTEXITCODE) { throw 'Verifier build failed' }
& work\compact\verify.exe
if ($LASTEXITCODE) { throw 'Payload verification failed' }
~~~

The builder stores scanner and runtime entries without inner compression, rebuilds Setup with the matching SHA-256 manifest and compresses the whole folder using solid LZMA2. The test compares every inner ZIP entry against its original and verifies the runtime installer digest. Archive integrity alone cannot establish publisher identity, licensing or successful installation.

## Release checklist

- Review distribution rights for every bundled runtime, tool, dependency and database. Include notices and corresponding source where required. The application MIT license does not cover those packages.
- Treat the current build as unsigned. A signed build needs a signing step before the final archive is created. Verify signatures and hashes, then test the exact archive on a clean Windows x64 guest.
- Check the finished file is below the per-asset limit and supply its SHA-256 alongside it. Never include the working directory, real repositories, reports, user settings or credentials.
- On the receiving PC, extract the complete archive to a short local path with about 7 GB free for extraction and at least 12 GB additional system drive space. Run Setup.exe once. Keep the inner ZIP files intact.
