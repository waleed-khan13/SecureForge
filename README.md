# SecureForge

A Windows desktop dashboard for local code checks. Choose a project and run the configured scanners one at a time. See each result separately, inspect grouped findings and print the report. Optional MCP access lets an AI client read a limited summary.

**Source preview for Windows x64.** The repository includes the Rust/Tauri application, dashboard, adapter source, tests and packaging scripts. Scanner binaries, advisory snapshots, client credentials and private reports are excluded. A source checkout starts with an empty tool registry.

## First run

Install stable Rust with the MSVC toolchain, Visual Studio C++ Build Tools, the Windows SDK, Microsoft Edge WebView2 and Git. Use PowerShell in a writable folder.

```powershell
git clone https://github.com/waleed-khan13/SecureForge.git
Set-Location SecureForge
cargo test --locked
cargo run --locked
```

Close the app to add your first scanner. Obtain a Windows executable from [Gitleaks releases](https://github.com/gitleaks/gitleaks/releases). Verify the publisher's release archive checksum before extracting it. Register the verified executable from PowerShell.

```powershell
$exe = Read-Host 'Full path to the verified gitleaks.exe'
.\register-tool.ps1 -Name gitleaks -Executable $exe -Sha256 (Get-FileHash -LiteralPath $exe).Hash
cargo run --locked
```

Open **Project Scan**, select **Local folder**, choose the included fixtures directory and click **Start scan**. Zero findings from one tool does not certify a project. Keep project build checks disabled for unfamiliar code. Development builds use the checkout as their workspace. Release builds expect the tools, rules, reports directory and trust file next to the executable.

## Reading a scan

- The dashboard shows the active file or batch when the adapter reports it. Project-wide scanners show their root directory and an activity bar. A skipped row explains which input the tool needs.
- Open **View findings** to filter by tool, search by file or rule, or page through ten groups at a time. Print retains the full report.
- ESLint uses a fixed security policy. It excludes generated folders such as .next, dist, build and coverage by default. Use Optional checks to include them. Dependencies in node_modules remain excluded. Warning counts are review signals, not confirmed vulnerabilities.
- Staging an offline release requires both PyPI and npm OSV snapshots in the local osv-scalibr cache. Neither database is committed. See [compact packaging](installer/COMPACT.md).

## Tool coverage

The registration helper handles Gitleaks, Opengrep, OSV-Scanner and Trivy. Offline OSV and Trivy require compatible local advisory databases. The included Opengrep rule is a minimal demonstration. Extended adapter paths are shown in [catalog.example.json](catalog.example.json). Provision the matching packages and runtimes before creating a local catalog.json and pinning executable hashes in trust.json. See [adapter code](src/adapters.py) for the expected layouts. Extended checks require the Python environment under tools/bandit/Scripts. PDF export uses Node and Playwright. Printing from the UI works independently.

The other adapters cover Bandit, cargo-audit, Checkov, clang-tidy, Clippy, Cppcheck, ESLint, FindSecBugs, gosec, hadolint, PHPStan, Playwright, Roslyn, ShellCheck, SpotBugs and passive ZAP analysis of supplied test traffic. Builds and tests can execute project code. Run trusted checks only in a suitable environment. This app does not isolate arbitrary repositories.

Rows show tool status and raw finding counts. A compatible JSON adapter may provide a native project score. The dashboard sums earned points and possible points across completed scored checks only. Severity ratings and missing checks never become project scores. The current bundled adapters do not produce a project score.

## AI review

Configure an MCP client with the absolute executable path and the single argument `--mcp`. The latest summary includes counts and statuses. Share one report explicitly to expose grouped rule identifiers and tool names. Ask the client to read shared findings and save a draft. Keep the panel open for automatic updates. Review the draft and stop sharing. Cloud clients can transmit shared data to their providers.

## Tests and distribution

Run `python tests/bridgecheck.py target/debug/secureforge.exe` after a debug build. For dashboard simulation install Playwright locally and run `node tests/dashboard.cjs` with Edge installed. The [installer scripts](installer) are maintainer tooling for a pre-provisioned workspace. They require local runtimes, pinned scanner packages, databases and an offline WebView2 installer. Review staging paths carefully. Never publish your workspace, local trust files, credentials, generated reports or unreviewed third-party archives.

## License

[MIT](LICENSE) covers original SecureForge code. Third-party components retain their own licenses. The project is an evaluation build. No signed public binary is included.
