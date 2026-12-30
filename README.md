# SecureForge

[![Windows build](https://github.com/waleed-khan13/SecureForge/actions/workflows/windows.yml/badge.svg)](https://github.com/waleed-khan13/SecureForge/actions/workflows/windows.yml) · [Code signing policy](CODE_SIGNING.md) · [Privacy policy](PRIVACY.md)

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

## Web24 checks

The full package has 24 checks. SecureForge detects source extensions and package declarations, then selects checks for matching inputs. React Hooks also runs on JSX. TypeScript ESLint checks selected syntax rules, not a full type build. Next.js ESLint uses a fixed rule subset. Oxlint uses the bundled JSON policy. Generated directories are excluded by default for these linters.

To prepare the web dependencies in a provisioned Windows workspace, copy both manifests from web into runtime/web, run npm ci there and copy web/secure.cjs to tools/eslint/secure.cjs. Pin reviewed entry files using the example catalog. The release app payload includes runtime/web, so exclude that directory from the runtime ZIP. Compile fixtures/Hello.java with javac before staging the synthetic suite. Select the fixtures directory outside ignored directories. Enable trusted checks only after reviewing the samples. Some samples intentionally trigger alerts. The standalone installer includes the Java class and runtimes.

Checkov supports Terraform, Dockerfiles and Kubernetes manifests. Trusted Playwright runs configured tests or checks local HTML titles and language attributes offline. ZAP passively reviews existing HAR or single-HAR ZIP inputs. No traffic means no passive traffic result.

## Codex project review

Use the installed executable with the single argument --mcp-codex and follow [the project review instructions](integrations/CODEX.md). This optional mode exposes rule IDs and relative locations for a requested local static scan without the dashboard sharing toggle. Codex can request any local project folder accessible to the process. Restrict tool access to projects you authorize. Client instructions require approval before changes and a subsequent rescan. The connector itself does not edit source. See [client configuration](integrations/README.md).

## Reading a scan

- The dashboard shows the active file or batch when the adapter reports it. Project-wide scanners show their root directory and an activity bar. A skipped row explains which input the tool needs.
- Open **View findings** to filter by tool, search by file or rule, or page through ten groups at a time. Print retains the full report.
- ESLint uses a fixed security policy. It excludes generated folders such as .next, dist, build and coverage by default. Use Optional checks to include them. Dependencies in node_modules remain excluded. Warning counts are review signals, not confirmed vulnerabilities.
- Staging an offline release requires both PyPI and npm OSV snapshots in the local osv-scalibr cache. Neither database is committed. See [compact packaging](installer/COMPACT.md).

## Tool coverage

The registration helper handles Gitleaks, Opengrep, OSV-Scanner and Trivy. Offline OSV and Trivy require compatible local advisory databases. The local Opengrep policy contains example Python and web rules and provides limited coverage. Extended adapter paths are shown in [catalog.example.json](catalog.example.json). Provision the matching packages and runtimes before creating a local catalog.json and pinning executable hashes in trust.json. See [adapter code](src/adapters.py) for the expected layouts. Extended checks require the Python environment under tools/bandit/Scripts. PDF export uses Node and Playwright. Printing from the UI works independently.

The other adapters cover Bandit, cargo-audit, Checkov, clang-tidy, Clippy, Cppcheck, ESLint, FindSecBugs, gosec, hadolint, PHPStan, Playwright, Roslyn, ShellCheck, SpotBugs and passive ZAP analysis of supplied test traffic. Builds and tests can execute project code. Run trusted checks only in a suitable environment. This app does not isolate arbitrary repositories.

Rows show tool status and raw finding counts. A compatible JSON adapter may provide a native project score. The dashboard sums earned points and possible points across completed scored checks only. Severity ratings and missing checks never become project scores. The current bundled adapters do not produce a project score.

## AI review

Configure an MCP client with the absolute executable path and the single argument `--mcp`. The latest summary includes counts and statuses. Share one report explicitly to expose grouped rule identifiers and tool names. Ask the client to read shared findings and save a draft. Keep the panel open for automatic updates. Review the draft and stop sharing. Cloud clients can transmit shared data to their providers.

## Testing evidence

See the [offline Windows Sandbox results](tests/Web24-QA.md) for the local Web24 ZIP tested with synthetic fixtures. The maintainer performed this test separately from the automated build. It does not measure community adoption or certify other installer builds.

## Windows builds

[GitHub Actions](https://github.com/waleed-khan13/SecureForge/actions/workflows/windows.yml) tests the dashboard with simulated data, checks stack detection, compiles Setup with a test manifest, and builds and tests the unsigned Rust desktop executable and MCP bridge on Windows. Successful main builds retain a desktop-only CI artifact for 14 days with a SHA-256 digest and commit ID. The test installer is never distributed. The offline scanner bundle is assembled separately and remains under redistribution review.

## Tests and distribution

Run `python tests/bridgecheck.py target/debug/secureforge.exe` after a debug build. For dashboard simulation run npm ci --prefix tests --ignore-scripts and then `node tests/dashboard.cjs` with Edge installed. The [installer scripts](installer) are maintainer tooling for a pre-provisioned workspace. They require local runtimes, pinned scanner packages, databases and an offline WebView2 installer. Review staging paths carefully. Never publish your workspace, local trust files, credentials, generated reports or unreviewed third-party archives.

## License

[MIT](LICENSE) covers original SecureForge code. Third-party components retain their own licenses. The project is an evaluation build. No signed public binary is included.

[Code signing policy](CODE_SIGNING.md)
