# SecureForge offline validation

Official Visual C++ offline test using internal quiet Setup on a fresh Windows Sandbox guest. The staged payload was mounted read-only. The public candidate adds a consent dialog and notices. The public installer itself was not interactively tested. No network adapters were active. The guest had no existing SecureForge installation. Tests used the bundled synthetic fixtures with trusted checks enabled. Counts are raw diagnostics and do not indicate confirmed vulnerabilities.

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

## Guest results

~~~
3:10:20 PM Windows 10.0.26100.0 | clean True | D workspace False | free 83111444480

3:10:24 PM Existing runtimes

3:16:39 PM Setup 0

3:22:55 PM Runner 0

3:22:56 PM Completed 24/24

3:23:12 PM Desktop 0

3:23:32 PM PDF 56284

3:23:43 PM PASS ESLint active file, build exclusion and opt-in

3:24:09 PM PASS offline npm lookup (exit 1)

3:24:10 PM PASS 24 checks and web diagnostics

3:24:28 PM PASS CA2200 without SDK or bundled Git

3:24:28 PM Finished
~~~

Edge process starts observed: 17.

This test covers one guest image. It does not establish behavior on every Windows version, physical hardware or external projects. No live service or cloud AI was tested.

The official Microsoft x64 runtime returned exit code 0. The guest and candidate had identical scanner, runtime, WebView2 and VC installer hashes. All previous application entries matched byte for byte. The candidate added 11 notice files. Its quiet mode correctly returned 1602.
