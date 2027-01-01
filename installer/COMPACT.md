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

## Private Web24 Actions build

The manual Offline Web24 workflow runs in the private SecureForge-build-inputs repository. Only maintainers with access can run it on main. Pin the reviewed public SecureForge commit in the checkout step before dispatch. The public Windows workflow has no access to the private seed.

The private job tests and builds the pinned desktop, checks MCP, downloads the 37 parts from the private web24-input-v1 release and runs installer/offline.py with Python 3.11 or later, 7-Zip and the Windows framework compiler. The seed hash pins the scanner binaries, offline snapshots, runtimes and fixtures. Updating those requires a fresh inventory and a new seed. Only the selected application files and installer are rebuilt. A build requires network access. Local installation requires the entire archive and a compatible extractor and does not fetch scanners.

The job verifies the inner ZIPs and 24 registered entry point digests, generates the Setup manifest and tests the solid archive. The private draft contains a single install archive, a SHA-256 file and build.json. An archive test does not demonstrate that all checks ran. Repeat the disconnected Windows guest test on the exact candidate before promotion.

### Distribution review

Keep the draft private. The npm index maps the seed manifest inventory to license, attribution and README files. It does not establish complete transitive coverage. The source-candidates.json digests identify upstream evidence and do not fulfill a corresponding source obligation by themselves.

Record publisher authorization for the actual Visual C++ files, assess the .NET SDK terms and end-user agreement, or replace those payloads with reviewed alternatives. Match Git for Windows components, scanners and JDK to source and build instructions. Review browser and advisory data terms, native libraries, bundled dependencies and the final notices against the candidate hash. No step promotes the draft to a public release.

## Optional managed C# source profile

For an internal trial without Git for Windows or the .NET SDK in the runtime ZIP, set SF_MANAGED_INPUTS to a local directory with the two NuGet packages pinned in portable_runtime.py. Obtain the exact files from NuGet, check both signatures with dotnet nuget verify, and keep the original names in lowercase. The packager checks SHA-256 before loading either package. Use a fresh directory for temporary ZIPs. Keep the full profile available for projects requiring MSBuild.

This profile uses the .NET Framework already present on the tested Windows image. Roslyn compiles simple Microsoft.NET.Sdk net10.0 source projects into a temporary library using the bundled reference assemblies and analyzers. It does not run MSBuild, NuGet restore or project-generated targets. Results are source diagnostics and may differ from a project build. Projects with explicit references or custom compilation inputs should use the full profile. Remote cloning in the reduced profile uses Git for Windows under Program Files on the host.

Run python tests/managed_offline.py PATH_TO_EXTRACTED_PACKAGE to verify the tool catalog, the managed analyzer, and SDK and Git exclusions. Follow with the offline guest test and a separate warning fixture. These checks are independent of redistribution eligibility. Both profiles remain internal candidates until the remaining rights and source review is complete.

## Temurin and Edge internal profile

Use an extracted managed Web24 package in a fresh working directory under package/. Provide the pinned Temurin JRE ZIP and matching source archive in a separate inputs folder. Extract the original cache/trivy/db/trivy.db from scanners.zip to a temporary path. From installer/feeds run go run . INPUT_DATABASE OUTPUT_DATABASE with absolute paths. Place the fresh filtered.db in the working directory. From the repository root run python installer/reviewed_profile.py WORKING_DIRECTORY TEMURIN_DIRECTORY ADVISORY_NOTICES_ZIP. Run only with trusted, verified local artifacts. Keep the source kit separate and available alongside any authorized release.

The trial uses an existing Windows Edge installation for Playwright and PDF. It does not include Chromium. The Trivy snapshot includes GitHub language advisories only. It excludes OS feeds, non-GitHub feeds and third-party descriptions. The fixture test does not demonstrate equivalent coverage across projects.

A clean offline Windows Sandbox guest completed all 24 checks, the Edge and PDF checks, offline npm lookup and CA2200 fixture. The initial database stored a numeric severity and Trivy reported UNKNOWN. The corrected filter writes a severity label. A focused offline retest recovered MEDIUM on the same requirements fixture. The repack verified the 24 tool hashes and ZIP integrity. The corrected archive passed a second full disconnected guest test with 24 completed checks and MEDIUM restored. No publisher authorization is implied.


For a distribution build, the publisher must supply reviewed end-user and distributor terms. Pass public_terms=path to compile_setup with a UTF-8 text file. This embeds the terms and enables PUBLIC_TERMS. The public installer rejects silent installation with code 1602. Internal validation builds omit the flag and must not be promoted as public releases. Check that the final terms cover the shipped components, rights and obligations before rebuilding. Verify the public UI, refusal and installation flows on that exact build.
