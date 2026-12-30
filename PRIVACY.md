# SecureForge privacy policy

SecureForge is a Windows desktop application. Its own dashboard runs locally. You can choose a local project without configuring an AI account or using GitHub.

## Local data

The scanner processes project files and dependency metadata. Reports may contain project locations, files, line numbers, rule identifiers, tool results and a report heading. Local reports and AI drafts are stored in the reports folder of the workspace. Temporary clones, caches and tool outputs may also remain under work and cache. Protect this workspace and any exported PDFs. Close the application before removing data. Delete exported copies separately. Uninstallation can preserve reports.

## Network and code execution

- Selecting a public GitHub project contacts GitHub and creates a local clone. See the [GitHub privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
- Third-party runtimes and scanners have their own behavior. WebView2 may install or update through Microsoft. See the [Microsoft privacy statement](https://privacy.microsoft.com/privacystatement). SecureForge does not guarantee that all dependencies operate without network access.
- Optional trusted checks can run project code with the current user's permissions. They can write files, make network requests and access environment data. Keep this option disabled for unreviewed projects.

## Optional AI access

Standard MCP clients can read latest tool statuses and counts. Sharing a report enables connected clients to read grouped rule identifiers and tool names and save one draft. Stop sharing to revoke subsequent requests for that selection. Codex project mode separately allows scans of accessible local folders and returns relative file locations, line numbers and rules for the requested scan. It does not require the dashboard sharing toggle. Disable the connector in your client to remove that access.

Clients can send data to providers or read project files independently of SecureForge. Review the policies applicable to your account before sharing, including those of [OpenAI](https://openai.com/policies/privacy-policy/), [Anthropic](https://www.anthropic.com/legal/privacy) or [Google](https://policies.google.com/privacy). Revoking access does not erase information already sent.

For general questions use the [repository issues page](https://github.com/waleed-khan13/SecureForge/issues). Do not post private reports, credentials or client data.
