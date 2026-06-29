# GitHub Job Summary

When `GITHUB_ACTIONS=true`, PBIP Doctor writes a Markdown summary to the file
named by `GITHUB_STEP_SUMMARY`.

The summary includes:

- scanned project path
- severity counts
- success message when there are no findings
- findings grouped by severity
- file path, page name, message, and recommendation when available

Long reports are truncated after a fixed number of findings. The summary then
asks users to download the full report artifact or run PBIP Doctor locally.

PBIP Doctor escapes Markdown table-sensitive characters and HTML brackets. It
does not write full user JSON files to the summary.

If summary writing fails, scanning still completes and the CLI exit code is
preserved.

