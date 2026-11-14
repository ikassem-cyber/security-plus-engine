# Phase 2 audit probes (preserved copies)

Copied from the session scratchpad on 2026-11-08 so the audit evidence survives the temp directory. These are the
reviewers' read-only reproduction scripts and outputs. **Run them only from a temporary working directory** with
`PYTHONPATH=<repo>/src`; several use relative `data/user/...` paths that are safe only because they first `chdir` into
a temp directory. Never run them with the repository root as the working directory unless you have read the script.
Paths inside the scripts may refer to the original scratchpad location.
