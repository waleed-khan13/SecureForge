# SecureForge offline validation

Managed Web24 internal candidate BAF1D5F8EC71E662FEE2EA4326B1040397AB50C17CC1FA4B1C79BBB8A997AF84 on a fresh Windows Sandbox guest. The installer was extracted on the host and mounted read-only. No network adapters were active. The guest had no existing SecureForge installation. Tests used the bundled synthetic fixtures with trusted checks enabled. Counts are raw diagnostics and do not indicate confirmed vulnerabilities.

| Tool | Status | Findings | Previous fixture run |
|---|---|---:|---:|
| bandit | Completed | 0 | 0 |
| cargo-audit | Completed | 0 | 0 |
| checkov | Completed | 9 | 9 |
| clang-tidy | Completed | 0 | 0 |
| clippy | Completed | 0 | 0 |
| cppcheck | Completed | 0 | 0 |
| eslint | Completed | 1 | 1 |
| findsecbugs | Completed | 0 | 0 |
| gitleaks | Completed | 0 | 0 |
| gosec | Completed | 0 | 0 |
| hadolint | Completed | 0 | 0 |
| next-eslint | Completed | 1 | 1 |
| opengrep | Completed | 2 | 2 |
| osv-scanner | Completed | 2 | 2 |
| oxlint | Completed | 1 | 1 |
| phpstan | Completed | 0 | 0 |
| playwright | Completed | 0 | 0 |
| react-hooks | Completed | 1 | 1 |
| roslyn | Completed | 0 | 0 |
| shellcheck | Completed | 2 | 2 |
| spotbugs | Completed | 0 | 0 |
| trivy | Completed | 1 | 1 |
| typescript-eslint | Completed | 1 | 1 |
| zap | Completed | 5 | 5 |


## Other checks

The offline installer exited successfully. The desktop smoke check, PDF generation, ESLint scope and progress checks and offline npm advisory lookup passed. A separate C# fixture reported CA2200 at line one. No Git for Windows or .NET SDK was installed in the bundle. The process trace showed headless browser activity. Fixtures exercise each adapter and are not an assessment of general project coverage.

The test used one Windows Sandbox image, build 26100. The seven installer files were mounted read-only and the archive passed a separate 7-Zip integrity test. The desktop executable came from public Actions run 52808923011. The revised package and adapters were assembled locally. The package remains internal. No external services were tested.

## Remaining constraints

Roslyn source diagnostics cover simple net10.0 projects. Online GitHub cloning needs host Git. Distribution review remains open for Visual C++ runtime files, JDK sources, browser provenance and versions, advisory data and transitive components. This test does not grant permission to publish the binaries.
