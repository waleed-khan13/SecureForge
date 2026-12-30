# Code signing policy

SecureForge Web24 is unsigned. No certificate has been approved for this project. We are evaluating [SignPath Foundation](https://signpath.org/terms) for free open-source signing.

The current maintainer, reviewer and release approver is [@waleed-khan13](https://github.com/waleed-khan13). The maintainer reviews external contributions and manually approves signing and publication for a specific commit and verifiable build. Use MFA for both services.

## Signing order

1. Sign the project-built SecureForge.exe before assembling app.zip. Preserve third-party signatures. Include reviewed notices, applicable end-user terms and matching source access.
2. Finalize payload hashes and compile Setup.exe. Compact builds need their own manifest. Sign the final Setup.exe separately. Do not rebuild it after signing.
3. Run installer/verify-signatures.ps1 on the extracted app and Setup with the approved certificate thumbprint. Recheck the archive hash, clean installation, removal and all 24 checks.
4. Publish only after distribution issues are resolved. Include the checksum and corresponding source instructions alongside each release.

## Privacy

See the [privacy policy](PRIVACY.md) for local storage, client access and external services.

Reports and drafts reside in the local workspace. Public imports contact GitHub. Trusted checks can execute project scripts, change files and contact services. Scanner and runtime behavior depends on third-party software. Review project scripts and network policy first.

AI clients can transmit information to providers. Standard MCP exposes summary counts and selected rule groups. Codex mode also supplies relative paths and rule locations for requested project scans independently of the dashboard toggle. Only authorize projects you may share. See [client instructions](integrations/README.md).
