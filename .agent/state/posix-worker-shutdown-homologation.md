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
- Investigation branch: `investigation/android-thread-shutdown`, current
  fetched head `1ce660953d76d96427a205c14624d2f3d7f66e7b`.
- PR #583 is open, draft, base `master` at `6beef491f28c63aa364d3661dd5c37ccff01fb0d`.
- Worktrees are recorded in `POSIX-HOMOLOGATION-PLAN.md`.
- Active slice: review implementation and reusable test infrastructure; no
  validation for the POSIX candidate has been run yet.

## Next Concrete Action

Review the complete production diff in the PR worktree, trace generic worker
admission/context/rooting through thread wrapper and shutdown, then inspect the
#465 native runtime regression infrastructure and the canonical build workflow.

## Evidence and Deferrals

- PR metadata/description fetched from GitHub; exact details in the plan.
- Both named branches fetched. Desktop runtime is hosted-CI-only; Android
  runtime is the local API 30 ARM64 emulator. No builds or runtime tests have
  yet run on this candidate.
- Reserve the final 15 minutes for docs, commit, push, and exact remote-head
  verification.
