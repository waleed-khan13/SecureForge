# SecureForge Web24 | Offline Windows QA

Windows Sandbox x64 build 26100, networking disabled, clean user profile, no pre-existing development tools detected. Setup ran in quiet mode from read-only staged files verified against the ZIP. No host development workspace was mounted. This tests one disposable Windows environment.

Installer: SecureForge-0.4.0-Web24-Windows-x64.zip

SHA-256: 436998b2f8c6db1d190e2526ed339eb15a0f4c1f6efea1c666d030e8891cfe55

## Results

24 of 24 checks completed on the included synthetic fixtures. Alerts are expected. Completion measures execution only.

| Check | Status | Raw alerts |
|---|---|---:|
| bandit | Completed | 0 |
| cargo-audit | Completed | 0 |
| checkov | Completed | 9 |
| clang-tidy | Completed | 0 |
| clippy | Completed | 0 |
| cppcheck | Completed | 0 |
| eslint | Completed | 1 |
| findsecbugs | Completed | 0 |
| gitleaks | Completed | 0 |
| gosec | Completed | 0 |
| hadolint | Completed | 0 |
| next-eslint | Completed | 1 |
| opengrep | Completed | 2 |
| osv-scanner | Completed | 2 |
| oxlint | Completed | 1 |
| phpstan | Completed | 0 |
| playwright | Completed | 0 |
| react-hooks | Completed | 1 |
| roslyn | Completed | 0 |
| shellcheck | Completed | 2 |
| spotbugs | Completed | 0 |
| trivy | Completed | 1 |
| typescript-eslint | Completed | 1 |
| zap | Completed | 5 |

The four web adapters each reported fixture diagnostics. Native desktop smoke, PDF creation, ESLint active-file events, generated-file exclusion and opt-in, and offline npm lookup passed. The runner exit field in the guest log was empty. Results were verified directly against the saved report.

No live cloud AI, physical hardware, upgrade or other operating system was tested in this run. Unsigned local evaluation package.