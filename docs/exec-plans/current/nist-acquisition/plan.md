# Approved SD302 acquisition before Phase 5

Scope: download the user-approved participant metadata, errata, and SD302a–i
into `/Users/darren/dev/nist-data`, outside the repository. Preserve original
files without extracting or processing biometric data. No Phase 5 implementation.

Authorization: user supplied NIST approval and download links on 2026-10-21.
Source: https://www.nist.gov/itl/iad/btg/nist-special-database-302.
Do not put access tokens, signed URLs, participant metadata, or data in this repo.

## Execution

- Checked repository architecture, stack, tooling, security, testing, and review guidance.
- Confirmed approximately 1.6 TiB free before acquisition.
- Decoded quoted-printable email wrapping in the approved links.
- Started a detached, resumable downloader with three concurrent transfers.
- Participant metadata and errata passed the email's SHA-256 checks.
- Acquisition complete: all eleven files passed the approval email SHA-256 checks.
- Completion checked on 2026-10-22; all verified files remain present at their recorded sizes.

## Completion evidence

Local `download.log` reports transfer failures and per-file hash verification.
Local `verification.json` records file names, exact byte counts, supplied versions,
and expected SHA-256 values only after successful verification. All eleven files
must be verified before acquisition is complete. Partial downloads retain `.part`
names; verified archives use `.zip`. Preserve the supplied SD302f version string
`20181814` verbatim rather than guessing a correction.

The local README records provenance and terms reminders. Original archives remain
unextracted. No application code changed; application test gates are not applicable.
