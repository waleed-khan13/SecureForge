# SecureForge offline validation

Temurin Web24 offline trial df38b0f15424c12f00961d01308efee1b13f935ad68e15a9317476e553a850bd on a fresh Windows Sandbox guest. The installer was extracted on the host and mounted read-only. No network adapters were active. The guest had no existing SecureForge installation. Tests used the bundled synthetic fixtures with trusted checks enabled. Counts are raw diagnostics and do not indicate confirmed vulnerabilities.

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


## Coverage and limitations

This internal candidate completed all 24 checks with 26 raw diagnostics. The bundled Eclipse Temurin JRE has 316 files verified against the vendor's Windows x64 archive. Its associated source archive and build metadata share the same source tag and build commit. The guest used installed Microsoft Edge. Desktop smoke, PDF generation, offline npm, lint scope and the CA2200 regression fixture passed. The GHSA-only Trivy snapshot reported the expected MEDIUM diagnostic. No OS vendor feed coverage is claimed. This archive predates the optional publisher terms screen and is not a public distribution build.
