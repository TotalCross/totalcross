<!--
Copyright (C) 2026 Amalgam Solucoes em TI Ltda

SPDX-License-Identifier: LGPL-2.1-only
-->
# POSIX Worker Shutdown Homologation State

## State

- Started: 2026-12-02T16:23:23Z. Hard deadline: 2026-12-02T19:23:23Z UTC.
- Final 15-minute closeout starts at 2026-12-02T19:08:23Z UTC.
- Production branch: `fix/posix-worker-shutdown`, initial PR head
  `e152abe8bd8c0f76d013b7372e1551a8456421ac`.
- Investigation branch: `investigation/android-thread-shutdown`; final report,
  results, and closeout state are committed and pushed.
- PR #583 is open, draft, base `master` at `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Worktrees are recorded in `POSIX-HOMOLOGATION-PLAN.md`.
- Candidate product source: `8c791d79e8400aa039cf3e1bcd7963db287a0269`.
  Final PR head `a34e40194e42633f7e1e14241081e394b973c4e8` adds only
  `workflow_dispatch` to the native regression workflow.
- Android API 30 ARM64, hosted native runtime, full compatibility matrix, and
  disposable #571/#573 graphics integration all completed. Results and
  limitations are in `POSIX-FINAL-REPORT.md` and
  `evidence/posix-homologation-results.json`.
- Both hosted workflows passed. PR #583 remains open and draft; no merge or
  issue update was performed.

## Next Concrete Action

Homologation is complete. Final review confirmed the target branch refs and
open/draft PR state; local runtime cleanup is complete.

## Evidence and Deferrals

- PR metadata/description fetched from GitHub; exact details in the plan.
- Hosted runs: Merge flow `46937956085` passed on product source `8c791d79`;
  Native startup regression `46938095297` passed on final PR head `a34e4019`.
- Android test artifact hashes, result counts, and local evidence paths are in
  `evidence/posix-homologation-results.json` and `evidence/INDEX.md`.
- At closeout, MANAGE_EXTERNAL_STORAGE was restored to `default`, READ/WRITE
  storage permissions remained denied, the external probe file was absent,
  adbd was unrooted, and the named emulator was stopped.
- Remaining limits: Windows runtime, active embedded-host unload/restart, and
  pthread create/join failure injection were not run. The POSIX selector is
  OS-derived rather than configurable; Windows/I386 compiled the inactive
  backend. The two-second grace and timeout policy need maintainer acceptance.
